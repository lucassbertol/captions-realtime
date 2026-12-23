# Quase todas as línguas — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ampliar o app de 9 origens / 7 destinos para 50 línguas no modo de tela, 40 no modo áudio e 37 destinos, só com modelos de qualidade boa.

**Architecture:** Tudo continua passando pelo inglês (`langs.route`). Mudam três coisas. O catálogo cresce em `langs.py`/`models.py`. Cada modo ganha sua própria lista de origens (`SCREEN_SOURCES`, `AUDIO_SOURCES`). Alguns destinos pedem um rótulo `>>xxx<<`, guardado por língua em `models.TARGET_PREFIX`. A janela mostra as listas por modo, avisa quando o modelo de voz é fraco para a língua e resume a tela "Modelos".

**Tech Stack:** Python 3.12, PyQt5, CTranslate2 (OpusMTConverter), faster-whisper, RapidOCR 3.10 (onnx), pytest (`QT_QPA_PLATFORM=offscreen`).

**Spec:** `docs/superpowers/specs/2026-12-23-todas-as-linguas-design.md`. As tabelas de pares, as URLs, as notas e a seção "Conferência do Whisper" são a fonte dos valores.

## Global Constraints

- Os 13 pares de `models._PAIRS` e o `TRANSLATOR` (en→pt) mantêm a mesma chave e a mesma URL.
- Só modelos com `source.spm`/`target.spm`. Nada de modelos transformer-big novos.
- Nomes das línguas em português, com inicial maiúscula ("Inglês", "Português (BR)" só como destino; como origem, "Português").
- Ordem das listas: as atuais primeiro (origens `en es fr de it ru ja zh ko`, destinos `pt en es fr de it ru`), depois as novas em ordem alfabética do nome (`locale`-free: `sorted(key=unicodedata.normalize("NFD", nome))`).
- Texto da interface em português (BR), sem símbolos que o `test_no_symbol_characters` barre.
- Rodar os testes: `.venv/Scripts/python -m pytest -q` (Windows). Todos passam no fim de cada tarefa.

## Review Focus

1. **Valor salvo que sumiu da lista do modo:** por exemplo, `audio_src: "sr"` ou `ocr_src: "he"` num config antigo, ou editado à mão. O esperado é cair no padrão `en` sem erro (Task 3).
2. **Trocar de modo com uma língua que só existe no outro modo:** hebraico no áudio e depois ir para a tela. A caixa da tela mostra a sua própria escolha salva e nada quebra (Task 4).
3. **Rota com dois rótulos:** sérvio → norueguês passa por hbs→en e depois en→no com `>>nob<<`. O rótulo só entra no passo en→X (Task 2).
4. **Um zip servindo a três línguas:** baixar "en→hbs" uma vez marca croata, sérvio e bósnio como prontos como destino (Task 1).
5. **Tailandês sem espaços:** a legenda original é paginada por caracteres e as caixas do OCR são unidas sem espaço (Task 1 e Task 5).

---

### Task 1: Catálogo de línguas e tradutores

**Files:**
- Modify: `legenda/langs.py`, `legenda/models.py`
- Test: `tests/test_langs.py`, `tests/test_models.py`

**Interfaces:**
- Produces:
  - `langs.NAMES: dict[str, str]`: código → nome, para todas as 51 línguas, com `"pt": "Português"`.
  - `langs.SOURCES: dict[str, str]`: a união das origens dos dois modos (51), na ordem das Global Constraints.
  - `langs.SCREEN_SOURCES: dict[str, str]` (50) e `langs.AUDIO_SOURCES: dict[str, str]` (40), ambos subconjuntos ordenados de `SOURCES`.
  - `langs.TARGETS: dict[str, str]` (37), com `"pt": "Português (BR)"`.
  - `langs.NO_SPACES = frozenset({"ja", "zh", "th"})`.
  - `langs.MIN_MODEL: dict[str, str]`, exatamente a lista "Menor modelo bom por língua" do spec.
  - `langs.model_ok(src: str, key: str) -> bool`: `True` para `src == "en"`. Senão, compara a posição de `key` com a de `MIN_MODEL[src]` na ordem de `models.SPEECH_MULTI`.
  - `models.TARGET_PREFIX: dict[str, str] = {"pt": ">>pob<<", "lv": ">>lav<<", "no": ">>nob<<", "ro": ">>ron<<", "vi": ">>vie<<", "hr": ">>hrv<<", "sr": ">>srp_Cyrl<<", "bs": ">>bos_Latn<<"}`.
  - `models.opus_item(src, tgt)` aceita `hr/sr/bs` e devolve os itens `opus-hbs-en` / `opus-en-hbs` (um só para as três línguas).

