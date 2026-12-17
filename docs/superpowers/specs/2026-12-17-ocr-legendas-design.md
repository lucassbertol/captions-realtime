# Ler legendas da tela (OCR) e traduzir — desenho

Data: 2026-12-17 · Versão alvo: v1.1.0

## Por quê
Hoje o app só funciona com fala em inglês. Muitos filmes, séries, animes e vídeos
vêm com a legenda **gravada na imagem** (legenda fixa) numa língua que a pessoa não
entende. O novo modo lê essa legenda direto da tela, traduz para a língua que a
pessoa escolher e mostra a tradução por cima da original, sem depender do áudio.

## Objetivos
- Um segundo modo na janela: **Ouvir o áudio** (o atual) ou **Ler legenda da tela**.
- A pessoa escolhe a língua da legenda ("Legenda em") e a língua de saída
  ("Traduzir para", padrão português do Brasil).
- A pessoa marca uma vez, arrastando, a faixa da tela onde a legenda aparece.
- A tradução aparece **cobrindo a legenda original**, com fundo escuro, ~0,5 s depois
  de a legenda mudar.
- **Leve:** o AppImage não leva modelos. Cada leitor de texto e cada tradutor é
  baixado pela tela **Modelos**, só se a pessoa escolher aquela língua.

## Fora do escopo (desta versão)
- Mudar a língua do modo áudio (continua inglês → português do Brasil).
- Wayland (o app já é só X11).
- Ler legendas fora de uma faixa marcada (achar sozinho onde está a legenda).
- Escritas da direita para a esquerda (árabe, hebraico).

## Anti-objetivos (seria fracasso mesmo funcionando)
- Usar qualquer serviço pago, com conta, chave ou token, ou mandar imagens para a internet.
- O AppImage crescer com modelos dentro.
- Piorar ou quebrar o modo áudio.
- Legenda traduzida piscando ou trocando enquanto a original está parada.

## Abordagens consideradas (leitor de texto)
| | Abordagem | Prós | Contras |
|---|---|---|---|
| **A (escolhida pelo usuário)** | Pacote **RapidOCR** completo (modelos PaddleOCR em ONNX, Apache-2.0) | pronto, testado, detecção e leitura robustas | puxa o OpenCV: AppImage ~+50 MB |
| B | Leitor próprio com os mesmos modelos ONNX | AppImage +1 MB | código novo de detecção de linhas, risco de ler pior |
| C | Tesseract | conhecido | precisa instalar no sistema (sudo), lê mal texto sobre vídeo |

O usuário escolheu **A**.

## Como capturar a legenda (decidido por teste)
A tradução cobre a original, então uma captura comum da tela leria **a nossa própria
legenda**. Testado neste PC (Cinnamon, X11, compositor ativo):
- captura comum da área → pegou a nossa janela por cima;
- **X Composite** (`name_window_pixmap` via python-xlib, que o app já tem) da janela
  que está embaixo → pegou o conteúdo da janela de baixo, sem a nossa.

Decisão: capturar pelo X Composite a janela abaixo da faixa (o player). Se não houver
compositor ou o pixmap falhar (ex.: player em tela cheia "não-redirecionado"), o app
cai para a captura comum e passa a mostrar a tradução **logo acima** da faixa, sem
cobri-la, e avisa isso uma vez na barra de status.

## Funcionamento
1. **Marcar área:** botão "Marcar área da legenda" escurece todas as telas; a pessoa
   arrasta um retângulo; Esc cancela. Guardado em coordenadas da tela virtual no
   config (`ocr_area: [x, y, w, h]`). Mostrado na janela como "1280 × 110 em (320, 940)".
2. **Captura:** ~4 vezes por segundo, só a faixa marcada. A janela de baixo é
   procurada de novo a cada 2 s (o player pode mudar ou mover).
3. **Mudou?** Compara com a captura anterior numa versão reduzida em tons de cinza.
   Sem mudança → nada a fazer (não gasta processamento).
4. **Estável?** Só lê quando duas capturas seguidas são iguais (evita ler a legenda
   no meio do fade).
5. **Ler:** RapidOCR na faixa. Linhas ordenadas de cima para baixo e juntas com espaço
   (chinês/japonês: sem espaço). Resultados com confiança baixa são descartados.
   Sem texto → a tradução some.
6. **Mesma legenda?** Se o texto lido é quase igual ao anterior (≥ 90 % parecido),
   mantém a tradução que já está na tela.
7. **Traduzir:** ver "Tradução". Usa o cache por frase que já existe.
8. **Mostrar:** no modo cobrir, um retângulo escuro quase opaco exatamente sobre a
   faixa, com a tradução centralizada, no tamanho de fonte escolhido (diminui sozinho
   se não couber). Sem limite de 9 palavras nesse modo: uma legenda fixa é uma frase
   curta e deve aparecer inteira. O original vai para o Histórico junto.
9. **Ctrl+Alt+H**, Histórico e "Parar" funcionam igual ao modo áudio.

## Leitores de texto (tela Modelos → "Leitura de legendas")
| Item | Cobre | Download |
|---|---|---|
| Leitor principal (PP-OCRv6 small: detecção + leitura) | chinês, japonês, inglês e 40+ línguas de alfabeto latino (português, espanhol, francês, alemão, italiano…) | ~31 MB |
| Leitor de coreano (PP-OCRv5 korean mobile) | coreano | ~15 MB |
| Leitor de russo / cirílico (PP-OCRv5 eslav mobile) | russo, ucraniano… | ~15 MB |

