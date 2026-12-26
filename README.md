<div align="center">

<img src="docs/assets/logo.svg" width="96" alt="Logo do Legenda ao vivo">

# Legenda ao vivo

Legendas traduzidas em tempo real para qualquer vídeo no seu computador.<br>
Gratuito, offline e sem conta.

**Português** · [English](README.en.md)

[![Versão](https://img.shields.io/github/v/release/lucassbertol/captions-realtime?label=vers%C3%A3o&color=3b82f6)](https://github.com/lucassbertol/captions-realtime/releases/latest)
![Windows 10 e 11](https://img.shields.io/badge/Windows-10_%7C_11-0078d4)
![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-30a46c)

</div>

| Legenda original | Com o Legenda ao vivo |
|:---:|:---:|
| <img src="docs/assets/demo-antes.png" alt="Vídeo com legenda em inglês"> | <img src="docs/assets/demo-depois.png" alt="A mesma cena com a tradução em português cobrindo a legenda"> |

## Sobre

O Legenda ao vivo mostra a tradução do que passa no seu computador como uma legenda por
cima de qualquer janela: player de vídeo, navegador, aula ou transmissão ao vivo. Os
modelos rodam no próprio computador e, depois de baixados, o app funciona sem internet.

Ele tem dois modos:

- **Ouvir o áudio:** reconhece a fala do som do computador e mostra a tradução cerca de
  1 segundo depois.
- **Ler legenda da tela:** lê a legenda gravada na imagem do vídeo e mostra a tradução
  por cima dela.

<div align="center">
<img src="docs/assets/janela-audio.png" width="300" alt="Janela no modo áudio">
&nbsp;&nbsp;
<img src="docs/assets/janela-tela.png" width="300" alt="Janela no modo leitura de tela">
</div>

## Recursos

- 40 línguas no modo áudio, 48 no modo de tela e 37 línguas de tradução.
- Baixa só os modelos da língua escolhida, com o tamanho informado antes.
- Usa a placa de vídeo NVIDIA quando existe e também funciona só no processador.
- O atalho **Ctrl+Alt+H** esconde e mostra a legenda.
- Atualização pelo próprio app, em **Ajustes → Sobre**.
- Nada do que você assiste sai do computador.

## Instalação

Baixe o arquivo do seu sistema na página de
[Releases](https://github.com/lucassbertol/captions-realtime/releases/latest).

**Windows 10 (2004 ou mais novo) e 11, 64 bits:** execute o
`LegendaAoVivo-<versão>-Windows-x64-Setup.exe`. Ele instala só para o seu usuário, sem
pedir administrador. Se aparecer "O Windows protegeu o computador", clique em
**Mais informações → Executar assim mesmo**.

**Linux x86_64 com sessão X11:** dê permissão de execução ao AppImage e abra o arquivo.

```bash
chmod +x LegendaAoVivo-x86_64.AppImage
./LegendaAoVivo-x86_64.AppImage
```

Os dois já trazem tudo o que o app precisa. No Linux, a captura de som usa `pactl` e
`parec`, que vêm na maioria das distribuições (`sudo apt install pulseaudio-utils` se
faltarem).

## Como usar

**Modo áudio**

1. Escolha **Ouvir o áudio**, a língua falada (**Fala em**) e a da tradução
   (**Traduzir para**).
2. Clique em **Instalar e iniciar**. Na primeira vez, o app baixa os modelos necessários.
3. Dê play no vídeo.

**Modo leitura de tela**

1. Escolha **Ler legenda da tela**, a língua da legenda e a da tradução.
2. Com o vídeo aberto, clique em **Marcar área** e selecione a faixa onde a legenda aparece.
3. Clique em **Instalar e iniciar**.

A engrenagem abre os ajustes: tamanho e posição da legenda, modelo de voz, uso da placa de
vídeo e a lista de modelos baixados.

<div align="center">
<img src="docs/assets/ajustes.png" width="620" alt="Janela com os ajustes abertos">
</div>

## Línguas

<details>
<summary>Ver todas as línguas</summary>

<br>

| Modo | Línguas |
|---|---|
| Áudio (40) | Inglês, espanhol, francês, alemão, italiano, russo, japonês, chinês, coreano, árabe, bósnio, búlgaro, catalão, croata, dinamarquês, eslovaco, estoniano, finlandês, galego, grego, hebraico, hindi, holandês, húngaro, indonésio, letão, lituano, macedônio, malaio, norueguês, polonês, português, romeno, sueco, tagalo, tailandês, tcheco, turco, ucraniano, vietnamita |
| Leitura de tela (48) | Inglês, espanhol, francês, alemão, italiano, russo, japonês, chinês, coreano, africâner, albanês, árabe, basco, bielorrusso, bósnio, búlgaro, catalão, croata, dinamarquês, eslovaco, estoniano, finlandês, galego, galês, grego, hindi, holandês, húngaro, indonésio, islandês, letão, lituano, macedônio, malaio, marati, norueguês, persa, polonês, português, romeno, sérvio, suaíli, sueco, tagalo, tailandês, tcheco, turco, ucraniano |
| Tradução (37) | Português (BR), inglês, espanhol, francês, alemão, italiano, russo, africâner, albanês, basco, bósnio, búlgaro, catalão, croata, dinamarquês, eslovaco, estoniano, finlandês, galego, galês, grego, hebraico, holandês, húngaro, indonésio, letão, lituano, macedônio, norueguês, polonês, romeno, sérvio, sueco, tcheco, turco, ucraniano, vietnamita |

Traduções entre duas línguas que não são o inglês passam pelo inglês. Algumas línguas
precisam do modelo de voz `medium` ou maior; a janela avisa quando é o caso.

</details>

## Tecnologias

[faster-whisper](https://github.com/SYSTRAN/faster-whisper) (reconhecimento de fala),
[Opus-MT](https://github.com/Helsinki-NLP/Opus-MT) com
[CTranslate2](https://github.com/OpenNMT/CTranslate2) (tradução),
[RapidOCR](https://github.com/RapidAI/RapidOCR) (leitura da tela),
[Silero VAD](https://github.com/snakers4/silero-vad) (detecção de voz) e PyQt5 (interface).
Todos são de código aberto e não exigem chave de API nem login.
