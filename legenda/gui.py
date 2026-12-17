"""Control window: start/stop, audio source, subtitle look, history."""
import sys

from PyQt5.QtCore import QRectF, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPen, QPixmap
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QFormLayout,
                             QGroupBox, QHBoxLayout, QLabel, QMenu, QMessageBox, QPlainTextEdit,
                             QProgressBar, QPushButton, QSlider, QSpinBox, QSystemTrayIcon,
                             QToolButton, QVBoxLayout, QWidget)

from . import config, gpu, models
from .engine import Engine
from .overlay import Overlay

DEVICES = [("auto", "Automático (GPU se houver)"), ("cuda", "GPU (NVIDIA)"), ("cpu", "CPU")]
STATE_COLORS = {"stopped": "#8a8f98", "loading": "#e0a500", "listening": "#2ecc71",
                "error": "#e74c3c"}
SAMPLE = ("Esta é uma legenda de exemplo para você ajustar o tamanho e a posição.",
          "This is a sample subtitle so you can adjust the size and position.")


def icon_pixmap(color: str = "#2ecc71", size: int = 64) -> QPixmap:
    k = size / 64
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QColor("#1e1f24"))
    pen = QPen(QColor(color))
    pen.setWidthF(2.5 * k)
    p.setPen(pen)
    p.drawRoundedRect(QRectF(4 * k, 12 * k, 56 * k, 40 * k), 8 * k, 8 * k)
    f = QFont("Sans")
    f.setPixelSize(int(22 * k))
    f.setBold(True)
    p.setFont(f)
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, "CC")
    p.end()
    return pm


def make_icon(color: str = "#2ecc71") -> QIcon:
    return QIcon(icon_pixmap(color))


def dark_palette(app: QApplication):
    app.setStyle("Fusion")
    pal = QPalette()
    base, alt, text = QColor("#1e1f24"), QColor("#2a2c33"), QColor("#e8e8ea")
    for role, c in [(QPalette.ColorRole.Window, base), (QPalette.ColorRole.Base, QColor("#16171b")),
                    (QPalette.ColorRole.AlternateBase, alt), (QPalette.ColorRole.Button, alt),
                    (QPalette.ColorRole.Text, text), (QPalette.ColorRole.WindowText, text),
                    (QPalette.ColorRole.ButtonText, text), (QPalette.ColorRole.ToolTipBase, alt),
                    (QPalette.ColorRole.ToolTipText, text),
                    (QPalette.ColorRole.Highlight, QColor("#2e86de")),
                    (QPalette.ColorRole.HighlightedText, QColor("white"))]:
        pal.setColor(role, c)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#666"))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#666"))
    app.setPalette(pal)


def slider(lo: int, hi: int, value: int) -> QSlider:
    s = QSlider(Qt.Orientation.Horizontal)
    s.setRange(lo, hi)
    s.setValue(value)
    return s


