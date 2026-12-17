# Ler legendas da tela (OCR) — plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um segundo modo do app que lê a legenda gravada numa faixa marcada da tela, traduz da língua escolhida para a língua escolhida e mostra a tradução cobrindo a original.

**Architecture:** Um laço em thread (`OcrEngine`) captura a faixa pelo X Composite (janela de baixo, sem o nosso overlay), detecta mudança/estabilidade, lê com RapidOCR, traduz por uma rota Opus-MT (origem → inglês → destino) e emite sinais iguais aos do `Engine` atual. Modelos de leitura e tradutores entram no catálogo de `models.py` e são baixados pela tela Modelos.

**Tech Stack:** Python 3.12, PyQt5, python-xlib (Composite), RapidOCR 3.10.1 + onnxruntime (CPU) + opencv-python-headless, CTranslate2 + SentencePiece (Opus-MT), pytest.

**Spec:** `docs/superpowers/specs/2026-12-17-ocr-legendas-design.md`

## Global Constraints
- Nada pago, com conta, chave ou token; nenhuma imagem sai do PC.
- AppImage sem modelos dentro (inclusive os `.onnx` que vêm no wheel do RapidOCR). Meta de tamanho: ≤ ~165 MB.
- Modo áudio não muda de comportamento; os 40 testes atuais continuam passando.
- Só X11. Textos da interface em português do Brasil.
- Modelos de leitura em `MODELS_DIR/ocr-<nome>/`, tradutores em `MODELS_DIR/opus-<de>-<para>/`; `opus-en-pt` continua como está.
- Línguas de legenda: en, es, fr, de, it, ru, ja, zh, ko. Línguas de saída: pt (pt-BR), en, es, fr, de, it, ru.
- Rodar Python que lê arquivos baixados com `-I`.
- Versão: 1.1.0.

## Review Focus
1. **Player em tela cheia sem Composite** (pixmap falha ou não há compositor) → captura comum + tradução logo acima da faixa + aviso uma vez. Teste na Task 3 (`test_grabber_falls_back_when_pixmap_fails`).
2. **Janela do player some ou muda de lugar** depois de marcar a área → nova busca a cada 2 s; sem janela, captura comum. Teste na Task 3 (`test_grabber_without_window_uses_root`).
3. **Legenda some** → tradução some em até ~0,5 s, sem piscar no meio. Teste na Task 7 (`test_empty_read_clears_once`).
4. **Faltam modelos da combinação escolhida** (ex.: coreano sem `ocr-korean` ou sem `opus-ko-en`) → Iniciar abre Modelos com dica nomeando o que falta. Teste na Task 1 (`test_missing_for_route`).
5. **Tela com zoom (HiDPI) ou dois monitores** → área guardada em pixels reais do X. Teste na Task 5 (`test_to_device_rect_scales`).

---

### Task 1: Catálogo de línguas e modelos novos

**Files:**
- Create: `legenda/langs.py`
- Modify: `legenda/models.py`
- Test: `tests/test_langs.py`, `tests/test_models.py`

**Interfaces:**
- Produces:
  - `langs.SOURCES: dict[str, str]` (código → nome, ex. `"ko": "Coreano"`), `langs.TARGETS: dict[str, str]` (`"pt": "Português (BR)"` primeiro).
  - `langs.ocr_items(src: str) -> list[models.Item]` — itens de leitura necessários (`ocr-main` sempre; `+ ocr-korean` para ko; `+ ocr-cyrillic` para ru).
  - `langs.route(src: str, tgt: str) -> list[models.Item]` — tradutores em ordem; `[]` se `src == tgt`.
  - `langs.missing_for(src: str, tgt: str) -> list[models.Item]` — itens de `ocr_items + route` não instalados.
  - `models.Item` ganha `url: str = ""`, `sha256: str = ""`, `files: tuple[tuple[str, str, str], ...] = ()` (nome, url, sha256 para itens de leitura).
  - Novos kinds: `"ocr"` (pasta `ocr-<key>`), `"opus"` (pasta `<key>`, ex. `opus-ko-en`). `models.OCR: list[Item]`, `models.OPUS: list[Item]`, `models.opus_item(src, tgt) -> Item` (`("en","pt")` devolve `TRANSLATOR`).
  - `models.install` aceita os kinds novos; `_install_translator` usa `item.url or OPUS_ZIP`.

