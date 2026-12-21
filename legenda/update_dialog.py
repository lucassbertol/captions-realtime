"""'Procurar atualizações': check GitHub, show what is new, download and install."""
import threading

from PyQt5.QtCore import QObject, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (QDialog, QHBoxLayout, QLabel, QProgressBar, QPushButton,
                             QStackedWidget, QTextBrowser, QVBoxLayout, QWidget)

from . import __version__, models, update
from .needs import fmt_mb


class _Signals(QObject):
    checked = pyqtSignal(object, str)      # Release or None, error
    progress = pyqtSignal(int, int, str)
    downloaded = pyqtSignal(object, str)   # Path or None, error ("cancelado")


def _thread(fn):
    threading.Thread(target=fn, daemon=True).start()


def _error_text(e: BaseException) -> str:
    if isinstance(e, PermissionError):
        return ("Sem permissão para trocar o arquivo do programa nesta pasta. "
                "Baixe a versão nova pela página da release.")
    if isinstance(e, OSError) and not str(e).startswith(("O ", "Esta ", "Instalado")):
        return "Não foi possível falar com o GitHub. Verifique a internet e tente de novo."
    return str(e)


class UpdateDialog(QDialog):
    ready = pyqtSignal(object)  # Path of the downloaded update: the window installs it

    def __init__(self, parent=None, check=None, download=None, run=None, how="auto"):
        super().__init__(parent)
        self.setWindowTitle("Atualizações — Legenda ao vivo")
        self.setMinimumWidth(480)
        self.check = check or update.check
        self.download = download or update.download
        self.run = run or _thread
        self.how = update.kind() if how == "auto" else how
        self.rel = None
        self.cancel = threading.Event()
        self.sig = _Signals()
        self.sig.checked.connect(self._on_checked)
        self.sig.progress.connect(self._on_progress)
        self.sig.downloaded.connect(self._on_downloaded)

        self.pages = QStackedWidget()
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.addWidget(self.pages)
        self._build_message()
        self._build_new()
        self._build_progress()
        self.start_check()

    # ---------- pages ----------
    def _title(self, text: str = "") -> QLabel:
        t = QLabel(text)
        t.setObjectName("title")
        t.setWordWrap(True)
        return t

    def _buttons(self, v: QVBoxLayout, *buttons) -> None:
        b = QHBoxLayout()
        b.addStretch(1)
        for x in buttons:
            b.addWidget(x)
        v.addLayout(b)

    def _build_message(self):
        """Used for 'checking', 'up to date' and errors."""
        self.msg_page = QWidget()
        v = QVBoxLayout(self.msg_page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        self.msg_title = self._title()
        self.msg_text = QLabel()
        self.msg_text.setWordWrap(True)
        self.msg_text.setObjectName("muted")
        v.addWidget(self.msg_title)
        v.addWidget(self.msg_text)
        v.addStretch(1)
        self.retry = QPushButton("Tentar de novo")
        self.retry.clicked.connect(self._retry)
        self.close_btn = QPushButton("Fechar")
        self.close_btn.clicked.connect(self.reject)
        self._buttons(v, self.retry, self.close_btn)
        self.pages.addWidget(self.msg_page)

    def _build_new(self):
        self.new_page = QWidget()
        v = QVBoxLayout(self.new_page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        self.new_title = self._title()
        self.new_text = QLabel()
        self.new_text.setWordWrap(True)
        self.new_text.setObjectName("muted")
        self.notes = QTextBrowser()
        self.notes.setOpenExternalLinks(True)
        self.notes.setMinimumHeight(180)
        v.addWidget(self.new_title)
        v.addWidget(self.new_text)
        v.addWidget(self.notes, 1)
        self.later = QPushButton("Agora não")
        self.later.clicked.connect(self.reject)
        self.go = QPushButton()
        self.go.setObjectName("primary")
        self.go.setDefault(True)
        self.go.clicked.connect(self._go)
        self._buttons(v, self.later, self.go)
        self.pages.addWidget(self.new_page)

    def _build_progress(self):
        self.progress_page = QWidget()
        v = QVBoxLayout(self.progress_page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        v.addWidget(self._title("Baixando a atualização"))
        self.prog_lbl = QLabel()
        self.prog_lbl.setObjectName("muted")
        v.addWidget(self.prog_lbl)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(8)
        v.addWidget(self.bar)
        v.addStretch(1)
        self.stop = QPushButton("Cancelar")
        self.stop.clicked.connect(self.cancel.set)
        self._buttons(v, self.stop)
        self.pages.addWidget(self.progress_page)

    def _message(self, title: str, text: str, retry: bool):
        self.msg_title.setText(title)
        self.msg_text.setText(text)
        self.retry.setVisible(retry)
        self.close_btn.setVisible(True)
        self.close_btn.setText("Fechar")
        self.pages.setCurrentWidget(self.msg_page)

    # ---------- check ----------
    def start_check(self):
        self._message("Procurando atualizações…", f"Você está na versão {__version__}.", False)
        self.close_btn.setText("Cancelar")

        def work():
            try:
                self.sig.checked.emit(self.check(), "")
            except Exception as e:  # noqa: BLE001 (any failure is shown to the user)
                self.sig.checked.emit(None, _error_text(e))
        self.run(work)

    def _retry(self):
        if self.rel and self.rel.asset_url and self.how:
            self._go()
        else:
            self.start_check()

    def _on_checked(self, rel, error: str):
        if error:
            self._message("Não deu para procurar", error, True)
            return
        if rel is None:
            self._message("Você já tem a versão mais nova",
                          f"Versão {__version__}. Nada para atualizar.", False)
            return
        self.rel = rel
        self.new_title.setText(f"Versão {rel.version} disponível")
        self.notes.setMarkdown(rel.notes or "Sem notas para esta versão.")
        if self.how and rel.asset_url:
            size = fmt_mb(max(1, round(rel.size / 1_000_000))) if rel.size else ""
            how = ("O instalador fecha o app, troca os arquivos e abre de novo. "
                   if self.how == "exe" else "O app reinicia já na versão nova. ")
            self.new_text.setText(
                f"Você tem a {__version__}. " + (f"Download de {size}. " if size else "")
                + how + "Seus ajustes e modelos continuam.")
            self.go.setText("Atualizar agora")
        else:
            self.new_text.setText(
                f"Você tem a {__version__}. "
                + ("Este app foi iniciado a partir do código: atualize com git pull."
                   if not self.how else "Esta release não tem arquivo para o seu sistema.")
                + " A página da release tem os downloads.")
            self.go.setText("Abrir página")
        self.pages.setCurrentWidget(self.new_page)

    # ---------- download ----------
    def _go(self):
        rel = self.rel
        if not (self.how and rel.asset_url):
            QDesktopServices.openUrl(QUrl(rel.page))
            self.accept()
            return
        self.cancel.clear()
        self.bar.setValue(0)
        self.prog_lbl.setText("Começando…")
        self.pages.setCurrentWidget(self.progress_page)

        def work():
            try:
                path = self.download(rel, self.sig.progress.emit, self.cancel)
                self.sig.downloaded.emit(path, "")
            except models.Cancelled:
                self.sig.downloaded.emit(None, "cancelado")
            except Exception as e:  # noqa: BLE001
                self.sig.downloaded.emit(None, _error_text(e))
        self.run(work)

    def _on_progress(self, done: int, total: int, msg: str):
        if total:
            self.bar.setValue(min(1000, done * 1000 // total))
            self.prog_lbl.setText(f"{msg}: {done / 1e6:.0f} de {total / 1e6:.0f} MB")
        else:
            self.prog_lbl.setText(f"{msg}: {done / 1e6:.0f} MB")

    def _on_downloaded(self, path, error: str):
        if error == "cancelado":
            self.pages.setCurrentWidget(self.new_page)
            return
        if error:
            self._message("A atualização falhou", error, True)
            self.retry.setText("Tentar de novo")
            return
        self.ready.emit(path)
        self.accept()

    def reject(self):
        self.cancel.set()  # stops a download that is still going
        super().reject()
