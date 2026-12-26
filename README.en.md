<div align="center">

<img src="docs/assets/logo.svg" width="96" alt="Legenda ao vivo logo">

# Legenda ao vivo

Real-time translated subtitles for any video on your computer.<br>
Free, offline and no account needed.

[Português](README.md) · **English**

[![Version](https://img.shields.io/github/v/release/lucassbertol/captions-realtime?label=version&color=3b82f6)](https://github.com/lucassbertol/captions-realtime/releases/latest)
![Windows 10 and 11](https://img.shields.io/badge/Windows-10_%7C_11-0078d4)
![Linux x86_64](https://img.shields.io/badge/Linux-x86__64-30a46c)

</div>

| Original subtitle | With Legenda ao vivo |
|:---:|:---:|
| <img src="docs/assets/demo-antes.png" alt="Video with an English subtitle"> | <img src="docs/assets/demo-depois.png" alt="The same scene with the Portuguese translation covering the subtitle"> |

## About

Legenda ao vivo shows a translation of whatever is playing on your computer as a subtitle
on top of any window: a video player, the browser, a class or a live stream. The models
run on your own computer and, once downloaded, the app works without internet.

It has two modes:

- **Listen to audio:** recognizes speech from the computer's sound and shows the
  translation about 1 second later.
- **Read on-screen subtitles:** reads the subtitle burned into the video and shows the
  translation over it.

The interface is in Portuguese (BR).

<div align="center">
<img src="docs/assets/janela-audio.png" width="300" alt="Window in audio mode">
&nbsp;&nbsp;
<img src="docs/assets/janela-tela.png" width="300" alt="Window in screen reading mode">
</div>

## Features

- 40 languages in audio mode, 48 in screen mode and 37 translation languages.
- Downloads only the models for the chosen language, showing the size first.
- Uses an NVIDIA graphics card when available and also runs on the CPU alone.
- The **Ctrl+Alt+H** shortcut hides and shows the subtitle.
- Updates from within the app, in **Ajustes → Sobre** (Settings → About).
- Nothing you watch leaves your computer.

## Installation

Download the file for your system from the
[Releases](https://github.com/lucassbertol/captions-realtime/releases/latest) page.

**Windows 10 (2004 or newer) and 11, 64-bit:** run
`LegendaAoVivo-<version>-Windows-x64-Setup.exe`. It installs for your user only, without
administrator rights. If "Windows protected your PC" appears, click
**More info → Run anyway**.

**Linux x86_64 with an X11 session:** make the AppImage executable and open it.

```bash
chmod +x LegendaAoVivo-x86_64.AppImage
./LegendaAoVivo-x86_64.AppImage
```

Both include everything the app needs. On Linux, audio capture uses `pactl` and `parec`,
which ship with most distributions (`sudo apt install pulseaudio-utils` if missing).

## Usage

**Audio mode**

1. Choose **Ouvir o áudio**, the spoken language (**Fala em**) and the translation
   language (**Traduzir para**).
2. Click **Instalar e iniciar**. The first time, the app downloads the models it needs.
3. Play the video.

**Screen reading mode**

1. Choose **Ler legenda da tela**, the subtitle language and the translation language.
2. With the video open, click **Marcar área** and select the strip where the subtitle
   appears.
3. Click **Instalar e iniciar**.

The gear icon opens the settings: subtitle size and position, speech model, graphics card
use and the list of downloaded models.

<div align="center">
<img src="docs/assets/ajustes.png" width="620" alt="Window with the settings open">
</div>

## Languages

<details>
<summary>See all languages</summary>

<br>

| Mode | Languages |
|---|---|
| Audio (40) | English, Spanish, French, German, Italian, Russian, Japanese, Chinese, Korean, Arabic, Bosnian, Bulgarian, Catalan, Croatian, Czech, Danish, Dutch, Estonian, Finnish, Galician, Greek, Hebrew, Hindi, Hungarian, Indonesian, Latvian, Lithuanian, Macedonian, Malay, Norwegian, Polish, Portuguese, Romanian, Slovak, Swedish, Tagalog, Thai, Turkish, Ukrainian, Vietnamese |
| Screen reading (48) | English, Spanish, French, German, Italian, Russian, Japanese, Chinese, Korean, Afrikaans, Albanian, Arabic, Basque, Belarusian, Bosnian, Bulgarian, Catalan, Croatian, Czech, Danish, Dutch, Estonian, Finnish, Galician, Greek, Hindi, Hungarian, Icelandic, Indonesian, Latvian, Lithuanian, Macedonian, Malay, Marathi, Norwegian, Persian, Polish, Portuguese, Romanian, Serbian, Slovak, Swahili, Swedish, Tagalog, Thai, Turkish, Ukrainian, Welsh |
| Translation (37) | Portuguese (BR), English, Spanish, French, German, Italian, Russian, Afrikaans, Albanian, Basque, Bosnian, Bulgarian, Catalan, Croatian, Czech, Danish, Dutch, Estonian, Finnish, Galician, Greek, Hebrew, Hungarian, Indonesian, Latvian, Lithuanian, Macedonian, Norwegian, Polish, Romanian, Serbian, Slovak, Swedish, Turkish, Ukrainian, Vietnamese, Welsh |

Translations between two languages other than English go through English. Some languages
need the `medium` speech model or larger; the window tells you when that is the case.

</details>

## Built with

[faster-whisper](https://github.com/SYSTRAN/faster-whisper) (speech recognition),
[Opus-MT](https://github.com/Helsinki-NLP/Opus-MT) with
[CTranslate2](https://github.com/OpenNMT/CTranslate2) (translation),
[RapidOCR](https://github.com/RapidAI/RapidOCR) (screen reading),
[Silero VAD](https://github.com/snakers4/silero-vad) (voice detection) and PyQt5
(interface). All are open source and need no API key or login.