- [ ] **Step 1: Testes que falham** (`tests/test_langs.py`)

```python
from legenda import langs, models

def test_route_skips_english_steps():
    assert [i.key for i in langs.route("ko", "pt")] == ["opus-ko-en", "opus-en-pt"]
    assert [i.key for i in langs.route("en", "es")] == ["opus-en-es"]
    assert [i.key for i in langs.route("ja", "en")] == ["opus-ja-en"]
    assert langs.route("es", "es") == []

def test_ocr_items_per_script():
    assert [i.key for i in langs.ocr_items("es")] == ["main"]
    assert [i.key for i in langs.ocr_items("ko")] == ["main", "korean"]
    assert [i.key for i in langs.ocr_items("ru")] == ["main", "cyrillic"]

def test_missing_for_route(tmp_path, monkeypatch):
    monkeypatch.setattr(models, "MODELS_DIR", tmp_path)
    assert [i.key for i in langs.missing_for("ko", "pt")] == ["main", "korean", "opus-ko-en", "opus-en-pt"]

def test_every_language_has_items():
    for s in langs.SOURCES:
        for t in langs.TARGETS:
            for it in langs.route(s, t) + langs.ocr_items(s):
                assert it.url or it.files or it is models.TRANSLATOR
```

E em `tests/test_models.py`, com o `_fetch` falso já usado lá: `test_install_ocr_checks_sha256` (arquivo com hash errado → exceção e nada instalado; hash certo → `.ok` e os arquivos com os nomes de `files`), `test_install_opus_uses_item_url` (o `_fetch` falso recebe `item.url`).

- [ ] **Step 2: Rodar e ver falhar** — `.venv/bin/pytest tests/test_langs.py tests/test_models.py -q` → falha com `ModuleNotFoundError: legenda.langs`.

- [ ] **Step 3: Implementar** os valores abaixo.

Itens de leitura (base `https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx`):

| key | arquivos (nome → caminho, SHA256) | size_mb |
|---|---|---|
| `main` | `det.onnx` → `PP-OCRv6/det/PP-OCRv6_det_small.onnx` `090f04ab…f94f`; `rec.onnx` → `PP-OCRv6/rec/PP-OCRv6_rec_small.onnx` `6f327246…4884` | 31 |
| `korean` | `rec.onnx` → `PP-OCRv5/rec/korean_PP-OCRv5_rec_mobile.onnx` `cd6e2ea5…3c9b` | medir no download |
| `cyrillic` | `rec.onnx` → `PP-OCRv5/rec/eslav_PP-OCRv5_rec_mobile.onnx` `08705d67…aab` | medir no download |

(Hashes completos: `default_models.yaml` do rapidocr 3.10.1, entradas `multi_PP-OCRv6_det_small`, `multi_PP-OCRv6_rec_small`, `korean_PP-OCRv5_rec_mobile`, `eslav_PP-OCRv5_rec_mobile` da seção `onnxruntime`.)

Títulos: "Leitor de legendas" / "chinês, japonês, inglês e 40+ línguas latinas"; "Leitor de coreano"; "Leitor de russo (cirílico)".

Tradutores (base `https://object.pouta.csc.fi/`; título "Espanhol → Inglês" etc.):

| key | caminho | MB |
|---|---|---|
| opus-es-en | `Tatoeba-MT-models/spa-eng/opus-2021-02-19.zip` | 289 |
| opus-fr-en | `OPUS-MT-models/fr-en/opus-2020-02-26.zip` | 278 |
| opus-de-en | `OPUS-MT-models/de-en/opus-2020-02-26.zip` | 275 |
| opus-it-en | `OPUS-MT-models/it-en/opus-2019-12-18.zip` | 318 |
| opus-ru-en | `OPUS-MT-models/ru-en/opus-2020-02-26.zip` | 284 |
| opus-ja-en | `OPUS-MT-models/ja-en/opus-2019-12-18.zip` | 281 |
| opus-zh-en | `Tatoeba-MT-models/zho-eng/opus-2020-07-17.zip` | 289 |
| opus-ko-en | `Tatoeba-MT-models/kor-eng/opus-2020-06-17.zip` | 289 |
| opus-en-es | `Tatoeba-MT-models/eng-spa/opus-2021-02-19.zip` | 290 |
| opus-en-fr | `OPUS-MT-models/en-fr/opus-2020-02-26.zip` | 278 |
| opus-en-de | `OPUS-MT-models/en-de/opus-2020-02-26.zip` | 275 |
| opus-en-it | `OPUS-MT-models/en-it/opus-2019-12-04.zip` | 318 |
| opus-en-ru | `OPUS-MT-models/en-ru/opus-2020-02-11.zip` | 284 |

