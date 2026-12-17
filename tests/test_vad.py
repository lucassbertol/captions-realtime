import wave
from pathlib import Path

import numpy as np

from legenda.vad import SileroVAD

RATE = 16000


def load_speech():
    w = wave.open(str(Path(__file__).parent / "data" / "fala.wav"))
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def probs(vad, audio, chunk=1600):
    return [vad.prob(audio[i:i + chunk]) for i in range(0, len(audio), chunk)]


def test_speech_detected():
    p = probs(SileroVAD(), load_speech())
    assert np.mean(np.array(p) > 0.5) > 0.5


def test_noise_and_music_like_tones_not_speech():
    rng = np.random.default_rng(0)
    t = np.arange(3 * RATE) / RATE
    noise = (0.2 * rng.standard_normal(len(t))).astype(np.float32)
    chord = sum(0.1 * np.sin(2 * np.pi * f * t) for f in (261.6, 329.6, 392.0)).astype(np.float32)
    for audio in (noise, chord):
        assert max(probs(SileroVAD(), audio)) < 0.5


def test_odd_chunk_sizes_are_buffered():
    vad = SileroVAD()
    assert vad.prob(np.zeros(100, np.float32)) == 0.0  # not enough for a frame yet
    vad.prob(np.zeros(1000, np.float32))
    assert len(vad.pending) < 512
