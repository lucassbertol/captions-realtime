"""Control window: start/stop, mode (audio or screen subtitles), look, history."""
import sys

from PyQt5.QtCore import QRectF, QSize, Qt, QTimer
from PyQt5.QtGui import QColor, QCursor, QFont, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QDialog, QFrame,
                             QHBoxLayout, QLabel, QMenu, QMessageBox, QPlainTextEdit,
                             QProgressBar, QPushButton, QRadioButton, QScrollArea, QSlider,
                             QSpinBox, QSystemTrayIcon, QToolButton, QVBoxLayout, QWidget)

from . import __version__, config, gpu, icons, langs, models, needs, theme, update, winsize
from .engine import Engine
from .install_dialog import InstallDialog
from .ocr_engine import OcrEngine
from .overlay import Overlay

DEVICES = [("auto", "Automático (GPU se houver)"), ("cuda", "GPU (NVIDIA)"), ("cpu", "CPU")]
STATE_COLORS = {"stopped": "#8a8f98", "loading": "#e0a500", "listening": theme.OK,
                "error": theme.DANGER}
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


def dot_pixmap(color: str, dpr: float = 1.0, size: int = 10) -> QPixmap:
    """Status dot, drawn (not a text character)."""
    pm = QPixmap(round(size * dpr), round(size * dpr))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(QRectF(0, 0, pm.width(), pm.height()))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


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
        self.ocr = OcrEngine()
        self.can_cover = True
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
        self._auto_h = None      # height the app chose (None = the user's: saved or resized)

        self.setWindowTitle("Legenda ao vivo")
        self.setWindowIcon(make_icon())
        self._build()
        self._wire()
        self._make_tray()
        self._set_state("stopped", "Parado — aperte o botão acima e dê play no vídeo")

    # ---------- layout ----------
    MAIN_W = 440      # main column (logical px; fonts in pt follow the system scale)
    PANEL_W = 430     # settings panel

    def _card(self, title: str = "", icon_name: str = "") -> tuple:
        card = QFrame()
        card.setObjectName("card")
        v = QVBoxLayout(card)
        v.setContentsMargins(14, 12, 14, 14)
        v.setSpacing(10)
        if title:
            head = QHBoxLayout()
            head.setSpacing(8)
            if icon_name:
                ic = QLabel()
                ic.setPixmap(icons.pixmap(icon_name, theme.MUTED, 16, self.devicePixelRatioF()))
                head.addWidget(ic)
            t = QLabel(title)
            t.setObjectName("cardTitle")
            head.addWidget(t)
            head.addStretch(1)
            v.addLayout(head)
        return card, v

    def _row(self, label: str, *widgets, stretch_first: bool = True) -> QWidget:
        """A labelled line inside a card (a widget, so it can be hidden whole)."""
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        if label:
            lbl = QLabel(label)
            lbl.setMinimumWidth(96)
            h.addWidget(lbl)
        for i, x in enumerate(widgets):
            h.addWidget(x, 1 if (i == 0 and stretch_first) else 0)
        return w

    def _button(self, text: str, icon_name: str = "", flat: bool = False) -> QPushButton:
        b = QPushButton(("  " + text) if icon_name and text else text)
        if icon_name:
            b.setIcon(icons.icon(icon_name, theme.TEXT, 18))
        if flat:
            b.setObjectName("flat")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def _build(self):
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---------------- main page ----------------
        self.page = QWidget()
        self.page.setObjectName("page")
        root = QVBoxLayout(self.page)
        root.setSpacing(12)
        root.setContentsMargins(18, 16, 18, 16)

        head = QHBoxLayout()
        head.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(icon_pixmap(theme.ACCENT, 40))
        head.addWidget(logo)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        title = QLabel("Legenda ao vivo")
        title.setObjectName("title")
        self.sub = QLabel()
        self.sub.setObjectName("muted")
        titles.addWidget(title)
        titles.addWidget(self.sub)
        head.addLayout(titles, 1)
        self.gear = QToolButton()
        self.gear.setObjectName("flat")
        self.gear.setIcon(icons.icon("gear", theme.TEXT, 22))
        self.gear.setIconSize(QSize(22, 22))
        self.gear.setToolTip("Ajustes")
        self.gear.setCheckable(True)
        self.gear.setCursor(Qt.CursorShape.PointingHandCursor)
        head.addWidget(self.gear)
        root.addLayout(head)

        # mode: segmented buttons (the hidden radios keep the old API)
        self.mode_audio = QRadioButton("Ouvir o áudio", self)
        self.mode_screen = QRadioButton("Ler legenda da tela", self)
        self.mode_audio.hide()
        self.mode_screen.hide()
        (self.mode_screen if self.cfg["mode"] == "screen" else self.mode_audio).setChecked(True)
        seg = QHBoxLayout()
        seg.setSpacing(0)
        self.seg_audio = self._button("Ouvir o áudio", "speaker")
        self.seg_screen = self._button("Ler legenda da tela", "screen")
        self.seg_audio.setToolTip("Reconhece a fala do vídeo e traduz.")
        self.seg_screen.setToolTip("Lê a legenda que já vem gravada na imagem do vídeo e traduz.")
        self.seg_group = QButtonGroup(self)
        for b, pos in ((self.seg_audio, "first"), (self.seg_screen, "last")):
            b.setObjectName("seg")
            b.setProperty(pos, True)
            b.setCheckable(True)
            self.seg_group.addButton(b)
            seg.addWidget(b, 1)
        root.addLayout(seg)

        # screen mode card
        self.g_screen, fs = self._card("Legenda do vídeo", "screen")
        self.ocr_src = QComboBox()
        self.ocr_tgt = QComboBox()
        fs.addWidget(self._row("Legenda em", self.ocr_src))
        fs.addWidget(self._row("Traduzir para", self.ocr_tgt))
        self.pick_area = self._button("Marcar área", "area")
        self.pick_area.setToolTip("Arraste um retângulo em volta de onde a legenda aparece")
        self.area_lbl = QLabel()
        self.area_lbl.setObjectName("muted")
        fs.addWidget(self._row("", self.pick_area, self.area_lbl, stretch_first=False))
        self.cover = QCheckBox("Cobrir a legenda original")
        self.cover.setChecked(self.cfg["ocr_cover"])
        fs.addWidget(self.cover)
        root.addWidget(self.g_screen)

        # audio mode card
        self.g_audio, fa = self._card("Som do computador", "speaker")
        self.audio_src = QComboBox()
        self.audio_tgt = QComboBox()
        fa.addWidget(self._row("Fala em", self.audio_src))
        fa.addWidget(self._row("Traduzir para", self.audio_tgt))
        self._fill_langs()
        self.source = QComboBox()
        self.refresh = QToolButton()
        self.refresh.setIcon(icons.icon("refresh", theme.TEXT, 18))
        self.refresh.setToolTip("Atualizar lista de saídas de som")
        fa.addWidget(self._row("Ouvir de", self.source, self.refresh))
        self.meter = QProgressBar()
        self.meter.setRange(0, 100)
        self.meter.setTextVisible(False)
        self.meter.setFixedHeight(6)
        self.meter.setToolTip("Verde quando detecta voz, azul para outros sons")
        fa.addWidget(self.meter)
        root.addWidget(self.g_audio)

        # what is still missing for the current choice
        ready = QHBoxLayout()
        ready.setSpacing(8)
        self.ready_icon = QLabel()
        self.ready_lbl = QLabel()
        self.ready_lbl.setWordWrap(True)
        self.ready_lbl.setObjectName("muted")
        ready.addWidget(self.ready_icon, 0, Qt.AlignmentFlag.AlignTop)
        ready.addWidget(self.ready_lbl, 1)
        root.addLayout(ready)

        self.btn = QPushButton("Iniciar legendas")
        self.btn.setObjectName("primary")
        self.btn.setIconSize(QSize(18, 18))
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        root.addWidget(self.btn)

        st = QHBoxLayout()
        st.setSpacing(8)
        self.dot = QLabel()
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setObjectName("muted")
        st.addWidget(self.dot, 0, Qt.AlignmentFlag.AlignTop)
        st.addWidget(self.status, 1)
        root.addLayout(st)

        # history (collapsed)
        self.hist_btn = self._button("Histórico", "chevron-down", flat=True)
        self.hist_btn.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        hb_row = QHBoxLayout()
        hb_row.addWidget(self.hist_btn)
        hb_row.addStretch(1)
        root.addLayout(hb_row)
        self.hist_box = QWidget()
        vh = QVBoxLayout(self.hist_box)
        vh.setContentsMargins(0, 0, 0, 0)
        self.history = QPlainTextEdit()
        self.history.setReadOnly(True)
        self.history.setMinimumHeight(120)
        self.history.setMaximumBlockCount(2000)
        vh.addWidget(self.history, 1)
        hb = QHBoxLayout()
        hb.addStretch(1)
        self.copy = self._button("Copiar", "copy")
        self.clear = self._button("Limpar", "trash")
        hb.addWidget(self.copy)
        hb.addWidget(self.clear)
        vh.addLayout(hb)
        self.hist_box.hide()
        root.addWidget(self.hist_box, 1)
        self.spacer = QWidget()
        root.addWidget(self.spacer, 1)

        self.main_scroll = self._scroll(self.page)
        self.main_scroll.setMinimumWidth(self.MAIN_W)
        outer.addWidget(self.main_scroll, 1)

        # ---------------- settings panel ----------------
        panel = QWidget()
        panel.setObjectName("page")
        sp = QVBoxLayout(panel)
        sp.setContentsMargins(6, 16, 18, 16)
        sp.setSpacing(12)
        shead = QHBoxLayout()
        self.settings_back = QToolButton()
        self.settings_back.setObjectName("flat")
        self.settings_back.setIcon(icons.icon("back", theme.TEXT, 20))
        self.settings_back.setToolTip("Fechar ajustes")
        self.settings_back.setCursor(Qt.CursorShape.PointingHandCursor)
        shead.addWidget(self.settings_back)
        stitle = QLabel("Ajustes")
        stitle.setObjectName("title")
        shead.addWidget(stitle, 1)
        sp.addLayout(shead)

        g_look, fl = self._card("Legenda na tela")
        self.font_size = slider(16, 72, self.cfg["font_size"])
        self.font_lbl = QLabel()
        fl.addWidget(self._row("Tamanho", self.font_size, self.font_lbl))
        self.margin = slider(0, 600, self.cfg["margin"])
        self.margin_lbl = QLabel()
        r_margin = self._row("Altura", self.margin, self.margin_lbl)
        fl.addWidget(r_margin)
        self.bg = slider(0, 255, self.cfg["bg_alpha"])
        self.bg_lbl = QLabel()
        fl.addWidget(self._row("Fundo", self.bg, self.bg_lbl))
        self.max_words = QSpinBox()
        self.max_words.setRange(0, 40)
        self.max_words.setValue(self.cfg["max_words"])
        self.max_words.setSpecialValueText("sem limite")
        self.max_words.setSuffix(" palavras")
        self.max_words.setToolTip("Quando a legenda passa desse número de palavras, "
                                  "ela é apagada e começa uma nova.")
        r_words = self._row("Máx. na tela", self.max_words)
        fl.addWidget(r_words)
        self.show_en = QCheckBox("Mostrar o original também")
        self.show_en.setChecked(self.cfg["show_en"])
        fl.addWidget(self.show_en)
        self.two_lines = QCheckBox("Mostrar a frase anterior em cima")
        self.two_lines.setToolTip("A legenda anterior sobe uma linha, mais apagada")
        self.two_lines.setChecked(self.cfg["two_lines"])
        fl.addWidget(self.two_lines)
        self.audio_only = [r_margin, r_words, self.show_en, self.two_lines]
        self.preview = self._button("Ver exemplo")
        kb = QLabel()
        kb.setPixmap(icons.pixmap("keyboard", theme.MUTED, 16, self.devicePixelRatioF()))
        hk = QLabel(self.hotkey_text)
        hk.setObjectName("muted")
        hk.setWordWrap(True)
        rk = QHBoxLayout()
        rk.addWidget(kb)
        rk.addWidget(hk, 1)
        rk.addWidget(self.preview)
        fl.addLayout(rk)
        sp.addWidget(g_look)

        self.g_adv, fv = self._card("Reconhecimento de voz")
        self.model = QComboBox()
        self.model.setMinimumContentsLength(12)
        self.model.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLength)
        fv.addWidget(self._row("Modelo", self.model))
        self.model_warn = QLabel()
        self.model_warn.setWordWrap(True)
        self.model_warn.setObjectName("warn")
        fv.addWidget(self.model_warn)
        self.model.currentIndexChanged.connect(lambda _: self._update_model_warn())
        self.gpu_hint = QLabel("Placa NVIDIA encontrada: baixe a \"Aceleração por placa NVIDIA\" "
                               "em Ajustes, botão Modelos de voz e tradutor, para ficar bem mais rápido.")
        self.gpu_hint.setWordWrap(True)
        self.gpu_hint.setObjectName("warn")
        fv.addWidget(self.gpu_hint)
        self._fill_models()
        self.device = QComboBox()
        for d, label in DEVICES:
            self.device.addItem(label, d)
        self.device.setCurrentIndex(max(0, self.device.findData(self.cfg["device"])))
        fv.addWidget(self._row("Processar na", self.device))
        self.sens = slider(10, 90, round(100 - self.cfg["vad_threshold"] * 100))
        self.sens.setToolTip("O detector de voz separa fala de música e barulho. Diminua se "
                             "aparecerem legendas falsas; aumente se falas baixas forem ignoradas.")
        fv.addWidget(self._row("Sensibilidade", self.sens))
        self.stable = QCheckBox("Legenda mais estável (+0,5 s de atraso)")
        self.stable.setToolTip("Só mostra palavras confirmadas: treme menos")
        self.stable.setChecked(self.cfg["stable"])
        fv.addWidget(self.stable)
        self.timing = QLabel("—")
        self.timing.setObjectName("muted")
        fv.addWidget(self._row("Tempo", self.timing))
        self.manage = self._button("Modelos de voz e tradutor", "models")
        self.manage.setToolTip("Baixar ou remover modelos de voz, o tradutor e a aceleração por GPU")
        fv.addWidget(self.manage)
        sp.addWidget(self.g_adv)

        self.g_screen_adv, fo = self._card("Leitura de tela")
        self.ocr_timing = QLabel("—")
        self.ocr_timing.setObjectName("muted")
        fo.addWidget(self._row("Tempo", self.ocr_timing))
        self.manage_ocr = self._button("Leitores e tradutores", "models")
        self.manage_ocr.setToolTip("Baixar ou remover leitores de legenda e tradutores")
        fo.addWidget(self.manage_ocr)
        sp.addWidget(self.g_screen_adv)

        g_about, fu = self._card("Sobre")
        ver = QLabel(f"Versão {__version__}")
        ver.setObjectName("muted")
        self.updates = self._button("Procurar atualizações", "refresh")
        self.updates.setToolTip("Vê no GitHub se saiu uma versão nova e instala")
        fu.addWidget(self._row("", ver, self.updates))
        sp.addWidget(g_about)
        sp.addStretch(1)

        self.settings = self._scroll(panel)
        self.settings.setFixedWidth(self.PANEL_W)
        self.settings.hide()
        outer.addWidget(self.settings)

        self._fill_sources()
        self._update_labels()
        self._mode_changed()

    def _scroll(self, inner: QWidget) -> QScrollArea:
        s = QScrollArea()
        s.setWidget(inner)
        s.setWidgetResizable(True)
        s.setFrameShape(QFrame.Shape.NoFrame)
        s.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        return s

    def _avail(self):
        scr = self.screen() if hasattr(self, "screen") else None
        return (scr or QApplication.primaryScreen()).availableGeometry()

    def _settings_docked(self) -> bool:
        """Side by side when the screen is wide enough; otherwise it replaces the main page."""
        return self._avail().width() >= self.MAIN_W + self.PANEL_W + 40

    def toggle_settings(self):
        opening = not self.settings.isVisible() if self.isVisible() else \
            not self.settings.isVisibleTo(self)
        self.gear.setChecked(opening)
        if opening:
            docked = self._settings_docked()
            self.main_scroll.setVisible(docked)
            self.settings.setFixedWidth(self.PANEL_W if docked else max(self.width(), self.MAIN_W))
            self.settings.show()
            if docked and self.isVisible():
                g, a = self.geometry(), self._avail()
                w = self.main_scroll.width() + self.PANEL_W
                x = min(g.x(), a.right() - w)
                self.setGeometry(max(a.x(), x), g.y(), w, g.height())
        else:
            was_docked = self.main_scroll.isVisibleTo(self)
            self.settings.hide()
            self.main_scroll.show()
            self.layout().activate()  # drop the panel from the minimum width before shrinking
            if was_docked and self.isVisible():
                g = self.geometry()
                self.resize(max(self.MAIN_W, g.width() - self.PANEL_W), g.height())
        self._settings_open = opening
        self._fit_height()

    def toggle_history(self):
        show = not self.hist_box.isVisibleTo(self)
        self.hist_box.setVisible(show)
        self.spacer.setVisible(not show)
        self.hist_btn.setIcon(icons.icon("chevron-up" if show else "chevron-down", theme.TEXT, 18))
        self._fit_height()

    def _needed_height(self) -> int:
        self.page.layout().activate()
        need = self.page.sizeHint().height()
        if self.settings.isVisibleTo(self):  # the open settings panel wants room too
            need = max(need, self.settings.widget().sizeHint().height())
        return need

    def _fit_height(self):
        """Follow the content when it changes (mode, history, settings), up to 85% of the
        screen. A height the user chose is kept unless the content needs more."""
        if not self.isVisible() or self.isMaximized() or self.isFullScreen():
            return
        g, a = self.geometry(), self._avail()
        want = min(self._needed_height(), int(a.height() * winsize.MAX_FRACTION))
        user_sized = g.height() != self._auto_h  # restored or resized by the user
        h = max(g.height(), want) if user_sized else want
        if h == g.height():
            return
        y = min(g.y(), a.y() + a.height() - h - 8)
        self.setGeometry(g.x(), max(a.y(), y), g.width(), h)
        self._auto_h = h

    def main_width(self) -> int:
        """Window width without the settings panel (what is saved)."""
        if self.settings.isVisibleTo(self) and self.main_scroll.isVisibleTo(self):
            return self.width() - self.PANEL_W
        return self.width()

    def _fill_langs(self):
        for combo, names, key in ((self.ocr_src, langs.SCREEN_SOURCES, "ocr_src"),
                                  (self.ocr_tgt, langs.TARGETS, "ocr_tgt"),
                                  (self.audio_src, langs.AUDIO_SOURCES, "audio_src"),
                                  (self.audio_tgt, langs.TARGETS, "audio_tgt")):
            cur = combo.currentData() if combo.count() else self.cfg[key]
            combo.blockSignals(True)
            combo.clear()
            for code, name in names.items():
                combo.addItem(name, code)
            combo.setCurrentIndex(max(0, combo.findData(cur)))
            combo.blockSignals(False)
        self._mark_missing()

    def _mark_missing(self):
        """Suffix "(baixar)" on languages whose models are not downloaded yet."""
        for combo, names, ok in ((self.ocr_src, langs.SCREEN_SOURCES, langs.source_ready),
                                 (self.ocr_tgt, langs.TARGETS, langs.target_ready),
                                 (self.audio_src, langs.AUDIO_SOURCES, self._audio_src_ready),
                                 (self.audio_tgt, langs.TARGETS, langs.target_ready)):
            for i in range(combo.count()):
                code = combo.itemData(i)
                combo.setItemText(i, names[code] + ("" if ok(code) else "  (baixar)"))

    def _audio_cfg(self) -> dict:
        """The saved settings with the spoken language shown in the window."""
        return dict(self.cfg, audio_src=self.audio_src.currentData() or self.cfg["audio_src"])

    def _audio_src_ready(self, src: str) -> bool:
        """The speech model that would be used for `src` and the src -> English step
        are downloaded."""
        model = models.speech_item(needs.audio_model(dict(self._audio_cfg(), audio_src=src)))
        return models.installed(model) and all(models.installed(it)
                                               for it in langs.route(src, "en"))

    def screen_mode(self) -> bool:
        return self.mode_screen.isChecked()

    def _mode_changed(self):
        screen = self.screen_mode()
        (self.seg_screen if screen else self.seg_audio).setChecked(True)
        self.g_screen.setVisible(screen)
        self.g_audio.setVisible(not screen)
        self.g_adv.setVisible(not screen)
        self.g_screen_adv.setVisible(screen)
        for w in self.audio_only:
            w.setVisible(not screen)
        if screen:
            self.sub.setText(f"{langs.SOURCES[self.ocr_src.currentData()]} → "
                             f"{langs.TARGETS[self.ocr_tgt.currentData()]} · grátis e offline")
        else:
            self.sub.setText(f"{langs.SOURCES[self.audio_src.currentData()]} → "
                             f"{langs.TARGETS[self.audio_tgt.currentData()]} · grátis e offline")
            self.overlay.audio_mode()
        a = self.cfg["ocr_area"]
        self.area_lbl.setText(f"{a[2]} × {a[3]} px" if a else "nenhuma área marcada")
        if screen != getattr(self, "_last_mode", None):  # languages/area: same content size
            self._last_mode = screen
            self._fit_height()
        self._save()

    def _pick_area(self) -> bool:
        from .region import select_area

        self.hide()
        area = select_area()
        self.show_window()
        if area:
            self.cfg["ocr_area"] = list(area)
            self._mode_changed()
        return bool(area)

    def _fill_sources(self):
        from .audio import describe_monitors
        cur = self.source.currentData() if self.source.count() else self.cfg["source"]
        self.source.blockSignals(True)
        self.source.clear()
        self.source.addItem("Saída de som atual (padrão)", "")
        try:
            for name, desc in describe_monitors():
                self.source.addItem(desc, name)
        except (OSError, RuntimeError):  # no pactl (Linux) / audio service error (Windows)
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
        m.addAction("Procurar atualizações", self.check_updates)
        m.addSeparator()
        m.addAction("Sair", self.quit)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self.show_window() if r == QSystemTrayIcon.ActivationReason.Trigger else None)
        self.tray.show()

    # ---------- behaviour ----------
    def _wire(self):
        self.btn.clicked.connect(self.toggle)
        self.gear.clicked.connect(lambda: self.toggle_settings())
        self.settings_back.clicked.connect(lambda: self.toggle_settings())
        self.hist_btn.clicked.connect(self.toggle_history)
        self.seg_audio.clicked.connect(lambda: self.mode_audio.setChecked(True))
        self.seg_screen.clicked.connect(lambda: self.mode_screen.setChecked(True))
        self.refresh.clicked.connect(self._fill_sources)
        self.manage.clicked.connect(lambda: self.open_models())
        self.updates.clicked.connect(self.check_updates)
        for s in (self.font_size, self.margin, self.bg):
            s.valueChanged.connect(self._style_changed)
        self.show_en.toggled.connect(self._style_changed)
        self.max_words.valueChanged.connect(self._style_changed)
        self.two_lines.toggled.connect(self._style_changed)
        self.stable.toggled.connect(self._save)
        self.preview.clicked.connect(lambda: self._preview(5000))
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

        self.mode_audio.toggled.connect(self._mode_changed)
        for c in (self.ocr_src, self.ocr_tgt):
            c.currentIndexChanged.connect(lambda _: (self._mark_missing(), self._mode_changed()))
        self.audio_src.currentIndexChanged.connect(
            lambda _: (self._fill_models(), self._mark_missing(), self._mode_changed()))
        self.audio_tgt.currentIndexChanged.connect(lambda _: self._mode_changed())
        self.cover.toggled.connect(self._save)
        self.pick_area.clicked.connect(self._pick_area)
        self.manage_ocr.clicked.connect(lambda: self.open_models())
        self.ocr.status.connect(self._set_state)
        self.ocr.text.connect(self._on_ocr_text)
        self.ocr.covering.connect(lambda c: setattr(self, "can_cover", c))
        self.ocr.timing.connect(
            lambda a, t: self.ocr_timing.setText(f"leitura {a} ms · tradução {t} ms"))

    def _update_labels(self):
        self.font_lbl.setText(f"{self.font_size.value()} pt")
        self.margin_lbl.setText(f"{self.margin.value()} px")
        self.bg_lbl.setText(f"{round(self.bg.value() / 2.55)}%")

    def _style_changed(self):
        self._update_labels()
        self.overlay.set_style(self.font_size.value(), self.show_en.isChecked(),
                               self.margin.value(), self.bg.value(), self.max_words.value(),
                               self.two_lines.isChecked())
        if not self.overlay.pt and not self.overlay.area_text:
            self._preview(2500)
        self._save()

    def _preview(self, ms: int):
        """Sample subtitle where it will really appear (bottom band or the marked area)."""
        area = self.cfg["ocr_area"]
        if self.screen_mode() and area:
            if self.ocr.running:
                return
            self.overlay.show_area(SAMPLE[0], SAMPLE[1], area, self.cover.isChecked())
            QTimer.singleShot(ms, lambda: None if self.ocr.running else self.overlay.show_area(
                "", "", area, self.cover.isChecked()))
        else:
            self.overlay.show_text(*SAMPLE, hide_after_ms=ms)

    def _save(self):
        src = self.audio_src.currentData()
        # the English and the other-languages model choices are kept apart
        self.cfg["model" if src == "en" else "model_multi"] = self.model.currentData()
        self.cfg.update(
            source=self.source.currentData() or "",
            audio_src=src, audio_tgt=self.audio_tgt.currentData(),
            device=self.device.currentData(), font_size=self.font_size.value(),
            margin=self.margin.value(), bg_alpha=self.bg.value(),
            show_en=self.show_en.isChecked(), vad_threshold=round(1 - self.sens.value() / 100, 2),
            max_words=self.max_words.value(), two_lines=self.two_lines.isChecked(),
            stable=self.stable.isChecked(), mode="screen" if self.screen_mode() else "audio",
            ocr_src=self.ocr_src.currentData(), ocr_tgt=self.ocr_tgt.currentData(),
            ocr_cover=self.cover.isChecked(), window=self.cfg.get("window", []))
        try:
            config.save(self.cfg)
        except OSError:
            pass
        self._update_ready()

    def _update_ready(self):
        """Status line under the mode card + Start/Install label for the current choice."""
        missing = needs.needed(self.cfg)
        self.missing = missing
        self.ready_lbl.setText(needs.summary(missing))
        dpr = self.devicePixelRatioF()
        self.ready_icon.setPixmap(icons.pixmap("models", theme.MUTED, 16, dpr) if missing
                                  else icons.pixmap("check", theme.OK, 16, dpr))
        if not self.running() and self.btn.isEnabled():
            self.btn.setText(self._start_text())

    def _start_text(self) -> str:
        return "  Instalar e iniciar" if getattr(self, "missing", None) else "  Iniciar legendas"

    def _fill_models(self):
        cfg = self._audio_cfg()
        cur = needs.audio_model(cfg)
        self.model.blockSignals(True)
        self.model.clear()
        for it in langs.speech_models(cfg["audio_src"]):
            weak = "" if langs.model_ok(cfg["audio_src"], it.key) else "  · fraco nesta língua"
            mark = "" if models.installed(it) else "  (baixar)"
            self.model.addItem(f"{it.title} — {it.note}{weak}{mark}", it.key)
            self.model.setItemData(self.model.count() - 1,
                                   f"{it.title}: {it.note} · {needs.fmt_mb(it.size_mb)}",
                                   Qt.ItemDataRole.ToolTipRole)
        self.model.setCurrentIndex(max(0, self.model.findData(cur)))
        self.model.blockSignals(False)
        self._update_model_warn()
        self.gpu_hint.setVisible(models.has_nvidia_gpu() and not gpu.libs_available())

    def _update_model_warn(self):
        src, key = self.audio_src.currentData() or self.cfg["audio_src"], self.model.currentData()
        weak = key is not None and not langs.model_ok(src, key)
        if weak:
            self.model_warn.setText(
                f"Para {langs.SOURCES[src].lower()}, use {langs.MIN_MODEL[src]} ou maior: "
                "os menores erram muito nessa língua.")
        self.model_warn.setVisible(weak)

    def open_models(self, hint: str = ""):
        from .model_dialog import ModelDialog

        self.stop_all()
        wanted = {it.key for it in langs.route(self.ocr_src.currentData(), self.ocr_tgt.currentData())}
        wanted |= {it.key for it in langs.route(self.audio_src.currentData(),
                                                self.audio_tgt.currentData())}
        wanted |= {it.key for it in langs.ocr_items(self.ocr_src.currentData())}
        dlg = ModelDialog(self, hint, frozenset(wanted))
        dlg.changed.connect(self._fill_models)
        dlg.changed.connect(self._mark_missing)
        dlg.gpu_installed.connect(self._offer_restart)
        dlg.exec()
        self._fill_models()
        self._save()

    def check_updates(self):
        from .update_dialog import UpdateDialog

        self.show_window()
        dlg = UpdateDialog(self)
        dlg.ready.connect(self._install_update)
        dlg.exec()

    def _install_update(self, path):
        self.stop_all(wait=True)
        try:
            update.apply(path)
        except OSError as e:
            QMessageBox.warning(self, "A atualização falhou", str(e))
            return
        if update.kind() == "appimage":
            self.restart()          # the AppImage file is already the new version
        else:
            self.quit()             # the installer replaces the files and reopens the app

    def _offer_restart(self):
        if QMessageBox.question(
                self, "Aceleração por GPU instalada",
                "Para usar a placa de vídeo o app precisa reiniciar. Reiniciar agora?"
        ) == QMessageBox.StandardButton.Yes:
            self.restart()

    def restart(self, autostart: bool = False):
        import os
        import subprocess

        self.quitting = True
        self.stop_all(wait=True)
        self._save()
        if getattr(self, "server", None):
            self.server.close()
        appimage = os.environ.get("APPIMAGE")
        flags = ["-I"] if sys.flags.isolated else []
        if appimage:
            cmd = [appimage]
        elif getattr(sys, "frozen", False):  # the Windows .exe
            cmd = [sys.executable]
        else:
            cmd = [sys.executable, *flags, "-m", "legenda"]
        env = {k: v for k, v in os.environ.items()
               if k not in ("LEGENDA_REEXEC", "LEGENDA_AUTOSTART")}
        if autostart:
            env["LEGENDA_AUTOSTART"] = "1"  # start the subtitles right after the restart
        subprocess.Popen(cmd, env=env, start_new_session=True)
        self.app.quit()

    def running(self) -> bool:
        return self.engine.running or self.ocr.running

    def stop_all(self, wait: bool = False):
        for e in (self.engine, self.ocr):
            e.stop()
            if wait:
                e.wait()

    def toggle(self):
        if getattr(self, "_installing", False):  # e.g. tray menu while the install window is open
            return
        if self.running():
            self.stop_all()
            self.btn.setEnabled(False)
            self.btn.setText("Parando…")
            return
        self._save()
        if not self._install_missing():
            return
        if self.screen_mode():
            src, tgt = self.cfg["ocr_src"], self.cfg["ocr_tgt"]
            if not self.cfg["ocr_area"] and not self._pick_area():
                return
            self.history.appendPlainText(
                f"— Lendo legendas em {langs.SOURCES[src]} → {langs.TARGETS[tgt]} —")
            self.overlay.set_capture_hidden(True)  # Windows: lets it read under the overlay
            self.ocr.start(self.cfg["ocr_area"], src, tgt, self.cfg["device"],
                           int(self.overlay.winId()), self.cfg["ocr_cover"])
        else:
            src, tgt = self.cfg["audio_src"], self.cfg["audio_tgt"]
            self.history.appendPlainText(f"— Ouvindo {langs.SOURCES[src]} → {langs.TARGETS[tgt]} —")
            self.overlay.set_original_spaced(src not in langs.NO_SPACES)
            self.engine.start(self.cfg["source"] or None, needs.audio_model(self.cfg),
                              self.cfg["device"], self.cfg["vad_threshold"], self.cfg["stable"],
                              src, tgt)

    def _install_missing(self) -> bool:
        """Download what the current choice needs (after confirming). True = go on."""
        missing = needs.needed(self.cfg)
        if not missing:
            return True
        self._installing = True
        try:
            dlg = InstallDialog(missing, needs.suggested(self.cfg), self)
            ok = dlg.exec() == QDialog.DialogCode.Accepted
        finally:
            self._installing = False
        self._fill_models()
        self._mark_missing()
        self._save()
        if ok and dlg.installed_gpu:  # the GPU libraries load only in a new process
            self.restart(autostart=True)
            return False
        return ok and not needs.needed(self.cfg)

    def _set_state(self, state: str, msg: str):
        color = STATE_COLORS.get(state, "#8a8f98")
        self.dot.setPixmap(dot_pixmap(color, self.devicePixelRatioF()))
        self.status.setText(msg)
        running = state in ("loading", "listening")
        self.btn.setEnabled(True)
        self.btn.setText("  Parar legendas" if running else self._start_text())
        self.btn.setIcon(icons.icon("stop" if running else "play", "#ffffff", 18))
        self.btn.setProperty("running", running)
        self.btn.style().unpolish(self.btn)
        self.btn.style().polish(self.btn)
        for w in (self.source, self.model, self.device, self.refresh, self.sens, self.stable,
                  self.manage, self.mode_audio, self.mode_screen, self.seg_audio, self.seg_screen,
                  self.ocr_src, self.ocr_tgt, self.manage_ocr, self.pick_area, self.cover,
                  self.audio_src, self.audio_tgt):
            w.setEnabled(not running)
        if not running:
            self.timing.setText("—")
            self.ocr_timing.setText("—")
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
        self.meter.setStyleSheet("QProgressBar::chunk{background:%s;border-radius:3px}"
                                 % (theme.OK if voice else theme.ACCENT))

    def _on_ocr_text(self, kind: str, out: str, orig: str):
        cover = self.cfg["ocr_cover"] and self.can_cover
        self.overlay.show_area(out if kind == "final" else "", orig, self.cfg["ocr_area"], cover)
        if kind == "final":
            self.history.appendPlainText(f"{out}\n    {orig}\n")

    def _on_text(self, kind: str, pt: str, en: str):
        self.overlay.show_text(pt, en, kind=kind)
        if kind == "final":
            self.history.appendPlainText(f"{pt}\n    {en}\n")

    def show_window(self):
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def place_window(self):
        """Saved size and position if they still fit a connected screen; otherwise centered
        on the screen under the mouse, at most 85% of its height."""
        screens = [s.availableGeometry() for s in QApplication.screens()]
        rects = [(r.x(), r.y(), r.width(), r.height()) for r in screens]
        geo = winsize.restore_geometry(self.cfg["window"], rects)
        if geo is None:
            scr = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
            a = scr.availableGeometry()
            geo = winsize.initial_geometry(self.MAIN_W, self._needed_height(),
                                           (a.x(), a.y(), a.width(), a.height()))
            self._auto_h = geo[3]
        self.setGeometry(*geo)

    # size and position are tracked while visible, so hiding to the tray keeps them
    def _track_geometry(self):
        if (self.isVisible() and not self.isMinimized() and not self.isMaximized()
                and not self.settings.isVisibleTo(self)):
            g = self.geometry()
            self._geo = [g.x(), g.y(), g.width(), g.height()]

    def moveEvent(self, e):
        self._track_geometry()
        super().moveEvent(e)

    def resizeEvent(self, e):
        self._track_geometry()
        super().resizeEvent(e)

    def _remember_geometry(self):
        if getattr(self, "_geo", None):
            self.cfg["window"] = list(self._geo)

    def quit(self):
        self._remember_geometry()
        self.quitting = True
        self.stop_all(wait=True)
        self._save()
        self.app.quit()

    def closeEvent(self, e):
        # while subtitles are running, closing hides to the tray instead of quitting
        if not self.quitting and self.running() and self.tray:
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
    theme.apply(app)
    w = MainWindow(app)
    w.place_window()
    w.show()
    QLocalServer.removeServer(INSTANCE)  # leftover from a crash
    server = QLocalServer()
    server.listen(INSTANCE)
    server.newConnection.connect(lambda: (server.nextPendingConnection(), w.show_window()))
    w.server = server
    update.cleanup()  # Setup.exe left by the last update
    import os
    if os.environ.pop("LEGENDA_AUTOSTART", None):  # restarted after installing the GPU pack
        QTimer.singleShot(600, w.toggle)
    import signal
    signal.signal(signal.SIGINT, lambda *_: w.quit())
    tick = QTimer()
    tick.start(200)
    tick.timeout.connect(lambda: None)  # lets Python see Ctrl+C
    sys.exit(app.exec())
