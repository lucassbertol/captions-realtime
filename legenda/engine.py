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
        self._tr_key = None
        self.running = False

    # --- public API (call from the UI thread) ---
    def start(self, source: str | None, model: str, device: str,
              vad_threshold: float = 0.5, stable: bool = False,
              src: str = "en", tgt: str = "pt"):
        if self.running:
            return
        self.running = True
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, args=(source, model, device, vad_threshold, stable, src, tgt),
            daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def wait(self, timeout: float = 3.0):
        if self._thread:
            self._thread.join(timeout)

    # --- worker thread ---
    def _load(self, model: str, device: str, src: str = "en", tgt: str = "pt"):
        from . import asr, translate

        if self._asr_key != (model, device, src):
            self._asr = None  # free GPU memory before loading another model
            self._asr = asr.WhisperASR(model, device, lang=src)
            self._asr_key = (model, device, src)
        tr_device = "cuda" if self._asr.device == "cuda" else "cpu"
        if self._tr_key != (src, tgt, tr_device):
            self._tr = None
            self._tr = translate.make_translator(src, tgt, tr_device)
            self._tr_key = (src, tgt, tr_device)
            self._tr.translate("Hello." if src == "en" else ".")  # warm-up

    def _run(self, source, model, device, vad_threshold, stable, src="en", tgt="pt"):
        from . import langs
        from .audio import AudioCapture
        from .streamer import Streamer
        from .vad import SileroVAD

        cap = None
        try:
            self.status.emit("loading", "Carregando modelos…")
            t0 = time.time()
            self._load(model, device, src, tgt)
            spaced = src not in langs.NO_SPACES
            if self._stop.is_set():
                raise _Stopped
            cap = AudioCapture(source)
            self.status.emit("listening",
                             f"Ouvindo {langs.SOURCES[src]} → {langs.TARGETS[tgt]} · "
                             f"{self._asr.device.upper()} · {model} · pronto em {time.time() - t0:.1f}s")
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

            st = Streamer(timed_asr, is_speech=is_speech, stable=stable, spaced=spaced)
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
                        context[0] = " ".join(en.split()[-30:]) if spaced else en[-60:]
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
