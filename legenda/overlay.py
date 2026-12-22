"""Transparent, click-through subtitle overlay at the bottom of the screen.

- Current subtitle in white; when it moves on to a new page, the page that
  was on screen rolls up to a dimmer line above (like TV captions), so a
  missed line can still be read.
- At most `max_words` words per subtitle (see paging.py).
- When the subtitle switches to a new page, the old one stays at least
  `min_show_ms` on screen so there is time to read it.
- Screen mode (`show_area`): the translation of a burned-in subtitle, drawn
  over the marked strip (or just above it), font shrunk until it fits.
"""
import sys
import time

from PyQt5.QtCore import QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PyQt5.QtWidgets import QApplication, QWidget

from .paging import current_page, current_page_chars, page_key, split_sentences


def fit_font_size(text: str, w: int, h: int, start: int, measure) -> int:
    """Largest size <= start (min 12) whose wrapped text fits in w x h.
    measure(size, text, w) -> height of the text wrapped at width w."""
    size = start
    while size > 12 and measure(size, text, w) > h:
        size -= 1
    return max(12, size)


class Overlay(QWidget):
    def __init__(self, font_size: int = 30, show_en: bool = False,
                 bottom_margin: int = 90, hide_after: float = 4.0, bg_alpha: int = 150,
                 max_words: int = 9, two_lines: bool = True, min_show_ms: int = 1000):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.Tool
                            | Qt.WindowType.WindowTransparentForInput
                            | Qt.WindowType.X11BypassWindowManagerHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.pt = self.en = self.prev = ""
        self.key = None
        self.done_pt: list[str] = []   # finished sentences of the current stream
        self.done_en: list[str] = []
        self.offset = 0                # sentences trimmed from the start of the stream
        self.lines: list[str] = []
        self.hidden_by_user = False
        self.min_show_ms = min_show_ms
        self.page_since = 0.0
        self.pending = None
        self.hide_ms = int(hide_after * 1000)
        self.hide_timer = QTimer(self, singleShot=True)
        self.hide_timer.timeout.connect(self.clear)
        self.hold_timer = QTimer(self, singleShot=True)
        self.hold_timer.timeout.connect(self._apply_pending)
        self.area = None            # screen mode: (x, y, w, h) in X pixels
        self.area_text = ""
        self.area_cover = True
        self.original_spaced = True  # False: original without spaces (ja, zh)
        self.set_style(font_size, show_en, bottom_margin, bg_alpha, max_words, two_lines)
        self.show()

    def set_style(self, font_size: int, show_en: bool, bottom_margin: int, bg_alpha: int,
                  max_words: int = 9, two_lines: bool = True):
        """Apply look/position changes immediately (used by the settings window)."""
        self.font = QFont("Sans", font_size, QFont.Weight.Bold)
        self.prev_font = QFont("Sans", max(12, int(font_size * 0.8)), QFont.Weight.Bold)
        self.small = QFont("Sans", max(12, int(font_size * 0.55)))
        self.show_en = show_en
        self.bg_alpha = bg_alpha
        self.max_words = max_words  # 0 = sem limite
        self.two_lines = two_lines
        self.font_size = font_size
        self.bottom_margin = bottom_margin
        if self.area is not None:
            self._place_area()
            self.update()
            return
        scr = QApplication.primaryScreen().geometry()
        h = int(font_size * 7.5)
        self.setGeometry(scr.x(), scr.y() + scr.height() - h - bottom_margin,
                         scr.width(), h)
        self._layout()
        self.update()

    # --- screen mode ---
    def show_area(self, text: str, original: str, area: tuple[int, int, int, int], cover: bool):
        """Show `text` over the subtitle strip `area` (real screen pixels); "" hides it."""
        self.clear()
        self.area, self.area_cover = tuple(area), cover
        self.area_text, self.en = text, original
        self._place_area()
        self.update()

    def _place_area(self):
        r = QApplication.primaryScreen().devicePixelRatio()
        x, y, w, h = (round(v / r) for v in self.area)
        if not self.area_cover:
            y = max(0, y - h)  # same size, just above the original subtitle
        self.setGeometry(x, y, w, h)

    def set_capture_hidden(self, hidden: bool) -> bool:
        """Windows: leave this window out of screen captures, so the screen mode
        can read the subtitle under our translation. True if Windows agreed
        (Windows 10 2004 or newer). Linux reads the window below instead."""
        if sys.platform != "win32":
            return False
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32")
        user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
        WDA_NONE, WDA_EXCLUDEFROMCAPTURE = 0x0, 0x11
        return bool(user32.SetWindowDisplayAffinity(
            int(self.winId()), WDA_EXCLUDEFROMCAPTURE if hidden else WDA_NONE))

    def audio_mode(self):
        """Back to the audio-mode band at the bottom of the screen."""
        self.set_capture_hidden(False)  # screenshots and recordings show it again
        self.area, self.area_text = None, ""
        self.set_style(self.font_size, self.show_en, self.bottom_margin, self.bg_alpha,
                       self.max_words, self.two_lines)

    def _measure(self, size: int, text: str, w: int) -> int:
        fm = QFontMetrics(QFont("Sans", size, QFont.Weight.Bold))
        return len(self._wrap(text, fm, w)) * fm.height()

    def _paint_area(self, p: QPainter):
        pad = 8
        w, h = self.width() - 2 * pad, self.height() - 2 * pad
        size = fit_font_size(self.area_text, w, h, self.font_size, self._measure)
        font = QFont("Sans", size, QFont.Weight.Bold)
        fm = QFontMetrics(font)
        lines = self._wrap(self.area_text, fm, w)
        if self.area_cover:
            # fully opaque: any transparency lets the bright original text show through
            p.fillRect(self.rect(), QColor(12, 12, 12))
        y = (self.height() - len(lines) * fm.height()) / 2 + fm.ascent()
        for line in lines:
            if self.area_cover:
                path = QPainterPath()
                path.addText((self.width() - fm.horizontalAdvance(line)) / 2, y, font, line)
                p.fillPath(path, QColor(255, 255, 255))
            else:
                self._draw(p, line, font, y, QColor(255, 255, 255))
            y += fm.height()

    def set_original_spaced(self, spaced: bool):
        """The original text has spaces between words (False for Japanese, Chinese):
        then it is joined without spaces and paged by characters."""
        self.original_spaced = spaced

    def toggle_hidden(self):
        self.hidden_by_user = not self.hidden_by_user
        self.update()

    def clear(self):
        self.pt = self.en = self.prev = ""
        self.area_text = ""
        self.key = None
        self.done_pt, self.done_en, self.offset = [], [], 0
        self.pending = None
        self.lines = []
        self.update()

    def _wrap(self, text: str, fm: QFontMetrics, maxw: int) -> list[str]:
        out, cur = [], ""
        for w in text.split():
            t = (cur + " " + w).strip()
            if fm.horizontalAdvance(t) > maxw and cur:
                out.append(cur)
                cur = w
            else:
                cur = t
        if cur:
            out.append(cur)
        return out

    def _layout(self):
        maxw = int(self.width() * 0.8)
        self.lines = self._wrap(self.pt, QFontMetrics(self.font), maxw)[-2:]

    def show_text(self, pt: str, en: str, hide_after_ms: int | None = None,
                  kind: str = "partial"):
        """Show a recognized/translated text. kind="final" marks a finished sentence."""
        self.hide_timer.start(hide_after_ms or self.hide_ms)
        # finished sentences + the one being spoken form one growing stream,
        # so pages only move forward
        stream_pt = " ".join(self.done_pt + [pt])
        stream_en = (" " if self.original_spaced else "").join(self.done_en + [en])
        if kind == "final":
            self.done_pt.append(pt)
            self.done_en.append(en)
            while len(self.done_pt) > 4:
                self.offset += len(split_sentences(self.done_pt.pop(0)))
                self.done_en.pop(0)
        key = page_key(stream_pt, self.max_words)
        if key is None:
            return
        key = (key[0] + self.offset, key[1])
        shown_for = (time.monotonic() - self.page_since) * 1000
        if self.pt and key != self.key and shown_for < self.min_show_ms:
            # let the reader finish the current subtitle first
            self.pending = (stream_pt, stream_en, key)
            if not self.hold_timer.isActive():
                self.hold_timer.start(int(self.min_show_ms - shown_for))
            return
        self.pending = None
        self._apply(stream_pt, stream_en, key)

    def _apply_pending(self):
        if self.pending:
            pt, en, key = self.pending
            self.pending = None
            self._apply(pt, en, key)

    def _apply(self, stream_pt: str, stream_en: str, key):
        if self.pt and key != self.key:
            self.prev = self.pt  # roll the old subtitle up to the dim line
            self.page_since = time.monotonic()
        elif not self.pt:
            self.page_since = time.monotonic()
        self.key = key
        self.pt = current_page(stream_pt, self.max_words)
        self.en = (current_page(stream_en, self.max_words) if self.original_spaced
                   else current_page_chars(stream_en, 2 * self.max_words))
        self._layout()
        self.update()

    def _draw(self, p: QPainter, text: str, font: QFont, y: float, color: QColor,
              alpha: int | None = None):
        fm = QFontMetrics(font)
        w = fm.horizontalAdvance(text)
        x = (self.width() - w) / 2
        # translucent dark band behind the line, for bright scenes
        pad = fm.height() * 0.25
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, self.bg_alpha if alpha is None else alpha))
        p.drawRoundedRect(QRectF(x - pad, y - fm.ascent() - pad / 2,
                                 w + 2 * pad, fm.height() + pad / 2), 6, 6)
        path = QPainterPath()
        path.addText(x, y, font, text)
        p.setPen(QPen(QColor(0, 0, 0, 230), max(3, font.pointSize() / 7),
                      Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                      Qt.PenJoinStyle.RoundJoin))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.fillPath(path, color)

    def paintEvent(self, _):
        if self.hidden_by_user:
            return
        if self.area is not None:
            if self.area_text:
                p = QPainter(self)
                p.setRenderHint(QPainter.RenderHint.Antialiasing)
                self._paint_area(p)
                p.end()
            return
        if not self.lines:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        maxw = int(self.width() * 0.8)
        y = self.height() - QFontMetrics(self.font).descent() - 4
        if self.show_en and self.en:
            fm = QFontMetrics(self.small)
            for line in reversed(self._wrap(self.en, fm, maxw)[-1:]):
                self._draw(p, line, self.small, y, QColor(255, 235, 140))
                y -= fm.height()
        fm = QFontMetrics(self.font)
        for line in reversed(self.lines):
            self._draw(p, line, self.font, y, QColor(255, 255, 255))
            y -= fm.height()
        if self.two_lines and self.prev:
            fm = QFontMetrics(self.prev_font)
            y -= fm.height() * 0.15
            for line in reversed(self._wrap(self.prev, fm, maxw)[-1:]):
                self._draw(p, line, self.prev_font, y, QColor(200, 200, 200, 190),
                           alpha=int(self.bg_alpha * 0.7))
                y -= fm.height()
        p.end()
