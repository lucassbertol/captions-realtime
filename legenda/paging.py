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
    return [s for s in re.split(r"(?<=[.!?…])\s+", " ".join(text.split())) if s]


def current_page(text: str, max_words: int) -> str:
    words = text.split()
    if max_words <= 0:
        return " ".join(words)
    sentences = [s for s in re.split(r"(?<=[.!?…])\s+", " ".join(words)) if s]
    if not sentences:
        return ""
    words = sentences[-1].split()
    if len(words) <= max_words:
        return " ".join(words)
    start = (len(words) - 1) // max_words * max_words
    return " ".join(words[start:])


def current_page_chars(text: str, max_chars: int) -> str:
    """current_page for languages without spaces (Japanese, Chinese): the last
    sentence, counted in characters instead of words."""
    text = "".join(text.split())
    sentences = [s for s in re.split(r"(?<=[.!?…。！？])", text) if s]
    if not sentences:
        return ""
    last = sentences[-1]
    if max_chars <= 0 or len(last) <= max_chars:
        return last
    cut = (len(last) - 1) // max_chars * max_chars
    while cut and unicodedata.category(last[cut]).startswith("M"):
        cut -= 1  # keep Thai vowel and tone marks with their consonant
    return last[cut:]


def page_key(text: str, max_words: int) -> tuple[int, int] | None:
    """(sentence count, page index inside the last sentence) of a text.

    It changes only when the subtitle moves on (new sentence or past
    max_words), not when the recognizer corrects a word in place, so the
    overlay knows when to roll the old subtitle up and give it reading time.
    """
    sentences = [s for s in re.split(r"(?<=[.!?…])\s+", " ".join(text.split())) if s]
    if not sentences:
        return None
    n = len(sentences[-1].split())
    page = (n - 1) // max_words if max_words > 0 else 0
    return len(sentences), page