`_install_ocr`: baixa cada arquivo de `files` com `_fetch`, confere `hashlib.sha256`, erro "arquivo corrompido, tente de novo" se não bater.

- [ ] **Step 4: Rodar** — `.venv/bin/pytest tests -q` → tudo passa.

- [ ] **Step 5: Instalação real de um par base** (verifica que o `OpusMTConverter` aceita os zips base, não só o tc-big): `XDG_DATA_HOME=<scratchpad>/t .venv/bin/python -I -c "from legenda import models; models.install(models.opus_item('ko','en'), lambda *a: None)"` → termina com `.ok`; anotar MB no disco. Repetir para `ocr-main` e `korean`/`cyrillic` e corrigir `size_mb`.

- [ ] **Step 6: Commit** — `git add legenda/langs.py legenda/models.py tests/test_langs.py tests/test_models.py && git commit -m "Catálogo de línguas, leitores de texto e tradutores por par"`

---

### Task 2: Rotas de tradução

**Files:** Modify `legenda/translate.py`; Test `tests/test_translate.py`

**Interfaces:**
- Consumes: `langs.route`, `models.require`.
- Produces:
  - `split_sentences` também corta em `。！？`.
  - `_opus_fn(item: Item, device: str, prefix: str = "") -> Callable[[str], str]` (o atual vira `_opus_fn(models.TRANSLATOR, device, ">>pob<<")`).
  - `route_fn(steps: list[Callable[[str], str]]) -> Callable[[str], str]` — aplica em sequência; lista vazia devolve o texto.
  - `make_translator(src: str, tgt: str, device: str) -> Translator` — `Translator(fn=route_fn([...]))`; prefixo `>>pob<<` só no passo `opus-en-pt`.
  - `Translator()` sem argumentos continua sendo en → pt-BR (modo áudio intacto).

- [ ] **Step 1: Testes que falham**

```python
def test_split_sentences_cjk():
    assert split_sentences("你好。我很好！") == ["你好。", "我很好！"]

def test_route_fn_chains_and_empty_is_identity():
    f = route_fn([lambda s: s + "1", lambda s: s + "2"])
    assert f("a") == "a12"
    assert route_fn([])("abc") == "abc"

def test_make_translator_uses_prefix_only_for_pt(monkeypatch):
    calls = []
    monkeypatch.setattr(translate, "_opus_fn", lambda item, dev, prefix="": (calls.append((item.key, prefix)), lambda s: s)[1])
    translate.make_translator("ko", "pt", "cpu")
    assert calls == [("opus-ko-en", ""), ("opus-en-pt", ">>pob<<")]
```

- [ ] **Step 2:** `.venv/bin/pytest tests/test_translate.py -q` → falha (`route_fn` não existe).
- [ ] **Step 3:** Implementar.
- [ ] **Step 4:** `.venv/bin/pytest tests -q` → passa. Com `opus-ko-en` instalado (Task 1, Step 5): `make_translator("ko","pt","cuda").translate("안녕하세요. 만나서 반갑습니다.")` dá português legível.
- [ ] **Step 5: Commit** — "Tradução por rota entre línguas".

---

### Task 3: Captura da faixa

**Files:** Create `legenda/capture.py`; Test `tests/test_capture.py`

**Interfaces:**
- Produces:
  - `small_gray(img: np.ndarray) -> np.ndarray` — BGR/BGRA uint8 → cinza reduzido (lado maior ≤ 160 px), float32.
  - `changed(a: np.ndarray | None, b: np.ndarray, thresh: float = 6.0) -> bool` — média do erro absoluto > `thresh` (ou `a is None`).
  - `class Stabilizer: feed(frame: np.ndarray) -> np.ndarray | None` — devolve o frame quando ele mudou em relação ao último lido **e** é igual (não `changed`) ao frame anterior; senão `None`.
  - `class AreaGrabber(area: tuple[int,int,int,int], exclude: int)` — `grab() -> np.ndarray` (BGRA, h×w×4), `covered: bool` (True = captura sem o nosso overlay), `close()`. Usa uma conexão própria do python-xlib; acha a janela de baixo (maior janela visível que contém a área, ignorando `exclude` e seus filhos), procura de novo a cada 2 s; `composite.name_window_pixmap` + `get_image`; se falhar ou não houver janela → `root.get_image` e `covered = False`. Para testar, aceita `find_window: Callable[[], object | None]` e `display` injetáveis.

