from legenda.translate import Translator, split_sentences


def test_split_sentences():
    assert split_sentences("I don't know, man. Get out of here! Now?") == \
        ["I don't know, man.", "Get out of here!", "Now?"]


def test_cache_calls_backend_once():
    calls = []
    t = Translator(fn=lambda s: calls.append(s) or s.upper())
    assert t.translate("hello") == "HELLO"
    assert t.translate(" hello ") == "HELLO"
    assert calls == ["hello"]


def test_empty_skips_backend():
    t = Translator(fn=lambda s: 1 / 0)
    assert t.translate("  ") == ""


def test_each_sentence_translated_once_and_kept():
    calls = []
    t = Translator(fn=lambda s: calls.append(s) or s.upper())
    assert t.translate("Hi there. How are") == "HI THERE. HOW ARE"
    assert t.translate("Hi there. How are you?") == "HI THERE. HOW ARE YOU?"
    assert calls == ["Hi there.", "How are", "How are you?"]


def test_split_sentences_cjk():
    from legenda.translate import split_sentences

    assert split_sentences("你好。我很好！") == ["你好。", "我很好！"]


def test_route_fn_chains_and_empty_is_identity():
    from legenda.translate import route_fn

    f = route_fn([lambda s: s + "1", lambda s: s + "2"])
    assert f("a") == "a12"
    assert route_fn([])("abc") == "abc"


def test_make_translator_uses_prefix_only_for_pt(monkeypatch):
    from legenda import translate

    calls = []
    monkeypatch.setattr(translate, "_opus_fn",
                        lambda item, dev, prefix="": (calls.append((item.key, prefix)), lambda s: s)[1])
    tr = translate.make_translator("ko", "pt", "cpu")
    assert calls == [("opus-ko-en", ""), ("opus-en-pt", ">>pob<<")]
    assert tr.translate("Olá.") == "Olá."


def test_same_language_is_identity(monkeypatch):
    import pytest

    from legenda import translate

    monkeypatch.setattr(translate, "_opus_fn", lambda *a, **k: pytest.fail("must not load"))
    assert translate.make_translator("es", "es", "cpu").translate("Hola. ¿Qué tal?") == \
        "Hola. ¿Qué tal?"


def test_prefix_only_on_english_to_target_step(monkeypatch):
    from legenda import translate
    calls = []
    monkeypatch.setattr(translate, "_opus_fn",
                        lambda item, dev, prefix="": (calls.append((item.key, prefix)), lambda s: s)[1])
    translate.make_translator("sr", "no", "cpu")
    assert calls == [("opus-hbs-en", ""), ("opus-en-no", ">>nob<<")]
    calls.clear()
    translate.make_translator("en", "hr", "cpu")
    assert calls == [("opus-en-hbs", ">>hrv<<")]


def test_split_sentences_arabic_and_devanagari_marks():
    # ؟ is the Arabic/Persian question mark; । ends a sentence in Hindi and Marathi
    assert split_sentences("أين محطة القطار؟ لا أعرف.") == ["أين محطة القطار؟", "لا أعرف."]
    assert split_sentences("मैं नहीं जानता। धन्यवाद।") == ["मैं नहीं जानता।", "धन्यवाद।"]
