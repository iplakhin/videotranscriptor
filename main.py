#!/usr/bin/env python3
import sys
import tempfile
import time
import traceback

from pathlib import Path
from rich.panel import Panel, Text

from cli import log, build_parser, HAS_RICH, console
from preprocessing import detect_device, check_dependencies
from lang import to_nllb, to_xtts
from audio_extraction import extract_audio
from transcription import transcribe_segments
from translate import translate_segments
from synthesis import synthesize_track
from muxvideo import mux_video

"""
video_translate.py — pipeline: видео → извлечь аудио → STT посегментно
                     → перевод → TTS посегментно → сборка с паузами → новое видео

Использование:
  python video_translate.py video.mp4
  python video_translate.py video.mp4 --target-lang fra_Latn --tts-lang fr
  python video_translate.py video.mp4 --whisper-model medium --cpu --no-clone
  python video_translate.py video.mp4 --output-video result.mp4 --keep-original-audio

Зависимости:
  pip install openai-whisper transformers sentencepiece coqui-tts pydub rich ffmpeg-python
  apt install ffmpeg   # или: brew install ffmpeg / scoop install ffmpeg
"""

def main():
    #check_dependencies()
    args = build_parser().parse_args()

    video_path = Path(args.input)
    if not video_path.exists():
        log(f"[red]Файл не найден: {video_path}[/red]")
        sys.exit(1)

    audio_path = video_path.parent

    output_path = Path(args.output_video) if args.output_video else \
        video_path.parent / f"{video_path.stem}_dubbed{video_path.suffix}"

    tgt_nllb  = to_nllb(args.target_lang)
    src_nllb  = to_nllb(args.src_lang) if args.src_lang else "eng_Latn"

    tts_lang  = args.tts_lang or to_xtts(tgt_nllb)
    tgt_short = tgt_nllb.split("_")[0]

    device = detect_device(args.cpu)

    if HAS_RICH:
        console.print(Panel.fit(
            Text("🎬 Video Dub Pipeline", justify="center", style="bold white"),
            subtitle=f"{video_path.name}  →  {output_path.name}",
            border_style="cyan",
        ))

    total_start = time.time()

    with tempfile.TemporaryDirectory(prefix="audio_translate_") as tmp:
        tmp_dir = Path(tmp)
        try:
            # Шаг 1: извлечь аудио
            audio_path = extract_audio(video_path, audio_path)

            # Получаем длительность для сборки трека
            from pydub import AudioSegment as _AS
            total_duration = len(_AS.from_file(str(audio_path))) / 1000.0

            # Шаг 2: транскрибация посегментно
            segments = transcribe_segments(
                audio_path, args.whisper_model, device, args.src_lang
            )
            log(f"  [dim]Шаг 2 завершён, переходим к переводу...[/dim]")
            if not segments:
                log("[red]Whisper не нашёл речи в аудио. Проверьте файл.[/red]")
                sys.exit(1)

            # Шаг 3: перевод
            if src_nllb == tgt_nllb:
                log("[yellow]⚡ Языки совпадают, перевод пропущен[/yellow]")
                sys.exit(1)
            else:
                translated = translate_segments(segments, src_nllb, tgt_nllb, device)

            # Шаг 4: TTS + сборка
            speaker_wav = None if args.no_clone else audio_path
            dubbed_track = synthesize_track(
                translated, tts_lang, speaker_wav, tmp_dir, device, total_duration
            )

            # Шаг 5: сборка видео
            mux_video(video_path, dubbed_track, output_path,
                      tgt_short, args.keep_original_audio)

        except KeyboardInterrupt:
            log("\n[yellow]Прервано пользователем[/yellow]")
            sys.exit(0)
        except Exception:
            log("[red]Произошла ошибка:[/red]")
            traceback.print_exc()
            sys.exit(1)

    elapsed = time.time() - total_start
    m, s = divmod(int(elapsed), 60)
    if HAS_RICH:
        console.print(Panel.fit(
            f"[bold green]✓ Готово![/bold green]  Время: {m}м {s}с\n"
            f"Результат: [bold]{output_path}[/bold]",
            border_style="green",
        ))
    else:
        print(f"\nГотово! Время: {m}м {s}с | Файл: {output_path}")


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    main()