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
