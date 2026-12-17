# Instalar e iniciar Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The Start button becomes "Instalar e iniciar" when something is missing. It opens a confirm-and-progress window that downloads everything needed and then starts.

**Architecture:** A new pure module, `legenda/needs.py`, decides what the current choice needs. A new `legenda/install_dialog.py` runs `models.install` for a list of items in one worker thread, with overall progress. `gui.py` shows readiness, changes the button, opens the dialog, and starts once it is done. GPU installs end with a restart that starts the subtitles automatically.

**Tech Stack:** PyQt5, existing `models.install(item, progress, cancel)`; pytest (offscreen).

**Spec:** docs/superpowers/specs/2026-12-17-instalar-e-iniciar-design.md

## Global Constraints
- No emojis or symbol characters in UI text; icons are SVG (`legenda/icons.py`).
- The NVIDIA pack is optional: it is labelled "(sugerido)", checked by default, and only offered when `models.has_nvidia_gpu()` is true and the pack is not installed.
- No new dependencies.
- pt-BR UI text.

## Review Focus
1. **Download fails midway** (network drops on item 2 of 3) → the error text is shown, and "Tentar de novo" resumes from item 2 without re-downloading item 1. Test in Task 2 (`test_retry_resumes_from_failed_item`).
2. **Cancel during download** → the dialog closes, nothing starts, and the button still says "Instalar e iniciar". Test in Task 2 (`test_cancel_stops_and_rejects`).
3. **Readiness after models are removed in Modelos** → the status line and button update. Test in Task 3 (`test_ready_line_updates_after_models_change`).
4. **Selected speech model not downloaded** → it is listed with "(baixar)" and included in the needs. Test in Task 1 (`test_audio_needs_selected_model`).
5. **GPU installed in the flow** → restart with autostart. Test in Task 3 (`test_gpu_install_restarts_with_autostart`).

---

### Task 1: What is needed
**Files:** Create `legenda/needs.py`; Test `tests/test_needs.py`
**Interfaces:** Produces:
- `needed(cfg: dict) -> list[Item]`. In audio mode it returns the missing TRANSLATOR and the missing `speech_item(cfg["model"])`. In screen mode it returns `langs.missing_for(src, tgt)`.
- `suggested(cfg) -> list[Item]`. Returns `[models.GPU]` if there is an NVIDIA GPU, the pack is not installed, and `needed(cfg)` is non-empty.
- `total_mb(items) -> int`.
- `summary(items) -> str`. Returns "Tudo pronto" or "Falta baixar: A, B · 1,3 GB".
- [ ] Tests: `test_audio_needs_selected_model`, `test_audio_ready_when_installed`, `test_screen_needs_route`, `test_suggested_gpu_only_with_nvidia_and_needs`, `test_summary_text`. Watch them fail, implement, watch them pass, commit.

### Task 2: Install dialog
**Files:** Create `legenda/install_dialog.py`; Test `tests/test_install_dialog.py`
**Interfaces:** `InstallDialog(items, suggested=(), parent=None, install=models.install)`. Its pages are confirm, progress and error, held in a QStackedWidget. `chosen() -> list[Item]` returns the items plus the checked suggestions. `start()` begins the downloads and is the same as clicking "Baixar e iniciar". `installed_gpu: bool`. On success it closes with `accept()`; Cancel calls `reject()`.
- [ ] Tests, using a fake synchronous-capable `install`: `test_confirm_lists_items_and_total`, `test_suggested_is_optional_and_checked`, `test_downloads_all_then_accepts`, `test_retry_resumes_from_failed_item`, `test_cancel_stops_and_rejects`, `test_progress_text`. Watch them fail, implement, watch them pass, commit.

### Task 3: Main window integration
**Files:** Modify `legenda/gui.py`; Test `tests/test_gui_layout.py`
**Interfaces:**
- `self.ready_lbl` and `self.ready_icon` in each mode card. To keep it simple there is one widget pair that moves between cards, or one row placed under both cards.
- `_update_ready()`.
- The model combo lists every SPEECH item with "  (baixar)" on the ones not downloaded.
- `toggle()` uses `needs`, opens `InstallDialog`, and on accept either restarts (GPU) or starts.
- `restart(autostart=False)` sets `LEGENDA_AUTOSTART=1`, and `main()` starts the subtitles when it sees it.
- The first-run auto-open of Modelos is removed.
- [ ] Tests: `test_button_says_install_when_missing`, `test_ready_line_updates_after_models_change`, `test_model_combo_lists_all_with_marks`, `test_gpu_install_restarts_with_autostart` (monkeypatch dialog + restart). Watch them fail, implement, watch them pass, take screenshots, commit.
