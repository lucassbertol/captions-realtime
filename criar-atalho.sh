#!/usr/bin/env bash
# Cria o ícone "Legenda ao vivo" na Área de Trabalho e no menu de aplicativos.
# Dois cliques no ícone abrem o app (sem terminal).
set -e
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
APPS="$HOME/.local/share/applications"
DESK="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
mkdir -p "$APPS"

write_entry() {
  cat > "$1" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=Legenda ao vivo
Comment=Legendas em português (BR) para qualquer vídeo em inglês
Exec="$DIR/legenda.sh"
Path=$DIR
Icon=$DIR/assets/icone.png
Terminal=false
Categories=AudioVideo;Video;
Keywords=legenda;caption;subtitle;tradução;
StartupWMClass=legenda-ao-vivo
EOF
  chmod +x "$1"
}

write_entry "$APPS/legenda-ao-vivo.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true

if [ -d "$DESK" ]; then
  write_entry "$DESK/legenda-ao-vivo.desktop"
  # Cinnamon/Nemo e GNOME: marca como confiável para abrir direto no 2 cliques
  gio set "$DESK/legenda-ao-vivo.desktop" metadata::trusted true 2>/dev/null || true
  echo "Ícone criado na Área de Trabalho ($DESK) e no menu de aplicativos."
else
  echo "Ícone criado no menu de aplicativos (procure 'Legenda ao vivo')."
fi
