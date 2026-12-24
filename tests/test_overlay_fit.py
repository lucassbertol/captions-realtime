import pytest

from legenda.overlay import fit_font_size


def test_fit_font_shrinks_until_it_fits():
    measure = lambda size, text, w: size * 2      # fake height
    assert fit_font_size("x", 500, 60, 40, measure) == 30
    assert fit_font_size("x", 500, 10, 40, measure) == 12
    assert fit_font_size("x", 500, 999, 40, measure) == 40


@pytest.fixture(scope="module")
def overlay():
    from PyQt5.QtWidgets import QApplication

    from legenda.overlay import Overlay

    app = QApplication.instance() or QApplication([])
    o = Overlay()
    yield o, app.primaryScreen().devicePixelRatio()
    o.close()


def test_show_area_covers_or_goes_above(overlay):
    o, r = overlay
    area = (400, 900, 1100, 100)
    o.show_area("Olá", "Hello", area, cover=True)
    g = o.geometry()
    assert (g.x(), g.y(), g.width(), g.height()) == tuple(round(v / r) for v in area)
    o.show_area("Olá", "Hello", area, cover=False)
    g = o.geometry()
    assert g.y() + g.height() <= round(900 / r) and g.width() == round(1100 / r)


def test_style_change_keeps_area_and_audio_mode_restores(overlay):
    o, r = overlay
    area = (400, 900, 1100, 100)
    o.show_area("Olá", "Hello", area, cover=True)
    o.set_style(30, False, 90, 150)
    assert o.geometry().y() == round(900 / r)
    o.audio_mode()
    assert o.geometry().height() == int(30 * 7.5)


def test_empty_text_hides(overlay):
    o, _ = overlay
    o.show_area("Olá", "Hello", (0, 0, 300, 50), cover=True)
    o.show_area("", "", (0, 0, 300, 50), cover=True)
    assert o.area_text == ""


def test_cover_background_is_fully_opaque(overlay):
    from PyQt5.QtGui import QColor

    o, _ = overlay
    o.show_area("Olá", "Hello", (0, 0, 300, 60), cover=True)
    img = o.grab().toImage()
    assert img.pixelColor(2, 2).alpha() == 255


def test_unspaced_original_paged_by_chars(overlay):
    o, _ = overlay
    o.audio_mode()
    o.set_style(30, True, 90, 150, max_words=3)
    o.set_original_spaced(False)
    o.show_text("Hoje está muito bom tempo", "今日はとても天気ですね", kind="final")
    assert o.en == "天気ですね"            # 2 * max_words = 6 characters per page
    assert o.pt == "bom tempo"
    o.set_original_spaced(True)
    o.clear()


def test_thai_original_paged_by_chars(overlay):
    o, _ = overlay
    o.audio_mode()
    o.set_style(30, True, 90, 150, max_words=3)
    o.set_original_spaced(False)
    thai = "สวัสดีครับยินดีต้อนรับ"
    o.show_text("Olá, bem-vindo", thai, kind="final")
    assert o.en == thai[(len(thai) - 1) // 6 * 6:]   # 2 * max_words characters per page
    o.set_original_spaced(True)
    o.clear()


def test_hebrew_text_is_laid_out(overlay):
    from PyQt5.QtGui import QFontMetrics

    o, _ = overlay
    o.audio_mode()
    o.show_text("שלום וברוכים הבאים", "Welcome", kind="final")
    assert o.lines
    assert QFontMetrics(o.font).horizontalAdvance(o.lines[0]) > 0
    o.clear()
