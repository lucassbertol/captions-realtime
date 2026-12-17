"""Full-screen picker for the strip of the screen where the subtitle appears."""
from typing import Optional

from PyQt5.QtCore import QEventLoop, QPoint, QRect, Qt
from PyQt5.QtGui import QColor, QFont, QPainter, QPen
from PyQt5.QtWidgets import QApplication, QWidget


def to_device_rect(rect: QRect, ratio: float) -> tuple[int, int, int, int]:
    """Qt (scaled) coordinates -> real X pixels, which is what the capture uses."""
    return (round(rect.x() * ratio), round(rect.y() * ratio),
            round(rect.width() * ratio), round(rect.height() * ratio))


class _Picker(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                            | Qt.WindowType.X11BypassWindowManagerHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setGeometry(QApplication.primaryScreen().virtualGeometry())
        self.start: Optional[QPoint] = None
        self.rect_: Optional[QRect] = None
        self.result: Optional[QRect] = None
        self.loop = QEventLoop()

    def paintEvent(self, _):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0, 0, 0, 120))
        p.setPen(QColor("white"))
        p.setFont(QFont("Sans", 16, QFont.Weight.Bold))
        # centered on the main screen, not on the whole (multi-monitor) desktop
        main = QApplication.primaryScreen().geometry().translated(-self.geometry().topLeft())
        p.drawText(main.adjusted(0, 60, 0, 0), Qt.AlignmentFlag.AlignHCenter,
                   "Arraste um retângulo em volta de onde a legenda aparece  ·  Esc cancela")
        if self.rect_:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
            p.fillRect(self.rect_, Qt.GlobalColor.transparent)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            p.setPen(QPen(QColor("#2ecc71"), 2))
            p.drawRect(self.rect_)

    def mousePressEvent(self, e):
        self.start = e.pos()
        self.rect_ = QRect(self.start, self.start)
        self.update()

    def mouseMoveEvent(self, e):
        if self.start is not None:
            self.rect_ = QRect(self.start, e.pos()).normalized()
            self.update()

    def mouseReleaseEvent(self, e):
        if self.rect_ and self.rect_.width() > 20 and self.rect_.height() > 10:
            self.result = self.rect_.translated(self.geometry().topLeft())
            self._finish()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self._finish()

    def _finish(self):
        self.hide()
        self.loop.quit()


def select_area(parent=None) -> Optional[tuple[int, int, int, int]]:
    """Let the user drag the subtitle area. Returns (x, y, w, h) in X pixels, or None."""
    w = _Picker()
    w.show()
    w.activateWindow()
    w.grabKeyboard()
    w.loop.exec()
    w.releaseKeyboard()
    if w.result is None:
        return None
    ratio = QApplication.primaryScreen().devicePixelRatio()
    return to_device_rect(w.result, ratio)