Listas exatas (códigos):
- SCREEN_SOURCES: `en es fr de it ru ja zh ko` + `af ar be bg bs ca cs cy da el et eu fa fi gl hi hr hu id is ka lt lv mk mr ms nl no pl pt ro sk sq sr sv sw th tl tr uk vi`.
- AUDIO_SOURCES: `en` + as chaves de `MIN_MODEL`.
- TARGETS: `pt en es fr de it ru` + `af bg bs ca cs cy da el et eu fi gl he hr hu id lt lv mk nl no pl ro sk sq sr sv tr uk vi`.

Os pares novos são as linhas da tabela "Tradutores (pares novos)" do spec, mais as extras (hbs, sk), **menos** as que já existem em `_PAIRS`. Tamanho = coluna MB. `_NAMES` some de `models.py`: os títulos usam `langs.NAMES` (o import fica dentro da função, para não criar import circular; ou mova `NAMES` para um módulo `legenda/names.py` que os dois importam, à sua escolha). O título do hbs é `"Tradutor Croata/Sérvio/Bósnio → Inglês"` e o inverso.

- [ ] **Step 1: Testes que falham** em `tests/test_langs.py`:

```python
def test_lists_have_spec_sizes():
    assert (len(langs.SCREEN_SOURCES), len(langs.AUDIO_SOURCES), len(langs.TARGETS)) == (50, 40, 37)
    assert set(langs.SCREEN_SOURCES) | set(langs.AUDIO_SOURCES) == set(langs.SOURCES)
    assert "he" in langs.AUDIO_SOURCES and "he" not in langs.SCREEN_SOURCES
    assert "sr" in langs.SCREEN_SOURCES and "sr" not in langs.AUDIO_SOURCES
    assert "hy" not in langs.SOURCES and "bn" not in langs.SOURCES

def test_current_languages_come_first():
    assert list(langs.SCREEN_SOURCES)[:9] == ["en", "es", "fr", "de", "it", "ru", "ja", "zh", "ko"]
    assert list(langs.TARGETS)[:7] == ["pt", "en", "es", "fr", "de", "it", "ru"]
    assert langs.TARGETS["pt"] == "Português (BR)" and langs.SOURCES["pt"] == "Português"

def test_hbs_shared_and_prefixes():
    assert [i.key for i in langs.route("sr", "no")] == ["opus-hbs-en", "opus-en-no"]
    assert models.opus_item("en", "hr") is models.opus_item("en", "bs")
    assert models.TARGET_PREFIX["sr"] == ">>srp_Cyrl<<"

def test_hbs_install_makes_three_targets_ready(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    _install(models.opus_item("en", "hr"))
    assert all(langs.target_ready(t) for t in ("hr", "sr", "bs"))

def test_model_ok_uses_min_model():
    assert langs.model_ok("en", "tiny.en")
    assert langs.model_ok("pt", "tiny")
    assert not langs.model_ok("lv", "medium") and langs.model_ok("lv", "large-v3-turbo")
    assert not langs.model_ok("ar", "small") and langs.model_ok("ar", "medium")

def test_existing_pairs_unchanged():
    assert models.opus_item("es", "en").url.endswith("Tatoeba-MT-models/spa-eng/opus-2021-02-19.zip")
    assert models.opus_item("en", "fr").url.endswith("OPUS-MT-models/en-fr/opus-2020-02-26.zip")
```