- [ ] **Step 1: Testes que falham**

```python
def test_changed_threshold():
    a = np.zeros((20, 100), np.float32)
    assert not changed(a, a + 2)
    assert changed(a, a + 20)
    assert changed(None, a)

def test_stabilizer_needs_two_equal_frames():
    s = Stabilizer()
    f1, f2 = frame(0), frame(200)       # helper: BGRA sólido
    assert s.feed(f1) is None           # primeiro frame: ainda não estável
    assert s.feed(f1) is not None       # igual ao anterior e novo → ler
    assert s.feed(f1) is None           # já lido
    assert s.feed(f2) is None           # mudou, fade
    assert s.feed(f2) is not None

def test_grabber_falls_back_when_pixmap_fails(): ...   # display falso: name_window_pixmap levanta → covered False, root.get_image chamado
def test_grabber_without_window_uses_root(): ...       # find_window → None → covered False
def test_grabber_composite_when_available(): ...       # pixmap falso devolve bytes → covered True, shape (h, w, 4)
```

- [ ] **Step 2:** `.venv/bin/pytest tests/test_capture.py -q` → falha.
- [ ] **Step 3:** Implementar (o spike em `composite_spike.py` do scratchpad mostra as chamadas Xlib que funcionaram neste PC).
- [ ] **Step 4:** Testes passam. Conferência manual: janela vermelha sobre o VLC na área, `AreaGrabber(...).grab()` não tem vermelho e `covered` é True.
- [ ] **Step 5: Commit** — "Captura da faixa da legenda (X Composite com recuo)".

---

### Task 4: Leitor de legendas

**Files:** Create `legenda/ocr.py`; Test `tests/test_ocr.py`, `tests/data/` (gerado pelo teste)

**Interfaces:**
- Consumes: `langs.ocr_items`, `models.require`.
- Produces:
  - `join_lines(boxes: list[tuple[float, str, float]], src: str, min_score: float = 0.5) -> str` — `(y_centro, texto, score)`; ordena por y, descarta score baixo, junta com espaço (ja/zh sem espaço).
  - `class SubtitleReader(src: str)` — `read(img_bgra: np.ndarray) -> str`. Monta `RapidOCR(params={"Det.model_path": .../det.onnx, "Rec.model_path": .../rec.onnx, "Global.use_cls": False, "Global.log_level": "error"})` (det sempre do `ocr-main`; rec do item da escrita). Confirmar os nomes dos parâmetros no `rapidocr/config.yaml` da 3.10.1.
- [ ] **Step 1: Testes**

```python
def test_join_lines_orders_and_filters():
    assert join_lines([(80, "world", .9), (40, "Hello", .9), (60, "xx", .2)], "en") == "Hello world"
    assert join_lines([(10, "你好", .9), (30, "朋友", .9)], "zh") == "你好朋友"

@pytest.mark.skipif(not models_installed, reason="leitor não baixado")
@pytest.mark.parametrize("src,text", [("en","Where are you going?"), ("es","¿A dónde vas?"),
    ("ja","どこへ行くの？"), ("zh","你要去哪里？"), ("ko","어디 가세요?"), ("ru","Куда ты идёшь?")])
def test_reads_outlined_subtitle(src, text): ...
    # imagem 1280×110 gerada com QPainter: fundo ruído/gradiente, texto branco 40 px
    # com contorno preto (fontes Noto CJK para ja/zh/ko); similaridade ≥ 0.85
```
- [ ] **Step 2–4:** falha → implementar → passa (com os leitores baixados no Task 1). Anotar ms por leitura na CPU.
- [ ] **Step 5: Commit** — "Leitor de legendas com RapidOCR".

---

### Task 5: Área marcada e configuração

**Files:** Create `legenda/region.py`; Modify `legenda/config.py`; Test `tests/test_config.py`, `tests/test_region.py`

