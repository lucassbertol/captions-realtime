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
    import sys
    # Windows: the offscreen platform measures Segoe UI with FreeType, ~6% taller than
    # Windows draws it (screen mode: 590 px here, 554 px in the real window)
    limit = 600 if sys.platform == "win32" else 560
    for screen in (False, True):
        win.mode_screen.setChecked(screen)
        win.mode_audio.setChecked(not screen)
        assert win.page.sizeHint().height() <= limit, screen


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
    assert win.source.isEnabled() and "iniciar" in win.btn.text().lower()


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


def test_first_open_fits_screen_mode_content(win):
    win.mode_screen.setChecked(True)
    win.cfg["window"] = []
    win.place_window()
    win.show()
    _APP.processEvents()
    bottom = win.btn.mapTo(win.page, win.btn.rect().bottomLeft()).y()
    assert bottom <= win.main_scroll.viewport().height()
    win.hide()


def test_geometry_remembered_when_hidden_to_tray(win):
    win.show()
    win.setGeometry(100, 120, 460, 500)
    _APP.processEvents()
    win.hide()                                  # e.g. closed to the tray while running
    win.cfg["window"] = []
    win.quit = lambda: None
    win._remember_geometry()
    assert win.cfg["window"] == [100, 120, 460, 500]


def test_user_height_kept_on_language_change(win):
    win.mode_screen.setChecked(True)
    win.show()
    win.resize(440, 700)
    _APP.processEvents()
    win.ocr_tgt.setCurrentIndex(2)
    _APP.processEvents()
    assert win.height() == 700
    win.mode_audio.setChecked(True)              # less content: keep the user's size
    _APP.processEvents()
    assert win.height() == 700
    win.hide()


def test_models_hint_names_the_real_button(win, monkeypatch):
    win._fill_models()
    assert "Modelos…" not in win.model.itemText(0)
    assert "Ajustes" not in win.gpu_hint.text() or "Modelos de voz" in win.gpu_hint.text()


def test_icon_files_are_private(tmp_path, monkeypatch):
    import os
    import sys
    from pathlib import Path
    from legenda import theme
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))  # Windows
    d = theme._icon_dir()
    assert Path(d).is_relative_to(tmp_path)
    if sys.platform != "win32":  # Windows keeps user folders private by its own permissions
        assert os.stat(d).st_mode & 0o077 == 0


def _fake_installed(it):
    p = models.path_of(it)
    p.mkdir(parents=True, exist_ok=True)
    (p / ".ok").write_text("ok")


def test_button_says_install_when_missing(win):
    assert "Instalar e iniciar" in win.btn.text()
    assert win.ready_lbl.text().startswith("Falta baixar")


def test_ready_line_updates_after_models_change(win):
    _fake_installed(models.TRANSLATOR)
    _fake_installed(models.speech_item("small.en"))
    win._fill_models()
    win._save()
    assert win.ready_lbl.text() == "Tudo pronto" and "Iniciar legendas" in win.btn.text()
    win.seg_screen.click()                      # screen mode: reader missing again
    assert win.ready_lbl.text().startswith("Falta baixar") and "Instalar" in win.btn.text()


def test_model_combo_lists_all_with_marks(win):
    _fake_installed(models.speech_item("base.en"))
    win._fill_models()
    texts = [win.model.itemText(i) for i in range(win.model.count())]
    assert len(texts) == len(models.SPEECH)
    assert any(t.startswith("base.en") and "(baixar)" not in t for t in texts)
    assert any(t.startswith("small.en") and t.endswith("(baixar)") for t in texts)


def test_gpu_install_restarts_with_autostart(win, monkeypatch):
    from PyQt5.QtWidgets import QDialog
    calls = []

    class FakeDialog:
        def __init__(self, items, suggested=(), parent=None, **k):
            calls.append([i.key for i in items])
            self.installed_gpu = True

        def exec(self):
            return QDialog.Accepted

    monkeypatch.setattr(gui, "InstallDialog", FakeDialog)
    monkeypatch.setattr(win, "restart", lambda autostart=False: calls.append(("restart", autostart)))
    win.toggle()
    assert calls == [["opus-en-pt", "small.en"], ("restart", True)]


def test_cancelled_install_does_not_start(win, monkeypatch):
    from PyQt5.QtWidgets import QDialog

    class FakeDialog:
        installed_gpu = False

        def __init__(self, *a, **k):
            pass

        def exec(self):
            return QDialog.Rejected

    monkeypatch.setattr(gui, "InstallDialog", FakeDialog)
    started = []
    monkeypatch.setattr(win.engine, "start", lambda *a, **k: started.append(1))
    win.toggle()
    assert not started and "Instalar e iniciar" in win.btn.text()


def test_empty_saved_model_falls_back_to_recommended(monkeypatch, tmp_path):
    cfg = dict(config.DEFAULTS, model="")          # saved by v1.x when no voice model existed
    monkeypatch.setattr(config, "load", lambda *a: dict(cfg))
    monkeypatch.setattr(config, "save", lambda *a, **k: None)
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(hotkey, "Hotkey", _NoHotkey)
    w = gui.MainWindow(_APP)
    try:
        assert w.model.currentData() == "small.en" and w.cfg["model"] == "small.en"
    finally:
        w.quitting = True
        w.overlay.close()
        w.close()


def test_toggle_ignored_while_installing(win, monkeypatch):
    opened = []
    monkeypatch.setattr(gui, "InstallDialog", lambda *a, **k: opened.append(1))
    win._installing = True
    win.toggle()
    assert not opened


