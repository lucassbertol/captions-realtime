import threading

import pytest

from legenda import models


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(models, "CUDA_DIR", tmp_path / "cuda")
    files = [{"type": "file", "path": "model.bin", "size": 10},
             {"type": "file", "path": "config.json", "size": 5},
             {"type": "file", "path": ".gitattributes", "size": 1},
             {"type": "file", "path": "README.md", "size": 1}]
    monkeypatch.setattr(models, "_get_json", lambda url: files)
    return tmp_path


def fake_fetch(fail_on=None):
    def fetch(url, dest, progress, done, total, msg, cancel):
        if fail_on and fail_on in url:
            cancel.set()
            raise models.Cancelled
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(url)
        progress(done + 5, total, msg)
        return done + 5
    return fetch


def test_install_speech_model(store, monkeypatch):
    monkeypatch.setattr(models, "_fetch", fake_fetch())
    item = models.speech_item("tiny.en")
    seen = []
    models.install(item, lambda d, t, m: seen.append((d, t)))
    path = models.path_of(item)
    assert models.installed(item)
    assert sorted(p.name for p in path.iterdir()) == [".ok", "config.json", "model.bin"]
    assert seen[-1] == (10, 15)
    assert not list(path.parent.glob("*.baixando"))


def test_cancel_leaves_nothing(store, monkeypatch):
    monkeypatch.setattr(models, "_fetch", fake_fetch(fail_on="config.json"))
    item = models.speech_item("tiny.en")
    with pytest.raises(models.Cancelled):
        models.install(item, lambda *a: None, threading.Event())
    assert not models.installed(item)
    assert not models.path_of(item).exists()
    assert not list(models.MODELS_DIR.glob("*.baixando"))


def test_require_missing_model_explains_what_to_do(store):
    with pytest.raises(models.ModelMissing, match="Modelos"):
        models.require(models.TRANSLATOR)


def test_remove(store, monkeypatch):
    monkeypatch.setattr(models, "_fetch", fake_fetch())
    item = models.speech_item("tiny.en")
    models.install(item, lambda *a: None)
    models.remove(item)
    assert not models.installed(item)


def test_install_ocr_checks_sha256(store, monkeypatch):
    import hashlib

    monkeypatch.setattr(models, "_fetch", fake_fetch())
    good = models.Item("t", "t", "", 1, "ocr", files=(
        ("det.onnx", "http://x/det", hashlib.sha256(b"http://x/det").hexdigest()),))
    models.install(good, lambda *a: None)
    assert models.installed(good)
    assert (models.path_of(good) / "det.onnx").exists()
    assert models.path_of(good).name == "ocr-t"

    bad = models.Item("u", "u", "", 1, "ocr", files=(("rec.onnx", "http://x/rec", "0" * 64),))
    with pytest.raises(Exception, match="corrompido"):
        models.install(bad, lambda *a: None)
    assert not models.installed(bad)
    assert not models.path_of(bad).exists()


def test_install_opus_uses_item_url(store, monkeypatch):
    seen = []

    def fetch(url, dest, progress, done, total, msg, cancel):
        seen.append(url)
        raise models.Cancelled

    monkeypatch.setattr(models, "_fetch", fetch)
    it = models.opus_item("ko", "en")
    with pytest.raises(models.Cancelled):
        models.install(it, lambda *a: None)
    assert seen == [it.url]
    assert models.path_of(it).name == "opus-ko-en"


def test_opus_item_en_pt_is_the_existing_translator():
    assert models.opus_item("en", "pt") is models.TRANSLATOR


def test_speech_item_finds_multilingual():
    assert models.speech_item("small").repo == "Systran/faster-whisper-small"
    assert models.path_of(models.speech_item("small")).name == "whisper-small"
    assert models.speech_item("large-v3-turbo").repo == "deepdml/faster-whisper-large-v3-turbo-ct2"
