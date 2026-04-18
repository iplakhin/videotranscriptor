from pathlib import Path
from cli import log, step_header, progress_bar, plain_progress


def synthesize_track(translation_path: Path, tts_lang: str,
                     speaker_wav: Path | None, tmp_dir: Path,
                     device: str, total_duration: float) -> Path:
    step_header(4, 5, "Синтез речи и сборка дорожки (XTTS-v2 + мягкий подход)")

    import torch
    import transformers.pytorch_utils as _pu
    if not hasattr(_pu, "isin_mps_friendly"):
        _pu.isin_mps_friendly = torch.isin

    from TTS.api import TTS
    from pydub import AudioSegment


    segments = []

    with translation_path.open("r", encoding="utf-8") as f:
        blocks = f.read().strip().split("\n\n")
        for block in blocks:
            lines = block.strip().splitlines()
            if len(lines) < 2:
                continue
            time_line, text = lines[0], "\n".join(lines[1:])
            start_str, end_str = time_line.split(" --> ")
            segments.append({
                "start": float(start_str),
                "end": float(end_str),
                "text": text,
            })

    log(f"  Язык TTS: [bold]{tts_lang}[/bold]")
    use_clone = speaker_wav is not None and speaker_wav.exists()
    if use_clone:
        log(f"  Клонирование голоса из: [bold]{speaker_wav.name}[/bold]")
    else:
        log("[yellow]  ⚠ Клонирование отключено — используется стандартный голос[/yellow]")

    log("  Загрузка модели XTTS-v2...")
    tts_model = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to(device)

    default_speaker = None
    if not use_clone:
        speakers = tts_model.speakers or []
        default_speaker = next(
            (s for s in speakers if tts_lang in s.lower()),
            speakers[0] if speakers else None,
        )
        if default_speaker:
            log(f"  Стандартный спикер: [bold]{default_speaker}[/bold]")

    total = len(segments)
    seg_dir = tmp_dir / "segments"
    seg_dir.mkdir()

    pb = progress_bar()
    seg_files = []

    if pb:
        with pb:
            task = pb.add_task("Синтез сегментов", total=total)
            for i, seg in enumerate(segments):
                seg_path = seg_dir / f"seg_{i:04d}.wav"
                _tts_segment(tts_model, seg["text"], tts_lang,
                             speaker_wav if use_clone else None,
                             default_speaker, seg_path)
                seg_files.append((seg, seg_path))
                pb.advance(task)
                pct = (i + 1) / total * 100
                pb.print(f"  [{i+1}/{total}] [{pct:3.0f}%]  {seg['text'][:60]}")
    else:
        for i, seg in enumerate(segments):
            seg_path = seg_dir / f"seg_{i:04d}.wav"
            _tts_segment(tts_model, seg["text"], tts_lang,
                         speaker_wav if use_clone else None,
                         default_speaker, seg_path)
            seg_files.append((seg, seg_path))
            plain_progress("Синтез", i + 1, total)
        print()

    # Мягкая сборка: вставляем сегменты по таймкодам, паузы = тишина
    log("  Сборка итоговой дорожки (мягкий подход)...")
    track_ms = int(total_duration * 1000)
    silence = AudioSegment.silent(duration=track_ms)
    cursor_ms = 0

    for seg, seg_path in seg_files:
        start_ms = int(seg["start"] * 1000)
        insert_ms = max(start_ms, cursor_ms)
        tts_audio = AudioSegment.from_wav(str(seg_path))
        silence = silence.overlay(tts_audio, position=insert_ms)
        cursor_ms = insert_ms + len(tts_audio)

    out_path = tmp_dir / "dubbed_track.wav"
    silence.export(str(out_path), format="wav")
    log(f"[green]✓ Дорожка собрана:[/green] {len(silence)/1000:.1f}с")
    return out_path


def _tts_segment(tts_model, text: str, lang: str, speaker_wav: Path | None,
                 default_speaker: str | None, out_path: Path):
    kwargs = dict(text=text, language=lang, file_path=str(out_path))
    if speaker_wav:
        kwargs["speaker_wav"] = str(speaker_wav)
    elif default_speaker:
        kwargs["speaker"] = default_speaker
    tts_model.tts_to_file(**kwargs)
