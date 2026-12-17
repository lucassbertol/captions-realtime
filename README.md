# Legenda ao vivo (EN → PT-BR)

Ouve o som que o PC está tocando (filme, YouTube, VLC…) e mostra a tradução em
português do Brasil como legenda na parte de baixo da tela. 100% grátis e offline.

**Novo na 1.3:** escolha o modo e aperte **Instalar e iniciar**: o app baixa só o que
falta, mostra o progresso e já começa.

**Na 1.2:** interface nova, mais simples, que cabe em qualquer tela.

**Na 1.1:** modo **Ler legenda da tela**: lê a legenda que já vem gravada na
imagem do vídeo (em inglês, espanhol, francês, alemão, italiano, russo, japonês,
chinês ou coreano), traduz para a língua que você escolher e mostra a tradução
cobrindo a original.

- **Voz → texto:** faster-whisper (Whisper) em streaming, com detector de voz Silero
  (separa fala de música e barulho). A legenda aparece ~1 s depois do início da fala.
- **Frases travadas:** quando uma frase termina e o reconhecimento confirma ela duas
  vezes, ela vira definitiva e não muda mais na tela.
- **Tradução:** Opus-MT da Helsinki-NLP com o rótulo `>>pob<<` (português do Brasil),
  frase por frase, ~40 ms.
- **Legenda:** estilo TV: a legenda anterior sobe para uma linha de cima, mais apagada;
  cada legenda fica pelo menos 1 s na tela; no máximo 9 palavras (configurável).
  **Ctrl+Alt+H** esconde/mostra.

