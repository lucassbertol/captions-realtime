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


def small_gray(img: np.ndarray) -> np.ndarray:
    """BGR/BGRA uint8 image -> small grayscale float image, for cheap comparisons."""
    h, w = img.shape[:2]
    step = max(1, -(-max(h, w) // 160))
    g = img[::step, ::step, :3].astype(np.float32)
    return g.mean(axis=2)


def changed(a: Optional[np.ndarray], b: np.ndarray, thresh: float = 6.0) -> bool:
    if a is None or a.shape != b.shape:
        return True
    return float(np.abs(a - b).mean()) > thresh


class Stabilizer:
    """Says when a frame should be read: it differs from the last frame read
    and is equal to the frame before it (the subtitle stopped fading in/out)."""

    def __init__(self):
        self.prev: Optional[np.ndarray] = None
        self.read: Optional[np.ndarray] = None

    def feed(self, frame: np.ndarray) -> Optional[np.ndarray]:
        g = small_gray(frame)
        stable = not changed(self.prev, g)
        self.prev = g
        if stable and changed(self.read, g):
            self.read = g
            return frame
        return None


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
    REFIND_S = 2.0

    def __init__(self, area: tuple[int, int, int, int], exclude: int, root=None,
                 find_window: Optional[Callable[[], object]] = None):
        self.area = area
        self.covered = False
        self._display = None
        if root is None:
            from Xlib import display
            from Xlib.ext import composite  # noqa: F401  (adds the composite methods)

            self._display = display.Display()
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
        if self._found is not None:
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
                self._found = None  # look again next time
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
