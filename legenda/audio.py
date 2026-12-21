"""Capture what the PC is playing.

Linux: the PipeWire/PulseAudio monitor source, read with parec.
Windows: WASAPI loopback of an output device (see the end of this file).
Both give 16 kHz mono float32 chunks through the same AudioCapture API.
"""
import os
import queue
import re
import subprocess
import sys
import threading
from typing import Optional

import numpy as np

RATE = 16000
CHUNK_SEC = 0.1


def _drain(q: "queue.Queue[np.ndarray]", timeout: float) -> np.ndarray:
    """Block for the first chunk, then grab everything queued (so a slow
    transcription never makes us fall behind real time)."""
    try:
        parts = [q.get(timeout=timeout)]
    except queue.Empty:
        return np.zeros(0, dtype=np.float32)
    while True:
        try:
            parts.append(q.get_nowait())
        except queue.Empty:
            break
    return np.concatenate(parts)


def list_monitors() -> list[str]:
    out = subprocess.run(["pactl", "list", "short", "sources"],
                         capture_output=True, text=True).stdout
    return [l.split("\t")[1] for l in out.splitlines()
            if "\t" in l and l.split("\t")[1].endswith(".monitor")]


def describe_monitors() -> list[tuple[str, str]]:
    """[(source name, friendly description)] for every output monitor."""
    out = subprocess.run(["pactl", "list", "sources"], capture_output=True, text=True,
                         env={**os.environ, "LC_ALL": "C"}).stdout
    res, name = [], None
    for line in out.splitlines():
        line = line.strip()
        if line.startswith("Name:"):
            name = line.split(":", 1)[1].strip()
        elif line.startswith("Description:") and name and name.endswith(".monitor"):
            desc = line.split(":", 1)[1].strip().removeprefix("Monitor of ")
            res.append((name, desc))
            name = None
    return res


def source_volume(source: str) -> float:
    """Linear volume (0..1+) the mixer applies to this source."""
    out = subprocess.run(["pactl", "get-source-volume", source],
                         capture_output=True, text=True).stdout
    vals = [int(v) for v in re.findall(r":\s*(\d+)\s*/", out)]
    return (sum(vals) / len(vals) / 65536.0) ** 3 if vals else 1.0  # cubic scale


def default_monitor() -> str:
    sink = subprocess.run(["pactl", "get-default-sink"],
                          capture_output=True, text=True).stdout.strip()
    if sink:
        return sink + ".monitor"
    mons = list_monitors()
    if not mons:
        raise SystemExit("Nenhuma fonte .monitor encontrada (pactl list short sources).")
    return mons[0]


class AudioCapture:
    def __init__(self, source: Optional[str] = None):
        self.source = source or default_monitor()
        mons = list_monitors()
        if mons and self.source not in mons:
            raise SystemExit(f"Fonte '{self.source}' não existe. Disponíveis:\n  "
                             + "\n  ".join(mons))
        self.q: "queue.Queue[np.ndarray]" = queue.Queue()
        # the monitor source often has a low volume set in the mixer; undo it
        self.vol = source_volume(self.source)
        self.gain = 1.0 / max(self.vol, 1e-4)
        self.proc = subprocess.Popen(
            ["parec", "-d", self.source, "--format=float32le", f"--rate={RATE}",
             "--channels=1", "--latency-msec=50",
             "--client-name=legenda", "--stream-name=legenda-captura"],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        nbytes = int(RATE * CHUNK_SEC) * 4
        while True:
            data = self.proc.stdout.read(nbytes)
            if not data:
                break
            a = np.frombuffer(data, dtype=np.float32) * self.gain
            self.q.put(np.clip(a, -1.0, 1.0))

    def drain(self, timeout: float = 0.2) -> np.ndarray:
        return _drain(self.q, timeout)

    def close(self):
        self.proc.terminate()


# ---------- Windows: WASAPI loopback ----------
#
# A source is the id of an output device (speakers, headphones, HDMI). Windows
# converts the device mix to 16 kHz mono for us (soundcard asks for
# AUTOCONVERTPCM). Loopback has no capture volume of its own, so, unlike the
# Linux monitor source, there is no mixer volume to undo.

def _soundcard():
    """The soundcard module, with COM ready in the calling thread.

    WASAPI is COM: every thread that touches it joins the multithreaded
    apartment (in the UI thread, which Qt already set up, this fails harmlessly).
    soundcard initializes COM itself when imported, so it is imported first."""
    import ctypes
    import warnings

    import soundcard

    ctypes.windll.ole32.CoInitializeEx(None, 0)  # COINIT_MULTITHREADED
    # "data discontinuity" just means a chunk came late; the stream goes on
    warnings.filterwarnings("ignore", category=soundcard.SoundcardRuntimeWarning)
    return soundcard


def _win_describe() -> list[tuple[str, str]]:
    return [(s.id, s.name) for s in _soundcard().all_speakers()]


def _win_default() -> str:
    spk = _soundcard().default_speaker()
    if spk is None:
        raise SystemExit("Nenhuma saída de som encontrada.")
    return spk.id


class _WinCapture:
    def __init__(self, source: Optional[str] = None):
        sc = _soundcard()
        self.source = source or _win_default()
        ids = [s.id for s in sc.all_speakers()]
        if self.source not in ids:
            raise SystemExit("Saída de som não encontrada. Disponíveis:\n  "
                             + "\n  ".join(name for _, name in _win_describe()))
        self.q: "queue.Queue[np.ndarray]" = queue.Queue()
        self._stop = threading.Event()
        self._ready = threading.Event()
        self._error: Optional[BaseException] = None
        threading.Thread(target=self._reader, daemon=True).start()
        self._ready.wait(5)
        if self._error:
            raise self._error

    def _reader(self):
        n = int(RATE * CHUNK_SEC)
        try:
            mic = _soundcard().get_microphone(self.source, include_loopback=True)
            with mic.recorder(samplerate=RATE, channels=1, blocksize=n // 2) as rec:
                self._ready.set()
                while not self._stop.is_set():
                    # silence comes back as zeros, so this never blocks for long
                    a = rec.record(numframes=n).reshape(-1).astype(np.float32, copy=False)
                    self.q.put(np.clip(a, -1.0, 1.0))
        except BaseException as e:  # device unplugged or busy
            self._error = e
        finally:
            self._ready.set()

    def drain(self, timeout: float = 0.2) -> np.ndarray:
        if self._error and self.q.empty():
            raise RuntimeError(f"A captura de som parou: {self._error}")
        return _drain(self.q, timeout)

    def close(self):
        self._stop.set()


if sys.platform == "win32":
    describe_monitors = _win_describe
    default_monitor = _win_default
    AudioCapture = _WinCapture  # noqa: F811

    def list_monitors() -> list[str]:  # noqa: F811
        return [f"{name}  ({sid})" for sid, name in _win_describe()]
