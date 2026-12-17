"""Global keyboard shortcut on X11 (works while the video player has focus)."""
import threading

from PyQt5.QtCore import QObject, pyqtSignal

DEFAULT = "Ctrl+Alt+H"


class Hotkey(QObject):
    pressed = pyqtSignal()

    def __init__(self, key: str = "h"):
        super().__init__()
        self.ok = False
        self.error = ""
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
