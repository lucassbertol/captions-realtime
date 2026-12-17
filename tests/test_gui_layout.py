import re

import pytest
from PyQt5.QtWidgets import QAbstractButton, QApplication, QGroupBox, QLabel

_APP = QApplication.instance() or QApplication([])

from legenda import config, gui, hotkey, models  # noqa: E402

SYMBOLS = re.compile("[▶■●⟳⌨✓↳☀-➿\U0001F300-\U0001FAFF]")


class _NoHotkey:
    ok, error = True, ""

    def __init__(self):
        from PyQt5.QtCore import QObject, pyqtSignal

        class S(QObject):
            pressed = pyqtSignal()
        self._s = S()
        self.pressed = self._s.pressed


@pytest.fixture
def win(monkeypatch, tmp_path):
    cfg = dict(config.DEFAULTS)
    monkeypatch.setattr(config, "load", lambda *a: dict(cfg))
    monkeypatch.setattr(config, "save", lambda *a, **k: None)
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(hotkey, "Hotkey", _NoHotkey)
    from legenda import theme
    theme.apply(_APP)
    w = gui.MainWindow(_APP)
    yield w
    w.quitting = True
    w.overlay.close()
    w.close()


def _visible(w, widget):
    return widget.isVisibleTo(w)


def test_compact_height(win):
    for screen in (False, True):
        win.mode_screen.setChecked(screen)
        win.mode_audio.setChecked(not screen)
        assert win.page.sizeHint().height() <= 560, screen


def test_history_collapsed_by_default(win):
    assert not _visible(win, win.hist_box)
    win.toggle_history()
    assert _visible(win, win.hist_box)
    win.toggle_history()
    assert not _visible(win, win.hist_box)


def test_settings_panel_toggles(win):
    assert not _visible(win, win.settings)
    assert not _visible(win, win.font_size)          # look settings live in the panel
    win.toggle_settings()
    assert _visible(win, win.settings) and _visible(win, win.font_size)
    win.toggle_settings()
    assert not _visible(win, win.settings)


def test_mode_switch_hides_audio_only_settings(win):
    win.toggle_settings()
    win.mode_screen.setChecked(True)
    # main-page cards are checked against the page: on a narrow screen the open
    # settings panel takes the page's place
    assert _visible(win.page, win.g_screen) and not _visible(win.page, win.g_audio)
    assert not _visible(win, win.margin) and not _visible(win, win.model)
    assert _visible(win, win.font_size) and _visible(win, win.bg)
    win.mode_audio.setChecked(True)
    assert _visible(win.page, win.g_audio) and not _visible(win.page, win.g_screen)
    assert _visible(win, win.margin) and _visible(win, win.model)


def test_segmented_buttons_drive_mode(win):
    win.seg_screen.click()
    assert win.screen_mode()
    win.seg_audio.click()
    assert not win.screen_mode()


def test_running_disables_controls(win):
    win._set_state("listening", "Ouvindo")
    for w in (win.source, win.model, win.device, win.refresh, win.sens, win.stable, win.manage,
              win.seg_audio, win.seg_screen, win.ocr_src, win.ocr_tgt, win.pick_area, win.cover):
        assert not w.isEnabled(), w
    assert win.btn.isEnabled() and "Parar" in win.btn.text()
    win._set_state("stopped", "Parado")
    assert win.source.isEnabled() and "Iniciar" in win.btn.text()


def test_no_symbol_characters(win):
    win.toggle_settings()
    win.toggle_history()
    texts = [x.text() for x in win.findChildren(QLabel) + win.findChildren(QAbstractButton)]
    texts += [g.title() for g in win.findChildren(QGroupBox)]
    bad = [t for t in texts if SYMBOLS.search(t)]
    assert not bad
    win._on_text("final", "Olá", "Hello")
    assert not SYMBOLS.search(win.history.toPlainText())


def test_window_fits_content_after_mode_switch(win):
    win.show()
    win.seg_screen.click()
    _APP.processEvents()
    avail = win._avail()
    assert win.height() >= min(win.page.sizeHint().height(), int(avail.height() * 0.85)) - 2
    win.hide()


def test_theme_draws_check_and_arrow():
    from legenda import theme
    theme.apply(_APP)
    qss = _APP.styleSheet()
    assert "QCheckBox::indicator:checked" in qss and "check.svg" in qss
    assert "QComboBox::down-arrow" in qss and "chevron-down.svg" in qss
