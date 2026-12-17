"""Capture -> recognize -> translate loop, running on a background thread.

Talks to the UI only through Qt signals, so both the GUI and the CLI use it.
"""
import threading
import time

import numpy as np
from PyQt5.QtCore import QObject, pyqtSignal


class _Stopped(Exception):
    pass


class Engine(QObject):
    status = pyqtSignal(str, str)        # state ("loading"|"listening"|"stopped"|"error"), message
    text = pyqtSignal(str, str, str)     # kind ("partial"|"final"), pt, en
    level = pyqtSignal(float, bool)      # input level 0..1 (for a meter), voice detected
    timing = pyqtSignal(int, int)        # recognition ms, translation ms

    def __init__(self):
        super().__init__()
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._asr = None
        self._asr_key = None
        self._tr = None
        self.running = False

    # --- public API (call from the UI thread) ---
    def start(self, source: str | None, model: str, device: str,
              vad_threshold: float = 0.5, stable: bool = False):
        if self.running:
            return
        self.running = True
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, args=(source, model, device, vad_threshold, stable), daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def wait(self, timeout: float = 3.0):
        if self._thread:
            self._thread.join(timeout)

    # --- worker thread ---
    def _load(self, model: str, device: str):
        from .asr import WhisperASR
        from .translate import Translator

        if self._asr_key != (model, device):
            self._asr = None  # free GPU memory before loading another model
            self._asr = WhisperASR(model, device)
            self._asr_key = (model, device)
        if self._tr is None:
            self._tr = Translator(device="cuda" if self._asr.device == "cuda" else "cpu")
            self._tr.translate("Hello.")  # warm-up

    def _run(self, source, model, device, vad_threshold, stable):
        from .audio import AudioCapture
        from .streamer import Streamer
        from .vad import SileroVAD

        cap = None
        try:
            self.status.emit("loading", "Carregando modelos…")
            t0 = time.time()
            self._load(model, device)
            if self._stop.is_set():
                raise _Stopped
            cap = AudioCapture(source)
            self.status.emit("listening",
                             f"Ouvindo · {self._asr.device.upper()} · {model} · pronto em {time.time() - t0:.1f}s")
            last_asr = [0]
            # the last finished sentence is given to Whisper as context, so names
            # and terms stay consistent from one sentence to the next
            context = [""]

            def timed_asr(audio):
                a = time.time()
                r = self._asr(audio, prompt=context[0])
                last_asr[0] = int(1000 * (time.time() - a))
                return r

            vad = SileroVAD()
            voice = [False]

            def is_speech(chunk):
                voice[0] = vad.prob(chunk) >= vad_threshold
                return voice[0]

            st = Streamer(timed_asr, is_speech=is_speech, stable=stable)
            last_level = 0.0
            while not self._stop.is_set():
                chunk = cap.drain()
                events = st.feed(chunk)
                if len(chunk):
                    now = time.time()
                    if now - last_level > 0.1:
                        rms = float(np.sqrt(np.mean(chunk ** 2)))
                        # map -60..0 dBFS to 0..1
                        self.level.emit(max(0.0, min(1.0, 1 + 20 * np.log10(rms + 1e-9) / 60)),
                                        voice[0])
                        last_level = now
                for kind, en in events:
                    a = time.time()
                    pt = self._tr.translate(en)
                    self.timing.emit(last_asr[0], int(1000 * (time.time() - a)))
                    self.text.emit(kind, pt, en)
                    if kind == "final":
                        context[0] = " ".join(en.split()[-30:])
        except _Stopped:
            error = None
        except BaseException as e:
            error = f"Erro: {e}"
        else:
            error = None
        finally:
            if cap:
                cap.close()
            self.running = False
            self.level.emit(0.0, False)
        if error:
            self.status.emit("error", error)
        else:
            self.status.emit("stopped", "Parado")
