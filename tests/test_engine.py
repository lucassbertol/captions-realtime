from legenda import asr, engine, translate


class FakeASR:
    def __init__(self, model, device, lang="en"):
        self.args, self.device = (model, device, lang), "cpu"


def test_load_follows_languages(monkeypatch):
    made = []

    class FakeTr:
        def translate(self, s):
            return s

    monkeypatch.setattr(asr, "WhisperASR", FakeASR)
    monkeypatch.setattr(translate, "make_translator",
                        lambda src, tgt, dev: (made.append((src, tgt, dev)), FakeTr())[1])
    e = engine.Engine()
    e._load("small", "auto", "ja", "pt")
    assert e._asr.args == ("small", "auto", "ja")
    e._load("small", "auto", "ja", "pt")           # same choice: nothing reloaded
    assert made == [("ja", "pt", "cpu")]
    e._load("small", "auto", "ja", "en")           # only the translation changes
    assert e._asr.args == ("small", "auto", "ja") and made[-1] == ("ja", "en", "cpu")
    e._load("small.en", "auto", "en", "pt")
    assert e._asr.args == ("small.en", "auto", "en") and made[-1] == ("en", "pt", "cpu")
