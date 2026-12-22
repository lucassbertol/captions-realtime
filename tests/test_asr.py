from legenda.asr import SENTENCE_END, sentence_segments


def test_cjk_sentence_end():
    words = [(0, .5, "今日は"), (.5, 1, "晴れ。"), (1, 1.5, "明日"), (1.5, 2, "も")]
    assert [s[2] for s in sentence_segments(words)] == ["今日は晴れ。", "明日も"]


def test_sentence_end_marks():
    assert set("。！？.!?") <= set(SENTENCE_END)
