"""Languages of both modes (screen subtitles and audio) and the models each one needs."""
import unicodedata

from . import models
from .names import NAMES

_FIRST_SOURCES = ["en", "es", "fr", "de", "it", "ru", "ja", "zh", "ko"]
_FIRST_TARGETS = ["pt", "en", "es", "fr", "de", "it", "ru"]

# smallest multilingual Whisper model with WER <= 30% on FLEURS (see the spec);
# these are also the languages of the audio mode (plus English)
MIN_MODEL = {
    "ar": "medium", "bg": "medium", "bs": "medium", "ca": "base", "cs": "medium",
    "da": "medium", "de": "tiny", "el": "medium", "es": "tiny", "et": "medium",
    "fi": "small", "fr": "base", "gl": "medium", "he": "large-v3-turbo", "hi": "medium",
    "hr": "medium", "hu": "medium", "id": "small", "it": "tiny", "ja": "base",
    "ko": "base", "lt": "large-v3-turbo", "lv": "large-v3-turbo", "mk": "medium",
    "ms": "small", "nl": "small", "no": "small", "pl": "small", "pt": "tiny",
    "ro": "small", "ru": "base", "sk": "medium", "sv": "small", "th": "small",
    "tl": "small", "tr": "base", "uk": "small", "vi": "small", "zh": "small",
}

# languages with a screen reader. he and ka have none (PaddleOCR's "ka" model reads Kannada);
# he stays in the audio mode, ka has no other mode and is left out. vi is audio only too:
# the main reader's dictionary lacks the tone vowels
_SCREEN_CODES = set(_FIRST_SOURCES) | set("""af ar be bg bs ca cs cy da el et eu fa fi gl hi hr hu
    id is lt lv mk mr ms nl no pl pt ro sk sq sr sv sw th tl tr uk""".split())
_AUDIO_CODES = {"en"} | set(MIN_MODEL)
_TARGET_CODES = set(_FIRST_TARGETS) | set("""af bg bs ca cs cy da el et eu fi gl he hr hu id lt lv
    mk nl no pl ro sk sq sr sv tr uk vi""".split())


def _sort_key(code: str) -> str:
    return unicodedata.normalize("NFD", NAMES[code])


def _ordered(codes, first, names) -> dict[str, str]:
    """The current languages first, then the new ones by name (accents ignored by NFD)."""
    rest = sorted((c for c in codes if c not in first), key=_sort_key)
    return {c: names.get(c, NAMES[c]) for c in [c for c in first if c in codes] + rest}


SOURCES = _ordered(_SCREEN_CODES | _AUDIO_CODES, _FIRST_SOURCES, {})
SCREEN_SOURCES = _ordered(_SCREEN_CODES, _FIRST_SOURCES, {})
AUDIO_SOURCES = _ordered(_AUDIO_CODES, _FIRST_SOURCES, {})
TARGETS = _ordered(_TARGET_CODES, _FIRST_TARGETS, {"pt": "Português (BR)"})

# languages written without spaces between words
NO_SPACES = frozenset({"ja", "zh", "th"})


def model_ok(src: str, key: str) -> bool:
    """The speech model `key` is good enough for `src` (English: any model)."""
    order = [it.key for it in models.SPEECH_MULTI]
    if src == "en" or src not in MIN_MODEL or key not in order:
        return True
    return order.index(key) >= order.index(MIN_MODEL[src])


_EXTRA_READER = {
    "ko": "korean", "ru": "cyrillic", "uk": "cyrillic", "be": "cyrillic",
    "bg": "cyrillic-all", "mk": "cyrillic-all", "sr": "cyrillic-all",
    "ar": "arabic", "fa": "arabic", "hi": "devanagari", "mr": "devanagari",
    "el": "greek", "th": "thai",
}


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
