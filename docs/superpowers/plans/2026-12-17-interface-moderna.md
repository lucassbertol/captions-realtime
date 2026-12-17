# Interface moderna Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Main window becomes a compact modern page (mode switch, mode card, big Start, status, collapsible history) with a separate settings panel, SVG icons only, and a size that fits any screen.

**Architecture:** Only `legenda/gui.py`'s layout changes. Every widget attribute that `_wire`, `_save`, `toggle` and the tests use keeps its name. New `legenda/icons.py` renders inline SVG through Qt's image plugin, so the AppImage needs no new Python module. New `legenda/theme.py` holds the palette and QSS. New `legenda/winsize.py` holds pure geometry helpers.

**Tech Stack:** PyQt5 (Fusion + QSS), Qt SVG image plugin (`libqsvg`, already shipped), pytest with `QT_QPA_PLATFORM=offscreen`.

**Spec:** docs/superpowers/specs/2026-12-17-interface-moderna-design.md

## Global Constraints
- No emojis or special symbol characters in UI text (▶ ■ ● ⟳ ⌨ ✓ ↳ included): symbols are SVG icons.
- PyQt5 only; no new dependencies; the AppImage must not grow.
- Behaviour unchanged: engines, overlay, config keys already in use, tray, hotkey.
- Window starts at no more than 85% of the available height of its screen; content scrolls if needed.
- pt-BR UI text.

## Review Focus
1. **Notebook 1366×768 with 125% scaling** → the window fits and the Start button is visible without scrolling. Test in Task 2 (`test_initial_geometry_small_screen`).
2. **Saved position on a monitor that is no longer connected** → open centered on a connected screen. Test in Task 2 (`test_restore_off_screen_recenters`).
3. **Switching modes while the history is open or settings are open** → no widget left in the wrong mode. Test in Task 3 (`test_mode_switch_hides_audio_only_settings`).
4. **Running state** → the controls that are disabled today stay disabled, including those inside the settings panel. Test in Task 3 (`test_running_disables_controls`).
5. **Old config without `window`** → loads with defaults. Test in Task 2 (`test_config_window_default_and_validation`).

---

### Task 1: SVG icons and theme
**Files:** Create `legenda/icons.py`, `legenda/theme.py`; Test `tests/test_icons.py`
**Interfaces:** Produces `icons.icon(name: str, color: str = "#e8e8ea", size: int = 20) -> QIcon`, `icons.pixmap(name, color, size, dpr=1.0) -> QPixmap`, `icons.NAMES: tuple[str, ...]` (play, stop, gear, back, refresh, speaker, screen, chevron-down, chevron-up, keyboard, check, area, copy, trash, models), `theme.apply(app)` (Fusion + palette + QSS), `theme.ACCENT`, `theme.MUTED`.
- [ ] Test: `test_every_icon_renders` (each name gives a non-null pixmap whose size is size×dpr at dpr 2, with some pixel of the requested color), `test_unknown_icon_raises`.
- [ ] Run it and watch it fail (module missing).
- [ ] Implement: 24×24 stroke SVGs with `currentColor` replaced by the color; load with `QImageReader(QBuffer)` and `setScaledSize`.
- [ ] Tests pass; commit "Ícones SVG e tema".

### Task 2: Window size helpers + config
**Files:** Create `legenda/winsize.py`; Modify `legenda/config.py`; Test `tests/test_winsize.py`, `tests/test_config.py`
**Interfaces:** Produces `initial_geometry(hint_w, hint_h, avail: tuple[x,y,w,h], frac=0.85) -> (x,y,w,h)` (centered, clamped to avail), `restore_geometry(saved: list, screens: list[tuple]) -> tuple | None` (None when less than 60% of the saved rect sits on a screen), and config key `window: []` (4 ints, w and h ≥ 200, else default).
- [ ] Tests: `test_initial_geometry_small_screen` (avail (0,0,1093,614) for 768p at 125% → h ≤ 522, fits, centered), `test_initial_geometry_big_screen_uses_hint`, `test_restore_off_screen_recenters` (saved on x=1920 with only one 1920 screen → None), `test_restore_on_screen_keeps`, `test_config_window_default_and_validation`.
- [ ] Watch them fail; implement; pass; commit "Tamanho da janela cabe na tela".

### Task 3: New main window layout
**Files:** Modify `legenda/gui.py` (`_build`, `_mode_changed`, `_set_state`, `_on_*text`, `main`), `legenda/model_dialog.py` (status texts without ✓; use the check icon); Test `tests/test_gui_layout.py`
**Interfaces:** Consumes Task 1 and Task 2. Keeps every existing attribute name. Adds `self.settings` (panel widget), `self.toggle_settings()`, `self.hist_btn`, `self.hist_box`, `self.toggle_history()`.
- [ ] Tests (offscreen, `XDG_CONFIG_HOME` in tmp): `test_compact_height` (sizeHint height ≤ 560 in both modes, settings closed, history closed), `test_settings_panel_toggles`, `test_history_collapsed_by_default`, `test_mode_switch_hides_audio_only_settings`, `test_running_disables_controls` (`_set_state("listening", …)` disables the same set as today), `test_no_symbol_characters` (no text of any QLabel/QAbstractButton/QGroupBox contains a char from "▶■●⟳⌨✓↳" or any emoji range).
- [ ] Watch them fail; rebuild `_build`: header (CC icon, title, subtitle, gear), segmented mode buttons (checkable QPushButtons in a QButtonGroup that drive the existing `mode_audio`/`mode_screen` radios, which stay hidden), mode cards, Start button with play/stop icon, status row with a painted dot, history toggle + box. Settings panel: QScrollArea with cards, docked right when the screen width ≥ main + panel + 40, otherwise a stacked page with a back button. Main column inside a QScrollArea. Apply `initial_geometry`/`restore_geometry` in `main()`; save geometry on quit.
- [ ] Pass; full suite green; commit "Interface nova: tela enxuta, ajustes e histórico recolhido".

### Task 4: Check on screen and package
- [ ] Screenshots of both modes, settings open, history open, at 1920×1080 and in a 1366×768 Xephyr-free check (`QT_SCALE_FACTOR=1.25` with an offscreen screen of 1366×768): Start visible, nothing cut.
- [ ] Rebuild the AppImage; size within 1 MB of 172 MB; the icons render inside it.
- [ ] Commit (no push).
