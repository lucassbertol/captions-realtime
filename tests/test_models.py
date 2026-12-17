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
