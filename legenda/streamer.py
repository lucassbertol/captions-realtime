"""Streaming logic: growing window, partial results, commit on silence/length.

Pure (no audio/GPU) so it can be tested with a fake transcriber.

- A finished sentence that the recognizer reads the same way in two passes in
  a row is "locked": emitted as final and cut from the buffer, so it never
  changes on screen again and later passes get shorter (faster).
- stable=True shows only the words two consecutive passes agree on: less
  flicker, about half a second more delay. With spaced=False (Japanese,
  Chinese) it compares characters, and segments are joined without spaces.
"""
from typing import Callable, Optional

import numpy as np

Seg = tuple[float, float, str]
# marks that end a sentence, Western and CJK (Japanese/Chinese full-width)
SENTENCE_END = (".", "!", "?", "。", "！", "？", "؟", "।")  # ؟ Arabic and Persian, । Hindi and Marathi
TranscribeFn = Callable[[np.ndarray], list[Seg]]

# Whisper tends to "hear" these on near-silence / music
HALLUCINATIONS = {
    "thank you", "thank you.", "thanks for watching", "thanks for watching!",
    "you", "bye", "bye.", ".", "...", "so", "okay.", "oh", "uh", "um",
    "subtitles by the amara.org community", "please subscribe",
    # multilingual models: stock phrases from subtitled videos in each language
    "ご視聴ありがとうございました", "ご視聴ありがとうございました。", "ありがとうございました。",
    "字幕由amara.org社区提供", "请不吝点赞 订阅 转发 打赏支持明镜与点点栏目",
    "시청해주셔서 감사합니다.", "시청해주셔서 감사합니다",
    "продолжение следует...", "редактор субтитров а.семкин корректор а.егорова",
    "untertitel im auftrag des zdf, 2017", "untertitel im auftrag des zdf", "untertitel der amara.org-community",
    "subtítulos realizados por la comunidad de amara.org", "gracias por ver el video.",
    "sous-titres réalisés para la communauté d'amara.org", "sous-titrage st' 501",
    "sottotitoli creati dalla comunità amara.org", "grazie per la visione",
    "legendas pela comunidade amara.org", "obrigado por assistir", "inscreva-se no canal",
    "ondertitels ingediend door de amara.org gemeenschap", "bedankt voor het kijken",
    "napisy stworzone przez społeczność amara.org", "dziękuję za uwagę",
    "altyazı m.k.", "izlediğiniz için teşekkürler",
    "дякую за перегляд",
    "hãy subscribe cho kênh ghiền mì gõ để không bỏ lỡ những video hấp dẫn",
    "cảm ơn các bạn đã theo dõi", "terima kasih telah menonton",
    "ترجمة نانسي قنقر", "اشتركوا في القناة",
}


def _join(segs: list[Seg], sep: str = " ") -> str:
    return sep.join(t.strip() for _, _, t in segs if t.strip()).strip()


def _ends_sentence(seg: Seg) -> bool:
    return seg[2].strip().endswith(SENTENCE_END)


def _common_prefix(a: list[str], b: list[str]) -> list[str]:
    out = []
    for x, y in zip(a, b):
        if x.lower().strip(",.!?") != y.lower().strip(",.!?"):
            break
        out.append(y)
    return out


