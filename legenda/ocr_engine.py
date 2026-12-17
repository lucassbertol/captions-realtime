"""Screen mode: grab the subtitle strip -> read it -> translate, on a background thread.

Same signals as engine.Engine, so the window and the CLI reuse everything.
"""
import difflib
import threading
import time

from PyQt5.QtCore import QObject, pyqtSignal

from .capture import AreaGrabber, Stabilizer

TICK_S = 0.25      # 4 grabs per second
SAME_TEXT = 0.9    # reads at least this similar are the same subtitle (OCR noise)


def _norm(s: str) -> str:
    return "".join(s.split()).lower()


class OcrEngine(QObject):
    status = pyqtSignal(str, str)        # "loading"|"listening"|"stopped"|"error", message
    text = pyqtSignal(str, str, str)     # kind ("final"|"clear"), translation, original
    timing = pyqtSignal(int, int)        # reading ms, translation ms
    covering = pyqtSignal(bool)          # True = drawing over the original is possible

    def __init__(self, reader=None, translator=None):
        super().__init__()
        self.reader, self.translator = reader, translator
        self.stab = Stabilizer()
        self.last = ""
        self.ms = (0, 0)
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self.running = False

    # --- pure step (tested without threads or X) ---
    def step(self, frame) -> list[tuple[str, str, str]]:
        img = self.stab.feed(frame)
        if img is None:
            return []
        a = time.perf_counter()
        text = self.reader.read(img).strip()
        ocr_ms = int(1000 * (time.perf_counter() - a))
        if not text:
            self.ms = (ocr_ms, 0)
            if self.last:
                self.last = ""
                return [("clear", "", "")]
            return []
        if self.last and difflib.SequenceMatcher(
                None, _norm(self.last), _norm(text)).ratio() >= SAME_TEXT:
            return []
        self.last = text
        a = time.perf_counter()
        out = self.translator.translate(text)
        self.ms = (ocr_ms, int(1000 * (time.perf_counter() - a)))
        return [("final", out, text)]

    def reset(self) -> list[tuple[str, str, str]]:
        """Start reading from scratch (e.g. covering just stopped and the strip
        still shows our own translation). Clears what is on screen."""
        self.stab = Stabilizer()
        shown, self.last = self.last, ""
        return [("clear", "", "")] if shown else []

    # --- public API (UI thread) ---
    def start(self, area, src: str, tgt: str, device: str, exclude_window: int,
              cover: bool = True):
        if self.running:
            return
        self.running = True
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._run, args=(tuple(area), src, tgt, device, exclude_window, cover),
            daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def wait(self, timeout: float = 3.0):
        if self._thread:
            self._thread.join(timeout)

    # --- worker thread ---
    def _load(self, src: str, tgt: str, device: str):
        from . import gpu, models
        from .ocr import SubtitleReader
        from .translate import make_translator

        self.reader = SubtitleReader(src)
        dev = "cpu" if device == "cpu" or not (models.has_nvidia_gpu() and gpu.libs_available()) \
            else "cuda"
        try:
            self.translator = make_translator(src, tgt, dev)
            self.translator.fn("Hello.")  # warm-up; a broken GPU setup fails here
        except Exception:
            if dev == "cpu":
                raise
            dev = "cpu"
            self.translator = make_translator(src, tgt, dev)
        return dev

    def _run(self, area, src, tgt, device, exclude_window, cover):
        grabber = None
        error = None
        try:
            self.status.emit("loading", "Carregando leitor e tradutor…")
            t0 = time.time()
            dev = self._load(src, tgt, device)
            self.stab, self.last = Stabilizer(), ""
            grabber = AreaGrabber(area, exclude_window)
            self.status.emit("listening", f"Lendo a legenda · tradução na {dev.upper()} · "
                                          f"pronto em {time.time() - t0:.1f}s")
            covered = None
            while not self._stop.is_set():
                tick = time.monotonic()
                frame = grabber.grab()
                if grabber.covered != covered:
                    first = covered is None
                    covered = grabber.covered
                    self.covering.emit(covered)
                    if cover and not covered:
                        self.status.emit("listening", "Lendo a legenda · não dá para cobrir a "
                                                      "original aqui: mostrando logo acima")
                    if not first:
                        # this frame may contain our own translation: skip it
                        for kind, out, orig in self.reset():
                            self.text.emit(kind, out, orig)
                        self._stop.wait(TICK_S)
                        continue
                for kind, out, orig in self.step(frame):
                    self.timing.emit(*self.ms)
                    self.text.emit(kind, out, orig)
                self._stop.wait(max(0.0, TICK_S - (time.monotonic() - tick)))
        except BaseException as e:
            error = f"Erro: {e}"
        finally:
            if grabber:
                grabber.close()
            self.running = False
        self.status.emit("error", error) if error else self.status.emit("stopped", "Parado")
