<div align="center">

<img src="docs/assets/logo.svg" width="112" alt="Logo do Legenda ao vivo">

# Legenda ao vivo

**Legendas traduzidas em tempo real para qualquer vídeo no seu PC.**<br>
Grátis, offline e sem conta.

<a href="README.md"><img src="https://img.shields.io/badge/Português-selecionado-3b82f6?style=for-the-badge" alt="Português"></a>
<a href="README.en.md"><img src="https://img.shields.io/badge/English-read_in_English-30333b?style=for-the-badge" alt="Read in English"></a>

<a href="https://github.com/lucassbertol/captions-realtime/releases/latest"><img src="https://img.shields.io/github/v/release/lucassbertol/captions-realtime?label=vers%C3%A3o&color=3b82f6" alt="Versão"></a>
<img src="https://img.shields.io/badge/Windows-10_%7C_11-0078d4" alt="Windows 10 e 11">
<img src="https://img.shields.io/badge/Linux-x86__64-30a46c" alt="Linux x86_64">
<img src="https://img.shields.io/badge/100%25-offline-5b5bd6" alt="100% offline">
<img src="https://img.shields.io/badge/sem_conta-sem_token-8a8f98" alt="Sem conta e sem token">

<br>
<a href="https://github.com/lucassbertol/captions-realtime/releases/latest"><img src="https://img.shields.io/badge/Baixar_para_Windows-0078d4?style=for-the-badge&logo=windows&logoColor=white" alt="Baixar para Windows"></a>
<a href="https://github.com/lucassbertol/captions-realtime/releases/latest"><img src="https://img.shields.io/badge/Baixar_o_AppImage_(Linux)-3b82f6?style=for-the-badge&logo=linux&logoColor=white" alt="Baixar o AppImage para Linux"></a>

</div>

<br>

| Legenda original do vídeo | Com o Legenda ao vivo |
|:---:|:---:|
| <img src="docs/assets/demo-antes.png" alt="Vídeo com legenda em inglês"> | <img src="docs/assets/demo-depois.png" alt="A mesma cena com a tradução em português cobrindo a legenda"> |

## Sobre

O **Legenda ao vivo** mostra a tradução do que está passando no seu computador como uma
legenda por cima de qualquer janela: filme no VLC, vídeo no navegador, aula, live.
Tudo roda no seu PC, com modelos de código aberto. Depois de baixados, ele funciona
**sem internet**.

São dois modos:

- **Ouvir o áudio.** Ouve o som do PC, reconhece a fala em 40 línguas e mostra a tradução
  na língua que você escolher (português do Brasil por padrão) cerca de 1 segundo depois
  da fala.
- **Ler legenda da tela.** Lê a legenda que já vem gravada na imagem do vídeo, em 48 línguas,
  traduz para a língua que você escolher e mostra a tradução **cobrindo a original**.

## Destaques

- **Um botão só.** Escolha o modo e aperte **Instalar e iniciar**: o app mostra o que vai
  baixar, baixa com barra de progresso e já começa.
- **Baixa só o que você usa.** O programa não traz modelos, e cada língua é um download à parte.
- **Legenda estilo TV.** Frases que não ficam mudando, a frase anterior em cima e um
  limite de palavras na tela. O atalho **Ctrl+Alt+H** esconde e mostra a legenda.
- **Rápido com placa NVIDIA**, e também funciona só na CPU.
- **Janela que cabe em qualquer tela**, de notebook pequeno a monitor grande.
- **Privado.** Nada do que você assiste sai do seu computador.

<div align="center">
<img src="docs/assets/janela-audio.png" width="250" alt="Janela no modo áudio">
&nbsp;
<img src="docs/assets/janela-tela.png" width="250" alt="Janela no modo leitura de tela">
&nbsp;
<img src="docs/assets/instalar.png" width="270" alt="Confirmação do que será baixado">
</div>

## Instalação

### Windows

