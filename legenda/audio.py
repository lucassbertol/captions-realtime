"""Capture what the PC is playing via the PipeWire/PulseAudio monitor source."""
import os
import queue
import re
import subprocess
import threading
from typing import Optional

import numpy as np

RATE = 16000
CHUNK_SEC = 0.1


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
        """Block for the first chunk, then grab everything queued (so a slow
        transcription never makes us fall behind real time)."""
        try:
            parts = [self.q.get(timeout=timeout)]
        except queue.Empty:
            return np.zeros(0, dtype=np.float32)
        while True:
            try:
                parts.append(self.q.get_nowait())
            except queue.Empty:
                break
        return np.concatenate(parts)

    def close(self):
        self.proc.terminate()
