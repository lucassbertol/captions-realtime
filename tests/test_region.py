from PyQt5.QtCore import QRect

from legenda.region import to_device_rect


def test_to_device_rect_scales():
    assert to_device_rect(QRect(10, 20, 100, 50), 2.0) == (20, 40, 200, 100)
    assert to_device_rect(QRect(5, 6, 7, 8), 1.0) == (5, 6, 7, 8)
