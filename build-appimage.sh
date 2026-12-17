#!/usr/bin/env bash
# Gera dist/LegendaAoVivo-x86_64.AppImage (sem modelos: o app baixa o que o usuário escolher).
# Usa só ferramentas grátis: python-appimage (PyPI) e os pacotes do requirements.txt.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
if [ ! -x .venv-build/bin/python-appimage ]; then
  python3 -m venv .venv-build
  .venv-build/bin/pip install -q python-appimage
fi
rm -rf build/appimage dist/LegendaAoVivo-*.AppImage
mkdir -p build/appimage dist
cp packaging/appimage/*.{txt,sh,desktop,xml} build/appimage/
cp assets/icone.png build/appimage/legenda-ao-vivo.png
find legenda -name __pycache__ -prune -exec rm -rf {} +
# monta a pasta AppDir (Python 3.12 + bibliotecas + app) ...
cd build
rm -rf "Legenda ao vivo-x86_64" LegendaAoVivo-x86_64
PYTHONPATH="$DIR" "$DIR/.venv-build/bin/python-appimage" build app -p 3.12 -n LegendaAoVivo \
  --no-packaging "$DIR/build/appimage"
mv "Legenda ao vivo-x86_64" LegendaAoVivo-x86_64  # nome vem do .desktop
# ... tira o que não é usado em tempo de execução ...
APPDIR="$DIR/build/LegendaAoVivo-x86_64"
SITE=$(echo "$APPDIR"/opt/python3.12/lib/python3.12/site-packages)
rm -rf "$SITE"/pip "$SITE"/pip-*
python3 "$DIR/packaging/appimage/trim.py" "$SITE"
find "$APPDIR" -name __pycache__ -prune -exec rm -rf {} +
# ... e empacota com o appimagetool oficial (o python-appimage já baixou ele)
TOOL=$("$DIR/.venv-build/bin/python-appimage" which appimagetool)
ARCH=x86_64 "$TOOL" --no-appstream "$APPDIR" "$DIR/dist/LegendaAoVivo-x86_64.AppImage"
chmod +x "$DIR/dist/LegendaAoVivo-x86_64.AppImage"
ls -lh "$DIR/dist/LegendaAoVivo-x86_64.AppImage"
rm -rf "$APPDIR"  # pasta intermediária (~560 MB)
