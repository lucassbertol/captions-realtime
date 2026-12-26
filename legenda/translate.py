"""Offline translation with a small cache.

Audio mode: Helsinki-NLP opus-mt-tc-big-en-pt (downloaded and converted to
CTranslate2 by models.py) with the >>pob<< tag, which asks for Brazilian Portuguese.
Screen mode: a route of Opus-MT pairs, through English when needed (langs.route).
"""
import re
from collections import OrderedDict
from typing import Callable, Optional



def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?؟।])\s+|(?<=[。！？])", text.strip()) if s.strip()]


def _opus_fn(item, device: str, prefix: str = "") -> Callable[[str], str]:
    import ctranslate2
    import sentencepiece as spm

    from . import models

    model_dir = models.require(item)
    src = spm.SentencePieceProcessor(model_file=str(model_dir / "source.spm"))
    tgt = spm.SentencePieceProcessor(model_file=str(model_dir / "target.spm"))
    try:
        tr = ctranslate2.Translator(str(model_dir), device=device,
                                    compute_type="int8_float16" if device == "cuda" else "int8")
    except Exception:
        tr = ctranslate2.Translator(str(model_dir), device="cpu", compute_type="int8")

    def fn(text: str) -> str:
        # one sentence per batch item: the model tends to drop trailing sentences
        batch = [([prefix] if prefix else []) + src.encode(s, out_type=str) + ["</s>"]
                 for s in split_sentences(text)]
        res = tr.translate_batch(batch, beam_size=2, max_decoding_length=200)
        return " ".join(tgt.decode(r.hypotheses[0]) for r in res).strip()

    return fn


def route_fn(steps: list[Callable[[str], str]]) -> Callable[[str], str]:
    def fn(text: str) -> str:
        for step in steps:
            text = step(text)
        return text

    return fn


def make_translator(src: str, tgt: str, device: str) -> "Translator":
    from . import langs, models

    items = langs.route(src, tgt)
    last = len(items) - 1
    # the target tag belongs only to the final English -> target step
    steps = [_opus_fn(it, device, models.TARGET_PREFIX.get(tgt, "") if i == last and tgt != "en" else "")
             for i, it in enumerate(items)]
    return Translator(fn=route_fn(steps))


class Translator:
    def __init__(self, fn: Optional[Callable[[str], str]] = None,
                 device: str = "cpu", size: int = 512):
        if fn is None:
            from . import models

            fn = _opus_fn(models.TRANSLATOR, device, ">>pob<<")
        self.fn = fn
        self.cache: OrderedDict[str, str] = OrderedDict()
        self.size = size

    def translate(self, text: str) -> str:
        """Translate sentence by sentence, remembering each one, so a sentence
        already on screen keeps the same wording while the next is spoken."""
        return " ".join(self._one(s) for s in split_sentences(text))

    def _one(self, sentence: str) -> str:
        if sentence in self.cache:
            self.cache.move_to_end(sentence)
            return self.cache[sentence]
        out = self.fn(sentence)
        self.cache[sentence] = out
        if len(self.cache) > self.size:
            self.cache.popitem(last=False)
        return out
