"""Decide which part of a growing subtitle is on screen.

- Each new sentence starts a new subtitle (earlier sentences disappear).
- Without spaces (Japanese, Chinese) the original is counted in characters.
- Within a sentence, at most N words are shown: when it grows past N words
  the screen is cleared and the next words start a fresh subtitle.

Counting inside the current sentence keeps the subtitle steady while the
recognizer keeps refining earlier sentences.
"""
import re
import unicodedata


def split_sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?…؟।])\s+", " ".join(text.split())) if s]


def current_page(text: str, max_words: int) -> str:
    words = text.split()
    if max_words <= 0:
        return " ".join(words)
    sentences = [s for s in re.split(r"(?<=[.!?…؟।])\s+", " ".join(words)) if s]
    if not sentences:
        return ""
    words = sentences[-1].split()
    if len(words) <= max_words:
        return " ".join(words)
    start = (len(words) - 1) // max_words * max_words
    return " ".join(words[start:])


_THAI_LEADING = frozenset("เแโใไ")  # vowels written before their consonant


def current_page_chars(text: str, max_chars: int) -> str:
    """current_page for languages without spaces (Japanese, Chinese): the last
    sentence, counted in characters instead of words."""
    text = "".join(text.split())
    sentences = [s for s in re.split(r"(?<=[.!?…。！？؟।])", text) if s]
    if not sentences:
        return ""
    last = sentences[-1]
    # Thai vowel and tone marks take no width: count only the letters
    letters = [i for i, c in enumerate(last) if not unicodedata.category(c).startswith("M")]
    if max_chars <= 0 or len(letters) <= max_chars:
        return last
    cut = letters[(len(letters) - 1) // max_chars * max_chars]
    if cut and last[cut - 1] in _THAI_LEADING:
        cut -= 1  # the vowel is written before its consonant: keep them together
    return last[cut:]


def page_key(text: str, max_words: int) -> tuple[int, int] | None:
    """(sentence count, page index inside the last sentence) of a text.

    It changes only when the subtitle moves on (new sentence or past
    max_words), not when the recognizer corrects a word in place, so the
    overlay knows when to roll the old subtitle up and give it reading time.
    """
    sentences = [s for s in re.split(r"(?<=[.!?…؟।])\s+", " ".join(text.split())) if s]
    if not sentences:
        return None
    n = len(sentences[-1].split())
    page = (n - 1) // max_words if max_words > 0 else 0
    return len(sentences), page
