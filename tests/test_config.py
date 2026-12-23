import json

from legenda.config import DEFAULTS, load, save


def test_missing_file_gives_defaults(tmp_path):
    assert load(tmp_path / "nope.json") == DEFAULTS


def test_roundtrip_and_unknown_keys_ignored(tmp_path):
    p = tmp_path / "c.json"
    save({**DEFAULTS, "font_size": 44, "lixo": 1}, p)
    cfg = load(p)
    assert cfg["font_size"] == 44
    assert "lixo" not in cfg


def test_corrupt_file_gives_defaults(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{not json")
    assert load(p) == DEFAULTS


def test_wrong_types_fall_back(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"font_size": "grande", "show_en": True}))
    cfg = load(p)
    assert cfg["font_size"] == DEFAULTS["font_size"]
    assert cfg["show_en"] is True


def test_screen_mode_defaults(tmp_path):
    from legenda import config

    c = config.load(tmp_path / "none.json")
    assert (c["mode"], c["ocr_src"], c["ocr_tgt"], c["ocr_area"], c["ocr_cover"]) == \
        ("audio", "en", "pt", [], True)


def test_config_ocr_area_validated(tmp_path):
    from legenda import config

    p = tmp_path / "c.json"
    p.write_text('{"ocr_area": [1, 2, -5, 9], "ocr_src": "xx", "ocr_tgt": "ko", "mode": "screen"}')
    c = config.load(p)
    assert c["ocr_area"] == [] and c["ocr_src"] == "en" and c["ocr_tgt"] == "pt"
    assert c["mode"] == "screen"
    p.write_text('{"ocr_area": [1, 2, 300, 40], "mode": "tv"}')
    c = config.load(p)
    assert c["ocr_area"] == [1, 2, 300, 40] and c["mode"] == "audio"


def test_config_saves_area(tmp_path):
    from legenda import config

    p = tmp_path / "c.json"
    c = config.load(p)
    c["ocr_area"] = [10, 20, 30, 40]
    config.save(c, p)
    assert config.load(p)["ocr_area"] == [10, 20, 30, 40]


def test_config_window_default_and_validation(tmp_path):
    p = tmp_path / "c.json"
    p.write_text('{"font_size": 40}')                    # v1.1 config: no "window"
    assert load(p)["window"] == []
    p.write_text('{"window": [10, 20, 100, 600]}')       # too narrow
    assert load(p)["window"] == []
    p.write_text('{"window": [-1900, 20, 460, 600]}')    # negative x is a valid X position
    assert load(p)["window"] == [-1900, 20, 460, 600]


def test_old_config_keeps_english(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"model": "base.en"}))
    c = load(p)
    assert (c["audio_src"], c["audio_tgt"], c["model"], c["model_multi"]) == \
        ("en", "pt", "base.en", "small")


def test_audio_languages_validated(tmp_path):
    p = tmp_path / "c.json"
    p.write_text(json.dumps({"audio_src": "xx", "audio_tgt": "ko"}))
    c = load(p)
    assert (c["audio_src"], c["audio_tgt"]) == ("en", "pt")   # ko is not a target
    p.write_text(json.dumps({"audio_src": "ja", "audio_tgt": "es"}))
    assert (load(p)["audio_src"], load(p)["audio_tgt"]) == ("ja", "es")


def test_language_saved_for_other_mode_falls_back(tmp_path):
    p = tmp_path / "c.json"
    p.write_text('{"audio_src": "sr", "ocr_src": "he", "audio_tgt": "hr", "ocr_tgt": "ja"}')
    c = load(p)
    assert (c["audio_src"], c["ocr_src"], c["audio_tgt"], c["ocr_tgt"]) == ("en", "en", "hr", "pt")
