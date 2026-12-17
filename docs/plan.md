# Legenda ao vivo — Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans. Steps use `- [ ]`.

**Goal:** App Linux que captura o áudio do sistema, transcreve inglês em streaming e mostra a tradução PT-BR num overlay de legenda.
**Architecture:** thread de captura (`parec`) → `Streamer` (lógica pura: janela crescente, parciais, commit por silêncio/tamanho) → `Translator` (Argos + cache) → sinal Qt → `Overlay`.
**Tech Stack:** Python 3.12, faster-whisper (CUDA, int8_float16), argostranslate, PyQt6, numpy, pytest.
**Spec:** docs/design.md

## Global Constraints
- 16 kHz mono float32 internamente; `parec --format=s16le --rate=16000 --channels=1`.
- Modelo padrão `small.en`, `beam_size=1`, `condition_on_previous_text=False`.
- Parcial a cada 0,5 s; silêncio para commit 0,5 s; buffer máx. 8 s; overlay some após 4 s.
- Tudo offline após a instalação; venv em `./.venv`.

## Review Focus
1. Silêncio longo / música sem fala → não gerar alucinações ("Thank you.", "you") — filtrar por RMS e por `no_speech_prob`.
2. Fala contínua sem pausa (> 8 s) → confirmar os segmentos completos e cortar o buffer, sem perder nem repetir texto.
3. Fonte de áudio inexistente → erro claro listando as fontes `.monitor`.
4. GPU indisponível → cair para CPU `int8` com aviso.
5. Texto longo → quebrar em no máx. 2 linhas sem estourar a largura da tela.

---

### Task 1: Streamer (lógica de streaming)
**Files:** Create `legenda/streamer.py`, Test `tests/test_streamer.py`
**Interfaces — Produces:**
- `Seg = (start: float, end: float, text: str)`; `TranscribeFn = Callable[[np.ndarray], list[Seg]]`
- `class Streamer(transcribe, rate=16000, step=0.5, silence=0.5, max_buf=8.0, rms_thresh=0.008)`
- `Streamer.feed(chunk: np.ndarray) -> list[tuple[str, str]]` — retorna eventos `("partial", texto)` / `("final", texto)`.

- [ ] Testes (transcritor falso): silêncio puro → nenhum evento e transcribe nunca chamado; fala + 0,6 s de silêncio → `partial` e depois um `final` com o texto; 10 s de fala contínua com 3 segmentos falsos → `final` dos segmentos completos, buffer < 8 s, sem texto repetido; filtrar alucinações (`"Thank you."` sozinho em trecho de RMS baixo → descartado).
- [ ] Implementar; `pytest tests -q` passa.

### Task 2: Translator
**Files:** Create `legenda/translate.py`, Test `tests/test_translate.py`
**Interfaces — Produces:** `class Translator(fn=None)`; `Translator.translate(text: str) -> str` (cache LRU, strip; vazio → vazio). `fn` injetável para teste; padrão = argostranslate en→pt.
- [ ] Teste: cache chama fn uma vez para o mesmo texto; vazio não chama fn.
- [ ] Implementar; teste passa.

### Task 3: Captura, Overlay, CLI, install
**Files:** Create `legenda/audio.py` (`AudioCapture(source: str|None)`, `.chunks() -> Iterator[np.ndarray]`, `default_monitor() -> str`), `legenda/overlay.py` (`Overlay(font_size, show_en)`, slot `show(pt: str, en: str, final: bool)`), `legenda/__main__.py` (argparse `--source --model --font-size --show-en --device`), `install.sh`, `legenda.sh`, `README.md`.
- [ ] `install.sh` cria venv, instala deps e baixa modelos (whisper + pacote argos en→pt).
- [ ] Teste manual: tocar áudio em inglês (vídeo do YouTube/arquivo local) e medir a latência do primeiro parcial (log com `--debug`).
