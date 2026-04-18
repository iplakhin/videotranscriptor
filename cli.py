import argparse
from typer.core import HAS_RICH


def create_console():
    try:
        from rich.console import Console
        from rich.progress import (
            BarColumn, MofNCompleteColumn, Progress,
            SpinnerColumn, TaskProgressColumn, TextColumn, TimeElapsedColumn,
        )
        from rich.panel import Panel
        from rich.text import Text
        HAS_RICH = True
    except ImportError:
        HAS_RICH = False

    console = Console() if HAS_RICH else None
    return console

console = create_console()

def log(msg: str, style: str = ""):
    if HAS_RICH:
        console.print(msg, style=style)
    else:
        import re
        print(re.sub(r"\[/?[a-zA-Z_ ]*\]", "", msg))

def step_header(n: int, total: int, title: str):
    if HAS_RICH:
        console.rule(f"[bold cyan]Шаг {n}/{total} — {title}[/bold cyan]")
    else:
        print(f"\n{'='*60}\n  Шаг {n}/{total} — {title}\n{'='*60}")

def progress_bar(**kwargs):
    if HAS_RICH:
        from rich.progress import (
            BarColumn, MofNCompleteColumn, Progress,
            SpinnerColumn, TaskProgressColumn, TextColumn, TimeElapsedColumn,
        )
        return Progress(
            SpinnerColumn(),
            TextColumn("[bold blue]{task.description}"),
            BarColumn(bar_width=35),
            TaskProgressColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
            **kwargs,
        )
    return None

def plain_progress(desc: str, current: int, total: int):
    pct = current / total * 100 if total else 0
    print(f"  {desc}: {current}/{total} ({pct:.0f}%)", end="\r", flush=True)

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Pipeline: видео → STT → перевод → TTS → новое видео",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
    Примеры:
      python video_translate.py video.mp4
      python video_translate.py video.mp4 --target-lang fra_Latn --tts-lang fr
      python video_translate.py video.mp4 --whisper-model medium --cpu
      python video_translate.py video.mp4 --keep-original-audio --output-video out.mp4

    Поддерживаемые языки (--target-lang):
      de → deu_Latn | fr → fra_Latn | es → spa_Latn | it → ita_Latn
      ru → rus_Cyrl | pl → pol_Latn | pt → por_Latn | nl → nld_Latn
            """,
      )
    p.add_argument("input", help="Путь к видеофайлу (mp4, mkv, avi, ...)", default=".\sample.mp4")
    p.add_argument("-o", "--output-video",
                       help="Выходной видеофайл (по умолчанию: <input>_dubbed.<ext>)")
    p.add_argument("--src-lang", default="rus_Cyrl",
                   help="Язык оригинала для Whisper (напр. en). По умолчанию — авто")
    p.add_argument("--target-lang", default="deu_Latn",
                   help="Целевой язык (напр. de или deu_Latn). По умолчанию: deu_Latn")
    p.add_argument("--tts-lang", default="de",
                   help="Язык TTS (напр. de). Если не задан — выводится из --target-lang")
    p.add_argument("--whisper-model", default="large-v3",
                   choices=["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"],
                   help="Размер модели Whisper (по умолчанию: large-v3)")
    p.add_argument("--no-clone", action="store_true",
                   help="Не клонировать голос (использовать стандартный голос TTS)")
    p.add_argument("--keep-original-audio", action="store_true",
                   help="Сохранить оригинальную дорожку + добавить переведённую")
    p.add_argument("--cpu", action="store_true",
                   help="Принудительно использовать CPU")
    return p