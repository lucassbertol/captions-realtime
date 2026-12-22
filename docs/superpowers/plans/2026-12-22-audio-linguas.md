# Mais línguas no modo áudio — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** O modo "Ouvir o áudio" passa a ouvir as 9 línguas e traduzir para as 7 do modo de tela.

**Architecture:** Modelos Whisper multilíngues entram ao lado dos `.en`. A tradução do áudio usa `translate.make_translator(src, tgt)`, que já monta a rota Opus-MT do modo de tela. Novas chaves de configuração `audio_src`, `audio_tgt` e `model_multi`. Japonês e chinês ganham corte de frase por `。！？` e contagem por caracteres onde hoje se conta por palavras.

**Tech Stack:** Python, PySide6, faster-whisper, CTranslate2, pytest.

**Spec:** `docs/superpowers/specs/2026-12-22-audio-linguas-design.md`

**Testes:** `.venv/Scripts/python.exe -m pytest -q` (Windows). Ao fim de cada tarefa, a suíte inteira tem que passar.

## Global Constraints

- Línguas: `langs.SOURCES` (fala) e `langs.TARGETS` (tradução), sem novas listas de línguas.
- Padrões: `audio_src="en"`, `audio_tgt="pt"`, `model="small.en"` (inglês), `model_multi="small"` (outras línguas).
- Inglês → português continua igual: mesmo modelo de voz, mesmo `TRANSLATOR` com `>>pob<<` e nenhum download novo.
- Textos da interface em português (BR), sem caracteres de símbolo (ver `test_no_symbol_characters`).
- Línguas sem espaço entre palavras: `langs.NO_SPACES = {"ja", "zh"}`. O coreano usa espaços.

## Review Focus

1. **Config antiga sem as chaves novas**: abre com inglês → português e o `small.en` salvo (Task 1, `test_old_config_keeps_english`).
2. **Trocar a fala para outra língua com um modelo `.en` salvo**: a caixa mostra `small` e o `.en` continua salvo para quando voltar ao inglês (Task 5, `test_model_list_follows_language`).
3. **Fala e tradução na mesma língua** (ex.: espanhol → espanhol): mostra o texto reconhecido, sem baixar tradutor (Task 1 `test_audio_same_language_needs_no_translator`, Task 3 `test_same_language_is_identity`).
4. **Trocar de língua com as legendas rodando**: as caixas novas ficam desativadas como as outras (Task 5, `test_running_disables_language_combos`).
5. **Fala em japonês sem pontuação ocidental**: a frase fecha em `。` e o modo estável não fica vazio (Task 2).

---

### Task 1: Catálogo, configuração e o que falta baixar

**Files:**
- Modify: `legenda/models.py`, `legenda/langs.py`, `legenda/config.py`, `legenda/needs.py`
- Test: `tests/test_models.py`, `tests/test_langs.py`, `tests/test_config.py`, `tests/test_needs.py`

**Interfaces:**
- Produces:
  - `models.SPEECH_MULTI: list[Item]` com as chaves `tiny`, `base`, `small`, `medium`, `large-v3-turbo` e kind `"speech"`. Repositórios: `Systran/faster-whisper-{tiny,base,small,medium}` e `deepdml/faster-whisper-large-v3-turbo-ct2`. Tamanhos em MB: 76, 146, 484, 1529 e 1620 (conferir na API `tree/main` do HF, somando só o `size` de cada arquivo). Notas: `tiny` "Muito rápido · menos preciso", `base` "Rápido · bom para PC sem placa de vídeo", `small` "Equilibrado · recomendado", `medium` "Preciso · lento", `large-v3-turbo` "Mais preciso · só p/ placas fortes (RTX 3060+)".
  - `models.speech_item(key)` procura em `SPEECH + SPEECH_MULTI`.
  - `langs.NO_SPACES: frozenset[str] = {"ja", "zh"}`
  - `langs.speech_models(src: str) -> list[Item]`: `models.SPEECH` para `"en"` e `models.SPEECH_MULTI` para as outras línguas.
  - `config.DEFAULTS` ganha `"audio_src": "en"`, `"audio_tgt": "pt"` e `"model_multi": "small"`. `_valid` confere `audio_src` em `SOURCES` e `audio_tgt` em `TARGETS`.
  - `needs.audio_model(cfg: dict) -> str`: com `audio_src == "en"` usa `cfg["model"]`, senão `cfg["model_multi"]`. Se a chave não está em `langs.speech_models(src)`, usa `"small.en"` (inglês) ou `"small"` (outras).
  - `needs.needed(cfg)` no modo áudio: `speech_item(audio_model(cfg))` mais `langs.route(audio_src, audio_tgt)`, só os não instalados. Os tradutores vêm antes do modelo de voz, como hoje (`["opus-en-pt", "base.en"]`).

