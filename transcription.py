from pathlib import Path
from cli import log, step_header


def transcribe_segments(audio_path: Path, model_size: str, device: str, src_lang: str | None) -> Path:
    step_header(2, 5, "Транскрибация аудио (Whisper, посегментно)")
    from faster_whisper import WhisperModel
    from pydub import AudioSegment

    script_dir = Path(__file__).parent
    transcript_path = script_dir / "transcript.txt"

    if transcript_path.exists():
        print(f"Файл transcript.txt существует в {script_dir}")
        return transcript_path

    duration = len(AudioSegment.from_file(str(audio_path))) / 1000.0
    log(f"  Длительность: [bold]{duration:.1f}с[/bold] | модель: [bold]{model_size}[/bold]")
    log("  Загрузка модели Whisper...")

    model = WhisperModel(model_size, device=device, compute_type="int8")

    decode_options = {
        "beam_size": 5 if device == "cuda" else 1,
        "language": src_lang,
        "vad_filter": True
    }

    log("  Транскрибация...")
    result = model.transcribe(audio=str(audio_path), **decode_options)

    segments = [
        {"start": s.start, "end": s.end, "text": s.text.strip()}
        for s in result[0]
    ]

    log(f"  Определён язык: [bold green]{result[1].language}[/bold green]")
    log("  Сегменты:")
    for seg in segments:
        pct = min(seg["end"] / duration * 100, 100)
        log(f"    [dim]{seg['start']:6.1f}s → {seg['end']:6.1f}s[/dim]  "
            f"[{pct:3.0f}%]  {seg['text']}")

    # Запись сегментов в файл рядом со скриптом
    transcript_path = Path(__file__).parent / "transcript.txt"
    with transcript_path.open("w", encoding="utf-8") as f:
        for seg in segments:
            f.write(f"{seg['start']:.2f} --> {seg['end']:.2f}\n{seg['text']}\n\n")

    log(f"[green]✓ Получено сегментов: {len(segments)}. Сохранено в {transcript_path}[/green]")
    return transcript_path