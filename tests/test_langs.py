from legenda import langs, models


def test_route_skips_english_steps():
    assert [i.key for i in langs.route("ko", "pt")] == ["opus-ko-en", "opus-en-pt"]
    assert [i.key for i in langs.route("en", "es")] == ["opus-en-es"]
    assert [i.key for i in langs.route("ja", "en")] == ["opus-ja-en"]
    assert langs.route("es", "es") == []


def test_ocr_items_per_script():
    assert [i.key for i in langs.ocr_items("es")] == ["main"]
    assert [i.key for i in langs.ocr_items("ko")] == ["main", "korean"]
    assert [i.key for i in langs.ocr_items("ru")] == ["main", "cyrillic"]


def test_missing_for_route(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    assert [i.key for i in langs.missing_for("ko", "pt")] == \
        ["main", "korean", "opus-ko-en", "opus-en-pt"]


def test_every_language_has_items():
    for s in langs.SOURCES:
        for t in langs.TARGETS:
            for it in langs.route(s, t) + langs.ocr_items(s):
                assert it.url or it.files or it is models.TRANSLATOR


def test_portuguese_is_the_first_target():
    assert next(iter(langs.TARGETS)) == "pt"
