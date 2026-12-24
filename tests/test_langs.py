import pytest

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
            for it in langs.route(s, t):
                assert it.url or it is models.TRANSLATOR
    for s in langs.SCREEN_SOURCES:
        for it in langs.ocr_items(s):
            assert it.files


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
    assert langs.NO_SPACES == {"ja", "zh", "th"}


def test_lists_have_spec_sizes():
    assert (len(langs.SCREEN_SOURCES), len(langs.AUDIO_SOURCES), len(langs.TARGETS)) == (48, 40, 37)
    assert set(langs.SCREEN_SOURCES) | set(langs.AUDIO_SOURCES) == set(langs.SOURCES)
    assert "he" in langs.AUDIO_SOURCES and "he" not in langs.SCREEN_SOURCES
    assert "sr" in langs.SCREEN_SOURCES and "sr" not in langs.AUDIO_SOURCES
    assert "vi" in langs.AUDIO_SOURCES and "vi" not in langs.SCREEN_SOURCES
    assert "hy" not in langs.SOURCES and "bn" not in langs.SOURCES


def test_current_languages_come_first():
    assert list(langs.SCREEN_SOURCES)[:9] == ["en", "es", "fr", "de", "it", "ru", "ja", "zh", "ko"]
    assert list(langs.TARGETS)[:7] == ["pt", "en", "es", "fr", "de", "it", "ru"]
    assert langs.TARGETS["pt"] == "Português (BR)" and langs.SOURCES["pt"] == "Português"


def test_hbs_shared_and_prefixes():
    assert [i.key for i in langs.route("sr", "no")] == ["opus-hbs-en", "opus-en-no"]
    assert models.opus_item("en", "hr") is models.opus_item("en", "bs")
    assert models.TARGET_PREFIX["sr"] == ">>srp_Cyrl<<"


def test_hbs_install_makes_three_targets_ready(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    _install(models.opus_item("en", "hr"))
    assert all(langs.target_ready(t) for t in ("hr", "sr", "bs"))


def test_model_ok_uses_min_model():
    assert langs.model_ok("en", "tiny.en")
    assert langs.model_ok("pt", "tiny")
    assert not langs.model_ok("lv", "medium") and langs.model_ok("lv", "large-v3-turbo")
    assert not langs.model_ok("ar", "small") and langs.model_ok("ar", "medium")


def test_existing_pairs_unchanged():
    assert models.opus_item("es", "en").url.endswith("Tatoeba-MT-models/spa-eng/opus-2021-02-19.zip")
    assert models.opus_item("en", "fr").url.endswith("OPUS-MT-models/en-fr/opus-2020-02-26.zip")


def test_every_target_and_source_has_a_translator():
    for t in langs.TARGETS:
        assert all(it.url or it is models.TRANSLATOR for it in langs.route("en", t))
    for s in langs.SOURCES:
        assert s == "en" or langs.route(s, "en")
    assert [i.key for i in langs.route("pt", "en")] == ["opus-pt-en"]
    assert len({i.key for i in models.OPUS}) == len(models.OPUS)


def test_model_ok_is_total():
    assert langs.model_ok("en", "small.en")
    assert langs.model_ok("pt", "no-such-model")
    assert langs.model_ok("zz", "small")


def test_ocr_items_new_scripts():
    assert [i.key for i in langs.ocr_items("uk")] == ["main", "cyrillic"]
    assert [i.key for i in langs.ocr_items("sr")] == ["main", "cyrillic-all"]
    assert [i.key for i in langs.ocr_items("fa")] == ["main", "arabic"]
    assert [i.key for i in langs.ocr_items("vi")] == ["main"]


def test_georgian_has_no_reader():
    # PaddleOCR's "ka" model reads Kannada, not Georgian, and no speech model is good enough
    assert "ka" not in langs.SOURCES
    with pytest.raises(KeyError):
        models.opus_item("ka", "en")
