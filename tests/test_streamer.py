import numpy as np
import pytest

from legenda.streamer import HALLUCINATIONS, Streamer

RATE = 16000


def speech(sec, amp=0.1):
    t = np.arange(int(sec * RATE)) / RATE
    return (amp * np.sin(2 * np.pi * 220 * t)).astype(np.float32)


def silence(sec):
    return np.zeros(int(sec * RATE), dtype=np.float32)


def feed_in_chunks(s, audio, chunk=0.1):
    events = []
    n = int(chunk * RATE)
    for i in range(0, len(audio), n):
        events += s.feed(audio[i:i + n])
    return events


class FakeASR:
    def __init__(self, segs_fn):
        self.calls = 0
        self.segs_fn = segs_fn

    def __call__(self, audio):
        self.calls += 1
        return self.segs_fn(len(audio) / RATE)


def test_silence_never_transcribes():
    asr = FakeASR(lambda d: [(0, d, "x")])
    s = Streamer(asr)
    assert feed_in_chunks(s, silence(5)) == []
    assert asr.calls == 0


def test_speech_then_silence_gives_partial_then_final():
    asr = FakeASR(lambda d: [(0, d, "Hello there")])
    s = Streamer(asr)
    ev = feed_in_chunks(s, np.concatenate([speech(1.2), silence(0.7)]))
    kinds = [k for k, _ in ev]
    assert "partial" in kinds
    assert kinds[-1] == "final"
    assert ev[-1][1] == "Hello there"
    assert kinds.count("final") == 1


def test_first_partial_is_fast():
    asr = FakeASR(lambda d: [(0, d, "Hi")])
    s = Streamer(asr)
    ev = feed_in_chunks(s, speech(0.6))
    assert ("partial", "Hi") in ev


def test_long_continuous_speech_commits_without_repeating():
    # 3 s blocks with distinct loudness; the fake ASR names each block by its
    # loudness, so a word repeats only if the streamer re-commits old audio
    def asr_fn(audio):
        win = int(0.1 * RATE)
        amps = [round(float(np.abs(audio[i:i + win]).max()) * 100)
                for i in range(0, len(audio), win)]
        out, start = [], 0
        for i in range(1, len(amps) + 1):
            if i == len(amps) or amps[i] != amps[start]:
                if amps[start]:  # silence produces no words
                    out.append((start * 0.1, i * 0.1, f"w{amps[start]}"))
                start = i
        return out
    s = Streamer(asr_fn, max_buf=8.0)
    audio = np.concatenate([speech(3, a) for a in (0.10, 0.11, 0.12, 0.13)])
    ev = feed_in_chunks(s, np.concatenate([audio, silence(0.7)]))
    finals = [t for k, t in ev if k == "final"]
    assert finals, "should commit before the buffer exceeds max_buf"
    assert len(s.buf) <= 8.0 * RATE
    words = " ".join(finals).split()
    assert len(words) == len(set(words))
    assert words == ["w10", "w11", "w12", "w13"]


def test_hallucination_on_quiet_audio_dropped():
    asr = FakeASR(lambda d: [(0, d, "Thank you.")])
    s = Streamer(asr, rms_thresh=0.008)
    ev = feed_in_chunks(s, np.concatenate([speech(1.0, amp=0.012), silence(0.7)]))
    assert all(t != "Thank you." for _, t in ev)


def test_length_commit_prefers_sentence_end():
    def asr(audio):
        d = len(audio) / RATE
        segs = [(0, 2, "First sentence."), (2, 4, "Second part,"), (4, d, "and more")]
        return [s for s in segs if s[0] < d]

    s = Streamer(asr, max_buf=6.0)
    ev = feed_in_chunks(s, speech(6.5))
    finals = [t for k, t in ev if k == "final"]
    assert finals[0] == "First sentence."


def test_sentence_segments_regroups_words():
    from legenda.asr import sentence_segments
    words = [(0, .5, " Hi"), (.5, 1, " there."), (1, 1.5, " How"), (1.5, 2, " are")]
    assert sentence_segments(words) == [(0, 1, "Hi there."), (1, 2, "How are")]


def runs_asr(labels):
    """Fake ASR that names each constant-loudness run of audio by a label,
    so its output follows the audio content even after the buffer is cut."""
    def asr(audio):
        win = int(0.1 * RATE)
        amps = [round(float(np.abs(audio[i:i + win]).max()) * 100)
                for i in range(0, len(audio), win)]
        out, start = [], 0
        for i in range(1, len(amps) + 1):
            if i == len(amps) or amps[i] != amps[start]:
                if amps[start] in labels:
                    out.append((start * 0.1, i * 0.1, labels[amps[start]]))
                start = i
        return out
    return asr


def test_finished_sentence_is_locked_before_the_pause():
    s = Streamer(runs_asr({10: "Hi there.", 11: "How are you"}))
    audio = np.concatenate([speech(1.5, 0.10), speech(2.0, 0.11)])
    ev = feed_in_chunks(s, audio)  # no silence yet
    assert ("final", "Hi there.") in ev
    after = ev[ev.index(("final", "Hi there.")) + 1:]
    assert all("Hi there" not in t for _, t in after)
    ev += feed_in_chunks(s, silence(0.7))
    assert [t for k, t in ev if k == "final"] == ["Hi there.", "How are you"]