**Interfaces:**
- Produces:
  - Config: `"mode": "audio"` (`"audio"|"screen"`), `"ocr_src": "en"`, `"ocr_tgt": "pt"`, `"ocr_area": []` (lista `[x, y, w, h]` em pixels do X; vazia = não marcada), `"ocr_cover": True`. `load` valida `ocr_area` (4 ints, w,h > 0, senão `[]`) e `mode`/`ocr_src`/`ocr_tgt` contra `langs`.
  - `region.to_device_rect(rect: QRect, ratio: float) -> tuple[int,int,int,int]`.
  - `region.select_area(parent=None) -> tuple[int,int,int,int] | None` — janela por cima de todas as telas (geometria virtual), fundo escurecido, arrastar desenha o retângulo, soltar confirma, Esc cancela.
- [ ] **Step 1: Testes**

```python
def test_to_device_rect_scales():
    assert to_device_rect(QRect(10, 20, 100, 50), 2.0) == (20, 40, 200, 100)

def test_config_ocr_area_validated(tmp_path):
    p = tmp_path / "c.json"; p.write_text('{"ocr_area": [1, 2, -5, 9], "ocr_src": "xx", "mode": "screen"}')
    c = config.load(p)
    assert c["ocr_area"] == [] and c["ocr_src"] == "en" and c["mode"] == "screen"
```
- [ ] **Step 2–4:** falha → implementar → passa. Manual: `select_area()` nas duas situações (arrasto e Esc).
- [ ] **Step 5: Commit** — "Seletor da área da legenda e config do modo tela".

---

### Task 6: Overlay no modo "cobrir área"

**Files:** Modify `legenda/overlay.py`; Test `tests/test_overlay_fit.py`

**Interfaces:**
- Produces:
  - `fit_font_size(text: str, w: int, h: int, start: int, measure: Callable[[int, str, int], int]) -> int` — maior tamanho ≤ `start` (mín. 12) cuja altura medida (texto quebrado em largura `w`) cabe em `h`; `measure(size, text, w) -> altura`.
  - `Overlay.show_area(text: str, original: str, area: tuple[int,int,int,int], cover: bool)` — muda a geometria para a área (cover) ou para uma faixa de mesma largura logo acima dela (não cover); fundo com alpha ≥ 230 em cover; texto centralizado. `Overlay.show_area("", ...)` esconde. Respeita `hidden_by_user` (Ctrl+Alt+H esconde também no modo tela). `set_style` volta ao modo áudio (faixa de baixo).
- [ ] **Step 1: Teste**

```python
def test_fit_font_shrinks_until_it_fits():
    measure = lambda size, text, w: size * 2      # altura falsa
    assert fit_font_size("x", 500, 60, 40, measure) == 30
    assert fit_font_size("x", 500, 10, 40, measure) == 12
```
- [ ] **Step 2–4:** falha → implementar → passa. Manual: print da tela com `show_area` cobrindo e não cobrindo.
- [ ] **Step 5: Commit** — "Overlay cobre a faixa da legenda".

---

### Task 7: Laço do modo tela

**Files:** Create `legenda/ocr_engine.py`; Test `tests/test_ocr_engine.py`

**Interfaces:**
- Consumes: `AreaGrabber`, `Stabilizer`, `small_gray`, `SubtitleReader`, `make_translator`.
- Produces: `class OcrEngine(QObject)` com
  - sinais `status(str, str)` (mesmos estados do `Engine`), `text(str, str, str)` (`kind` `"final"` ou `"clear"`, tradução, original), `timing(int, int)` (ms leitura, ms tradução), `covering(bool)`;
  - `start(area, src, tgt, device, exclude_window: int)`, `stop()`, `wait()`, `running`;
  - `step(frame: np.ndarray) -> list[tuple[str, str, str]]` (puro, sem thread, para teste) — estável? → ler → vazio emite `clear` só se havia texto; `difflib.SequenceMatcher` ratio ≥ 0.9 com o último original → nada; senão traduz e devolve `("final", trad, orig)`.
  - Laço: 4 Hz (`time.sleep` até completar 250 ms), `covering` emitido quando `grabber.covered` muda; aviso de status "não dá para cobrir aqui: mostrando acima" na primeira vez.
- [ ] **Step 1: Testes** (reader/translator falsos injetados via construtor `OcrEngine(reader=..., translator=...)`)

