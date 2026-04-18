import sys
from cli import log

NLLB_MAP = {
    "en": "eng_Latn", "de": "deu_Latn", "fr": "fra_Latn",
    "es": "spa_Latn", "it": "ita_Latn", "pl": "pol_Latn",
    "ru": "rus_Cyrl", "pt": "por_Latn", "nl": "nld_Latn",
    "ja": "jpn_Jpan", "zh": "zho_Hans", "ar": "ara_Arab",
    "tr": "tur_Latn", "ko": "kor_Hang", "sv": "swe_Latn",
    "cs": "ces_Latn", "hu": "hun_Latn",
}
XTTS_MAP = {
    "en": "en", "de": "de", "fr": "fr", "es": "es", "it": "it",
    "pl": "pl", "ru": "ru", "pt": "pt", "nl": "nl", "cs": "cs",
    "tr": "tr", "zh": "zh-cn", "ja": "ja", "hu": "hu", "ko": "ko",
}

def to_nllb(lang: str) -> str:
    if "_" in lang:
        return lang
    if lang in NLLB_MAP:
        return NLLB_MAP[lang]
    log(f"[red]Неизвестный язык: '{lang}'[/red]")
    sys.exit(1)

def to_xtts(nllb_code: str) -> str:
    short = nllb_code.split("_")[0].lower()
    return XTTS_MAP.get(short, short)