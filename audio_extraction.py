import sys
import subprocess
from pathlib import Path
from cli import log, step_header


def probe_audio_streams(video_path: Path) -> list[dict]:
    import json
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-select_streams", "a",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"[red]ffprobe error:[/red]\n{result.stderr}")
        sys.exit(1)
    data = json.loads(result.stdout)
    streams = []
    for s in data.get("streams", []):
        lang = s.get("tags", {}).get("language", "und").lower()
        streams.append({"index": s["index"], "lang": lang})
    return streams

def find_english_stream(streams: list[dict]) -> dict:
    en_aliases = {"eng", "en", "english"}
    eng_streams = [s for s in streams if s["lang"] in en_aliases]

    if len(streams) == 0:
        log("[red]В файле не найдено ни одной аудиодорожки.[/red]")
        sys.exit(1)

    log(f"  Найдено аудиодорожек: [bold]{len(streams)}[/bold]")
    for s in streams:
        marker = "[green]← English[/green]" if s["lang"] in en_aliases else ""
        log(f"    Stream #{s['index']}  язык: [bold]{s['lang']}[/bold]  {marker}")

    if len(eng_streams) >= 1:
        chosen = eng_streams[0]
        if len(eng_streams) > 1:
            log(f"[yellow]  Найдено несколько английских дорожек, берём первую (Stream #{chosen['index']})[/yellow]")
        else:
            log(f"  Выбрана английская дорожка: Stream #{chosen['index']}")
        return chosen

    log("[yellow]  ⚠ Английская дорожка не найдена.[/yellow]")
    for i, s in enumerate(streams):
        log(f"    [{i}] Stream #{s['index']}  язык: {s['lang']}")
    try:
        choice = int(input(f"  Введите номер дорожки [0-{len(streams)-1}]: "))
        chosen = streams[choice]
        log(f"  Выбрана дорожка: Stream #{chosen['index']} ({chosen['lang']})")
        return chosen
    except (ValueError, IndexError):
        log("[red]Неверный выбор.[/red]")
        sys.exit(1)


def extract_audio(video_path: Path, output_dir: Path) -> Path:
    step_header(1, 5, "Извлечение аудио из видео (ffmpeg)")
    out = output_dir / "extracted.wav"

    if out.exists():
        print(f"Аудио extracted.wav уже извлечено в {output_dir}")
        return out

    streams = probe_audio_streams(video_path)
    chosen = find_english_stream(streams)

    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-map", f"0:{chosen['index']}",
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "22050",
        "-ac", "1",
        str(out),
    ]
    log(f"  Команда: [dim]{' '.join(cmd)}[/dim]")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"[red]ffmpeg error:[/red]\n{result.stderr}")
        sys.exit(1)
    size_mb = out.stat().st_size / 1e6
    log(f"[green]✓ Аудио извлечено:[/green] {out.name} ({size_mb:.1f} MB)")
    return out