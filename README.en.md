<div align="center">

<img src="docs/assets/logo.svg" width="112" alt="Legenda ao vivo logo">

# Legenda ao vivo

**Real-time translated subtitles for any video on your PC.**<br>
Free, offline, no account needed.

<a href="README.md"><img src="https://img.shields.io/badge/Português-ler_em_português-30333b?style=for-the-badge" alt="Ler em português"></a>
<a href="README.en.md"><img src="https://img.shields.io/badge/English-selected-3b82f6?style=for-the-badge" alt="English"></a>

<a href="https://github.com/lucassbertol/captions-realtime/releases/latest"><img src="https://img.shields.io/github/v/release/lucassbertol/captions-realtime?label=version&color=3b82f6" alt="Version"></a>
<img src="https://img.shields.io/badge/Windows-10_%7C_11-0078d4" alt="Windows 10 and 11">
<img src="https://img.shields.io/badge/Linux-x86__64-30a46c" alt="Linux x86_64">
<img src="https://img.shields.io/badge/100%25-offline-5b5bd6" alt="100% offline">
<img src="https://img.shields.io/badge/no_account-no_token-8a8f98" alt="No account, no token">

<br>
<a href="https://github.com/lucassbertol/captions-realtime/releases/latest"><img src="https://img.shields.io/badge/Download_for_Windows-0078d4?style=for-the-badge&logo=windows&logoColor=white" alt="Download for Windows"></a>
<a href="https://github.com/lucassbertol/captions-realtime/releases/latest"><img src="https://img.shields.io/badge/Download_the_AppImage_(Linux)-3b82f6?style=for-the-badge&logo=linux&logoColor=white" alt="Download the AppImage for Linux"></a>

</div>

<br>

| The video's own subtitle | With Legenda ao vivo |
|:---:|:---:|
| <img src="docs/assets/demo-antes.png" alt="Video with an English subtitle"> | <img src="docs/assets/demo-depois.png" alt="The same scene with the Portuguese translation covering the subtitle"> |

## About

**Legenda ao vivo** ("live subtitles") shows a translation of whatever is playing on your
computer as a subtitle on top of any window: a movie in VLC, a video in the browser, a
class, a live stream. Everything runs on your PC with open-source models, and once they
are downloaded it works **without internet**.

The app's interface is in Brazilian Portuguese. Button names below are given in
Portuguese, with their meaning in parentheses.

There are two modes:

- **Ouvir o áudio** (listen to the audio). It listens to the PC's sound, recognizes speech in
  40 languages, and shows the translation in the language you pick (Brazilian Portuguese by
  default) about 1 second after it is spoken.
- **Ler legenda da tela** (read on-screen subtitles). It reads subtitles burned into the
  video image in 48 languages, translates them into the language you pick, and draws the
  translation **over the original**.

## Highlights

- **One button.** Pick a mode and press **Instalar e iniciar** (install and start). The app
  shows what it will download, downloads it with a progress bar, and starts.
- **Downloads only what you use.** The app ships no models, and each language is a
  separate download.
- **TV-style subtitles.** Lines don't keep changing, the previous line is shown above, and
  there is a word limit on screen. **Ctrl+Alt+H** hides and shows the subtitle.
- **Fast on NVIDIA GPUs**, and it also works on the CPU alone.
- **A window that fits any screen**, from a small laptop to a large monitor.
- **Private.** Nothing you watch leaves your computer.

<div align="center">
<img src="docs/assets/janela-audio.png" width="250" alt="Window in audio mode">
&nbsp;
<img src="docs/assets/janela-tela.png" width="250" alt="Window in screen-reading mode">
&nbsp;
<img src="docs/assets/instalar.png" width="270" alt="Confirmation of what will be downloaded">
</div>

## Installation

### Windows