```python
def test_new_subtitle_is_translated_once(): ...   # mesmo frame 3x → 1 evento final
def test_similar_reads_do_not_flicker(): ...       # "Hello there" depois "Hello there." → sem evento novo
def test_empty_read_clears_once(): ...              # texto → vazio → vazio: só um ("clear", "", "")
```
- [ ] **Step 2–4:** falha → implementar → passa.
- [ ] **Step 5: Commit** — "Laço do modo tela".

---

### Task 8: Janela e tela Modelos

**Files:** Modify `legenda/gui.py`, `legenda/model_dialog.py`; Test `tests/test_gui_hint.py`

**Interfaces:**
- Consumes: tudo acima.
- Produces:
  - `MainWindow.missing_hint_screen() -> str` — vazio se nada falta; senão "Para ler legendas em <língua> e traduzir para <língua>, baixe: <títulos>." (usa `langs.missing_for`); também pede a área se `ocr_area` vazio ("Marque a área da legenda.").
  - Topo da janela: rádio "Ouvir o áudio" / "Ler legenda da tela" (`cfg["mode"]`); subtítulo do topo mostra o par escolhido no modo tela.
  - Grupo "Leitura de tela" (só no modo tela): "Legenda em" e "Traduzir para" (todas as línguas, com "(baixar)" nas que faltam modelos), botão "Marcar área da legenda", rótulo da área, ☑ "Cobrir a legenda original". Grupos "Áudio" e "Reconhecimento" só no modo áudio.
  - `toggle()` no modo tela: hint → `open_models(hint)` ou `select_area`; senão `OcrEngine.start(...)` com `exclude_window=int(self.overlay.winId())`. `text` "final" → `overlay.show_area(...)` + Histórico; "clear" → `overlay.show_area("", ...)`.
  - `ModelDialog`: seções novas "Leitura de legendas na tela" (`models.OCR`) e "Tradutores para ler legendas" (`models.OPUS`, ordenados: "→ Inglês" primeiro, depois "Inglês →"), mesmo `_row`.
- [ ] **Step 1: Teste** de `missing_hint_screen` com `MODELS_DIR` temporário (falta tudo → nomeia os 4 itens de ko→pt; tudo instalado + área → "").
- [ ] **Step 2–4:** falha → implementar → passa. Manual: prints da janela nos dois modos e da tela Modelos.
- [ ] **Step 5: Commit** — "Modo tela na janela e na tela Modelos".

---

### Task 9: AppImage

**Files (locais, fora do git):** `packaging/appimage/requirements.txt`, `packaging/appimage/trim.py`

- [ ] **Step 1:** requirements + `rapidocr==3.10.1` (puxa `opencv-python-headless`).
- [ ] **Step 2:** `trim.py` remove `rapidocr/models/*.onnx` e as engines não usadas (`inference_engine/{paddle,openvino,pytorch,mnn,tensorrt}` se existirem) e não remove partes do onnxruntime que o rapidocr importa (conferir com `python -I -c "import rapidocr"` dentro do AppDir).
- [ ] **Step 3:** `./build-appimage.sh` → anotar tamanho (meta ≤ ~165 MB).
- [ ] **Step 4:** AppImage com `XDG_DATA_HOME` novo: tela Modelos mostra as seções novas; baixar `ocr-main` funciona (SSL/certifi).
- [ ] **Step 5:** Sem commit (arquivos locais).

---

### Task 10: Teste de verdade e versão

**Files:** Modify `legenda/__init__.py` (`__version__ = "1.1.0"`), `README.md` (seção "Ler legendas da tela"), `packaging/appimage/legenda-ao-vivo.appdata.xml` (release 1.1.0, local)

- [ ] **Step 1:** Gerar com `ffmpeg` (drawtext, fonte Noto, contorno preto) vídeos de 30 s com legendas embutidas em inglês, espanhol, japonês e coreano trocando a cada 3 s.
- [ ] **Step 2:** Pelo AppImage: tocar no VLC em janela e em tela cheia, marcar a área, iniciar. Conferir: tradução em ≤ 1 s após a troca, não pisca com a legenda parada, some quando a legenda some, cobre em janela; em tela cheia cobre ou cai para "acima" com aviso. Anotar ms de leitura/tradução.
- [ ] **Step 3:** Modo áudio ainda funciona (teste com `test.wav` como antes).
- [ ] **Step 4:** `.venv/bin/pytest tests -q` → tudo passa.
- [ ] **Step 5: Commit** — "v1.1.0: ler legendas da tela" (sem push; o usuário gera a release).
