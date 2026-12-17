from legenda import langs, models


def test_screen_hint_names_what_is_missing(tmp_path, monkeypatch):
    from legenda.gui import screen_hint

    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    h = screen_hint("ko", "pt")
    assert "Coreano" in h and "Português (BR)" in h
    for it in langs.missing_for("ko", "pt"):
        assert it.title in h


def test_screen_hint_empty_when_all_installed(tmp_path, monkeypatch):
    from legenda.gui import screen_hint

    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    for it in langs.ocr_items("es") + langs.route("es", "en"):
        models.path_of(it).mkdir(parents=True)
        (models.path_of(it) / ".ok").write_text("ok")
    assert screen_hint("es", "en") == ""
