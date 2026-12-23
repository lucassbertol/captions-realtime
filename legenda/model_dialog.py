"""Window to download / remove models and the optional GPU pack."""
import threading

from PyQt5.QtCore import QObject, Qt, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel, QMessageBox,
                             QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import gpu, models


def fmt_mb(mb: int) -> str:
    return f"{mb / 1000:.1f} GB".replace(".", ",") if mb >= 1000 else f"{mb} MB"


class _Signals(QObject):
    progress = pyqtSignal(str, int, int, str)
    finished = pyqtSignal(str, str)  # key, error ("" = ok, "cancelado")


class ModelDialog(QDialog):
    changed = pyqtSignal()           # something was installed or removed
    gpu_installed = pyqtSignal()

    def __init__(self, parent=None, hint: str = "", wanted: frozenset[str] = frozenset()):
        super().__init__(parent)
        self.setWindowTitle("Modelos — Legenda ao vivo")
        self.setMinimumWidth(760)
        self.sig = _Signals()
        self.sig.progress.connect(self._on_progress)
        self.sig.finished.connect(self._on_finished)
        self.busy: str | None = None
        self.cancel = threading.Event()
        self.rows: dict[str, dict] = {}

        root = QVBoxLayout(self)
        intro = QLabel(
            "Os modelos são baixados uma vez só, de graça (sem conta nem chave), "
            "e ficam no seu computador. Depois disso o app funciona sem internet.")
        intro.setWordWrap(True)
        intro.setStyleSheet("color:#9aa0a6")
        root.addWidget(intro)
        if hint:
            h = QLabel(hint)
            h.setWordWrap(True)
            h.setStyleSheet("background:#2e3b4e;padding:8px;border-radius:6px")
            root.addWidget(h)

        body = QWidget()
        grid = QVBoxLayout(body)
        grid.addWidget(self._section("Tradução"))
        grid.addLayout(self._row(models.TRANSLATOR))
        grid.addWidget(self._section("Reconhecimento de voz em inglês (modo áudio)"))
        for it in models.SPEECH:
            grid.addLayout(self._row(it))
        grid.addWidget(self._section("Reconhecimento de voz em outras línguas (modo áudio)"))
        for it in models.SPEECH_MULTI:
            grid.addLayout(self._row(it))
        grid.addWidget(self._section("Leitura de legendas na tela"))
        for it in models.OCR:
            grid.addLayout(self._row(it))
        grid.addWidget(self._section("Tradutores entre línguas"))
        hidden = 0
        for it in sorted(models.OPUS, key=lambda i: not i.key.endswith("-en")):
            box = QWidget()
            box.setLayout(self._row(it))
            self.rows[it.key]["box"] = box
            if it.key not in wanted and not models.installed(it):
                box.hide()
                hidden += 1
            grid.addWidget(box)
        self.show_all = QPushButton("Mostrar todos os tradutores")
        self.show_all.clicked.connect(self._show_all)
        self.show_all.setVisible(hidden > 0)
        grid.addWidget(self.show_all)
        if models.has_nvidia_gpu():
            grid.addWidget(self._section("Placa de vídeo NVIDIA"))
            grid.addLayout(self._row(models.GPU))
        grid.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(body)
        scroll.setMinimumHeight(430)
        root.addWidget(scroll, 1)

        close = QPushButton("Fechar")
        close.clicked.connect(self.close)
        b = QHBoxLayout()
        b.addStretch(1)
        b.addWidget(close)
        root.addLayout(b)
        self.refresh()

    def _show_all(self):
        for r in self.rows.values():
            if "box" in r:
                r["box"].show()
        self.show_all.hide()

    def _section(self, text: str) -> QLabel:
        l = QLabel(text)
        l.setFont(QFont("Sans", 11, QFont.Weight.Bold))
        l.setContentsMargins(0, 10, 0, 2)
        return l

    def _row(self, it: models.Item) -> QGridLayout:
        g = QGridLayout()
        title = QLabel(f"<b>{it.title}</b>  <span style='color:#9aa0a6'>{it.note}</span>")
        title.setWordWrap(True)  # long notes wrap instead of pushing the button out of sight
        size = QLabel(fmt_mb(it.size_mb))
        size.setStyleSheet("color:#9aa0a6")
        status = QLabel()
        bar = QProgressBar()
        bar.setFixedHeight(14)
        bar.hide()
        btn = QPushButton()
        btn.setFixedWidth(110)
        btn.clicked.connect(lambda _, i=it: self._clicked(i))
        g.addWidget(title, 0, 0, 1, 2)
        g.addWidget(size, 0, 2, Qt.AlignmentFlag.AlignRight)
        g.addWidget(btn, 0, 3, 2, 1)
        g.addWidget(status, 1, 0)
        g.addWidget(bar, 1, 1, 1, 2)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 2)
        self.rows[it.key] = {"item": it, "status": status, "bar": bar, "btn": btn}
        return g

    def _gpu_from_python_env(self, it: models.Item) -> bool:
        return it.kind == "gpu" and not models.installed(it) and gpu.libs_available()

    def refresh(self):
        for key, r in self.rows.items():
            it = r["item"]
            if self.busy == key:
                r["btn"].setText("Cancelar")
                r["btn"].setEnabled(True)
                continue
            r["bar"].hide()
            if self._gpu_from_python_env(it):
                r["status"].setText("Já incluído nesta instalação")
                r["status"].setStyleSheet("color:#2ecc71")
                r["btn"].setText("—")
                r["btn"].setEnabled(False)
            elif models.installed(it):
                r["status"].setText(f"Instalado ({fmt_mb(models.disk_mb(it))} no disco)")
                r["status"].setStyleSheet("color:#2ecc71")
                r["btn"].setText("Remover")
                r["btn"].setEnabled(self.busy is None)
            else:
                r["status"].setText("não baixado")
                r["status"].setStyleSheet("color:#9aa0a6")
                r["btn"].setText("Baixar")
                r["btn"].setEnabled(self.busy is None)

    def _clicked(self, it: models.Item):
        if self.busy == it.key:
            self.cancel.set()
            self.rows[it.key]["status"].setText("cancelando…")
            return
        if models.installed(it):
            if QMessageBox.question(self, "Remover", f"Remover \"{it.title}\" do computador?\n"
                                    "Dá pra baixar de novo depois.") == QMessageBox.StandardButton.Yes:
                models.remove(it)
                self.refresh()
                self.changed.emit()
            return
        self.busy = it.key
        self.cancel = threading.Event()
        r = self.rows[it.key]
        r["bar"].setRange(0, 0)
        r["bar"].show()
        r["status"].setText("conectando…")
        r["status"].setStyleSheet("")
        self.refresh()

        def work():
            try:
                models.install(it, lambda d, t, m: self.sig.progress.emit(it.key, d, t, m),
                               self.cancel)
                self.sig.finished.emit(it.key, "")
            except models.Cancelled:
                self.sig.finished.emit(it.key, "cancelado")
            except Exception as e:
                self.sig.finished.emit(it.key, str(e) or e.__class__.__name__)

        threading.Thread(target=work, daemon=True).start()

    def _on_progress(self, key: str, done: int, total: int, msg: str):
        r = self.rows[key]
        if total > 0:
            r["bar"].setRange(0, 1000)
            r["bar"].setValue(int(1000 * done / total))
            r["status"].setText(f"{msg} · {done / 1e6:.0f} de {total / 1e6:.0f} MB")
        else:
            r["bar"].setRange(0, 0)
            r["status"].setText(msg)

    def _on_finished(self, key: str, error: str):
        self.busy = None
        self.refresh()
        r = self.rows[key]
        if error == "cancelado":
            r["status"].setText("download cancelado")
        elif error:
            r["status"].setText("erro — veja a mensagem")
            r["status"].setStyleSheet("color:#e74c3c")
            QMessageBox.warning(self, "Erro ao baixar",
                                f"Não deu para baixar \"{r['item'].title}\".\n\n{error}\n\n"
                                "Confira a internet e tente de novo.")
        else:
            self.changed.emit()
            if r["item"].kind == "gpu":
                self.gpu_installed.emit()

    def closeEvent(self, e):
        if self.busy and QMessageBox.question(
                self, "Download em andamento", "Cancelar o download e fechar?"
        ) != QMessageBox.StandardButton.Yes:
            e.ignore()
            return
        self.cancel.set()
        e.accept()