Mude também `test_every_language_has_items` para iterar `langs.SCREEN_SOURCES` (o `ocr_items`) e `langs.SOURCES` (o `route`).

- [ ] **Step 2: Rodar e ver falhar:** `.venv/Scripts/python -m pytest tests/test_langs.py -q` → FAIL (`AttributeError: SCREEN_SOURCES`).
- [ ] **Step 3: Implementar** as listas, `MIN_MODEL`, `model_ok`, `_PAIRS` completo, os itens hbs, `TARGET_PREFIX` e `NO_SPACES` com `th`. O `ocr_items` para as línguas novas fica para a Task 5. Por enquanto, todas usam `main`.
- [ ] **Step 4: Rodar tudo:** `.venv/Scripts/python -m pytest -q` → PASS.
- [ ] **Step 5: Commit:** `git commit -m "Catálogo: 50 línguas na tela, 40 no áudio, 37 destinos"`.

### Task 2: Rótulo de destino por língua

**Files:** Modify `legenda/translate.py` · Test `tests/test_translate.py`

**Interfaces:**
- Consumes: `models.TARGET_PREFIX`, `langs.route`.
- Produces: `translate.make_translator(src, tgt, device)` passa ao `_opus_fn` o prefixo `TARGET_PREFIX.get(tgt, "")` só no passo en→tgt. O `Translator()` sem `fn` continua usando `>>pob<<`.

- [ ] **Step 1: Teste que falha:**

```python
def test_prefix_only_on_english_to_target_step(monkeypatch):
    from legenda import translate
    calls = []
    monkeypatch.setattr(translate, "_opus_fn",
                        lambda item, dev, prefix="": (calls.append((item.key, prefix)), lambda s: s)[1])
    translate.make_translator("sr", "no", "cpu")
    assert calls == [("opus-hbs-en", ""), ("opus-en-no", ">>nob<<")]
    calls.clear()
    translate.make_translator("en", "hr", "cpu")
    assert calls == [("opus-en-hbs", ">>hrv<<")]
```

Ajuste `test_make_translator_uses_prefix_only_for_pt` se a forma de calcular mudar (o resultado ko→pt continua `[("opus-ko-en",""),("opus-en-pt",">>pob<<")]`).

- [ ] **Step 2:** `pytest tests/test_translate.py -q` → FAIL.
- [ ] **Step 3: Implementar.** O prefixo vale para o último passo quando `tgt != "en"`.
- [ ] **Step 4:** `pytest -q` → PASS.
- [ ] **Step 5: Teste real (rede, fora do pytest).** Num script em scratch, use `models.install` + `make_translator` para `vi→en`, `en→hr`, `ar→en` e `en→ro`, traduzindo "Where is the train station?" (ou o equivalente na origem). Esperado: uma tradução coerente em cada um, e o conversor sem erro. Se um modelo Tatoeba falhar na conversão, pare e relate.
- [ ] **Step 6: Commit:** `"Tradução: rótulo de língua no passo inglês → destino"`.

### Task 3: Configuração, linha de comando e o que falta baixar

**Files:** Modify `legenda/config.py`, `legenda/__main__.py`, `legenda/needs.py` · Test `tests/test_config.py`, `tests/test_needs.py`

**Interfaces:**
- Consumes: `langs.SCREEN_SOURCES`, `langs.AUDIO_SOURCES`.
- Produces:
  - `config._valid`: `ocr_src` contra `SCREEN_SOURCES` e `audio_src` contra `AUDIO_SOURCES`.
  - `--lang`: aceita `AUDIO_SOURCES` (a CLI só roda o modo áudio). A ajuda lista os códigos a partir de `langs`, não mais à mão.
  - `--to` lista `TARGETS`.

Decisão do plano, que difere do spec: **o modelo não troca sozinho** para o "menor modelo bom". O `_save` da janela sempre grava a escolha visível, então "sem escolha salva" não dá para detectar. Trocar em silêncio poderia baixar 1,6 GB sem a pessoa pedir. Só o aviso da Task 4 cobre esse caso. `needs.audio_model` não muda.

- [ ] **Step 1: Testes que falham:**