Baixados dos endereços públicos que o próprio RapidOCR usa (ModelScope, sem login),
conferidos pelo SHA256 que vem no pacote. Os modelos que vêm dentro do pacote do
RapidOCR são **removidos do AppImage** para mantê-lo leve.

## Tradução
Opus-MT da Helsinki-NLP (CC-BY 4.0), convertido para CTranslate2 no PC, como o
tradutor atual. Rota: **língua da legenda → inglês → língua de saída**; passos
desnecessários são pulados (legenda em inglês só usa inglês → saída; saída em inglês
só usa legenda → inglês; mesma língua dos dois lados não traduz).

Na tela Modelos → "Tradutores", a pessoa escolhe **línguas**, não pares:
- "Ler legendas em espanhol" → baixa espanhol → inglês.
- "Traduzir para espanhol" → baixa inglês → espanhol.
- Português do Brasil usa o tradutor que já existe (inglês → pt-BR com `>>pob<<`).

Cada tradutor: ~250–320 MB de download, ~80 MB no disco depois de convertido.

Línguas da v1.1 (endereços a confirmar na implementação; os que estão marcados ✓ já
responderam):
- **Legenda em:** inglês, espanhol (spa-eng 2021-02-19), francês, alemão, italiano ✓,
  russo ✓, japonês ✓, chinês ✓, coreano ✓.
- **Traduzir para:** português do Brasil (já existe), inglês, espanhol ✓, francês ✓,
  alemão ✓, italiano ✓, russo ✓.

## Janela
- Topo: "Modo: (•) Ouvir o áudio ( ) Ler legenda da tela".
- No modo tela, a seção "Áudio" dá lugar a "Leitura de tela": Legenda em [lista],
  Traduzir para [lista], [Marcar área da legenda], texto da área marcada,
  ☑ Cobrir a legenda original.
- As listas mostram só línguas com modelos baixados; faltando algo, o botão Iniciar
  abre a tela Modelos já com uma dica do que baixar (igual ao modo áudio hoje).
- Seção "Reconhecimento" (modelo Whisper) só aparece no modo áudio.

## Partes do código
- `legenda/region.py` — seletor de área em tela cheia (Qt).
- `legenda/capture.py` — captura da faixa: Composite com fallback para captura comum;
  detecção de mudança e estabilidade (funções puras, testáveis).
- `legenda/ocr.py` — envolve o RapidOCR com os modelos baixados; junta linhas.
- `legenda/translate.py` — passa a montar rotas de tradução entre línguas.
- `legenda/ocr_engine.py` — laço do modo tela, com os mesmos sinais do `Engine`
  (`status`, `text`, `timing`) para a janela reaproveitar tudo.
- `legenda/models.py` / `model_dialog.py` — novas seções e itens do catálogo.
- `legenda/overlay.py` — modo "cobrir área": posição e tamanho iguais à faixa.
- `legenda/gui.py`, `config.py` — modo, línguas, área, cobrir.
- Receita do AppImage (fica só no PC): + `rapidocr`, `opencv-python-headless`;
  `trim.py` remove os modelos que vêm dentro do RapidOCR e partes não usadas.

## Testes e critério de pronto
- Testes automáticos: detecção de mudança/estabilidade, "mesma legenda", junção de
  linhas, rotas de tradução, config nova, catálogo e downloads (com download falso).
- Leitura: imagens de teste geradas com texto branco de contorno preto sobre fundos
  variados em inglês, espanhol, japonês, chinês, coreano e russo — o texto lido deve
  bater com o original (pequenas diferenças aceitas).
- De verdade: vídeo com legenda embutida tocando no mpv/VLC em janela **e** em tela
  cheia, e num navegador; tradução aparece em ≤ 1 s, não pisca com a legenda parada,
  some quando a legenda some.
- AppImage gerado do zero: tamanho anotado (meta ≤ ~165 MB), modos áudio e tela
  funcionando com modelos baixados pela tela Modelos.

## Decisões tomadas por mim (para conferir)
- Captura pelo X Composite, com recuo para "mostrar acima" quando não der.
- 4 capturas por segundo; lê só quando duas capturas seguidas são iguais.
- Sem limite de palavras no modo tela.
- Lista de línguas da v1.1 acima; o modo áudio continua só inglês → pt-BR.
- Modelos de leitura embutidos no RapidOCR saem do AppImage e viram download.
- Versão: v1.1.0.
- Leitura de texto roda na CPU (o onnxruntime do AppImage é só CPU); com a faixa
  pequena e lendo só quando a legenda muda, ~0,1–0,3 s por leitura é aceitável.
  A tradução continua na placa de vídeo quando houver.
- Coordenadas da área em pixels reais do X (não em pixels "escalados" do Qt), para
  bater com a captura em telas com zoom e em mais de um monitor.
- Modelos de leitura ficam em `~/.local/share/legenda-ao-vivo/models/ocr-<nome>/`;
  tradutores em `models/opus-<de>-<para>/` (o atual `opus-en-pt` continua igual).

## Deixado para quem constrói
- Limiar exato de "mudou" e de "parecido", tamanho da redução para comparar.
- Visual do seletor de área e do retângulo de cobertura (seguir o estilo atual).
- Quantas linhas/qual fonte cabem: diminuir a fonte até caber na faixa.
