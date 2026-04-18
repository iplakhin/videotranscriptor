import sys
import shutil
from cli import log


# ── Проверки ──────────────────────────────────────────────────────────────────

def check_dependencies():
    missing_py, missing_bin = [], []
    py_packages = {
        "whisper":        "openai-whisper",
        "transformers":   "transformers",
        "TTS":            "coqui-tts",
        "pydub":          "pydub",
        "ffmpeg":         "ffmpeg-python",
    }
    for import_name, pip_name in py_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            missing_py.append(pip_name)
    if shutil.which("ffmpeg") is None:
        missing_bin.append("ffmpeg (https://ffmpeg.org/download.html)")
    if missing_py:
        log(f"[red]Не установлены Python-пакеты:[/red] {', '.join(missing_py)}")
        log("  pip install openai-whisper transformers sentencepiece coqui-tts pydub rich ffmpeg-python")
    if missing_bin:
        log(f"[red]Не найдены системные утилиты:[/red] {', '.join(missing_bin)}")
    if missing_py or missing_bin:
        sys.exit(1)


def detect_device(force_cpu: bool) -> str:
    if force_cpu:
        log("[yellow]Режим CPU (принудительно)[/yellow]")
        return "cpu"
    try:
        import torch
        if torch.cuda.is_available():
            vram = torch.cuda.get_device_properties(0).total_memory / 1e9
            log(f"[green]✓ GPU:[/green] {torch.cuda.get_device_name(0)} ({vram:.1f} GB VRAM)")
            return "cuda"
    except ImportError:
        pass
    log("[yellow]⚠ GPU не найден — используется CPU[/yellow]")
    return "cpu"