## Instalar e usar
1. Baixe `LegendaAoVivo-x86_64.AppImage` na página de
   [Releases](https://github.com/lucassbertol/captions-realtime/releases).
2. Clique com o botão direito no arquivo → Propriedades → Permissões →
   "Permitir executar como programa" (ou `chmod +x LegendaAoVivo-x86_64.AppImage`).
3. Dê 2 cliques nele.
4. Escolha o modo e aperte **Instalar e iniciar**: o app mostra o que vai baixar
   (só o necessário para o que você escolheu), baixa com barra de progresso e já
   começa. Com placa NVIDIA ele sugere também a **Aceleração por placa NVIDIA**
   (opcional, deixa tudo bem mais rápido).
5. Dê play no vídeo. Nas próximas vezes o botão já diz **Iniciar legendas**.

Não precisa instalar mais nada: o AppImage já traz o Python e as bibliotecas.
Ele tem ~170 MB e **não traz modelos**: cada pessoa baixa só o que vai usar.

**Requisitos:** Linux x86_64 com X11 (Cinnamon, Xfce, MATE, KDE/GNOME em X11) e
`pactl`/`parec` (já vêm na maioria das distros; se faltar:
`sudo apt install pulseaudio-utils`).

Pelo terminal, sem janela (mostra os tempos de cada etapa):
```bash
./LegendaAoVivo-x86_64.AppImage --cli --debug --show-en
./LegendaAoVivo-x86_64.AppImage --list-sources
```

## Ler legenda da tela
Para vídeos com legenda **gravada na imagem** (não dá para desligar no player).
1. Na janela, escolha **Modo: Ler legenda da tela**.
2. Escolha **Legenda em** (a língua da legenda do vídeo) e **Traduzir para**.
   Línguas marcadas com "(baixar)" ainda precisam de modelos: a linha embaixo do
   cartão diz o que falta, e **Instalar e iniciar** baixa tudo e começa.
3. Dê play no vídeo, aperte **Marcar área da legenda** e arraste um retângulo em volta
   de onde a legenda aparece (pegue a faixa toda, com folga em cima e embaixo).
4. Aperte **Iniciar legendas**. A tradução aparece ~0,5 s depois de cada legenda
   nova, cobrindo a original, e some quando ela some.

| O que baixar | Tamanho |
|---|---|
| Leitor de legendas (chinês, japonês, inglês e 40+ línguas latinas) | 31 MB |
| Leitor de coreano / de russo | 13 MB / 7 MB |
| Um tradutor por língua (ex.: Coreano → Inglês) | ~280 MB de download, ~80 MB no disco |

Línguas diferentes do inglês passam pelo inglês (ex.: coreano → inglês → português).
Funciona com o player em janela ou em tela cheia. Se em algum caso não der para cobrir
a original, a tradução aparece logo acima dela e o app avisa.
Funciona melhor com legenda clara (branca ou amarela) com contorno.

## A janela
A tela principal mostra só o que se usa sempre; o resto fica em **Ajustes** (engrenagem).
- **Modo**: *Ouvir o áudio* ou *Ler legenda da tela*.
- **Ouvir de** (modo áudio): saída de som (caixas de som, HDMI…). O medidor fica
  **verde quando detecta voz** e azul para outros sons.
- **Iniciar / Parar legendas**. O ponto ao lado do estado fica verde quando está rodando.
- **Histórico** (abre com um clique): tudo o que foi traduzido, com o original.
- **Ajustes**:
  - *Legenda na tela*: tamanho, altura, fundo, máximo de palavras, mostrar o inglês,
    frase anterior em cima. Tudo muda na hora ("Ver exemplo" mostra um teste).
  - *Reconhecimento de voz*: modelo, processar na GPU ou CPU, **sensibilidade** (diminua
    se aparecerem legendas falsas em música; aumente se falas baixas forem ignoradas),
    legenda mais estável, e o botão para baixar ou remover modelos.
  - *Leitura de tela*: botão para baixar leitores e tradutores.

A janela se ajusta ao tamanho da tela (cabe até em notebook pequeno) e lembra onde
você a deixou.

Configurações: `~/.config/legenda-ao-vivo/config.json`.
Modelos e pacote de GPU: `~/.local/share/legenda-ao-vivo/`.
Mensagens (quando aberto por 2 cliques): `~/.cache/legenda-ao-vivo/legenda.log`.

## Qual modelo de voz?
Medido numa GTX 1650 Super (tempo de cada atualização da legenda):

| Modelo | Download | Tempo | Comentário |
|---|---|---|---|
| tiny.en | 78 MB | menor | erra mais |
| base.en | 148 MB | ~160 ms | bom para PC sem placa de vídeo |
| **small.en** | 486 MB | ~390 ms | **recomendado** |
| medium.en | 1,5 GB | ~950 ms | mais lento que o tempo real ideal |
| distil-large-v3 | 1,5 GB | ~1,2 s | só vale em placas fortes (RTX 3060+) |

## Grátis pra sempre, sem conta e sem token
Tudo é código aberto e roda no seu PC. Nada usa API paga, chave ou login:

| Parte | Ferramenta | Licença |
|---|---|---|
| Voz → texto | faster-whisper + modelos Whisper | MIT |
| Detector de voz | Silero VAD (via onnxruntime) | MIT |
| Leitura de legendas | RapidOCR + modelos PaddleOCR (ONNX), OpenCV | Apache-2.0 |
| Tradução | Opus-MT (Helsinki-NLP) via CTranslate2 | CC-BY 4.0 / MIT |
| Aceleração GPU (opcional) | NVIDIA cuBLAS/cuDNN (pacotes gratuitos do PyPI) | licença NVIDIA, gratuita (cada usuário baixa direto do PyPI; o AppImage não inclui) |
| Janela / atalho | PyQt5, python-xlib | GPL / LGPL |
| Captura de áudio | parec (PipeWire/PulseAudio) | LGPL |
| Empacotamento | python-appimage, appimagetool | GPL / MIT |

Os downloads vêm de servidores públicos (Hugging Face, servidor da Universidade de
Helsinque, ModelScope, PyPI) sem login. Depois de baixado, o app **não usa a internet**: foi
testado com a rede totalmente bloqueada. Guarde uma cópia de
`~/.local/share/legenda-ao-vivo/` e ele funciona mesmo que esses sites saiam do ar.