def test_sentence_still_changing_is_not_locked():
    n = [0]

    def asr(audio):
        n[0] += 1
        d = len(audio) / RATE
        return [(0, 1.0, f"Version {n[0]}."), (1.2, d, "rest")]

    s = Streamer(asr)
    ev = feed_in_chunks(s, speech(3))
    assert not [t for k, t in ev if k == "final"]


def test_stable_mode_shows_only_words_agreed_by_two_passes():
    texts = iter(["the cat", "the cat sat", "the cat sat on", "the dog sat on the"])

    def asr(audio):
        return [(0, len(audio) / RATE, next(texts, "the dog sat on the"))]

    s = Streamer(asr, stable=True)
    ev = feed_in_chunks(s, speech(2.0))
    assert [t for k, t in ev if k == "partial"] == ["the cat", "the cat sat", "the"]


def test_custom_speech_detector_is_used():
    asr = FakeASR(lambda d: [(0, d, "Hello")])
    s = Streamer(asr, is_speech=lambda chunk: False)  # e.g. VAD says it's music
    assert feed_in_chunks(s, speech(2)) == []
    assert asr.calls == 0


def test_stable_by_character_without_spaces():
    texts = iter(["今日は晴れ", "今日は雨"])

    def asr(audio):
        return [(0, len(audio) / RATE, next(texts, "今日は雨"))]

    s = Streamer(asr, stable=True, spaced=False)
    ev = feed_in_chunks(s, speech(1.5))
    # first pass shows nothing (no previous pass to agree with), as in English
    assert [t for k, t in ev if k == "partial"] == ["今日は", "今日は雨"]


def test_segments_joined_without_space_when_unspaced():
    asr = FakeASR(lambda d: [(0, d / 2, "今日は晴れ。"), (d / 2, d, "明日も")])
    s = Streamer(asr, spaced=False)
    ev = feed_in_chunks(s, speech(1.0))
    assert all(" " not in t for _, t in ev) and ev


def test_multilingual_hallucinations_dropped_on_quiet_audio():
    for phrase in ("ご視聴ありがとうございました", "Subtítulos realizados por la comunidad de Amara.org",
                   "Продолжение следует...", "시청해주셔서 감사합니다", "Untertitel im Auftrag des ZDF"):
        asr = FakeASR(lambda d, p=phrase: [(0, d, p)])
        s = Streamer(asr, rms_thresh=0.008)
        ev = feed_in_chunks(s, np.concatenate([speech(1.0, amp=0.012), silence(0.7)]))
        assert all(t != phrase for _, t in ev), phrase


STOCK_PHRASES = [
    "legendas pela comunidade amara.org", "obrigado por assistir", "inscreva-se no canal",
    "ondertitels ingediend door de amara.org gemeenschap", "bedankt voor het kijken",
    "napisy stworzone przez społeczność amara.org", "dziękuję za uwagę",
    "altyazı m.k.", "izlediğiniz için teşekkürler",
    "дякую за перегляд",
    "hãy subscribe cho kênh ghiền mì gõ để không bỏ lỡ những video hấp dẫn",
    "cảm ơn các bạn đã theo dõi", "terima kasih telah menonton",
    "ترجمة نانسي قنقر", "اشتركوا في القناة",
]


@pytest.mark.parametrize("phrase", STOCK_PHRASES)
def test_stock_phrases_of_new_languages_are_listed(phrase):
    assert phrase.lower() in HALLUCINATIONS


def test_turkish_dotted_capital_is_still_filtered():
    # "İ".lower() is "i" plus a combining dot, unlike the listed "i"
    s = Streamer(lambda audio: [])
    assert s._clean("İzlediğiniz için teşekkürler") == ""


def quiet_stream():
    s = Streamer(lambda audio: [])
    s.buf = speech(1.0, amp=0.012)  # quiet enough for the stock phrase filter
    return s


@pytest.mark.parametrize("phrase", [
    "Obrigado por assistir.", "Inscreva-se no canal.", "Bedankt voor het kijken.",
    "Dziękuję za uwagę.", "Cảm ơn các bạn đã theo dõi.", "Terima kasih telah menonton.",
    "İzlediğiniz için teşekkürler.", "Obrigado por assistir…", "Altyazı M.K.",
    "Продолжение следует...",
])
def test_punctuated_stock_phrases_are_filtered(phrase):
    assert quiet_stream()._clean(phrase) == ""


@pytest.mark.parametrize("word", ["So.", "You.", "Oh.", "Um…"])
def test_single_words_with_period_are_kept(word):
    assert quiet_stream()._clean(word) == word


def test_arabic_and_devanagari_marks_end_a_sentence():
    from legenda.streamer import _ends_sentence
    assert _ends_sentence((0.0, 1.0, "أين محطة القطار؟"))
    assert _ends_sentence((0.0, 1.0, "मैं नहीं जानता।"))
    assert not _ends_sentence((0.0, 1.0, "أين محطة"))