class Streamer:
    def __init__(self, transcribe: TranscribeFn, rate: int = 16000,
                 step: float = 0.5, silence: float = 0.5, max_buf: float = 6.0,
                 rms_thresh: float = 0.008, preroll: float = 0.3,
                 is_speech: Optional[Callable[[np.ndarray], bool]] = None,
                 stable: bool = False, spaced: bool = True):
        self.transcribe = transcribe
        self.is_speech = is_speech or (
            lambda c: float(np.sqrt(np.mean(c ** 2))) >= self.rms_thresh)
        self.stable = stable
        self.spaced = spaced  # False: language without spaces (ja, zh)
        self.sep = " " if spaced else ""
        self.rate = rate
        self.step_n = int(step * rate)
        self.silence_n = int(silence * rate)
        self.max_n = int(max_buf * rate)
        self.preroll_n = int(preroll * rate)
        self.rms_thresh = rms_thresh
        self._reset(keep=np.zeros(0, dtype=np.float32))

    def _reset(self, keep: np.ndarray):
        self.buf = keep
        self.speech = False
        self.silent_n = 0
        self.pending_n = 0
        self.last_partial = ""
        self.prev_segs: list[Seg] = []
        self.prev_words: list[str] = []

    def _clean(self, text: str) -> str:
        low = text.lower().replace("i\u0307", "i")  # Turkish "İ" lowers to i + dot
        bare = low.strip(" !").rstrip(" .…!")  # Whisper usually adds the period
        if low.strip(" !") in HALLUCINATIONS or low in HALLUCINATIONS or \
                (len(bare.split()) > 1 and bare in HALLUCINATIONS):
            rms = float(np.sqrt(np.mean(self.buf ** 2))) if len(self.buf) else 0
            if rms < 3 * self.rms_thresh:
                return ""
        return text

    def _run(self) -> list[Seg]:
        return self.transcribe(self.buf)

    def feed(self, chunk: np.ndarray) -> list[tuple[str, str]]:
        chunk = np.asarray(chunk, dtype=np.float32)
        if not len(chunk):
            return []
        self.buf = np.concatenate([self.buf, chunk])
        loud = bool(self.is_speech(chunk))
        if loud:
            self.speech = True
            self.silent_n = 0
        else:
            self.silent_n += len(chunk)

        if not self.speech:
            self.buf = self.buf[-self.preroll_n:]
            return []

        events: list[tuple[str, str]] = []

        # end of utterance -> final
        if self.silent_n >= self.silence_n:
            text = self._clean(_join(self._run(), self.sep))
            if text:
                events.append(("final", text))
            self._reset(keep=np.zeros(0, dtype=np.float32))
            return events

        self.pending_n += len(chunk)
        if self.pending_n < self.step_n:
            return events
        self.pending_n = 0

        segs = self._run()
        segs = self._lock_sentences(segs, events)
        if len(self.buf) >= self.max_n:
            # buffer too long: commit all complete segments, keep the last one
            if len(segs) >= 2:
                # cut after the last complete sentence if there is one,
                # otherwise after all but the (still growing) last segment
                n = len(segs) - 1
                for i in range(len(segs) - 2, -1, -1):
                    if _ends_sentence(segs[i]):
                        n = i + 1
                        break
                done, rest = segs[:n], segs[n:]
                cut = int(rest[0][0] * self.rate)
                text = self._clean(_join(done, self.sep))
                self.buf = self.buf[cut:]
                self.prev_segs = []
                self.prev_words = []
                self.last_partial = ""
                if text:
                    events.append(("final", text))
                tail = self._clean(_join(rest, self.sep))
                if tail:
                    self.last_partial = tail
                    events.append(("partial", tail))
            else:
                text = self._clean(_join(segs, self.sep))
                if text:
                    events.append(("final", text))
                self._reset(keep=np.zeros(0, dtype=np.float32))
                self.speech = loud
            return events

        text = self._clean(_join(segs, self.sep))
        if self.stable:
            words = text.split() if self.spaced else list(text)
            text = self.sep.join(_common_prefix(self.prev_words, words))
            self.prev_words = words
        if text and text != self.last_partial:
            self.last_partial = text
            events.append(("partial", text))
        return events

    def _lock_sentences(self, segs: list[Seg], events: list) -> list[Seg]:
        """Commit leading finished sentences that match the previous pass."""
        n = 0
        while (n < len(segs) - 1 and n < len(self.prev_segs) and _ends_sentence(segs[n])
               and segs[n][2].strip() == self.prev_segs[n][2].strip()):
            n += 1
        if n == 0:
            self.prev_segs = segs
            return segs
        cut_t = (segs[n - 1][1] + segs[n][0]) / 2  # between the two sentences
        text = self._clean(_join(segs[:n], self.sep))
        if text:
            events.append(("final", text))
        self.buf = self.buf[int(cut_t * self.rate):]
        rest = [(a - cut_t, b - cut_t, t) for a, b, t in segs[n:]]
        self.prev_segs = rest
        self.prev_words = []
        self.last_partial = ""
        return rest