1. Baixe o **`LegendaAoVivo-<versão>-Windows-x64-Setup.exe`** na página de
   [Releases](https://github.com/lucassbertol/captions-realtime/releases/latest).
2. Dê dois cliques nele. Não pede senha de administrador: instala só para o seu usuário e
   cria o atalho no menu Iniciar.
3. Se aparecer **"O Windows protegeu o computador"**, clique em **Mais informações →
   Executar assim mesmo**. O aviso aparece porque o instalador não tem assinatura paga.

O instalador tem ~72 MB e já traz o Python e todas as bibliotecas (sem modelos). Para
desinstalar, use **Configurações → Aplicativos**; ele pergunta se apaga também os modelos.

**Requisitos:** Windows 10 (versão 2004 ou mais nova) ou Windows 11, 64 bits.

### Linux

1. Baixe o **`LegendaAoVivo-x86_64.AppImage`** na página de
   [Releases](https://github.com/lucassbertol/captions-realtime/releases/latest).
2. Permita executar: clique com o botão direito no arquivo, vá em **Propriedades →
   Permissões** e marque **Permitir executar como programa**. Pelo terminal:
   ```bash
   chmod +x LegendaAoVivo-x86_64.AppImage
   ```
3. Dê dois cliques no arquivo.

Não precisa instalar mais nada: o AppImage já traz o Python e todas as bibliotecas
(~170 MB, sem modelos).

**Requisitos:** Linux x86_64 com sessão **X11** (Cinnamon, Xfce, MATE, KDE ou GNOME em X11)
e `pactl`/`parec`, que já vêm na maioria das distros. Se faltarem:
`sudo apt install pulseaudio-utils`.

### Atualizar

Em **Ajustes → Sobre → Procurar atualizações** (ou no menu do ícone da bandeja). Se
tiver versão nova, o app mostra o que mudou e, com um clique, baixa e instala: no Windows o
instalador troca os arquivos e reabre o app; no Linux o AppImage é trocado no lugar e o app
reinicia. Ajustes e modelos continuam.

## Como usar

### Modo áudio
1. Escolha **Ouvir o áudio**, a língua falada no vídeo (**Fala em**) e a da tradução
   (**Traduzir para**). Em **Ouvir de**, escolha a saída de som (caixas de som, fone,
   HDMI). O medidor fica verde quando detecta voz.
2. Aperte **Instalar e iniciar** na primeira vez, ou **Iniciar legendas** nas próximas.
3. Dê play no vídeo.

### Modo leitura de tela
Para vídeos com legenda **gravada na imagem**, aquelas que não dá para desligar no player.

1. Escolha **Ler legenda da tela**, a língua da legenda do vídeo e a língua da tradução.
2. Dê play no vídeo e aperte **Marcar área**. Arraste um retângulo em volta de onde a
   legenda aparece, pegando a faixa toda com uma folga em cima e embaixo.
3. Aperte **Instalar e iniciar** ou **Iniciar legendas**. A tradução aparece cerca de
   0,5 s depois de cada legenda nova e some quando ela some.

Funciona com o player em janela ou em tela cheia, e funciona melhor com legenda clara
(branca ou amarela) com contorno.

### Ajustes
A engrenagem abre os ajustes ao lado da janela: tamanho, altura e fundo da legenda,
modelo de voz, sensibilidade do detector de voz, processamento na GPU ou CPU e a tela de
modelos, onde dá para baixar outros ou remover os que não usa.

<div align="center">
<img src="docs/assets/ajustes.png" width="640" alt="Janela com os ajustes abertos">
</div>

## Línguas

| Modo | Quantas | Línguas |
|---|---|---|
| Leitura de tela (lê) | 48 | Inglês, espanhol, francês, alemão, italiano, russo, japonês, chinês, coreano, africâner, albanês, árabe, basco, bielorrusso, bósnio, búlgaro, catalão, croata, dinamarquês, eslovaco, estoniano, finlandês, galego, galês, grego, hindi, holandês, húngaro, indonésio, islandês, letão, lituano, macedônio, malaio, marati, norueguês, persa, polonês, português, romeno, sérvio, suaíli, sueco, tagalo, tailandês, tcheco, turco, ucraniano |
| Áudio (ouve) | 40 | Inglês, espanhol, francês, alemão, italiano, russo, japonês, chinês, coreano, árabe, bósnio, búlgaro, catalão, croata, dinamarquês, eslovaco, estoniano, finlandês, galego, grego, hebraico, hindi, holandês, húngaro, indonésio, letão, lituano, macedônio, malaio, norueguês, polonês, português, romeno, sueco, tagalo, tailandês, tcheco, turco, ucraniano, vietnamita |
| Destino (traduz para, nos dois modos) | 37 | Português (BR), inglês, espanhol, francês, alemão, italiano, russo, africâner, albanês, basco, bósnio, búlgaro, catalão, croata, dinamarquês, eslovaco, estoniano, finlandês, galego, galês, grego, hebraico, holandês, húngaro, indonésio, letão, lituano, macedônio, norueguês, polonês, romeno, sérvio, sueco, tcheco, turco, ucraniano, vietnamita |

Nos dois modos, línguas diferentes do inglês passam pelo inglês
(por exemplo, coreano → inglês → português). No áudio, isso deixa a legenda um pouco mais
lenta que com fala em inglês.

Algumas línguas pedem o modelo de voz medium ou maior (hebraico, lituano e letão pedem o
large-v3-turbo). A janela avisa quando o modelo escolhido é fraco para a língua.

| Download | Tamanho |
|---|---|
| Tradutor inglês → português | 863 MB |
| Tradutor de outra língua (ex.: coreano → inglês) | cerca de 280 MB (ocupa ~80 MB no disco) |
| Leitor de legendas (chinês, japonês, inglês e 40+ línguas latinas) | 31 MB |
| Leitor de coreano | 13 MB (mais o Leitor de legendas) |
| Leitor de cirílico, árabe, devanágari, grego ou tailandês | 7 a 8 MB cada (mais o Leitor de legendas) |
| Aceleração por placa NVIDIA (opcional) | 1,3 GB |

Um mesmo tradutor serve croata, sérvio e bósnio.

## Qual modelo de voz?

Os modelos terminados em `.en` e o `distil-large-v3` só entendem inglês. Para as outras
línguas, a janela mostra os modelos multilíngues, e você escolhe qual baixar.

Fala em inglês. Tempo de cada atualização da legenda, medido numa GTX 1650 Super:

| Modelo | Download | Tempo | Para quem |
|---|---|---|---|
| tiny.en | 78 MB | menor | PCs bem fracos (erra mais) |
| base.en | 148 MB | ~160 ms | PC sem placa de vídeo |
| **small.en** | 486 MB | ~390 ms | **recomendado** |
| medium.en | 1,5 GB | ~950 ms | mais preciso, mais lento |
| distil-large-v3 | 1,5 GB | ~1,2 s | placas fortes (RTX 3060 ou melhor) |

Outras línguas:

| Modelo | Download | Para quem |
|---|---|---|
| tiny | 78 MB | PCs bem fracos (erra mais) |
| base | 147 MB | PC sem placa de vídeo |
| **small** | 486 MB | **recomendado** |
| medium | 1,5 GB | mais preciso, mais lento |
| large-v3-turbo | 1,6 GB | o mais preciso, placas fortes (RTX 3060 ou melhor) |

## Linha de comando

```bash
./LegendaAoVivo-x86_64.AppImage --cli --debug --show-en   # sem janela, mostra os tempos
./LegendaAoVivo-x86_64.AppImage --list-sources            # lista as saídas de som
./LegendaAoVivo-x86_64.AppImage --cli --lang es --to pt    # fala em espanhol, legenda em português
```

No Windows, as mesmas opções valem para o `LegendaAoVivo.exe`, que fica em
`%LOCALAPPDATA%\Programs\Legenda ao vivo\`.

## Grátis para sempre, sem conta e sem token

Tudo é código aberto e roda no seu PC. Nada usa API paga, chave ou login.

| Parte | Ferramenta | Licença |
|---|---|---|
| Voz → texto | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) + modelos Whisper | MIT |
| Detector de voz | [Silero VAD](https://github.com/snakers4/silero-vad) (onnxruntime) | MIT |
| Leitura de legendas | [RapidOCR](https://github.com/RapidAI/RapidOCR) + modelos PaddleOCR, OpenCV | Apache-2.0 |
| Tradução | [Opus-MT](https://github.com/Helsinki-NLP/Opus-MT) via [CTranslate2](https://github.com/OpenNMT/CTranslate2) | CC-BY 4.0 / MIT |
| Aceleração GPU (opcional) | NVIDIA cuBLAS e cuDNN, baixados do PyPI | Licença NVIDIA (gratuita) |
| Interface e atalho | PyQt5, python-xlib (Linux) | GPL / LGPL |
| Captura de áudio | parec (PipeWire / PulseAudio) no Linux, [SoundCard](https://github.com/bastibe/SoundCard) (WASAPI) no Windows | LGPL / BSD-3 |

Os modelos vêm de servidores públicos (Hugging Face, Universidade de Helsinque,
ModelScope, PyPI), sem login. Depois de baixados, o app **não usa a internet**: ele foi
testado com a rede totalmente bloqueada. Guarde uma cópia da pasta de modelos (veja abaixo)
e ele continua funcionando mesmo que esses sites saiam do ar.

## Onde ficam os arquivos

| O quê | Linux | Windows |
|---|---|---|
| Configurações | `~/.config/legenda-ao-vivo/config.json` | `%APPDATA%\legenda-ao-vivo\config.json` |
| Modelos e aceleração GPU | `~/.local/share/legenda-ao-vivo/` | `%LOCALAPPDATA%\legenda-ao-vivo\` |
| Registro de mensagens | `~/.cache/legenda-ao-vivo/legenda.log` | `%LOCALAPPDATA%\legenda-ao-vivo\cache\legenda.log` |

## Perguntas frequentes

**Aparecem legendas quando só toca música.**
Em **Ajustes → Reconhecimento de voz**, diminua a **Sensibilidade**.

**A tradução no modo tela aparece acima da legenda, e não cobrindo.**
Isso acontece quando o sistema não deixa ler a janela que fica embaixo da legenda. O app
avisa quando isso acontece e continua funcionando, só que com a tradução logo acima da
legenda original.

**Funciona no Wayland?**
No Linux, ainda não: o app precisa de uma sessão X11. Na tela de login, escolha a sessão "X11" ou "Xorg".

**Como removo um modelo que não uso mais?**
Em **Ajustes**, abra a tela de modelos e clique em **Remover**.
