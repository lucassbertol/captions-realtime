"""Dark theme: palette + stylesheet. Sizes in pt follow the system scale."""
import sys

from PyQt5.QtGui import QColor, QFont, QPalette

BG = "#16171b"        # window
CARD = "#1f2127"      # cards
FIELD = "#272a31"     # inputs and buttons
BORDER = "#30333b"
TEXT = "#e8e8ea"
MUTED = "#9aa0a6"
ACCENT = "#3b82f6"
DANGER = "#e5484d"
OK = "#30a46c"

QSS = f"""
QWidget {{ font-size: 10pt; }}
QWidget#page, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {BG}; }}
QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 12px; }}
QLabel#title {{ font-size: 15pt; font-weight: 700; }}
QLabel#cardTitle {{ font-size: 10.5pt; font-weight: 600; }}
QLabel#muted, QLabel#hint {{ color: {MUTED}; }}
QLabel#warn {{ color: #e0a500; }}
QPushButton, QToolButton, QComboBox, QSpinBox {{
    background: {FIELD}; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 6px 10px; min-height: 1.5em; }}
QPushButton:hover, QToolButton:hover, QComboBox:hover, QSpinBox:hover {{ border-color: #4a4f5a; }}
QPushButton:pressed, QToolButton:pressed {{ background: #30333b; }}
QPushButton:disabled, QToolButton:disabled, QComboBox:disabled, QSpinBox:disabled {{
    color: #6b6f78; background: #1c1e23; }}
QComboBox::drop-down {{ border: none; width: 26px; }}
QComboBox::down-arrow {{ image: url(@ICONS@/chevron-down.svg); width: 14px; height: 14px; }}
QSpinBox {{ padding-right: 24px; }}
QSpinBox::up-button, QSpinBox::down-button {{ subcontrol-origin: border; width: 22px;
    border: none; background: transparent; }}
QSpinBox::up-button {{ subcontrol-position: top right; }}
QSpinBox::down-button {{ subcontrol-position: bottom right; }}
QSpinBox::up-arrow {{ image: url(@ICONS@/chevron-up.svg); width: 12px; height: 12px; }}
QSpinBox::down-arrow {{ image: url(@ICONS@/chevron-down.svg); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: {FIELD}; border: 1px solid {BORDER};
    selection-background-color: {ACCENT}; outline: 0; }}
QToolButton#flat, QPushButton#flat {{ background: transparent; border: none; padding: 4px; }}
QToolButton#flat:hover, QPushButton#flat:hover {{ background: {FIELD}; }}
QPushButton#seg {{ border-radius: 0; padding: 8px 12px; }}
QPushButton#seg[first="true"] {{ border-top-left-radius: 10px; border-bottom-left-radius: 10px; }}
QPushButton#seg[last="true"] {{ border-top-right-radius: 10px; border-bottom-right-radius: 10px; }}
QPushButton#seg:checked {{ background: {ACCENT}; border-color: {ACCENT}; color: white;
    font-weight: 600; }}
QPushButton#primary {{ background: {ACCENT}; border: none; border-radius: 12px; color: white;
    font-size: 12pt; font-weight: 700; padding: 12px; }}
QPushButton#primary:hover {{ background: #5592f7; }}
QPushButton#primary[running="true"] {{ background: {DANGER}; }}
QPushButton#primary[running="true"]:hover {{ background: #ec6a6e; }}
QPushButton#primary:disabled {{ background: #3a3d45; color: #9aa0a6; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 5px;
    border: 1px solid #4a4f5a; background: {FIELD}; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT};
    image: url(@ICONS@/check.svg); }}
QSlider::groove:horizontal {{ height: 4px; background: {BORDER}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: white; width: 14px; height: 14px; margin: -5px 0;
    border-radius: 7px; }}
QProgressBar {{ background: {FIELD}; border: none; border-radius: 3px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 3px; }}
QPlainTextEdit {{ background: {BG}; border: 1px solid {BORDER}; border-radius: 8px; padding: 6px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #3a3d45; border-radius: 4px; min-height: 30px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QToolTip {{ background: {FIELD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px; }}
"""


def _icon_dir() -> str:
    """Small SVG files the stylesheet points to (check mark, combo arrow)."""
    from . import icons
    from .paths import cache_dir

    # private folder in the user's own cache (never a shared temp dir)
    d = cache_dir() / "icons"
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    d.chmod(0o700)
    for name, color in (("check", "#ffffff"), ("chevron-down", MUTED), ("chevron-up", MUTED)):
        data = icons.svg(name, color).replace(b'viewBox=', b'width="14" height="14" viewBox=')
        (d / f"{name}.svg").write_bytes(data)
    return d.as_posix()


def setup_fonts(app):
    """The code asks for the generic "Sans"; on Windows that means Segoe UI."""
    if sys.platform == "win32":
        QFont.insertSubstitution("Sans", "Segoe UI")
        app.setFont(QFont("Segoe UI"))


def apply(app):
    setup_fonts(app)
    app.setStyle("Fusion")
    pal = QPalette()
    for role, c in [(QPalette.Window, BG), (QPalette.Base, FIELD), (QPalette.AlternateBase, CARD),
                    (QPalette.Button, FIELD), (QPalette.Text, TEXT), (QPalette.WindowText, TEXT),
                    (QPalette.ButtonText, TEXT), (QPalette.ToolTipBase, FIELD),
                    (QPalette.ToolTipText, TEXT), (QPalette.Highlight, ACCENT),
                    (QPalette.HighlightedText, "white"), (QPalette.PlaceholderText, MUTED)]:
        pal.setColor(role, QColor(c))
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        pal.setColor(QPalette.Disabled, role, QColor("#6b6f78"))
    app.setPalette(pal)
    app.setStyleSheet(QSS.replace("@ICONS@", _icon_dir()))
