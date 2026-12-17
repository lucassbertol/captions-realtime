"""Grab the subtitle strip of the screen and decide when it is worth reading.

The translation is drawn *over* the original subtitle, so a plain screen grab
would read our own text. With a compositor (X Composite) we read the pixels of
the window below instead (the player), which never contain our overlay.
Without it we fall back to a plain grab, and the overlay goes above the strip.
"""
import time
from typing import Callable, Optional

import numpy as np

ZPIXMAP = 2  # Xlib.X.ZPixmap
ALL_PLANES = 0xFFFFFFFF


def text_mask(img: np.ndarray, bright: int = 205) -> np.ndarray:
    """Where the subtitle can be: very bright pixels (white or yellow text).
    The video moving behind the subtitle barely touches this mask."""
    h, w = img.shape[:2]
    step = max(1, -(-max(h, w) // 320))
    px = img[::step, ::step, :3].astype(np.float32)
    luma = 0.114 * px[..., 0] + 0.587 * px[..., 1] + 0.299 * px[..., 2]  # BGR
    return (luma > bright).astype(np.float32)


def changed(a: Optional[np.ndarray], b: np.ndarray, thresh: float = 6.0) -> bool:
    if a is None or a.shape != b.shape:
        return True
    return float(np.abs(a - b).mean()) > thresh


class Stabilizer:
    """Says when a frame should be read: its text mask differs from the last
    frame read and equals the frame before it (the subtitle stopped fading
    in/out). Comparing only the bright text pixels keeps this working with a
    moving video behind the subtitle."""

    MASK_THRESH = 0.01  # still-moving check: fraction of the strip that changed
    MIN_TEXT_PX = 30    # new-subtitle check: at least this many text pixels changed…
    TEXT_SHARE = 0.2    # …and this share of the text (short lines like "No!" count)

    def __init__(self):
        self.prev: Optional[np.ndarray] = None
        self.read: Optional[np.ndarray] = None

    def feed(self, frame: np.ndarray) -> Optional[np.ndarray]:
        g = text_mask(frame)
        stable = not changed(self.prev, g, self.MASK_THRESH)
        self.prev = g
        if stable and self._new_text(g):
            self.read = g
            return frame
        return None

    def _new_text(self, g: np.ndarray) -> bool:
        """Compared with the last frame read: did the text change? Measured
        against the amount of text, not the whole strip, so a short line on a
        wide strip still counts."""
        if self.read is None or self.read.shape != g.shape:
            return True
        diff = float(np.abs(self.read - g).sum())
        return diff > max(self.MIN_TEXT_PX, self.TEXT_SHARE * max(self.read.sum(), g.sum()))


def _default_find(display, area, exclude: int):
    """Largest visible top-level window containing the area, except ours."""
    from Xlib import X

    root = display.screen().root
    x, y, w, h = area
    for win in reversed(root.query_tree().children):  # top-most first
        try:
            if win.id == exclude or win.get_attributes().map_state != X.IsViewable:
                continue
            if any(c.id == exclude for c in win.query_tree().children):
                continue
            g = win.get_geometry()
        except Exception:
            continue
        if g.x <= x and g.y <= y and g.x + g.width >= x + w and g.y + g.height >= y + h:
            return win, g.x, g.y
    return None


class AreaGrabber:
    REFIND_S = 0.5  # a player opened over the area is picked up quickly

    def __init__(self, area: tuple[int, int, int, int], exclude: int, root=None,
                 find_window: Optional[Callable[[], object]] = None):
        self.area = area
        self.covered = False
        self._display = None
        if root is None:
            from Xlib import display
            from Xlib.ext import composite  # noqa: F401  (adds the composite methods)

            self._display = display.Display()
            # a window closing between two requests is normal here: no stderr noise
            self._display.set_error_handler(lambda *a: None)
            root = self._display.screen().root
        self.root = root
        self.find_window = find_window or (lambda: _default_find(self._display, area, exclude))
        self._found = None
        self._found_at = 0.0

    def grab(self) -> np.ndarray:
        x, y, w, h = self.area
        now = time.monotonic()
        if self._found is None or now - self._found_at > self.REFIND_S:
            self._found = self.find_window()
            self._found_at = now
        for attempt in range(2):
            if self._found is None:
                break
            win, wx, wy = self._found
            try:
                pix = win.composite_name_window_pixmap()
                try:
                    img = pix.get_image(x - wx, y - wy, w, h, ZPIXMAP, ALL_PLANES)
                finally:
                    pix.free()
                self.covered = True
                return self._array(img, w, h)
            except Exception:
                # e.g. the player was just closed: look for the window below it now
                self._found = self.find_window() if attempt == 0 else None
                self._found_at = now
        self.covered = False
        return self._array(self.root.get_image(x, y, w, h, ZPIXMAP, ALL_PLANES), w, h)

    @staticmethod
    def _array(img, w: int, h: int) -> np.ndarray:
        data = img.data if isinstance(img.data, (bytes, bytearray)) else bytes(img.data)
        return np.frombuffer(data, np.uint8)[: w * h * 4].reshape(h, w, 4)

    def close(self):
        if self._display is not None:
            self._display.close()
            self._display = None
