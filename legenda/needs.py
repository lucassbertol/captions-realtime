"""What the current choice (mode, languages, voice model) still needs to download."""
from . import gpu, langs, models


def fmt_mb(mb: int) -> str:
    return f"{mb / 1000:.1f} GB".replace(".", ",") if mb >= 1000 else f"{mb} MB"


def needed(cfg: dict) -> list:
    if cfg["mode"] == "screen":
        return langs.missing_for(cfg["ocr_src"], cfg["ocr_tgt"])
    items = [models.TRANSLATOR]
    try:
        items.append(models.speech_item(cfg["model"]))
    except KeyError:
        items.append(models.speech_item("small.en"))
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