- [ ] **Step 1: Testes que falham**

```python
# tests/test_langs.py
def test_speech_models_by_language():
    assert [i.key for i in langs.speech_models("en")] == [i.key for i in models.SPEECH]
    assert [i.key for i in langs.speech_models("ja")] == \
        ["tiny", "base", "small", "medium", "large-v3-turbo"]

# tests/test_models.py
def test_speech_item_finds_multilingual():
    assert models.speech_item("small").repo == "Systran/faster-whisper-small"
    assert models.path_of(models.speech_item("small")).name == "whisper-small"

# tests/test_config.py
def test_old_config_keeps_english(tmp_path):
    p = tmp_path / "c.json"; p.write_text(json.dumps({"model": "base.en"}))
    c = load(p)
    assert (c["audio_src"], c["audio_tgt"], c["model"], c["model_multi"]) == ("en", "pt", "base.en", "small")

def test_audio_languages_validated(tmp_path):
    p = tmp_path / "c.json"; p.write_text(json.dumps({"audio_src": "xx", "audio_tgt": "ko"}))
    c = load(p)
    assert (c["audio_src"], c["audio_tgt"]) == ("en", "pt")   # ko não é destino

# tests/test_needs.py
def test_audio_other_language(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed(cfg(mode="audio", audio_src="ko", audio_tgt="pt", model="small.en"))
    assert [i.key for i in got] == ["opus-ko-en", "opus-en-pt", "small"]

def test_audio_same_language_needs_no_translator(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    got = needs.needed(cfg(mode="audio", audio_src="es", audio_tgt="es", model_multi="base"))
    assert [i.key for i in got] == ["base"]

def test_audio_model_falls_back_per_language():
    assert needs.audio_model(cfg(audio_src="fr", model_multi="small.en")) == "small"
    assert needs.audio_model(cfg(audio_src="en", model="medium")) == "small.en"
```

- [ ] **Step 2: Rodar e ver falhar.** Os testes novos falham com `AttributeError` ou `KeyError`.
- [ ] **Step 3: Implementar as interfaces acima.** A docstring de `langs.py` passa a citar os dois modos.
- [ ] **Step 4: Rodar a suíte inteira.** Tudo verde, incluindo `test_audio_needs_selected_model` sem mudança.
- [ ] **Step 5: Commit** com a mensagem "Catálogo de modelos multilíngues e línguas do modo áudio".

### Task 2: Reconhecimento na língua escolhida e frases em japonês e chinês

**Files:**
- Modify: `legenda/asr.py`, `legenda/streamer.py`
- Test: `tests/test_streamer.py`, novo `tests/test_asr.py` (só funções puras, sem modelo)

**Interfaces:**
- Consumes: `langs.NO_SPACES`
- Produces:
  - `WhisperASR(model: str = "small.en", device: str = "auto", lang: str = "en")`. Passa `language=lang` ao `transcribe` e remove a lógica `self.lang`/`.en`.
  - `asr.SENTENCE_END = (".", "!", "?", "。", "！", "？")`, usado por `sentence_segments` e por `streamer._ends_sentence`.
  - `Streamer(..., stable: bool = False, spaced: bool = True)`. Com `spaced=False`, o modo estável compara o prefixo comum **por caractere** (`list(text)`) e junta com `""`.
  - `asr.sentence_segments` junta as palavras como já faz (`"".join`). O Whisper já põe o espaço inicial nas línguas com espaço.

- [ ] **Step 1: Testes que falham**

```python
# tests/test_asr.py
from legenda.asr import sentence_segments
def test_cjk_sentence_end():
    words = [(0, .5, "今日は"), (.5, 1, "晴れ。"), (1, 1.5, "明日"), (1.5, 2, "も")]
    assert [s[2] for s in sentence_segments(words)] == ["今日は晴れ。", "明日も"]

# tests/test_streamer.py — stable=True, spaced=False, ASR falso que devolve
# "今日は晴れ" e depois "今日は雨" em passes seguidos: o parcial emitido é "今日は".
def test_stable_by_character_without_spaces(): ...
```

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira.** Tudo verde.
- [ ] **Step 5: Commit** com a mensagem "Reconhecimento na língua escolhida; frases em japonês e chinês".

