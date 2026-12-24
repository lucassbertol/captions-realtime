import difflib
from types import SimpleNamespace

import numpy as np
import pytest

from legenda import langs, models
from legenda import ocr
from legenda.ocr import join_lines


def test_join_lines_orders_and_filters():
    assert join_lines([(80, "world", .9), (40, "Hello", .9), (60, "xx", .2)], "en") == "Hello world"
    assert join_lines([(10, "你好", .9), (30, "朋友", .9)], "zh") == "你好朋友"
    assert join_lines([], "en") == ""


def subtitle_image(text: str, src: str, w: int = 1280, h: int = 110) -> np.ndarray:
    """White text with a black outline over a noisy gradient, like a burned-in subtitle."""
    from PyQt5.QtCore import QPointF, Qt
    from PyQt5.QtGui import QColor, QFont, QFontMetrics, QImage, QPainter, QPainterPath, QPen
    from PyQt5.QtWidgets import QApplication

    global _APP  # keep a reference: a collected QApplication crashes Qt
    _APP = QApplication.instance() or QApplication([])
    rng = np.random.default_rng(len(text))
    bg = (np.linspace(40, 170, w)[None, :, None] + rng.normal(0, 18, (h, w, 1))).clip(0, 255)
    arr = np.dstack([bg, bg * 0.8, bg * 0.6, np.full((h, w, 1), 255)]).astype(np.uint8)
    img = QImage(arr.tobytes(), w, h, w * 4, QImage.Format.Format_RGB32).copy()
    family = {"ja": "Noto Sans CJK JP", "zh": "Noto Sans CJK SC", "ko": "Noto Sans CJK KR"}.get(
        src, "DejaVu Sans")
    font = QFont(family, 34, QFont.Weight.Bold)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    tw = QFontMetrics(font).horizontalAdvance(text)
    path.addText(QPointF((w - tw) / 2, h * 0.65), font, text)
    p.strokePath(path, QPen(QColor(0, 0, 0), 5))
    p.fillPath(path, QColor(255, 255, 255))
    p.end()
    ptr = img.constBits()
    ptr.setsize(h * w * 4)
    return np.frombuffer(bytes(ptr), np.uint8).reshape(h, w, 4).copy()


CASES = [("en", "Where are you going?"), ("es", "¿A dónde vas?"), ("ja", "どこへ行くの？"),
         ("zh", "你要去哪里？"), ("ko", "어디 가세요?"), ("ru", "Куда ты идёшь?")]


@pytest.mark.parametrize("src,text", CASES)
def test_reads_outlined_subtitle(src, text):
    if any(not models.installed(it) for it in langs.ocr_items(src)):
        pytest.skip("leitor não baixado")
    from legenda.ocr import SubtitleReader

    got = SubtitleReader(src).read(subtitle_image(text, src))
    norm = lambda s: "".join(s.split())
    assert difflib.SequenceMatcher(None, norm(got), norm(text)).ratio() >= 0.85, got


def test_read_is_fast_enough_for_live_use():
    if any(not models.installed(it) for it in langs.ocr_items("en")):
        pytest.skip("leitor não baixado")
    import time

    from legenda.ocr import SubtitleReader

    r = SubtitleReader("en")
    img = subtitle_image("Where are you going? I told you to wait.", "en")
    r.read(img)
    t = time.perf_counter()
    for _ in range(3):
        r.read(img)
    assert (time.perf_counter() - t) / 3 < 0.4


def test_lone_letter_is_noise_except_in_cjk():
    assert join_lines([(10, "A", .9)], "en") == ""
    assert join_lines([(10, "Oh.", .9)], "en") == "Oh."
    assert join_lines([(10, "好", .9)], "zh") == "好"
    assert join_lines([(10, "응.", .9)], "ko") == "응."


def test_thai_joins_without_spaces():
    assert join_lines([(10, "สวัสดี", .9), (30, "ครับ", .9)], "th") == "สวัสดีครับ"


def test_one_thai_character_can_be_a_line():
    assert join_lines([(10, "ค", .9)], "th") == "ค"


@pytest.mark.parametrize("key", [it.key for it in models.OCR if it.key != "main"])
def test_every_extra_reader_is_known_to_rapidocr(key):
    from rapidocr import LangRec, ModelType, OCRVersion

    version, lang, size = ocr._REC[key]
    assert OCRVersion(version) and LangRec(lang) and ModelType(size)


@pytest.mark.parametrize("word", ["मैं", "जी", "है।", "हाँ।", "हो."])
def test_short_devanagari_line_is_not_noise(word):
    assert join_lines([(10, word, .9)], "hi") == word


@pytest.mark.parametrize("src,expected", [("ar", "يمين يسار"), ("fa", "يمين يسار"),
                                          ("en", "يسار يمين")])
def test_boxes_on_one_line_follow_the_reading_direction(src, expected):
    def box(x, y):
        return np.array([[x, y], [x + 100, y], [x + 100, y + 40], [x, y + 40]], float)

    out = SimpleNamespace(boxes=[box(100, 30), box(400, 32)], txts=("يسار", "يمين"),
                          scores=(.9, .9))
    reader = object.__new__(ocr.SubtitleReader)  # no models needed
    reader.src = src
    reader.engine = lambda img, **kw: out
    assert reader.read(np.zeros((110, 640, 4), np.uint8)) == expected