1. Download **`LegendaAoVivo-<version>-Windows-x64-Setup.exe`** from the
   [Releases](https://github.com/lucassbertol/captions-realtime/releases/latest) page.
2. Double-click it. It does not ask for an administrator password: it installs for your
   user only and adds a Start menu shortcut.
3. If **"Windows protected your PC"** shows up, click **More info → Run anyway**. The warning
   appears because the installer has no paid signature.

The installer is ~72 MB and bundles Python and every library (no models). To uninstall,
use **Settings → Apps**; it asks whether to delete the models too.

**Requirements:** Windows 10 (version 2004 or newer) or Windows 11, 64-bit.

### Linux

1. Download **`LegendaAoVivo-x86_64.AppImage`** from the
   [Releases](https://github.com/lucassbertol/captions-realtime/releases/latest) page.
2. Make it executable: right-click the file, open **Properties → Permissions** and check
   **Allow executing file as program**. From a terminal:
   ```bash
   chmod +x LegendaAoVivo-x86_64.AppImage
   ```
3. Double-click the file.

Nothing else to install: the AppImage bundles Python and every library (~170 MB, no
models).

**Requirements:** Linux x86_64 with an **X11** session (Cinnamon, Xfce, MATE, or KDE/GNOME
on X11) and `pactl`/`parec`, which most distributions already include. If they are
missing: `sudo apt install pulseaudio-utils`.

### Updating

Use **Ajustes → Sobre → Procurar atualizações** (or the tray icon menu). If there is a
new version, the app shows what changed and installs it in one click: on Windows the
installer replaces the files and reopens the app; on Linux the AppImage is swapped in place
and the app restarts. Settings and models are kept.

## Usage

### Audio mode
1. Choose **Ouvir o áudio**, the language spoken in the video (**Fala em**) and the
   target language (**Traduzir para**). In **Ouvir de** (listen from), pick the sound output
   (speakers, headphones, HDMI). The meter turns green when it detects speech.
2. Press **Instalar e iniciar** the first time, or **Iniciar legendas** (start subtitles)
   afterwards.
3. Play the video.

### Screen-reading mode
This mode is for videos whose subtitles are **burned into the image** and can't be turned
off in the player.

1. Choose **Ler legenda da tela**, then the video's subtitle language and the target
   language.
2. Play the video and press **Marcar área** (mark area). Drag a rectangle around where the
   subtitle appears, taking the whole strip with some margin above and below.
3. Press **Instalar e iniciar** or **Iniciar legendas**. The translation appears about
   0.5 s after each new subtitle and disappears when the subtitle disappears.

It works with the player in a window or full screen. It works best with light (white or
yellow) outlined subtitles.

### Settings
The gear icon opens the settings next to the window. You can change:
- the subtitle's size, position and background;
- the speech model;
- the voice detector's sensitivity;
- whether processing runs on the GPU or the CPU.

The settings also open the models screen, where you can download other models or remove
the ones you don't use.

<div align="center">
<img src="docs/assets/ajustes.png" width="640" alt="Window with settings open">
</div>

## Languages

| Mode | Count | Languages |
|---|---|---|
| Screen reading (reads) | 48 | English, Spanish, French, German, Italian, Russian, Japanese, Chinese, Korean, Afrikaans, Albanian, Arabic, Basque, Belarusian, Bosnian, Bulgarian, Catalan, Croatian, Czech, Danish, Dutch, Estonian, Finnish, Galician, Greek, Hindi, Hungarian, Icelandic, Indonesian, Latvian, Lithuanian, Macedonian, Malay, Marathi, Norwegian, Persian, Polish, Portuguese, Romanian, Serbian, Slovak, Swahili, Swedish, Tagalog, Thai, Turkish, Ukrainian, Welsh |
| Audio (listens to) | 40 | English, Spanish, French, German, Italian, Russian, Japanese, Chinese, Korean, Arabic, Bosnian, Bulgarian, Catalan, Croatian, Czech, Danish, Dutch, Estonian, Finnish, Galician, Greek, Hebrew, Hindi, Hungarian, Indonesian, Latvian, Lithuanian, Macedonian, Malay, Norwegian, Polish, Portuguese, Romanian, Slovak, Swedish, Tagalog, Thai, Turkish, Ukrainian, Vietnamese |
| Targets (translates into, both modes) | 37 | Portuguese (BR), English, Spanish, French, German, Italian, Russian, Afrikaans, Albanian, Basque, Bosnian, Bulgarian, Catalan, Croatian, Czech, Danish, Dutch, Estonian, Finnish, Galician, Greek, Hebrew, Hungarian, Indonesian, Latvian, Lithuanian, Macedonian, Norwegian, Polish, Romanian, Serbian, Slovak, Swedish, Turkish, Ukrainian, Vietnamese, Welsh |

In both modes, languages other than English are translated through English
(for example Korean → English → Portuguese). In audio mode this makes the subtitle a little
slower than with English speech.

Some languages need the medium speech model or a larger one (Hebrew, Lithuanian and Latvian
need large-v3-turbo). The window warns you when the chosen model is weak for the language.

| Download | Size |
|---|---|
| English → Portuguese translator | 863 MB |
| Translator for another language (e.g. Korean → English) | about 280 MB (~80 MB on disk) |
| Subtitle reader (Chinese, Japanese, English and 40+ Latin-script languages) | 31 MB |
| Korean reader | 13 MB (plus the Subtitle reader) |
| Cyrillic, Arabic, Devanagari, Greek or Thai reader | 7 to 8 MB each (plus the Subtitle reader) |
| NVIDIA GPU acceleration (optional) | 1.3 GB |

A single translator serves Croatian, Serbian and Bosnian.

## Which speech model?

Models ending in `.en` and `distil-large-v3` only understand English. For other
languages the window lists the multilingual models, and you choose which one to download.

English speech. Time for each subtitle update, measured on a GTX 1650 Super:

| Model | Download | Time | Best for |
|---|---|---|---|
| tiny.en | 78 MB | lowest | very weak PCs (less accurate) |
| base.en | 148 MB | ~160 ms | PCs without a graphics card |
| **small.en** | 486 MB | ~390 ms | **recommended** |
| medium.en | 1.5 GB | ~950 ms | more accurate, slower |
| distil-large-v3 | 1.5 GB | ~1.2 s | strong GPUs (RTX 3060 or better) |

Other languages:

| Model | Download | Best for |
|---|---|---|
| tiny | 78 MB | very weak PCs (less accurate) |
| base | 147 MB | PCs without a graphics card |
| **small** | 486 MB | **recommended** |
| medium | 1.5 GB | more accurate, slower |
| large-v3-turbo | 1.6 GB | most accurate, strong GPUs (RTX 3060 or better) |

## Command line

```bash
./LegendaAoVivo-x86_64.AppImage --cli --debug --show-en   # no window, prints timings
./LegendaAoVivo-x86_64.AppImage --list-sources            # lists sound outputs
./LegendaAoVivo-x86_64.AppImage --cli --lang es --to pt    # Spanish speech, Portuguese subtitles
```

On Windows the same options work with `LegendaAoVivo.exe`, found in
`%LOCALAPPDATA%\Programs\Legenda ao vivo\`.

## Free forever, no account, no token

Everything is open source and runs on your PC. Nothing uses a paid API, a key, or a login.

| Part | Tool | License |
|---|---|---|
| Speech → text | [faster-whisper](https://github.com/SYSTRAN/faster-whisper) + Whisper models | MIT |
| Voice detection | [Silero VAD](https://github.com/snakers4/silero-vad) (onnxruntime) | MIT |
| Subtitle reading | [RapidOCR](https://github.com/RapidAI/RapidOCR) + PaddleOCR models, OpenCV | Apache-2.0 |
| Translation | [Opus-MT](https://github.com/Helsinki-NLP/Opus-MT) via [CTranslate2](https://github.com/OpenNMT/CTranslate2) | CC-BY 4.0 / MIT |
| GPU acceleration (optional) | NVIDIA cuBLAS and cuDNN, downloaded from PyPI | NVIDIA license (free) |
| Interface and hotkey | PyQt5, python-xlib (Linux) | GPL / LGPL |
| Audio capture | parec (PipeWire / PulseAudio) on Linux, [SoundCard](https://github.com/bastibe/SoundCard) (WASAPI) on Windows | LGPL / BSD-3 |

Models come from public servers (Hugging Face, University of Helsinki, ModelScope, PyPI)
with no login. Once they are downloaded, the app **does not use the internet**; it was
tested with the network fully blocked. Keep a copy of the models folder (see below) and it
keeps working even if those sites go offline.

## Where files live

| What | Linux | Windows |
|---|---|---|
| Settings | `~/.config/legenda-ao-vivo/config.json` | `%APPDATA%\legenda-ao-vivo\config.json` |
| Models and GPU acceleration | `~/.local/share/legenda-ao-vivo/` | `%LOCALAPPDATA%\legenda-ao-vivo\` |
| Message log | `~/.cache/legenda-ao-vivo/legenda.log` | `%LOCALAPPDATA%\legenda-ao-vivo\cache\legenda.log` |

## FAQ

**Subtitles appear when only music is playing.**
Go to **Ajustes → Reconhecimento de voz** (Settings → Speech recognition) and lower the
**Sensibilidade** (sensitivity).

**In screen mode the translation appears above the subtitle instead of covering it.**
This happens when the system doesn't allow reading the window underneath. The app tells
you when this happens and keeps working, with the translation just above the original.

**Does it work on Wayland?**
On Linux, not yet: the app needs an X11 session. On the login screen, choose the "X11" or "Xorg"
session.

**How do I remove a model I no longer use?**
In **Ajustes** (settings), open the models screen and click **Remover** (remove).
