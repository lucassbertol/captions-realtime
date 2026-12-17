import numpy as np

from legenda.ocr_engine import OcrEngine


class FakeReader:
    def __init__(self, texts):
        self.texts = dict(texts)  # frame value -> text read
        self.calls = 0

    def read(self, img):
        self.calls += 1
        return self.texts[int(img[0, 0, 0])]


class FakeTranslator:
    def __init__(self):
        self.calls = []

    def translate(self, text):
        self.calls.append(text)
        return f"PT({text})"


def frame(v, w=200, h=40):
    """Dark frame whose white "subtitle" block width depends on v (pixel [0,0] keeps v)."""
    img = np.full((h, w, 4), min(v, 100), np.uint8)
    img[0, 0, 0] = v
    img[10:30, 20:20 + v % (w - 20)] = 255
    return img


def engine(texts):
    r, t = FakeReader(texts), FakeTranslator()
    return OcrEngine(reader=r, translator=t), r, t


def test_new_subtitle_is_translated_once():
    e, r, t = engine({10: "Hello there"})
    events = [ev for _ in range(3) for ev in e.step(frame(10))]
    assert events == [("final", "PT(Hello there)", "Hello there")]
    assert r.calls == 1 and t.calls == ["Hello there"]


def test_similar_reads_do_not_flicker():
    e, r, t = engine({10: "Hello there", 20: "Hello there."})
    out = e.step(frame(10)) + e.step(frame(10)) + e.step(frame(20)) + e.step(frame(20))
    assert out == [("final", "PT(Hello there)", "Hello there")]
    assert r.calls == 2


def test_empty_read_clears_once():
    e, _, _ = engine({10: "Hello", 20: "", 30: ""})
    out = []
    for v in (10, 10, 20, 20, 30, 30):
        out += e.step(frame(v))
    assert out == [("final", "PT(Hello)", "Hello"), ("clear", "", "")]


def test_new_text_after_clear_is_shown():
    e, _, _ = engine({10: "Hello", 20: "", 30: "Hello"})
    out = []
    for v in (10, 10, 20, 20, 30, 30):
        out += e.step(frame(v))
    assert [k for k, *_ in out] == ["final", "clear", "final"]


def test_cover_change_clears_and_restarts_reading():
    # covering stops: the strip still shows our own translation, so it must
    # not be read; the old translation is cleared and reading starts fresh
    e, r, _ = engine({10: "Hello"})
    e.step(frame(10)), e.step(frame(10))
    assert e.reset() == [("clear", "", "")]
    calls = r.calls
    assert e.step(frame(10)) == [] and r.calls == calls      # needs 2 equal frames again
    assert e.step(frame(10)) == [("final", "PT(Hello)", "Hello")]
    e2, _, _ = engine({})
    assert e2.reset() == []                                   # nothing shown: no clear
