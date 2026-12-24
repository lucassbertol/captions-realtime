# Quase todas as línguas, com qualidade boa

## Intenção

Hoje o app ouve/lê 9 línguas e traduz para 7. O usuário quer **cobertura máxima**
nos dois modos ("Ler legenda da tela" e "Ouvir o áudio"), mas **só com qualidade
boa**: uma língua com tradução ou reconhecimento ruins é pior do que não tê-la.

## Objetivos

- Ampliar as línguas de origem e de destino até onde existem modelos bons e
  gratuitos/offline (mesmas fontes de hoje: Whisper, Opus-MT, PaddleOCR/RapidOCR).
- Português passa a ser língua de origem.
- Quem já usa o app não baixa nada de novo e não vê mudança de comportamento
  (os pares Opus-MT atuais ficam com as mesmas URLs e chaves).
- "Instalar e iniciar" continua baixando só o que falta para a escolha.

## Fora do escopo / anti-objetivos

- **Tradutor multilíngue único** (NLLB, M2M100, madlad): daria ~100 línguas com
  qualidade fraca ou licença NC. Descartado.
- Modelos Opus-MT "transformer-big" (~870 MB): nos testes publicados não traduzem
  melhor que os normais (~280 MB) para as línguas novas.
- Detecção automática da língua falada.
- Traduzir direto entre duas línguas sem passar pelo inglês.

## Abordagens

1. **Lista curada de pares Opus-MT por língua, com corte de qualidade**
   (escolhida). Mesmo código de download/conversão de hoje; cada língua entra
   só se passar no corte. Mais línguas, sem perder qualidade.
2. Tradutor multilíngue único (NLLB/M2M): cobertura maior, tradução bem pior,
   download maior, NLLB é não-comercial. Contraria "qualidade boa".
3. Modelos "transformer-big" para tudo: 3× maiores sem ganho medido.

## Critérios de qualidade (levantados em 2026-12-23)

Notas BLEU do teste Tatoeba publicadas junto de cada modelo (arquivo `.yml`/
`.eval.txt` ao lado do `.zip`). Tatoeba tem frases curtas e fáceis, então a
nota é otimista; os cortes compensam isso.

- **Origem (X → inglês): BLEU ≥ 35.**
- **Destino (inglês → X): BLEU ≥ 30**, e só línguas escritas com espaços.
  Japonês, coreano, chinês, tailandês, árabe, persa, hindi, bengali e urdu ficam
  de fora como destino (BLEU 4–22, ou métrica não comparável no caso do chinês).
- Só modelos com **SentencePiece** (`source.spm`/`target.spm`). Os modelos antigos
  com BPE (ex.: `hr-en`, `sr-en`) não funcionam com o `_opus_fn` atual.
- **Modo áudio:** além do tradutor, o Whisper precisa entender bem a língua.
  Critério: WER ≤ 30% no FLEURS com `large-v2` (tabela do artigo do Whisper,
  apêndice D). Já ficaram de fora por isso: haúça, crioulo haitiano, malgaxe,
  malaiala, cingalês, luxemburguês e maltês. **O builder confere a lista final
  contra a tabela** e tira do modo áudio quem não passar (candidatos a
  conferir: ka, hy, sw, is, tl, eu, be, mr, bn, cy). Quem tem leitor continua
  no modo de tela.
