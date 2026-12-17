import pytest
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import QApplication

_APP = QApplication.instance() or QApplication([])

from legenda import icons  # noqa: E402


@pytest.mark.parametrize("name", icons.NAMES)
def test_every_icon_renders(name):
    pm = icons.pixmap(name, "#ff0000", 20, dpr=2.0)
    assert not pm.isNull() and pm.width() == 40 and pm.height() == 40
    img = pm.toImage()
    reds = sum(1 for x in range(40) for y in range(40)
               if QColor(img.pixel(x, y)).red() > 200 and img.pixelColor(x, y).alpha() > 200)
    assert reds > 10


def test_unknown_icon_raises():
    with pytest.raises(KeyError):
        icons.pixmap("nope")


def test_theme_apply():
    from legenda import theme
    theme.apply(_APP)
    assert _APP.palette().highlight().color().name() == theme.ACCENT
    assert theme.ACCENT in _APP.styleSheet() and "QPushButton#primary" in _APP.styleSheet()
