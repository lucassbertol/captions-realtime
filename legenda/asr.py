"""faster-whisper wrapper tuned for low latency."""
import sys

import numpy as np

from .streamer import SENTENCE_END, Seg


def local_model(name: str) -> str:
    """Folder of a downloaded speech model (see models.py)."""
    from . import models
    return str(models.require(models.speech_item(name)))


class WhisperASR:
    def __init__(self, model: str = "small.en", device: str = "auto", lang: str = "en"):
        from faster_whisper import WhisperModel

        model = local_model(model)
        self.lang = lang  # spoken language: Whisper does not guess it
        if device in ("auto", "cuda"):
            try:
                self.m = WhisperModel(model, device="cuda", compute_type="int8_float16")
                self.device = "cuda"
                self(np.zeros(16000, dtype=np.float32))  # warm-up: missing CUDA libs fail here
            except Exception as e:  # no GPU / missing CUDA libs
                if device == "cuda":
                    raise
                print(f"[legenda] GPU indisponível ({e}); usando CPU.", file=sys.stderr)
                self.m = None
                device = "cpu"
        if device == "cpu":
            self.m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=8)
            self.device = "cpu"
            self(np.zeros(16000, dtype=np.float32))  # warm-up

    def __call__(self, audio: np.ndarray, prompt: str = "") -> list[Seg]:
        segs, _ = self.m.transcribe(
            audio, language=self.lang, beam_size=1, best_of=1,
            initial_prompt=prompt or None,
            temperature=0.0, condition_on_previous_text=False,
            without_timestamps=False, vad_filter=False,
            no_speech_threshold=0.6, word_timestamps=True)
        words = []
        for s in segs:
            if s.no_speech_prob > 0.6 and s.avg_logprob < -0.8:
                continue
            words += [(w.start, w.end, w.word) for w in (s.words or [])]
        return sentence_segments(words)


def sentence_segments(words: list[Seg]) -> list[Seg]:
    """Regroup word timings into one segment per sentence, so the streamer
    can commit at sentence boundaries instead of Whisper's arbitrary ones."""
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w[2].strip().endswith(SENTENCE_END):
            out.append((cur[0][0], cur[-1][1], "".join(x[2] for x in cur).strip()))
            cur = []
    if cur:
        out.append((cur[0][0], cur[-1][1], "".join(x[2] for x in cur).strip()))
    return out