class MainWindow(QWidget):
    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.cfg = config.load()
        self.engine = Engine()
        self.overlay = Overlay(self.cfg["font_size"], self.cfg["show_en"],
                               self.cfg["margin"], bg_alpha=self.cfg["bg_alpha"],
                               max_words=self.cfg["max_words"], two_lines=self.cfg["two_lines"])
        from .hotkey import DEFAULT as HOTKEY, Hotkey
        self.hotkey = Hotkey()
        self.hotkey.pressed.connect(self.overlay.toggle_hidden)
        self.hotkey_text = (f"{HOTKEY} esconde/mostra a legenda" if self.hotkey.ok
                            else self.hotkey.error)
        self.quitting = False
        self.tray_hint_shown = False

        self.setWindowTitle("Legenda ao vivo")
        self.setWindowIcon(make_icon())
        self.setMinimumWidth(520)
        self._build()
        self._wire()
        self._make_tray()
        self._set_state("stopped", "Parado — aperte Iniciar e dê play no vídeo")

    # ---------- layout ----------
    def _build(self):
        root = QVBoxLayout(self)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        title = QLabel("Legenda ao vivo")
        title.setFont(QFont("Sans", 16, QFont.Weight.Bold))
        sub = QLabel("Inglês → Português (BR) · grátis e offline")
        sub.setStyleSheet("color:#9aa0a6")
        head = QVBoxLayout()
        head.setSpacing(0)
        head.addWidget(title)
        head.addWidget(sub)
        root.addLayout(head)

        self.btn = QPushButton("▶  Iniciar legendas")
        self.btn.setMinimumHeight(48)
        self.btn.setFont(QFont("Sans", 12, QFont.Weight.Bold))
        root.addWidget(self.btn)

        st = QHBoxLayout()
        self.dot = QLabel("●")
        self.status = QLabel()
        self.status.setWordWrap(True)
        st.addWidget(self.dot)
        st.addWidget(self.status, 1)
        root.addLayout(st)

        # audio
        g_audio = QGroupBox("Áudio")
        fa = QFormLayout(g_audio)
        row = QHBoxLayout()
        self.source = QComboBox()
        self.refresh = QToolButton()
        self.refresh.setText("⟳")
        self.refresh.setToolTip("Atualizar lista de saídas de som")
        row.addWidget(self.source, 1)
        row.addWidget(self.refresh)
        fa.addRow("Ouvir de:", row)
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(10)
        fa.addRow("Nível:", self.meter)
        self.sens = slider(10, 90, round(100 - self.cfg["vad_threshold"] * 100))
        self.sens.setToolTip("O detector de voz separa fala de música e barulho. Diminua se "
                             "aparecerem legendas falsas; aumente se falas baixas forem ignoradas.")
        fa.addRow("Sensibilidade:", self.sens)
        root.addWidget(g_audio)

        # look
        g_look = QGroupBox("Legenda na tela")
        fl = QFormLayout(g_look)
        self.font_size = slider(16, 72, self.cfg["font_size"])
        self.font_lbl = QLabel()
        r1 = QHBoxLayout(); r1.addWidget(self.font_size, 1); r1.addWidget(self.font_lbl)
        fl.addRow("Tamanho:", r1)
        self.margin = slider(0, 600, self.cfg["margin"])
        self.margin_lbl = QLabel()
        r2 = QHBoxLayout(); r2.addWidget(self.margin, 1); r2.addWidget(self.margin_lbl)
        fl.addRow("Altura:", r2)
        self.bg = slider(0, 255, self.cfg["bg_alpha"])
        self.bg_lbl = QLabel()
        r3 = QHBoxLayout(); r3.addWidget(self.bg, 1); r3.addWidget(self.bg_lbl)
        fl.addRow("Fundo:", r3)
        r4 = QHBoxLayout()
        self.max_words = QSpinBox()
        self.max_words.setRange(0, 40)
        self.max_words.setValue(self.cfg["max_words"])
        self.max_words.setSpecialValueText("sem limite")
        self.max_words.setSuffix(" palavras")
        self.max_words.setToolTip("Quando a legenda passa desse número de palavras, "
                                  "ela é apagada e começa uma nova.")
        fl.addRow("Máx. na tela:", self.max_words)
        self.show_en = QCheckBox("Mostrar o inglês também")
        self.show_en.setChecked(self.cfg["show_en"])
        self.preview = QPushButton("Ver exemplo")
        r4.addWidget(self.show_en, 1)
        r4.addWidget(self.preview)
        fl.addRow(r4)
        self.two_lines = QCheckBox("Mostrar a frase anterior em cima (mais apagada)")
        self.two_lines.setChecked(self.cfg["two_lines"])
        fl.addRow(self.two_lines)
        hk = QLabel("⌨  " + self.hotkey_text)
        hk.setStyleSheet("color:#9aa0a6")
        fl.addRow(hk)
        root.addWidget(g_look)

        # advanced
        g_adv = QGroupBox("Reconhecimento de voz")
        fv = QFormLayout(g_adv)
        self.model = QComboBox()
        self.manage = QPushButton("Modelos…")
        self.manage.setToolTip("Baixar ou remover modelos de voz, o tradutor e a aceleração por GPU")
        rm = QHBoxLayout(); rm.addWidget(self.model, 1); rm.addWidget(self.manage)
        fv.addRow("Modelo:", rm)
        self.gpu_hint = QLabel("Placa NVIDIA encontrada: baixe a \"Aceleração por placa NVIDIA\" "
                               "em Modelos para ficar bem mais rápido.")
        self.gpu_hint.setWordWrap(True)
        self.gpu_hint.setStyleSheet("color:#e0a500")
        fv.addRow(self.gpu_hint)
        self._fill_models()
        self.device = QComboBox()
        for d, label in DEVICES:
            self.device.addItem(label, d)
        self.device.setCurrentIndex(max(0, self.device.findData(self.cfg["device"])))
        fv.addRow("Processar na:", self.device)
        self.stable = QCheckBox("Legenda mais estável (treme menos, +0,5 s de atraso)")
        self.stable.setChecked(self.cfg["stable"])
        fv.addRow(self.stable)
        self.timing = QLabel("—")
        self.timing.setStyleSheet("color:#9aa0a6")
        fv.addRow("Tempo:", self.timing)
        root.addWidget(g_adv)

        # history
        g_hist = QGroupBox("Histórico")
        vh = QVBoxLayout(g_hist)
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setMinimumHeight(140)
        self.history.setMaximumBlockCount(2000)
        vh.addWidget(self.history)
        hb = QHBoxLayout()
        hb.addStretch(1)
        self.copy = QPushButton("Copiar")
        self.clear = QPushButton("Limpar")
        hb.addWidget(self.copy)
        hb.addWidget(self.clear)
        vh.addLayout(hb)
        root.addWidget(g_hist, 1)

        self._fill_sources()
        self._update_labels()

    def _fill_sources(self):
        from .audio import describe_monitors
        cur = self.source.currentData() if self.source.count() else self.cfg["source"]
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem("Saída de som atual (padrão)", "")
        try:
            for name, desc in describe_monitors():
                self.source.addItem(desc, name)
        except OSError:
            pass
        i = self.source.findData(cur)
        self.source.setCurrentIndex(i if i >= 0 else 0)
        self.source.blockSignals(False)

    def _make_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(make_icon("#8a8f98"), self)
        self.tray.setToolTip("Legenda ao vivo")
        m = QMenu()
        self.tray_toggle = m.addAction("Iniciar legendas", self.toggle)
        m.addAction("Mostrar janela", self.show_window)
        m.addSeparator()
        m.addAction("Sair", self.quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self.show_window() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    # ---------- behaviour ----------
    def _wire(self):
        self.btn.clicked.connect(self.toggle)
        self.refresh.clicked.connect(self._fill_sources)
        self.manage.clicked.connect(lambda: self.open_models())
        for s in (self.font_size, self.margin, self.bg):
            s.valueChanged.connect(self._style_changed)
        self.show_en.toggled.connect(self._style_changed)
        self.max_words.valueChanged.connect(self._style_changed)
        self.two_lines.toggled.connect(self._style_changed)
        self.stable.toggled.connect(self._save)
        self.preview.clicked.connect(
            lambda: self.overlay.show_text(*SAMPLE, hide_after_ms=5000))
        self.copy.clicked.connect(
            lambda: QApplication.clipboard().setText(self.history.toPlainText()))
        self.clear.clicked.connect(self.history.clear)
        for w in (self.source, self.model, self.device):
            w.currentIndexChanged.connect(self._save)
        self.sens.valueChanged.connect(self._save)

        self.engine.status.connect(self._set_state)
        self.engine.text.connect(self._on_text)
        self.engine.level.connect(self._on_level)
        self.engine.timing.connect(
            lambda a, t: self.timing.setText(f"reconhecimento {a} ms · tradução {t} ms"))

    def _update_labels(self):
        self.font_lbl.setText(f"{self.font_size.value()} pt")
        self.margin_lbl.setText(f"{self.margin.value()} px")
        self.bg_lbl.setText(f"{round(self.bg.value() / 2.55)}%")

    def _style_changed(self):
        self._update_labels()
        self.overlay.set_style(self.font_size.value(), self.show_en.isChecked(),
                               self.margin.value(), self.bg.value(), self.max_words.value(),
                               self.two_lines.isChecked())
        if not self.overlay.pt:
            self.overlay.show_text(*SAMPLE, hide_after_ms=2500)
        self._save()

    def _save(self):
        self.cfg.update(
            source=self.source.currentData() or "", model=self.model.currentData(),
            device=self.device.currentData(), font_size=self.font_size.value(),
            margin=self.margin.value(), bg_alpha=self.bg.value(),
            show_en=self.show_en.isChecked(), vad_threshold=round(1 - self.sens.value() / 100, 2),
            max_words=self.max_words.value(), two_lines=self.two_lines.isChecked(),
            stable=self.stable.isChecked())
        try:
            config.save(self.cfg)
        except OSError:
            pass

    def _fill_models(self):
        cur = self.model.currentData() or self.cfg["model"]
        self.model.blockSignals(True)
        self.model.clear()
        for it in models.SPEECH:
            if models.installed(it):
                self.model.addItem(f"{it.title} — {it.note}", it.key)
        if not self.model.count():
            self.model.addItem("nenhum modelo baixado — clique em Modelos…", "")
        i = self.model.findData(cur)
        self.model.setCurrentIndex(i if i >= 0 else 0)
        self.model.blockSignals(False)
        self.gpu_hint.setVisible(models.has_nvidia_gpu() and not gpu.libs_available())

    def missing_hint(self) -> str:
        """What still has to be downloaded before captions can start ("" = nothing)."""
        need = []
        if not models.installed(models.TRANSLATOR):
            need.append("o Tradutor")
        if not any(models.installed(it) for it in models.SPEECH):
            need.append("um modelo de reconhecimento de voz (recomendado: small.en)")
        if not need:
            return ""
        return "Para começar, baixe " + " e ".join(need) + "."

    def open_models(self, hint: str = ""):
        from .model_dialog import ModelDialog

        if self.engine.running:
            self.engine.stop()
        dlg = ModelDialog(self, hint)
        dlg.changed.connect(self._fill_models)
        dlg.gpu_installed.connect(self._offer_restart)
        dlg.exec()
        self._fill_models()
        self._save()

    def _offer_restart(self):
        if QMessageBox.question(
                self, "Aceleração por GPU instalada",
                "Para usar a placa de vídeo o app precisa reiniciar. Reiniciar agora?"
        ) == QMessageBox.StandardButton.Yes:
            self.restart()

    def restart(self):
        import os
        import subprocess

        self.quitting = True
        self.engine.stop()
        self.engine.wait()
        self._save()
        if getattr(self, "server", None):
            self.server.close()
        appimage = os.environ.get("APPIMAGE")
        flags = ["-I"] if sys.flags.isolated else []
        cmd = [appimage] if appimage else [sys.executable, *flags, "-m", "legenda"]
        env = {k: v for k, v in os.environ.items() if k != "LEGENDA_REEXEC"}
        subprocess.Popen(cmd, env=env, start_new_session=True)
        self.app.quit()

    def toggle(self):
        if self.engine.running:
            self.engine.stop()
            self.btn.setEnabled(False)
            self.btn.setText("Parando…")
        else:
            self._save()
            hint = self.missing_hint()
            if hint or not self.cfg["model"]:
                self.open_models(hint or "Escolha um modelo de voz.")
                return
            self.engine.start(self.cfg["source"] or None, self.cfg["model"],
                              self.cfg["device"], self.cfg["vad_threshold"], self.cfg["stable"])

    def _set_state(self, state: str, msg: str):
        color = STATE_COLORS.get(state, "#8a8f98")
        self.dot.setStyleSheet(f"color:{color}; font-size:16px")
        self.status.setText(msg)
        running = state in ("loading", "listening")
        self.btn.setEnabled(True)
        self.btn.setText("■  Parar legendas" if running else "▶  Iniciar legendas")
        self.btn.setStyleSheet(
            "QPushButton{background:%s;color:white;border-radius:8px}"
            "QPushButton:disabled{background:#444}" % ("#c0392b" if running else "#2e86de"))
        for w in (self.source, self.model, self.device, self.refresh, self.sens, self.stable,
                  self.manage):
            w.setEnabled(not running)
        if not running:
            self.timing.setText("—")
            self.overlay.clear()
        if self.tray:
            self.tray.setIcon(make_icon(color))
            self.tray_toggle.setText("Parar legendas" if running else "Iniciar legendas")

    def _on_level(self, v: float, voice: bool):
        self.meter.setValue(int(v * 100))
        if voice == getattr(self, "_voice", None):
            return
        self._voice = voice
        # green while the detector hears speech, blue for other sounds
        self.meter.setStyleSheet("QProgressBar::chunk{background:%s}"
                                 % ("#2ecc71" if voice else "#2e86de"))

    def _on_text(self, kind: str, pt: str, en: str):
        self.overlay.show_text(pt, en, kind=kind)
        if kind == "final":
            self.history.appendPlainText(f"{pt}\n    ↳ {en}\n")

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def quit(self):
        self.quitting = True
        self.engine.stop()
        self.engine.wait()
        self._save()
        self.app.quit()

    def closeEvent(self, e):
        # while subtitles are running, closing hides to the tray instead of quitting
        if not self.quitting and self.engine.running and self.tray:
            e.ignore()
            self.hide()
            if not self.tray_hint_shown:
                self.tray.showMessage("Legenda ao vivo",
                                      "Continua rodando aqui. Clique no ícone para abrir.",
                                      make_icon(), 4000)
                self.tray_hint_shown = True
            return
        e.accept()
        self.quit()


INSTANCE = "legenda-ao-vivo"


def already_running() -> bool:
    """If another copy is open, ask it to show its window and return True."""
    s = QLocalSocket()
    s.connectToServer(INSTANCE)
    if s.waitForConnected(300):
        s.write(b"show")
        s.waitForBytesWritten(300)
        s.disconnectFromServer()
        return True
    return False


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Legenda ao vivo")
    app.setDesktopFileName("legenda-ao-vivo")
    if already_running():
        return
    app.setQuitOnLastWindowClosed(False)
    dark_palette(app)
    w = MainWindow(app)
    w.show()
    QLocalServer.removeServer(INSTANCE)  # leftover from a crash
    server = QLocalServer()
    server.listen(INSTANCE)
    server.newConnection.connect(lambda: (server.nextPendingConnection(), w.show_window()))
    w.server = server
    if w.missing_hint():  # first run: guide the user to download what is needed
        QTimer.singleShot(400, lambda: w.open_models(w.missing_hint()))
    import signal
    signal.signal(signal.SIGINT, lambda *_: w.quit())
    tick = QTimer()
    tick.start(200)
    tick.timeout.connect(lambda: None)  # lets Python see Ctrl+C
    sys.exit(app.exec())