### Task 3: Tradução do áudio pela rota e motor com línguas

**Files:**
- Modify: `legenda/translate.py`, `legenda/engine.py`, `legenda/__main__.py`
- Test: `tests/test_translate.py`

**Interfaces:**
- Consumes: `langs.route`, `langs.NO_SPACES`, `WhisperASR(..., lang=)`, `Streamer(..., spaced=)`
- Produces:
  - `translate.make_translator(src, tgt, device)` sem mudança de assinatura. Com `src == tgt` devolve um `Translator` que não altera o texto e não carrega modelo.
  - `Engine.start(source, model, device, vad_threshold, stable, src: str = "en", tgt: str = "pt")`.
  - `Engine._load(model, device, src, tgt)`: recarrega o ASR quando `(model, device, src)` muda e o tradutor quando `(src, tgt, device)` muda. O aquecimento traduz `"Hello."` só se `src == "en"`; nas outras línguas traduz `"."`.
  - No `_run`: `Streamer(..., spaced=src not in NO_SPACES)`. O contexto do Whisper fica nas últimas 30 palavras ou, sem espaços, nos últimos 60 caracteres. A linha de status mostra `SOURCES[src] → TARGETS[tgt]`.
  - `__main__.py`: `--lang` (padrão `en`) e `--to` (padrão `pt`), repassados ao motor. O `--help` do `--model` lista também os multilíngues.

- [ ] **Step 1: Testes que falham**

```python
def test_same_language_is_identity(monkeypatch):
    monkeypatch.setattr(translate, "_opus_fn", lambda *a, **k: pytest.fail("não deve carregar"))
    assert translate.make_translator("es", "es", "cpu").translate("Hola. ¿Qué tal?") == "Hola. ¿Qué tal?"

def test_route_uses_pob_only_for_en_pt(monkeypatch):
    calls = []
    monkeypatch.setattr(translate, "_opus_fn",
                        lambda it, dev, prefix="": calls.append((it.key, prefix)) or (lambda s: s))
    translate.make_translator("ko", "pt", "cpu")
    assert calls == [("opus-ko-en", ""), ("opus-en-pt", ">>pob<<")]
```

- [ ] **Step 2: Rodar e ver falhar.** O primeiro teste falha.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira.** Tudo verde.
- [ ] **Step 5: Commit** com a mensagem "Modo áudio traduz pela rota Opus-MT da língua escolhida".

### Task 4: Texto original em japonês e chinês no overlay

**Files:**
- Modify: `legenda/paging.py`, `legenda/overlay.py`
- Test: `tests/test_paging.py`

**Interfaces:**
- Produces:
  - `paging.current_page_chars(text: str, max_chars: int) -> str`: última frase (corte em `。！？.!?`). Se passa de `max_chars`, mostra o trecho a partir do último múltiplo de `max_chars`, igual à lógica por palavras. `max_chars <= 0` não limita.
  - `Overlay.set_original_spaced(spaced: bool)`: com `False`, `_apply` calcula `self.en = current_page_chars(stream_en, 2 * self.max_words)`. `show_text` junta `done_en` com `""` em vez de `" "`. A tradução continua por palavras.
  - `_wrap` quebra por caractere quando o texto não tem espaços e é mais largo que a linha.

- [ ] **Step 1: Testes que falham**

```python
def test_page_by_chars():
    assert current_page_chars("前の文。今日はとても天気ですね", 6) == "天気ですね"
    assert current_page_chars("短い。", 6) == "短い。"
    assert current_page_chars("ABCDEFG", 0) == "ABCDEFG"
```

Os valores saem da regra: a última frase tem 11 caracteres e o corte cai no índice `(11-1)//6*6 = 6`.

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira.** Tudo verde.
- [ ] **Step 5: Commit** com a mensagem "Original sem espaços paginado por caracteres".

### Task 5: Janela — "Fala em", "Traduzir para" e modelos por língua

**Files:**
- Modify: `legenda/gui.py`, `legenda/model_dialog.py`
- Test: `tests/test_gui_layout.py`

