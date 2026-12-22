"""Languages of both modes (screen subtitles and audio) and the models each one needs."""
from . import models

SOURCES = {"en": "Inglês", "es": "Espanhol", "fr": "Francês", "de": "Alemão",
           "it": "Italiano", "ru": "Russo", "ja": "Japonês", "zh": "Chinês", "ko": "Coreano"}
TARGETS = {"pt": "Português (BR)", "en": "Inglês", "es": "Espanhol", "fr": "Francês",
           "de": "Alemão", "it": "Italiano", "ru": "Russo"}

# languages written without spaces between words
NO_SPACES = frozenset({"ja", "zh"})

_EXTRA_READER = {"ko": "korean", "ru": "cyrillic"}


def _ocr(key: str) -> models.Item:
    return next(it for it in models.OCR if it.key == key)


def ocr_items(src: str) -> list[models.Item]:
    """Readers needed for subtitles in `src` (the main one also finds the text)."""
    items = [_ocr("main")]
    if src in _EXTRA_READER:
        items.append(_ocr(_EXTRA_READER[src]))
    return items


def route(src: str, tgt: str) -> list[models.Item]:
    """Translators to go from `src` to `tgt`, through English when needed."""
    if src == tgt:
        return []
    steps = []
    if src != "en":
        steps.append(models.opus_item(src, "en"))
    if tgt != "en":
        steps.append(models.opus_item("en", tgt))
    return steps


def speech_models(src: str) -> list[models.Item]:
    """Speech models that understand `src`: the English-only ones only hear English."""
    return models.SPEECH if src == "en" else models.SPEECH_MULTI


def missing_for(src: str, tgt: str) -> list[models.Item]:
    return [it for it in ocr_items(src) + route(src, tgt) if not models.installed(it)]


def source_ready(src: str) -> bool:
    """Readers and the src -> English step are downloaded."""
    return not [it for it in ocr_items(src) + route(src, "en") if not models.installed(it)]


def target_ready(tgt: str) -> bool:
    """The English -> tgt step is downloaded."""
    return all(models.installed(it) for it in route("en", tgt))
