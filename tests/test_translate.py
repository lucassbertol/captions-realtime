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
