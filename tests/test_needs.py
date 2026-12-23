from legenda import config, models, needs


def cfg(**kw):
    c = dict(config.DEFAULTS)
    c.update(kw)
    return c


def fake_install(it):
    p = models.path_of(it)
    p.mkdir(parents=True, exist_ok=True)
    (p / ".ok").write_text("ok")


def test_audio_needs_selected_model(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed(cfg(mode="audio", model="base.en"))
    assert [i.key for i in got] == ["opus-en-pt", "base.en"]


def test_audio_ready_when_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    fake_install(models.TRANSLATOR)
    fake_install(models.speech_item("small.en"))
    assert needs.needed(cfg(mode="audio", model="small.en")) == []


def test_screen_needs_route(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed(cfg(mode="screen", ocr_src="ko", ocr_tgt="pt"))
    assert {i.key for i in got} == {"main", "korean", "opus-ko-en", "opus-en-pt"}


def test_suggested_gpu_only_with_nvidia_and_needs(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    monkeypatch.setattr(models, "CUDA_DIR", tmp_path / "cuda")
    from legenda import gpu
    monkeypatch.setattr(gpu, "libs_available", lambda: False)   # dev venv may ship them
    monkeypatch.setattr(models, "has_nvidia_gpu", lambda: True)
    c = cfg(mode="audio")
    assert needs.suggested(c) == [models.GPU]
    monkeypatch.setattr(models, "has_nvidia_gpu", lambda: False)
    assert needs.suggested(c) == []
    monkeypatch.setattr(models, "has_nvidia_gpu", lambda: True)
    fake_install(models.TRANSLATOR)
    fake_install(models.speech_item("small.en"))
    assert needs.suggested(c) == []                      # nothing to install: no nagging


def test_summary_text():
    assert needs.summary([]) == "Tudo pronto"
    s = needs.summary([models.TRANSLATOR, models.speech_item("small.en")])
    assert s == "Falta baixar: Tradutor Inglês → Português (BR), small.en · 1,3 GB"
    assert needs.total_mb([models.TRANSLATOR]) == 863


def test_audio_other_language(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed(cfg(mode="audio", audio_src="ko", audio_tgt="pt", model="small.en"))
    assert [i.key for i in got] == ["opus-ko-en", "opus-en-pt", "small"]


def test_audio_same_language_needs_no_translator(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed(cfg(mode="audio", audio_src="es", audio_tgt="es", model_multi="base"))
    assert [i.key for i in got] == ["base"]


def test_audio_model_falls_back_per_language():
    assert needs.audio_model(cfg(audio_src="fr", model_multi="small.en")) == "small"
    assert needs.audio_model(cfg(audio_src="en", model="medium")) == "small.en"
    assert needs.audio_model(cfg(audio_src="fr", model_multi="medium")) == "medium"


def test_audio_new_language_pair_route(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed({**config.DEFAULTS, "audio_src": "pt", "audio_tgt": "sk"})
    assert [i.key for i in got] == ["opus-pt-en", "opus-en-sk", "small"]
