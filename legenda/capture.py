"""Grab the subtitle strip of the screen and decide when it is worth reading.

The translation is drawn *over* the original subtitle, so a plain screen grab
would read our own text. With a compositor (X Composite) we read the pixels of
the window below instead (the player), which never contain our overlay.
Without it we fall back to a plain grab, and the overlay goes above the strip.

On Windows the overlay asks to be left out of screen captures
(SetWindowDisplayAffinity, Windows 10 2004+), so a plain grab of the screen
already shows the player under it. On older Windows it falls back the same way.
"""
import sys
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


class XAreaGrabber:
    """Linux/X11: read the window under the area through X Composite."""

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


class WinAreaGrabber:
    """Windows: copy the strip from the screen with GDI. `covered` says whether our
    overlay is left out of the copy (it set WDA_EXCLUDEFROMCAPTURE on itself)."""

    WDA_EXCLUDEFROMCAPTURE = 0x11

    def __init__(self, area: tuple[int, int, int, int], exclude: int):
        import ctypes
        from ctypes import wintypes as W

        self.area = area
        u = self._user = ctypes.WinDLL("user32")
        g = self._gdi = ctypes.WinDLL("gdi32")
        H = W.HANDLE
        u.GetWindowDisplayAffinity.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
        u.GetDC.restype, u.GetDC.argtypes = H, [W.HWND]
        u.ReleaseDC.argtypes = [W.HWND, H]
        g.CreateCompatibleDC.restype, g.CreateCompatibleDC.argtypes = H, [H]
        g.CreateCompatibleBitmap.restype = H
        g.CreateCompatibleBitmap.argtypes = [H, ctypes.c_int, ctypes.c_int]
        g.SelectObject.restype, g.SelectObject.argtypes = H, [H, H]
        g.DeleteObject.argtypes = g.DeleteDC.argtypes = [H]
        g.BitBlt.argtypes = [H] + [ctypes.c_int] * 4 + [H] + [ctypes.c_int] * 2 + [W.DWORD]
        g.GetDIBits.argtypes = [H, H, W.UINT, W.UINT, ctypes.c_void_p, ctypes.c_void_p, W.UINT]

        aff = W.DWORD(0)
        self.covered = bool(exclude and u.GetWindowDisplayAffinity(exclude, ctypes.byref(aff))
                            and aff.value == self.WDA_EXCLUDEFROMCAPTURE)
        _, _, w, h = area
        self._screen = u.GetDC(None)
        self._mem = g.CreateCompatibleDC(self._screen)
        self._bmp = g.CreateCompatibleBitmap(self._screen, w, h)
        self._old = g.SelectObject(self._mem, self._bmp)
        # BITMAPINFO: 32-bit, top-down (negative height), BI_RGB -> the same BGRA
        # layout as X; one spare slot for the (unused) color table
        self._info = (ctypes.c_int32 * 11)(40, w, -h, 1 | (32 << 16), 0, 0, 0, 0, 0, 0, 0)
        self._buf = (ctypes.c_ubyte * (w * h * 4))()

    def grab(self) -> np.ndarray:
        x, y, w, h = self.area
        self._gdi.BitBlt(self._mem, 0, 0, w, h, self._screen, x, y, 0x00CC0020)  # SRCCOPY
        self._gdi.GetDIBits(self._mem, self._bmp, 0, h, self._buf, self._info, 0)
        return np.frombuffer(self._buf, np.uint8).reshape(h, w, 4).copy()

    def close(self):
        if self._screen:
            self._gdi.SelectObject(self._mem, self._old)
            self._gdi.DeleteObject(self._bmp)
            self._gdi.DeleteDC(self._mem)
            self._user.ReleaseDC(None, self._screen)
            self._screen = None


AreaGrabber = WinAreaGrabber if sys.platform == "win32" else XAreaGrabber
