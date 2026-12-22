"""What the current choice (mode, languages, voice model) still needs to download."""
from . import gpu, langs, models


def fmt_mb(mb: int) -> str:
    return f"{mb / 1000:.1f} GB".replace(".", ",") if mb >= 1000 else f"{mb} MB"


def audio_model(cfg: dict) -> str:
    """Speech model of the audio mode for the chosen spoken language: the English
    and the other-languages choices are kept apart; an unfit one gives the default."""
    src = cfg["audio_src"]
    key = cfg["model"] if src == "en" else cfg["model_multi"]
    if key in {it.key for it in langs.speech_models(src)}:
        return key
    return "small.en" if src == "en" else "small"


def needed(cfg: dict) -> list:
    if cfg["mode"] == "screen":
        return langs.missing_for(cfg["ocr_src"], cfg["ocr_tgt"])
    items = langs.route(cfg["audio_src"], cfg["audio_tgt"])
    items.append(models.speech_item(audio_model(cfg)))
    return [it for it in items if not models.installed(it)]


def suggested(cfg: dict) -> list:
    """Optional extras offered while installing: the NVIDIA pack (only when something
    has to be downloaded anyway)."""
    if (needed(cfg) and models.has_nvidia_gpu() and not models.installed(models.GPU)
            and not gpu.libs_available()):
        return [models.GPU]
    return []


def total_mb(items) -> int:
    return sum(it.size_mb for it in items)


def summary(items) -> str:
    if not items:
        return "Tudo pronto"
    return ("Falta baixar: " + ", ".join(it.title for it in items)
            + f" · {fmt_mb(total_mb(items))}")