- **Régua no modelo grande, com aviso (decidido pelo usuário):** o corte acima
  vale para o modelo grande. Para cada língua do áudio, `langs` guarda o
  menor modelo multilíngue com WER ≤ 30% (pela tabela FLEURS do artigo:
  colunas small e medium; sem dado → `medium`). Se o modelo escolhido for menor
  que esse, a janela mostra um aviso curto perto da caixa "Modelo" (ex.: "Para
  georgiano, use medium ou maior") e marca os modelos fracos na lista. Não
  bloqueia: a pessoa pode usar o modelo menor mesmo assim. Ao trocar para uma
  língua dessas sem escolha salva, o padrão passa a ser o menor modelo bom.
- **Modo de tela:** precisa de um leitor (OCR) para o alfabeto.

## As línguas

**Origem (53):** africâner, albanês, alemão, árabe, armênio, basco, bengali,
bielorrusso, bósnio, búlgaro, catalão, tcheco, chinês, coreano, croata,
dinamarquês, eslovaco, espanhol, estoniano, finlandês, francês, galego, galês,
georgiano, grego, hebraico, hindi, holandês, húngaro, indonésio, inglês,
islandês, italiano, japonês, letão, lituano, macedônio, malaio, marati,
norueguês, persa, polonês, português, romeno, russo, sérvio, suaíli, sueco,
tagalo, tailandês, turco, ucraniano, vietnamita.
(Lista exata = códigos da tabela abaixo + `en`; nomes em português (BR).)

**Destino (37):** português (BR), inglês, africâner, albanês, alemão, basco,
búlgaro, bósnio, catalão, tcheco, croata, dinamarquês, eslovaco, espanhol,
estoniano, finlandês, francês, galego, galês, grego, hebraico, holandês,
húngaro, indonésio, italiano, letão, lituano, macedônio, norueguês (bokmål),
polonês, romeno, russo, sérvio (cirílico), sueco, turco, ucraniano, vietnamita.

**Ficam de fora** (sem tradutor bom nos dois sentidos ou sem Whisper bom):
esloveno (BLEU 24/20), amárico, azeri, bretão, tâmil, télugo, urdu, iorubá,
xona, somali, panjabi, cazaque, mongol e as línguas sem par publicado.

**Leitor de tela por língua** (RapidOCR v3.10.0, mesmo `_OCR` de hoje; SHA256 em
`rapidocr/default_models.yaml`):

| Leitor (Item novo em `models.OCR`) | Modelo | Línguas |
|---|---|---|
| `main` (já existe) | PP-OCRv6 small | en, ja, zh e todas as de alfabeto latino |
| `korean` (já existe) | korean PP-OCRv5 | ko |
| `cyrillic` (já existe, eslav) | eslav PP-OCRv5 | ru, uk, be |
| `cyrillic-all` | cyrillic PP-OCRv5 | bg, mk, sr |
| `arabic` | arabic PP-OCRv5 | ar, fa |
| `devanagari` | devanagari PP-OCRv5 | hi, mr |
| `greek` | el PP-OCRv5 | el |
| `thai` | th PP-OCRv5 | th |
| `georgian` | ka PP-OCRv4 | ka |

Hebraico, armênio e bengali não têm leitor: **ficam só no modo áudio** (a caixa
"Ler em" do modo de tela não as mostra).

O builder testa o `main` com legendas em vietnamita, tcheco, polonês, turco e
romeno (acentos pesados). Se errar acentos, adiciona o leitor `latin`
(latin PP-OCRv5) para essas línguas.

## Tradutores (pares novos)

Os 13 pares que já existem em `models._PAIRS` **não mudam** (mesma URL e chave,
para quem já baixou). Os novos vêm desta tabela (melhor modelo SentencePiece por
nota Tatoeba; URL = `https://object.pouta.csc.fi/` + arquivo):

| de → para | arquivo (object.pouta.csc.fi/…) | MB | BLEU Tatoeba | rótulo |
|---|---|---|---|---|
| af → en | Tatoeba-MT-models/afr-eng/opus+bt-2021-04-30.zip | 275 | 62.4 | |
| ar → en | OPUS-MT-models/ar-en/opus-2019-12-18.zip | 284 | 49.4 | |
| be → en | Tatoeba-MT-models/bel-eng/opus+bt-2021-04-30.zip | 275 | 41.5 | |
| bg → en | OPUS-MT-models/bg-en/opus-2019-12-18.zip | 282 | 59.4 | |
| bn → en | Tatoeba-MT-models/ben-eng/opus+bt-2021-04-30.zip | 279 | 50.1 | |
| ca → en | Tatoeba-MT-models/cat-eng/opus+bt-2021-04-30.zip | 258 | 54.1 | |
| cs → en | OPUS-MT-models/cs-en/opus-2019-12-18.zip | 283 | 58.0 | |
| cy → en | Tatoeba-MT-models/cym-eng/opus+bt-2021-04-30.zip | 268 | 39.3 | |
| da → en | Tatoeba-MT-models/dan-eng/opus-2021-02-19.zip | 270 | 64.7 | |
| de → en | OPUS-MT-models/de-en/opus-2020-02-26.zip | 275 | 55.4 | |
| el → en | Tatoeba-MT-models/ell-eng/opus-2021-02-18.zip | 281 | 69.2 | |
| es → en | Tatoeba-MT-models/spa-eng/opus+bt-2021-04-30.zip | 289 | 59.7 | |
| et → en | OPUS-MT-models/et-en/opus-2019-12-18.zip | 277 | 59.9 | |
| eu → en | Tatoeba-MT-models/eus-eng/opusTCv20210807+nopar+ft95-sepvoc_transformer-small-align_2023-03-13.zip | 223 | 51.6 | |
| fa → en | Tatoeba-MT-models/fas-eng/opus-2021-02-23.zip | 282 | 38.2 | |
| fi → en | OPUS-MT-models/fi-en/opus-2020-02-13.zip | 288 | 57.4 | |
| fr → en | Tatoeba-MT-models/fra-eng/opus-2021-02-19.zip | 289 | 57.9 | |
| gl → en | Tatoeba-MT-models/glg-eng/opus+bt-2021-04-30.zip | 261 | 53.4 | |
| he → en | Tatoeba-MT-models/heb-eng/opus-2021-02-19.zip | 284 | 52.0 | |
| hi → en | Tatoeba-MT-models/hin-eng/opus+bt-2021-04-30.zip | 283 | 43.5 | |
| hu → en | OPUS-MT-models/hu-en/opus-2019-12-18.zip | 284 | 52.9 | |
| hy → en | Tatoeba-MT-models/hye-eng/opus+bt-2021-04-30.zip | 279 | 41.5 | |
| id → en | OPUS-MT-models/id-en/opus-2019-12-18.zip | 268 | 47.7 | |
| is → en | Tatoeba-MT-models/isl-eng/opus+bt-2021-04-30.zip | 276 | 54.7 | |
| it → en | OPUS-MT-models/it-en/opus-2019-12-18.zip | 318 | 70.9 | |
| ja → en | OPUS-MT-models/ja-en/opus-2019-12-18.zip | 280 | 41.7 | |
| ka → en | Tatoeba-MT-models/kat-eng/opus-2021-02-18.zip | 208 | 37.9 | |
| ko → en | Tatoeba-MT-models/kor-eng/opus-2020-06-17.zip | 288 | 41.3 | |
| lt → en | Tatoeba-MT-models/lit-eng/opus+bt-2021-04-30.zip | 276 | 59.5 | |
| lv → en | Tatoeba-MT-models/lav-eng/opus-2021-02-19.zip | 276 | 54.2 | |
| mk → en | OPUS-MT-models/mk-en/opus-2019-12-18.zip | 282 | 59.8 | |
| mr → en | Tatoeba-MT-models/mar-eng/opus+bt-2021-04-30.zip | 275 | 50.7 | |
| ms → en | Tatoeba-MT-models/msa-eng/opus+bt-2021-04-30.zip | 269 | 47.6 | |
| nl → en | Tatoeba-MT-models/nld-eng/opus+bt-2021-04-30.zip | 272 | 61.8 | |
| no → en | Tatoeba-MT-models/nor-eng/opus-2021-02-18.zip | 272 | 47.4 | |
| pl → en | OPUS-MT-models/pl-en/opus-2019-12-18.zip | 285 | 54.9 | |
| pt → en | Tatoeba-MT-models/por-eng/opus-2021-02-23.zip | 278 | 62.7 | |
| ro → en | Tatoeba-MT-models/ron-eng/opus+bt-2021-04-30.zip | 275 | 59.7 | |
| ru → en | OPUS-MT-models/ru-en/opus-2020-02-26.zip | 284 | 61.1 | |
| sq → en | OPUS-MT-models/sq-en/opus-2020-01-16.zip | 277 | 58.4 | |
| sv → en | OPUS-MT-models/sv-en/opus-2020-01-16.zip | 276 | 65.3 | |
| sw → en | Tatoeba-MT-models/swa-eng/opusTCv20210807+nopar+ft95-sepvoc_transformer-tiny11-align_2023-03-13.zip | 97 | 49.1 | |
| th → en | Tatoeba-MT-models/tha-eng/opus+bt-2021-04-30.zip | 283 | 50.1 | |
| tl → en | Tatoeba-MT-models/tgl-eng/opus+bt-2021-04-30.zip | 273 | 36.9 | |
| tr → en | OPUS-MT-models/tr-en/opus-2020-01-16.zip | 283 | 63.5 | |
| uk → en | OPUS-MT-models/uk-en/opus-2020-01-16.zip | 282 | 64.1 | |
| vi → en | Tatoeba-MT-models/vie-eng/opus+bt-2021-04-30.zip | 267 | 43.1 | |
| zh → en | Tatoeba-MT-models/zho-eng/opus-2020-07-17.zip | 288 | 36.1 | |
| en → af | Tatoeba-MT-models/eng-afr/opus+bt-2021-03-07.zip | 275 | 57.0 |  |
| en → bg | Tatoeba-MT-models/eng-bul/opus+bt-2021-04-13.zip | 281 | 50.7 |  |
| en → ca | Tatoeba-MT-models/eng-cat/opus+bt-2021-04-10.zip | 265 | 48.4 |  |
| en → cs | Tatoeba-MT-models/eng-ces/opus-2021-02-19.zip | 276 | 47.8 |  |
| en → cy | Tatoeba-MT-models/eng-cym/opus+bt-2021-03-07.zip | 268 | 35.1 |  |
| en → da | Tatoeba-MT-models/eng-dan/opus-2021-02-19.zip | 270 | 61.7 |  |
| en → de | OPUS-MT-models/en-de/opus-2020-02-26.zip | 275 | 47.3 |  |
| en → el | OPUS-MT-models/en-el/opus-2019-12-18.zip | 288 | 56.4 |  |
| en → es | Tatoeba-MT-models/eng-spa/opus-2021-02-19.zip | 289 | 55.1 |  |
| en → et | OPUS-MT-models/en-et/opus-2019-12-18.zip | 277 | 54.0 |  |
| en → eu | Tatoeba-MT-models/eng-eus/opus+bt-2021-03-07.zip | 275 | 33.5 |  |
| en → fi | OPUS-MT-models/en-fi/opus+bt-2020-02-26.zip | 288 | 41.4 |  |
| en → fr | Tatoeba-MT-models/eng-fra/opus-2021-02-22.zip | 289 | 50.8 |  |
| en → gl | OPUS-MT-models/en-gl/opus+bt-2020-05-23.zip | 177 | 43.5 |  |
| en → he | OPUS-MT-models/en-he/opus-2019-12-18.zip | 290 | 40.1 |  |
| en → hu | Tatoeba-MT-models/eng-hun/opus+bt-2021-04-13.zip | 271 | 40.5 |  |
| en → id | OPUS-MT-models/en-id/opus-2019-12-18.zip | 269 | 38.3 |  |
| en → it | Tatoeba-MT-models/eng-ita/opus+bt-2021-04-14.zip | 267 | 48.3 |  |
| en → lt | Tatoeba-MT-models/eng-lit/opus+bt-2021-04-14.zip | 274 | 39.0 |  |
| en → lv | Tatoeba-MT-models/eng-lav/opus+bt-2021-04-14.zip | 276 | 46.8 (eng-lav) | >>lav<< |
| en → mk | OPUS-MT-models/en-mk/opus-2019-12-18.zip | 283 | 52.1 |  |
| en → nl | Tatoeba-MT-models/eng-nld/opus+bt-2021-04-14.zip | 272 | 57.5 |  |
| en → no | Tatoeba-MT-models/eng-nor/opus+bt-2021-04-20.zip | 268 | 56.4 (eng-nob) | >>nob<< |
| en → pl | Tatoeba-MT-models/eng-pol/opus-2021-02-19.zip | 289 | 47.5 |  |
| en → ro | Tatoeba-MT-models/eng-ron/opus+bt-2021-03-07.zip | 288 | 46.9 | >>ron<< |
| en → ru | OPUS-MT-models/en-ru/opus-2020-02-11.zip | 284 | 48.4 |  |
| en → sq | OPUS-MT-models/en-sq/opus-2020-01-08.zip | 277 | 46.5 |  |
| en → sv | Tatoeba-MT-models/eng-swe/opus+bt-2021-04-14.zip | 286 | 62.0 |  |
| en → tr | Tatoeba-MT-models/eng-tur/opus+bt-2021-04-10.zip | 278 | 41.5 |  |
| en → uk | OPUS-MT-models/en-uk/opus-2020-01-08.zip | 282 | 50.2 |  |
| en → vi | Tatoeba-MT-models/eng-vie/opus-2020-09-10.zip | 266 | 37.2 | >>vie<< |

Pares extras fora da tabela:

| de → para | arquivo | MB | BLEU | rótulo |
|---|---|---|---|---|
| hr/sr/bs → en | Tatoeba-MT-models/hbs-eng/opus-2021-02-19.zip | 279 | 57 (hrv 57, srp 54–57, bos 62) | |
| en → hr | Tatoeba-MT-models/eng-hbs/opus+bt-2021-04-20.zip | 276 | 50.3 | `>>hrv<<` |
| en → sr | (mesmo zip) | | 45.1 | `>>srp_Cyrl<<` |
| en → bs | (mesmo zip) | | 46.5 | `>>bos_Latn<<` |
| sk → en | OPUS-MT-models/sk-en/opus-2020-01-16.zip | 279 | 42.2 (JW300) | |
| en → sk | OPUS-MT-models/en-sk/opus-2020-01-08.zip | 276 | 36.8 (JW300) | |
| pt → en | (na tabela) | | | |

**Rótulo de destino:** alguns modelos servem várias línguas e pedem um prefixo,
como o `>>pob<<` de hoje. O `Item` ganha um campo `prefix` e o `_opus_fn` usa
esse campo (o en→pt grande passa a ser só mais um item com `prefix=">>pob<<"`).
Um mesmo zip pode servir a três destinos (hbs). Ele é baixado uma vez e guardado
numa pasta só.

## Design

**`langs.py`**
- `SOURCES` / `TARGETS` com as listas acima, em ordem alfabética do nome em
  português, com as atuais primeiro. Nomes vêm de um único dicionário (hoje o
  `models._NAMES` duplica o `langs`; unificar).
- `SOURCES` = todas as origens (nomes). Dois subconjuntos: `SCREEN_SOURCES`
  (têm leitor) e `AUDIO_SOURCES` (passam no critério do Whisper). Uma língua
  pode estar só num deles (ex.: hebraico só áudio; uma que falhe no Whisper
  mas tenha leitor fica só na tela). `config`, `--lang` e as caixas validam
  contra o subconjunto do modo. *Escolha minha.*
- Pares com JW300 em vez de Tatoeba (sk) seguem os mesmos cortes.
- `NO_SPACES` ganha `th`. O mesmo vale para `ocr.NO_SPACE` (unificar com
  `langs.NO_SPACES`).
- `_EXTRA_READER` com o mapeamento da tabela de leitores.

**`models.py`**: `_PAIRS` vira a lista completa (atual + nova), com o prefixo
opcional. O `_install_translator` não muda (já copia `source.spm`/`target.spm`).

**`ocr.py`**: `_REC` ganha os leitores novos (`OCRVersion`, `LangRec`,
`ModelType`; o georgiano é `PP-OCRv4`).

**`config.py`**: valida `ocr_src` contra `SCREEN_SOURCES` e `audio_src` contra
`SOURCES`. Um valor salvo que sumiu da lista volta ao padrão.

**`__main__.py`**: `--lang` aceita `SOURCES` (no modo de tela, `SCREEN_SOURCES`).

**Janela (`gui.py`)**
- As quatro caixas de língua (tela e áudio) passam a listar as novas línguas,
  com "(baixar)" como hoje. Com ~50 itens, a caixa ganha busca ao digitar
  (`QComboBox` editável com completer, ou digitar a primeira letra). Escolha
  minha: digitar a primeira letra já basta.
- Tela "Modelos": com ~85 tradutores, mostra os instalados e os da escolha atual,
  mais um botão "Mostrar todos os tradutores". Leitores novos na seção de
  leitores. Escolha minha.

**Legenda (`overlay.py`)**
- Hebraico é escrito da direita para a esquerda: conferir que o `QPainter`
  desenha bem (o Qt aplica o bidi do Unicode). Contorno e quebra de linha também.
- Fontes: conferir que árabe, devanágari, georgiano, tailandês, grego e
  cirílico aparecem (sem quadradinhos) no Windows e no AppImage. No AppImage,
  se faltar fonte, embutir Noto para os alfabetos que faltarem.

**Frases fantasmas (`streamer.HALLUCINATIONS`)**: o Whisper inventa frases
típicas em cada língua no silêncio ("Legendas pela comunidade Amara.org",
"Obrigado por assistir"…). Adicionar as conhecidas das línguas novas mais
faladas (pt, nl, pl, tr, uk, vi, id, ar). As outras entram quando aparecerem.

**Português como origem**: usa `pt → en` (tabela). Português → português
continua sem tradução.

**README (pt e en)**: tabela de línguas por modo, e quanto cada uma baixa.

## Fica com quem implementar

- Conferir a lista do modo áudio contra a tabela FLEURS do Whisper (acima).
- Conferir cada URL e tamanho da tabela antes de fixar (um teste que faz `HEAD`
  em todas, marcado para não rodar offline).
- Converter e traduzir uma frase de teste com 3–4 pares novos de famílias
  diferentes (ex.: `vie-eng`, `eng-hbs` com rótulo, `ara-eng`, `eng-ron` com
  rótulo) para confirmar que o conversor atual aceita os modelos Tatoeba.
- Texto exato de dicas e da tela "Modelos".
- Testes: `langs` (rotas, `SCREEN_SOURCES`, leitores), `config` (valor salvo
  inválido), `translate` (prefixo por item), `ocr.join_lines` com `th`, layout
  da janela com listas longas.

## Conferência do Whisper (feita em 2026-12-23, tabela 13 do artigo, WER FLEURS)

- **Saem do modo áudio** (large-v2 > 30% ou sem dado): af, be, bn, cy, fa, hy,
  is, ka, mr, sr, sw, sq (sem dado), eu (sem dado). Armênio e bengali também não
  têm leitor, então **saem do app**. As outras ficam só no modo de tela.
- **Menor modelo bom por língua** (primeiro com WER ≤ 30%; `large-v2` → nosso
  `large-v3-turbo`):
  `ar medium, bg medium, bs medium, ca base, cs medium, da medium, de tiny,
  el medium, es tiny, et medium, fi small, fr base, gl medium, he large-v3-turbo,
  hi medium, hr medium, hu medium, id small, it tiny, ja base, ko base,
  lt large-v3-turbo, lv large-v3-turbo, mk medium, ms small, nl small, no small,
  pl small, pt tiny, ro small, ru base, sk medium, sv small, th small, tl small,
  tr base, uk small, vi small, zh small`.
- Resultado: **modo áudio 40 línguas** (essas 39 + inglês), **modo de tela 50**,
  **destino 37**.

## Ajustes da implementação (2026-12-24)

- **Georgiano sai do app:** o modelo "ka" do RapidOCR é de canarês, não de
  georgiano; não há leitor de georgiano. E ele já não passou no Whisper.
- **Vietnamita sai do modo de tela:** o leitor principal perde as vogais com tom
  ("Cảm ơn bạn" → "Cm ơn bn") e o leitor latino foi pior. Continua no áudio e
  como destino.
- Leitor latino não foi adicionado: leu pior que o principal em vi, cs, pl, tr, ro.
- Resultado: **tela 48**, áudio 40, destino 37.
