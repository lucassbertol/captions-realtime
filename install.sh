#!/usr/bin/env bash
# Instala a versão "código-fonte" num venv local e cria o ícone de 2 cliques.
# (Para distribuir, prefira o AppImage: ./build-appimage.sh)
# Os modelos NÃO são baixados aqui: na primeira vez o app abre a tela "Modelos"
# e você escolhe o que baixar. Tudo grátis, sem conta, chave ou token.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
command -v parec >/dev/null || { echo "Instale: sudo apt install pulseaudio-utils"; exit 1; }

python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q faster-whisper ctranslate2 sentencepiece numpy PyQt5 python-xlib \
  certifi pytest

chmod +x legenda.sh criar-atalho.sh build-appimage.sh
./criar-atalho.sh
echo "Pronto! Dê 2 cliques no ícone 'Legenda ao vivo' na Área de Trabalho."
