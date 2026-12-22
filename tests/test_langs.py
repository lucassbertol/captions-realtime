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


def _install(it):
    models.path_of(it).mkdir(parents=True, exist_ok=True)
    (models.path_of(it) / ".ok").write_text("ok")


def test_ready_checks_only_its_own_side(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    for it in langs.ocr_items("en") + [models.TRANSLATOR]:
        _install(it)
    assert langs.source_ready("en") and langs.target_ready("pt")
    assert not langs.source_ready("fr")      # fr -> en missing
    assert langs.target_ready("pt")          # does not depend on the source
    assert not langs.target_ready("es")      # en -> es missing
    assert langs.target_ready("en")          # nothing needed


def test_speech_models_by_language():
    assert [i.key for i in langs.speech_models("en")] == [i.key for i in models.SPEECH]
    assert [i.key for i in langs.speech_models("ja")] == \
        ["tiny", "base", "small", "medium", "large-v3-turbo"]
    assert langs.NO_SPACES == {"ja", "zh"}
