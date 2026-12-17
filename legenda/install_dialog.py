"""Confirm what will be downloaded, then download it all with progress ("Instalar e iniciar")."""
import html
import threading

from PyQt5.QtCore import QEvent, QObject, Qt, pyqtSignal
from PyQt5.QtWidgets import (QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QProgressBar,
                             QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from . import icons, models, theme
from .needs import fmt_mb


class _Signals(QObject):
    progress = pyqtSignal(int, int, str)     # done bytes, total bytes, message
    finished = pyqtSignal(str)               # "" = ok, "cancelado", or the error


def _thread(fn):
    threading.Thread(target=fn, daemon=True).start()


class InstallDialog(QDialog):
    def __init__(self, items, suggested=(), parent=None, install=None, run=None):
        super().__init__(parent)
        self.setWindowTitle("Instalar — Legenda ao vivo")
        self.setMinimumWidth(460)
        self.items = list(items)
        self.install = install or models.install
        self.run = run or _thread
        self.sig = _Signals()
        self.sig.progress.connect(self._on_progress)
        self.sig.finished.connect(self._on_finished)
        self.cancel = threading.Event()
        self.queue: list = []
        self.idx = 0
        self.installed_gpu = False
        self.downloading = False

        self.pages = QStackedWidget()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.addWidget(self.pages)
        self._build_confirm(suggested)
        self._build_progress()
        self._build_error()
        self.pages.setCurrentWidget(self.confirm_page)
        self._update_total()

    # ---------- pages ----------
    def _title(self, text: str) -> QLabel:
        t = QLabel(text)
        t.setObjectName("title")
        return t

    def _item_row(self, it) -> QWidget:
        w = QFrame()
        w.setObjectName("card")
        h = QHBoxLayout(w)
        h.setContentsMargins(12, 8, 12, 8)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("models", theme.MUTED, 18, self.devicePixelRatioF()))
        h.addWidget(ic)
        texts = QVBoxLayout()
        texts.setSpacing(2)
        title = QLabel(f"<b>{html.escape(it.title)}</b>")
        note = QLabel(it.note.split(" · ")[0])  # short: the full note is in the Models window
        note.setObjectName("muted")
        texts.addWidget(title)
        texts.addWidget(note)
        h.addLayout(texts, 1)
        size = QLabel(fmt_mb(it.size_mb))
        size.setObjectName("muted")
        h.addWidget(size)
        return w

    def _build_confirm(self, suggested):
        self.confirm_page = QWidget()
        v = QVBoxLayout(self.confirm_page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.addWidget(self._title("Baixar o que falta"))
        intro = QLabel("Para usar o que você escolheu, o app precisa baixar estes arquivos "
                       "uma vez só (grátis, sem conta). Depois funciona sem internet.")
        intro.setWordWrap(True)
        intro.setObjectName("muted")
        v.addWidget(intro)
        for it in self.items:
            v.addWidget(self._item_row(it))
        self.suggest_boxes = []
        for it in suggested:
            box = QCheckBox(f"{it.title} (sugerido) · {fmt_mb(it.size_mb)}")
            box.setToolTip(f"{it.note}. Não é obrigatório: dá pra baixar depois nos Ajustes.")
            box.setChecked(True)
            box.item = it
            box.toggled.connect(self._update_total)
            self.suggest_boxes.append(box)
            v.addWidget(box)
            note = QLabel("Deixa tudo bem mais rápido. O app reinicia sozinho no final.")
            note.setObjectName("muted")
            note.setWordWrap(True)
            v.addWidget(note)
        self.total_lbl = QLabel()
        v.addWidget(self.total_lbl)
        v.addStretch(1)
        b = QHBoxLayout()
        b.addStretch(1)
        no = QPushButton("Cancelar")
        no.clicked.connect(self.reject)
        self.go = QPushButton("  Baixar e iniciar")
        self.go.setObjectName("primary")
        self.go.setIcon(icons.icon("models", "#ffffff", 18))
        self.go.setDefault(True)
        self.go.clicked.connect(self.start)
        b.addWidget(no)
        b.addWidget(self.go)
        v.addLayout(b)
        self.pages.addWidget(self.confirm_page)

    def _build_progress(self):
        self.progress_page = QWidget()
        v = QVBoxLayout(self.progress_page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        v.addWidget(self._title("Baixando"))
        self.item_lbl = QLabel()
        self.item_lbl.setWordWrap(True)
        v.addWidget(self.item_lbl)
        self.item_bar = QProgressBar()
        self.item_bar.setTextVisible(False)
        self.item_bar.setFixedHeight(8)
        v.addWidget(self.item_bar)
        v.addSpacing(8)
        self.total_prog_lbl = QLabel()
        self.total_prog_lbl.setObjectName("muted")
        v.addWidget(self.total_prog_lbl)
        self.total_bar = QProgressBar()
        self.total_bar.setRange(0, 1000)
        self.total_bar.setTextVisible(False)
        self.total_bar.setFixedHeight(8)
        v.addWidget(self.total_bar)
        v.addStretch(1)
        b = QHBoxLayout()
        b.addStretch(1)
        self.stop = QPushButton("Cancelar")
        self.stop.clicked.connect(self._cancel)
        b.addWidget(self.stop)
        v.addLayout(b)
        self.pages.addWidget(self.progress_page)

    def _build_error(self):
        self.error_page = QWidget()
        v = QVBoxLayout(self.error_page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.addWidget(self._title("Não deu para baixar"))
        self.error_lbl = QLabel()
        self.error_lbl.setWordWrap(True)
        self.error_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        v.addWidget(self.error_lbl)
        v.addStretch(1)
        b = QHBoxLayout()
        b.addStretch(1)
        no = QPushButton("Cancelar")
        no.clicked.connect(self.reject)
        self.retry = QPushButton("  Tentar de novo")
        self.retry.setObjectName("primary")
        self.retry.setIcon(icons.icon("refresh", "#ffffff", 18))
        self.retry.clicked.connect(self._next)
        # an optional extra (the NVIDIA pack) that failed must not block the start
        self.skip = QPushButton("Iniciar sem ela")
        self.skip.clicked.connect(self.accept)
        self.skip.hide()
        b.addWidget(no)
        b.addWidget(self.skip)
        b.addWidget(self.retry)
        v.addLayout(b)
        self.pages.addWidget(self.error_page)

    # ---------- state ----------
    def chosen(self) -> list:
        return self.items + [b.item for b in self.suggest_boxes if b.isChecked()]

    def confirm_text(self) -> str:
        return "\n".join(f"{it.title} {fmt_mb(it.size_mb)}" for it in self.chosen())

    def _update_total(self):
        self.total_lbl.setText(f"Total: <b>{fmt_mb(sum(i.size_mb for i in self.chosen()))}</b>")

    def start(self):
        self.queue = self.chosen()
        self.idx = 0
        self._next()

    def _next(self):
        if self.idx >= len(self.queue):
            self.downloading = False
            self.accept()
            return
        it = self.queue[self.idx]
        self.cancel = threading.Event()
        self.downloading = True
        self.pages.setCurrentWidget(self.progress_page)
        self._on_progress(0, 0, "conectando…")
        cancel = self.cancel

        def work():
            try:
                self.install(it, lambda d, t, m: self.sig.progress.emit(d, t, m), cancel)
                self.sig.finished.emit("")
            except models.Cancelled:
                self.sig.finished.emit("cancelado")
            except Exception as e:  # network, disk, corrupt file…
                self.sig.finished.emit(str(e) or e.__class__.__name__)

        self.run(work)

    def _on_progress(self, done: int, total: int, msg: str):
        it = self.queue[self.idx]
        n = len(self.queue)
        if total > 0:
            frac = min(1.0, done / total)
            self.item_bar.setRange(0, 1000)
            self.item_bar.setValue(int(1000 * frac))
            detail = f"{done / 1e6:.0f} de {total / 1e6:.0f} MB"
        else:
            frac = 0.0
            self.item_bar.setRange(0, 0)  # busy
            detail = msg
        self.item_lbl.setText(f"{self.idx + 1} de {n}: <b>{it.title}</b> · {detail}")
        all_mb = sum(i.size_mb for i in self.queue)
        got_mb = sum(i.size_mb for i in self.queue[:self.idx]) + frac * it.size_mb
        self.total_bar.setValue(int(1000 * got_mb / max(1, all_mb)))
        self.total_prog_lbl.setText(f"No total: {fmt_mb(int(got_mb))} de {fmt_mb(all_mb)}")

    def _on_finished(self, error: str):
        it = self.queue[self.idx]
        if error == "cancelado" or self.cancel.is_set():
            self.downloading = False
            self.reject()
            return
        if error:
            self.downloading = False
            self.error_lbl.setText(f"Não deu para baixar <b>{html.escape(it.title)}</b>.<br><br>"
                                   f"{html.escape(error)}"
                                   "<br><br>Confira a internet e tente de novo. O que já foi "
                                   "baixado fica salvo.")
            optional = it in [b.item for b in self.suggest_boxes]
            self.skip.setVisible(optional)
            if optional:
                self.error_lbl.setText(self.error_lbl.text() + "<br><br>O resto já está "
                                       "baixado: dá pra iniciar sem ela agora e baixar depois "
                                       "nos Ajustes.")
            self.pages.setCurrentWidget(self.error_page)
            return
        if it.kind == "gpu":
            self.installed_gpu = True
        self.idx += 1
        self._next()

    def _cancel(self):
        self.cancel.set()
        self.stop.setEnabled(False)
        self.stop.setText("Cancelando…")

    # ---------- size ----------

    def _fit(self):
        """Never shorter than the content: wrapped text grows with big fonts / 200% zoom."""
        lay = self.layout()
        w = max(self.width(), self.minimumWidth())
        h = lay.heightForWidth(w) if lay.hasHeightForWidth() else lay.sizeHint().height()
        h = max(h, lay.minimumSize().height())
        self.setMinimumHeight(h)
        if self.height() < h:
            self.resize(w, h)

    def showEvent(self, e):
        super().showEvent(e)
        self._fit()

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.FontChange and self.isVisible():
            self._fit()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if e.size().width() != e.oldSize().width():
            self._fit()

    def reject(self):
        if self.downloading:  # closing the window while downloading = cancel
            self._cancel()
            return
        super().reject()