def test_closing_docked_settings_shrinks_window_back(win, monkeypatch):
    from PyQt5.QtCore import QRect

    monkeypatch.setattr(win, "_avail", lambda: QRect(0, 0, 1920, 1040))
    win.show()
    _APP.processEvents()
    narrow = win.width()
    win.toggle_settings()
    _APP.processEvents()
    assert win.width() >= narrow + win.PANEL_W - 2
    win.toggle_settings()
    _APP.processEvents()
    assert win.width() == narrow


def test_model_buttons_fit_the_dialog():
    from PyQt5.QtWidgets import QScrollArea

    from legenda.model_dialog import ModelDialog

    d = ModelDialog()
    d.show()
    _APP.processEvents()
    sc = d.findChild(QScrollArea)
    assert sc.widget().width() <= sc.viewport().width()
    for r in d.rows.values():
        b = r["btn"]
        right = b.mapTo(sc.viewport(), b.rect().topRight()).x()
        assert right <= sc.viewport().width(), r["item"].key
    d.close()


def _pick(combo, code):
    combo.setCurrentIndex(combo.findData(code))
    _APP.processEvents()


def test_model_list_follows_language(win):
    _pick(win.audio_src, "ja")
    keys = [win.model.itemData(i) for i in range(win.model.count())]
    assert "small.en" not in keys and win.model.currentData() == "small"
    assert win.cfg["model"] == "small.en" and win.cfg["model_multi"] == "small"
    win.model.setCurrentIndex(win.model.findData("base"))
    assert win.cfg["model_multi"] == "base" and win.cfg["model"] == "small.en"
    _pick(win.audio_src, "en")
    assert win.model.currentData() == "small.en"
    _pick(win.audio_src, "ko")
    assert win.model.currentData() == "base"          # other-language choice remembered


def test_audio_subtitle_and_needs(win):
    from legenda import needs

    _pick(win.audio_src, "fr")
    _pick(win.audio_tgt, "en")
    assert win.sub.text().startswith("Francês → Inglês")
    assert (win.cfg["audio_src"], win.cfg["audio_tgt"]) == ("fr", "en")
    assert [i.key for i in needs.needed(win.cfg)] == ["opus-fr-en", "small"]
    assert "inglês" not in win.seg_audio.toolTip()


def test_audio_language_marks(win):
    texts = [win.audio_src.itemText(i) for i in range(win.audio_src.count())]
    assert all(t.endswith("(baixar)") for t in texts)
    _fake_installed(models.speech_item("small.en"))
    win._mark_missing()
    assert win.audio_src.itemText(win.audio_src.findData("en")) == "Inglês"
    assert win.audio_tgt.itemText(win.audio_tgt.findData("en")) == "Inglês"


def test_running_disables_language_combos(win):
    win._set_state("listening", "Ouvindo")
    assert not win.audio_src.isEnabled() and not win.audio_tgt.isEnabled()
    win._set_state("stopped", "Parado")
    assert win.audio_src.isEnabled() and win.audio_tgt.isEnabled()


def test_start_passes_languages(win, monkeypatch):
    calls = []
    monkeypatch.setattr(win, "_install_missing", lambda: True)
    monkeypatch.setattr(win.engine, "start", lambda *a, **k: calls.append((a, k)))
    _pick(win.audio_src, "ja")
    _pick(win.audio_tgt, "es")
    win.toggle()
    (a, k), = calls
    assert a[1] == "small" and a[5:] == ("ja", "es")
    assert win.overlay.original_spaced is False
    assert "Japonês → Espanhol" in win.history.toPlainText()


def test_user_height_kept_on_audio_language_change(win):
    win.show()
    win.resize(440, 700)
    _APP.processEvents()
    _pick(win.audio_src, "de")
    assert win.height() == 700
    win.hide()


def test_language_boxes_follow_mode_lists(win):
    codes = lambda c: [c.itemData(i) for i in range(c.count())]
    assert "he" in codes(win.audio_src) and "he" not in codes(win.ocr_src)
    assert "sr" in codes(win.ocr_src) and "sr" not in codes(win.audio_src)
    assert win.ocr_tgt.count() == 37


def test_weak_model_warns(win):
    win.toggle_settings()
    win.mode_audio.setChecked(True)  # the voice card lives in the settings, audio mode
    win.audio_src.setCurrentIndex(win.audio_src.findData("lv"))
    win.model.setCurrentIndex(win.model.findData("small"))
    assert win.model_warn.isVisibleTo(win) and "letão" in win.model_warn.text()
    assert "fraco" in win.model.itemText(win.model.findData("small"))
    win.model.setCurrentIndex(win.model.findData("large-v3-turbo"))
    assert not win.model_warn.isVisibleTo(win)


def test_english_never_warns(win):
    win.audio_src.setCurrentIndex(win.audio_src.findData("en"))
    assert not win.model_warn.isVisibleTo(win)


def test_models_dialog_shows_only_wanted_translators(tmp_path, monkeypatch):
    from legenda.model_dialog import ModelDialog
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    d = ModelDialog(wanted=frozenset({"opus-en-sk"}))
    assert not d.rows["opus-en-sk"]["box"].isHidden()
    assert d.rows["opus-vi-en"]["box"].isHidden()
    d.show_all.click()
    assert not d.rows["opus-vi-en"]["box"].isHidden()
    assert d.show_all.isHidden()