**Interfaces:**
- Consumes: `langs.speech_models`, `needs.audio_model`, `config` (chaves da Task 1), `Engine.start(..., src, tgt)`, `Overlay.set_original_spaced`
- Produces (widgets): `self.audio_src` e `self.audio_tgt` (`QComboBox`), no cartão "Som do computador", nas linhas `_row("Fala em", ...)` e `_row("Traduzir para", ...)`, acima de "Ouvir de".

Comportamento:
- `_fill_langs` e `_mark_missing` passam a cuidar também dos dois combos. Para o áudio, a fala fica "pronta" quando o modelo de voz que `audio_model` escolheria para ela e o passo `route(src, "en")` estão baixados. O destino usa `langs.target_ready`.
- `_fill_models` lista `langs.speech_models(self.audio_src.currentData())` e seleciona `needs.audio_model(self.cfg)`. Trocar a fala chama `_fill_models` e depois `_save`.
- `_save` grava `audio_src` e `audio_tgt`, e grava a escolha da caixa "Modelo" em `model` (fala em inglês) ou em `model_multi` (outras línguas), sem tocar na outra chave.
- `_mode_changed` no modo áudio: subtítulo `f"{SOURCES[src]} → {TARGETS[tgt]} · grátis e offline"`. O tooltip de `seg_audio` passa a ser "Reconhece a fala do vídeo e traduz."
- Ao iniciar, chama `engine.start(..., needs.audio_model(cfg), ..., src, tgt)`, `overlay.set_original_spaced(src not in NO_SPACES)` e escreve no histórico `f"— Ouvindo {SOURCES[src]} → {TARGETS[tgt]} —"`.
- Os combos novos entram na lista de widgets desativados durante a execução (linha ~815) e nos que chamam `_save` ao mudar.
- `model_dialog.py`: a seção atual passa a se chamar "Reconhecimento de voz em inglês", e entra uma seção nova "Reconhecimento de voz em outras línguas" com `SPEECH_MULTI`. A seção "Tradutores para ler legendas" passa a se chamar "Tradutores entre línguas".

- [ ] **Step 1: Testes que falham** (usar a fixture `win` e `_fake_installed` que já existem)

```python
def test_model_list_follows_language(win):
    win.audio_src.setCurrentIndex(win.audio_src.findData("ja"))
    keys = [win.model.itemData(i) for i in range(win.model.count())]
    assert "small.en" not in keys and win.model.currentData() == "small"
    assert win.cfg["model"] == "small.en" and win.cfg["model_multi"] == "small"
    win.audio_src.setCurrentIndex(win.audio_src.findData("en"))
    assert win.model.currentData() == "small.en"

def test_audio_subtitle_and_needs(win):
    win.audio_src.setCurrentIndex(win.audio_src.findData("fr"))
    win.audio_tgt.setCurrentIndex(win.audio_tgt.findData("en"))
    assert win.sub.text().startswith("Francês → Inglês")
    assert [i.key for i in needs.needed(win.cfg)] == ["opus-fr-en", "small"]

def test_running_disables_language_combos(win): ...  # mesmo padrão de test_running_disables_controls

def test_user_height_kept_on_audio_language_change(win): ...  # mesmo padrão do teste de língua do modo tela
```

- [ ] **Step 2: Rodar e ver falhar.**
- [ ] **Step 3: Implementar.**
- [ ] **Step 4: Rodar a suíte inteira.** Tudo verde, incluindo `test_compact_height` e `test_window_fits_content_after_mode_switch`. Se a altura compacta mudou por causa das duas linhas novas, ajustar o limite do teste e dizer no commit.
- [ ] **Step 5: Teste manual.** `.venv/Scripts/python.exe -m legenda`, escolher Espanhol → Português e rodar um vídeo em espanhol. A legenda tem que aparecer. Depois voltar para Inglês e conferir que nada pede download.
- [ ] **Step 6: Commit** com a mensagem "Janela: escolher a língua falada e a da tradução no modo áudio".

### Task 6: Documentação

**Files:**
- Modify: `README.md`, `README.en.md`

- [ ] **Step 1:** Atualizar "Sobre" (o áudio reconhece as 9 línguas e traduz para as 7), a tabela de línguas (linha Áudio igual à da tela) e a tabela de downloads (modelos de voz multilíngues e os tamanhos da Task 1). Na seção de modelos, explicar que os `.en` servem só para inglês.
- [ ] **Step 2: Commit** com a mensagem "README: línguas do modo áudio".
