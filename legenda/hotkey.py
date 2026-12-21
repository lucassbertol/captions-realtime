"""Global keyboard shortcut (works while the video player has focus).

Linux: a key grab on the X11 root window. Windows: RegisterHotKey.
"""
import sys
import threading

from PyQt5.QtCore import QObject, pyqtSignal

DEFAULT = "Ctrl+Alt+H"


class Hotkey(QObject):
    pressed = pyqtSignal()

    def __init__(self, key: str = "h"):
        super().__init__()
        self.ok = False
        self.error = ""
        if sys.platform == "win32":
            self._start_windows(key)
            return
        try:
            from Xlib import X, XK, display
            from Xlib.error import CatchError, BadAccess

            self.X = X
            self.d = display.Display()
            self.root = self.d.screen().root
            self.code = self.d.keysym_to_keycode(XK.string_to_keysym(key))
            mods = X.ControlMask | X.Mod1Mask
            # also grab with NumLock (Mod2) / CapsLock on, or it would not fire then
            self.masks = [mods, mods | X.Mod2Mask, mods | X.LockMask,
                          mods | X.Mod2Mask | X.LockMask]
            catch = CatchError(BadAccess)
            for m in self.masks:
                self.root.grab_key(self.code, m, True, X.GrabModeAsync, X.GrabModeAsync,
                                   onerror=catch)
            self.d.sync()
            if catch.get_error():
                self.error = f"{DEFAULT} já é usado por outro programa"
                return
            self.ok = True
            threading.Thread(target=self._loop, daemon=True).start()
        except Exception as e:  # no X11 (e.g. Wayland) or python-xlib missing
            self.error = f"atalho indisponível ({e.__class__.__name__})"

    def _loop(self):
        while True:
            try:
                ev = self.d.next_event()
            except Exception:
                return
            if ev.type == self.X.KeyPress and ev.detail == self.code:
                self.pressed.emit()

    # --- Windows ---
    def _start_windows(self, key: str):
        # the hotkey belongs to the thread that registers it: register and wait
        # for WM_HOTKEY in the same background thread
        ready = threading.Event()
        threading.Thread(target=self._win_loop, args=(ord(key.upper()), ready),
                         daemon=True).start()
        ready.wait(2)

    def _win_loop(self, vk: int, ready: threading.Event):
        import ctypes
        from ctypes import wintypes

        user32 = ctypes.WinDLL("user32")
        user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT,
                                          wintypes.UINT]
        user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND,
                                       wintypes.UINT, wintypes.UINT]
        MOD_ALT, MOD_CONTROL, MOD_NOREPEAT, WM_HOTKEY = 0x1, 0x2, 0x4000, 0x0312
        try:
            if not user32.RegisterHotKey(None, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, vk):
                self.error = f"{DEFAULT} já é usado por outro programa"
                return
            self.ok = True
        finally:
            ready.set()
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY:
                self.pressed.emit()
