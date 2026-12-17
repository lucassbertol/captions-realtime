# Legenda ao vivo (EN → PT-BR)

Ouve o som que o PC está tocando (filme, YouTube, VLC…) e mostra a tradução em
português do Brasil como legenda na parte de baixo da tela. 100% grátis e offline.

- **Voz → texto:** faster-whisper (Whisper) em streaming, com detector de voz Silero
  (separa fala de música e barulho). A legenda aparece ~1 s depois do início da fala.
- **Frases travadas:** quando uma frase termina e o reconhecimento confirma ela duas
  vezes, ela vira definitiva e não muda mais na tela.
- **Tradução:** Opus-MT da Helsinki-NLP com o rótulo `>>pob<<` (português do Brasil),
  frase por frase, ~40 ms.
- **Legenda:** estilo TV: a legenda anterior sobe para uma linha de cima, mais apagada;
  cada legenda fica pelo menos 1 s na tela; no máximo 9 palavras (configurável).
  **Ctrl+Alt+H** esconde/mostra.

## Usar o AppImage (recomendado)
1. Baixe `LegendaAoVivo-x86_64.AppImage`, clique com o botão direito → Propriedades →
   Permissões → "Permitir executar como programa" (ou `chmod +x LegendaAoVivo-x86_64.AppImage`).
2. Dê 2 cliques nele.
3. Na primeira vez abre a tela **Modelos**: baixe o **Tradutor** e um modelo de voz
   (**small.en** é o recomendado). Com placa NVIDIA, baixe também a
   **Aceleração por placa NVIDIA** e deixe o app reiniciar.
4. Aperte **Iniciar legendas** e dê play no vídeo.

O AppImage tem ~110 MB e **não traz modelos**: cada pessoa baixa só o que vai usar.
Precisa de Linux com X11 (Cinnamon, Xfce, MATE, KDE/GNOME em X11) e do `pactl`/`parec`
(`sudo apt install pulseaudio-utils`, já vem na maioria das distros).

### Gerar o AppImage
```bash
./build-appimage.sh      # cria dist/LegendaAoVivo-x86_64.AppImage
```

## Rodar pelo código (desenvolvimento)
```bash
./install.sh             # cria o .venv e o ícone na Área de Trabalho
./legenda.sh             # abre a janela
./legenda.sh --cli --debug --show-en     # sem janela, mostrando tempos
.venv/bin/pytest tests -q
```

## A janela
- **Iniciar / Parar legendas**. A bolinha fica verde quando está ouvindo.
- **Ouvir de**: saída de som (caixas de som, HDMI…). O medidor fica **verde quando
  detecta voz** e azul para outros sons.
- **Sensibilidade**: diminua se aparecerem legendas falsas em música; aumente se falas
  baixas forem ignoradas.
- **Legenda na tela**: tamanho, altura, fundo, máximo de palavras, mostrar o inglês,
  mostrar a legenda anterior em cima. Tudo muda na hora ("Ver exemplo" mostra um teste).
- **Modelo** + botão **Modelos…**: baixar, trocar ou remover modelos.
- **Legenda mais estável**: só mostra palavras confirmadas (treme menos, +0,5 s).
- **Histórico**: tudo o que foi traduzido, com o original.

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
| Tradução | Opus-MT (Helsinki-NLP) via CTranslate2 | CC-BY 4.0 / MIT |
| Aceleração GPU (opcional) | NVIDIA cuBLAS/cuDNN (pacotes gratuitos do PyPI) | licença NVIDIA, gratuita (cada usuário baixa direto do PyPI; o AppImage não inclui) |
| Janela / atalho | PyQt5, python-xlib | GPL / LGPL |
| Captura de áudio | parec (PipeWire/PulseAudio) | LGPL |
| Empacotamento | python-appimage, appimagetool | GPL / MIT |

Os downloads vêm de servidores públicos (Hugging Face, servidor da Universidade de
Helsinque, PyPI) sem login. Depois de baixado, o app **não usa a internet**: foi
testado com a rede totalmente bloqueada. Guarde uma cópia de
`~/.local/share/legenda-ao-vivo/` e ele funciona mesmo que esses sites saiam do ar.

## Dicas
- O app compensa sozinho o volume baixo da fonte "monitor" do PipeWire.
- O overlay foi testado por cima de janelas normais. Se algum player em tela
  cheia ficar por cima dele, use o player maximizado.
- Música alta ou várias pessoas falando ao mesmo tempo pioram o reconhecimento.
