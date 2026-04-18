import sys
import subprocess
from pathlib import Path
from cli import log, step_header, progress_bar, plain_progress


CONTAINER_AUDIO_CODEC = {
    ".mp4": "aac", ".m4v": "aac",
    ".mkv": "aac", ".webm": "libopus",
    ".avi": "mp3", ".wmv": "wmav2",
    ".mov": "aac", ".flv": "aac",
    ".ts":  "aac", ".mts": "aac",
}

def get_audio_codec(output_path: Path) -> str:
    codec = CONTAINER_AUDIO_CODEC.get(output_path.suffix.lower(), "aac")
    log(f"  Аудиокодек для [bold]{output_path.suffix}[/bold]: [bold]{codec}[/bold]")
    return codec


def mux_video(video_path: Path, new_audio: Path, output_path: Path,
              tgt_lang_short: str, keep_original: bool):
    step_header(5, 5, "Сборка финального видео (ffmpeg)")
    acodec = get_audio_codec(output_path)

    if keep_original:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(new_audio),
            "-c:v", "copy",
            "-c:a", acodec,
            "-map", "0:v:0",
            "-map", "0:a:0",
            "-map", "1:a:0",
            "-metadata:s:a:0", "language=eng",
            "-metadata:s:a:0", "title=Original",
            f"-metadata:s:a:1", f"language={tgt_lang_short}",
            f"-metadata:s:a:1", f"title=Dubbed ({tgt_lang_short.upper()})",
            str(output_path),
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-i", str(new_audio),
            "-c:v", "copy",
            "-c:a", acodec,
            "-map", "0:v:0",
            "-map", "1:a:0",
            f"-metadata:s:a:0", f"language={tgt_lang_short}",
            str(output_path),
        ]

    log(f"  {'Добавление' if keep_original else 'Замена'} аудиодорожки...")
    log(f"  [dim]{' '.join(cmd)}[/dim]")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        log(f"[red]ffmpeg error:[/red]\n{result.stderr}")
        sys.exit(1)

    size_mb = output_path.stat().st_size / 1e6
    log(f"[green]✓ Видео готово:[/green] {output_path} ({size_mb:.1f} MB)")