```python
def test_language_saved_for_other_mode_falls_back(tmp_path):
    p = tmp_path / "c.json"
    p.write_text('{"audio_src": "sr", "ocr_src": "he", "audio_tgt": "hr", "ocr_tgt": "ja"}')
    c = config.load(p)
    assert (c["audio_src"], c["ocr_src"], c["audio_tgt"], c["ocr_tgt"]) == ("en", "en", "hr", "pt")
```

Em `tests/test_needs.py`: `needed({**DEFAULTS, "audio_src": "pt", "audio_tgt": "sk"})`, com nada instalado, lista `opus-pt-en`, `opus-en-sk` e `small`.

- [ ] **Step 2:** `pytest tests/test_config.py tests/test_needs.py -q` → FAIL.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** `pytest -q` → PASS. Confira também à mão que `.venv/Scripts/python -m legenda --lang sr --cli` termina com o erro de `--lang`.
- [ ] **Step 5: Commit:** `"Config e linha de comando validam as línguas por modo"`.

### Task 4: Janela: listas por modo, aviso do modelo, tela "Modelos" resumida

**Files:** Modify `legenda/gui.py`, `legenda/model_dialog.py` · Test `tests/test_gui_layout.py`

**Interfaces:**
- Consumes: `langs.SCREEN_SOURCES`, `AUDIO_SOURCES`, `TARGETS`, `NAMES`, `model_ok`, `MIN_MODEL`; `langs.route`, `langs.ocr_items`.
- Produces:
  - Em `MainWindow._fill_langs`/`_mark_missing`, `ocr_src` usa `SCREEN_SOURCES` e `audio_src` usa `AUDIO_SOURCES`.
  - `MainWindow.model_warn: QLabel` (objectName `"warn"`), logo abaixo da linha "Modelo". Fica visível quando `not langs.model_ok(src, modelo)`, com o texto `f"Para {SOURCES[src].lower()}, use {MIN_MODEL[src]} ou maior: os menores erram muito nessa língua."`.
  - Em `_fill_models`, os itens com `not model_ok` ganham o sufixo `"  · fraco nesta língua"`, antes do `"  (baixar)"`. O aviso é atualizado quando muda a língua e quando muda o modelo.
  - `ModelDialog(parent=None, hint="", wanted: frozenset[str] = frozenset())`. A seção "Tradutores entre línguas" mostra só os itens instalados ou cuja `key` está em `wanted`, e um botão `"Mostrar todos os tradutores"` revela os outros (e some depois). O `open_models` passa `wanted` = as chaves de `langs.route` das escolhas da tela e do áudio, mais `langs.ocr_items(ocr_src)`. As seções de leitores e de voz mostram tudo, como hoje.
  - Busca na caixa: o `QComboBox` já pula para o item ao digitar a primeira letra. Nada a fazer além de manter as caixas não editáveis.

- [ ] **Step 1: Testes que falham** (fixture `win`):

```python
def test_language_boxes_follow_mode_lists(win):
    codes = lambda c: [c.itemData(i) for i in range(c.count())]
    assert "he" in codes(win.audio_src) and "he" not in codes(win.ocr_src)
    assert "sr" in codes(win.ocr_src) and "sr" not in codes(win.audio_src)
    assert win.ocr_tgt.count() == 37

def test_weak_model_warns(win):
    win.audio_src.setCurrentIndex(win.audio_src.findData("lv"))
    win.model.setCurrentIndex(win.model.findData("small"))
    assert win.model_warn.isVisibleTo(win) and "letão" in win.model_warn.text()
    assert "fraco" in win.model.itemText(win.model.findData("small"))
    win.model.setCurrentIndex(win.model.findData("large-v3-turbo"))
    assert not win.model_warn.isVisibleTo(win)

def test_models_dialog_shows_only_wanted_translators(tmp_path, monkeypatch):
    from legenda.model_dialog import ModelDialog
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    d = ModelDialog(wanted=frozenset({"opus-en-sk"}))
    assert "opus-en-sk" in d.rows and d.rows["opus-en-sk"]["visible"]  # adapte à estrutura real de rows
    assert not d.rows["opus-vi-en"]["visible"]
```

