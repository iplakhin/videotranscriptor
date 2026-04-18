from pathlib import Path
from cli import log, step_header, progress_bar, plain_progress

def translate_segments(transcript_path: Path, src_nllb: str,
                       tgt_nllb: str, device: str) -> Path:
    step_header(3, 5, "Перевод сегментов (NLLB-200)")
    from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
    import torch

    script_dir = Path(__file__).parent
    translation_path = script_dir / "translation.txt"

    if translation_path.exists():
        print(f"Файл translation.txt существует в {script_dir}")
        return translation_path

    # Читаем сегменты из файла
    segments = []
    with transcript_path.open("r", encoding="utf-8") as f:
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

    log(f"  Направление: [bold]{src_nllb}[/bold] → [bold]{tgt_nllb}[/bold]")
    log("  Загрузка модели NLLB-200-distilled-600M...")

    model_name = "facebook/nllb-200-distilled-600M"
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
    model.to(device)
    model.eval()

    def translate_text(text: str) -> str:
        inputs = tokenizer(
            text,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        ).to(device)

        # Получаем id целевого языка для forced_bos_token_id
        tgt_lang_id = tokenizer.convert_tokens_to_ids(tgt_nllb)

        with torch.no_grad():
            output_ids = model.generate(
                **inputs,
                forced_bos_token_id=tgt_lang_id,
                max_length=512,
                num_beams=4,
            )

        return tokenizer.decode(output_ids[0], skip_special_tokens=True)

    total = len(segments)
    pb = progress_bar()

    translated = []
    if pb:
        with pb:
            task = pb.add_task("Перевод сегментов", total=total)
            for i, seg in enumerate(segments):
                tgt_text = translate_text(seg["text"])
                translated.append({**seg, "translated": tgt_text})
                pb.advance(task)
                pb.print(
                    f"  [{i+1}/{total}] [dim]{seg['text'][:45]}[/dim]\n"
                    f"         [cyan]→ {tgt_text[:55]}[/cyan]"
                )
    else:
        for i, seg in enumerate(segments):
            tgt_text = translate_text(seg["text"])
            translated.append({**seg, "translated": tgt_text})
            plain_progress("Перевод", i + 1, total)
        print()

    # Сохраняем перевод в ту же директорию, что и транскрипт
    translation_path = transcript_path.parent / "translation.txt"
    with translation_path.open("w", encoding="utf-8") as f:
        for seg in translated:
            f.write(f"{seg['start']:.2f} --> {seg['end']:.2f}\n"
                    f"{seg['translated']}\n\n")

    log(f"[green]✓ Переведено сегментов: {len(translated)}. Сохранено в {translation_path}[/green]")

    # Выгружаем модель из памяти перед загрузкой TTS
    log("  Выгрузка модели NLLB из памяти...")
    del model, tokenizer
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    import gc; gc.collect()

    return translation_path