(A forma de ler a visibilidade segue o que `ModelDialog.rows` guarda hoje. Se `rows` não guarda um widget por linha, faça guardar, por exemplo `rows[key]["box"]`, e use `isVisibleTo(d)`.)

- [ ] **Step 2:** `pytest tests/test_gui_layout.py -q` → FAIL.
- [ ] **Step 3: Implementar.**
- [ ] **Step 4:** `pytest -q` → PASS. Inclui `test_no_symbol_characters`, `test_model_buttons_fit_the_dialog` e `test_window_fits_content_after_mode_switch`.
- [ ] **Step 5: Commit:** `"Janela: línguas por modo, aviso de modelo fraco e Modelos resumido"`.

### Task 5: Leitores de tela novos

**Files:** Modify `legenda/models.py` (`OCR`), `legenda/langs.py` (`_EXTRA_READER`), `legenda/ocr.py` (`_REC`, `NO_SPACE`, `ONE_CHAR_OK`) · Test `tests/test_langs.py`, `tests/test_ocr.py`

**Interfaces:**
- Produces os `models.OCR` novos. As chaves, os títulos, os arquivos e o SHA256 vêm de `rapidocr/default_models.yaml` (seção PP-OCRv5 rec, e PP-OCRv4 para o georgiano). Os tamanhos você mede com `HEAD`.

| key | título | arquivo onnx | `_REC` |
|---|---|---|---|
| `cyrillic-all` | Leitor de cirílico (búlgaro, macedônio, sérvio) | `PP-OCRv5/rec/cyrillic_PP-OCRv5_rec_mobile.onnx` | `("PP-OCRv5","cyrillic","mobile")` |
| `arabic` | Leitor de árabe e persa | `PP-OCRv5/rec/arabic_PP-OCRv5_rec_mobile.onnx` | `("PP-OCRv5","arabic","mobile")` |
| `devanagari` | Leitor de hindi e marati | `PP-OCRv5/rec/devanagari_PP-OCRv5_rec_mobile.onnx` | `("PP-OCRv5","devanagari","mobile")` |
| `greek` | Leitor de grego | `PP-OCRv5/rec/el_PP-OCRv5_rec_mobile.onnx` | `("PP-OCRv5","el","mobile")` |
| `thai` | Leitor de tailandês | `PP-OCRv5/rec/th_PP-OCRv5_rec_mobile.onnx` | `("PP-OCRv5","th","mobile")` |
| `georgian` | Leitor de georgiano | `PP-OCRv4/rec/ka_PP-OCRv4_rec_mobile.onnx` | `("PP-OCRv4","ka","mobile")` |

O nota de cada um é `"precisa do Leitor de legendas"`, como hoje. Mapeamento: `uk be → cyrillic`, `bg mk sr → cyrillic-all`, `ar fa → arabic`, `hi mr → devanagari`, `el → greek`, `th → thai`, `ka → georgian`. `ocr.NO_SPACE` passa a ser `langs.NO_SPACES`, e `th` entra em `ONE_CHAR_OK`.

- [ ] **Step 1: Testes que falham:**

```python
def test_ocr_items_new_scripts():
    assert [i.key for i in langs.ocr_items("uk")] == ["main", "cyrillic"]
    assert [i.key for i in langs.ocr_items("sr")] == ["main", "cyrillic-all"]
    assert [i.key for i in langs.ocr_items("fa")] == ["main", "arabic"]
    assert [i.key for i in langs.ocr_items("ka")] == ["main", "georgian"]
    assert [i.key for i in langs.ocr_items("vi")] == ["main"]
```

Em `tests/test_ocr.py`: `join_lines([(10, "สวัสดี", .9), (30, "ครับ", .9)], "th") == "สวัสดีครับ"`.

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** `pytest -q` → PASS.
- [ ] **Step 5: Teste real (rede).** Baixe cada leitor (o SHA256 confere no download). Desenhe uma faixa com texto em PIL ou Qt para cada alfabeto, usando uma fonte do sistema, e rode `SubtitleReader(src).read`. Repita com o `main` para `vi cs pl tr ro`, com frases acentuadas ("Tôi không biết", "Příliš žluťoučký kůň", "Zażółć gęślą jaźń", "Çok güzel değil mi", "Știința și țara"). Se o `main` errar acentos nessas línguas, adicione o leitor `latin` (`PP-OCRv5/rec/latin_PP-OCRv5_rec_mobile.onnx`, `("PP-OCRv5","latin","mobile")`) para as que erraram, com um teste em `test_langs`, e anote isso no commit.
- [ ] **Step 6: Commit:** `"Leitores de tela: cirílico, árabe, devanágari, grego, tailandês, georgiano"`.

### Task 6: Frases fantasmas, legenda em outros alfabetos e README

**Files:** Modify `legenda/streamer.py`, `README.md`, `README.en.md` (e fontes no build do AppImage, se faltar alguma) · Test `tests/test_streamer.py`, `tests/test_overlay_fit.py`

- [ ] **Step 1: Testes que falham.** Em `test_streamer.py`, cada frase abaixo é filtrada, ou seja, `text.lower()` está em `HALLUCINATIONS`:

```python
NEW = ["legendas pela comunidade amara.org", "obrigado por assistir", "inscreva-se no canal",
       "ondertitels ingediend door de amara.org gemeenschap", "bedankt voor het kijken",
       "napisy stworzone przez społeczność amara.org", "dziękuję za uwagę",
       "altyazı m.k.", "izlediğiniz için teşekkürler",
       "дякую за перегляд",
       "hãy subscribe cho kênh ghiền mì gõ để không bỏ lỡ những video hấp dẫn",
       "cảm ơn các bạn đã theo dõi", "terima kasih telah menonton",
       "ترجمة نانسي قنقر", "اشتركوا في القناة"]
```

Em `test_overlay_fit.py`: o overlay com `set_original_spaced(False)` pagina "สวัสดีครับ…" por caracteres, como já acontece com ja/zh (use o teste de ja como modelo). Com texto hebraico, `show_text` não quebra, e a largura medida é maior que 0.

- [ ] **Step 2:** FAIL. **Step 3:** implementar. **Step 4:** `pytest -q` → PASS.
- [ ] **Step 5: Conferência visual no Windows.** Abra a janela e use "Ver exemplo" com uma legenda em hebraico, árabe, hindi, tailandês, georgiano e grego (texto fixo num script de scratch que chama `Overlay.show_text`). Tire um print. Esperado: sem quadradinhos, e o hebraico e o árabe da direita para a esquerda. Repita no AppImage pelo WSL (memória "AppImage via WSL"). Se faltar fonte lá, embuta as Noto que faltarem no build do AppImage e repita.
- [ ] **Step 6: README (pt e en).** Uma tabela com as línguas por modo (tela, áudio, destino), o tamanho típico de cada tradutor (cerca de 280 MB) e de cada leitor, e uma nota curta: "algumas línguas pedem o modelo de voz medium ou maior".
- [ ] **Step 7: Commit:** `"Frases fantasmas, legenda em outros alfabetos e README das línguas"`.

### Task 7: Conferência das URLs

**Files:** Create `tests/test_urls_online.py`

- [ ] **Step 1:** Teste marcado com `pytest.mark.skipif(not os.environ.get("LEGENDA_ONLINE"), reason="rede")`. Ele faz `HEAD` (via `models._open`) em cada `url` de `models.OPUS` e de cada arquivo de `models.OCR`. Esperado: status 200, e para os Opus `Content-Length` a até 5% de `size_mb`.
- [ ] **Step 2:** `LEGENDA_ONLINE=1 .venv/Scripts/python -m pytest tests/test_urls_online.py -q` → PASS. Se algo falhar, corrija o tamanho, ou a URL a partir do spec.
- [ ] **Step 3:** `pytest -q` sem a variável → o teste aparece como skipped.
- [ ] **Step 4: Commit:** `"Teste das URLs dos modelos (opcional, com rede)"`.
