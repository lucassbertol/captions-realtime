#!/usr/bin/env bash
# Inicia a legenda ao vivo. Sem opções abre a janela; ex. terminal: ./legenda.sh --cli --debug
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
PY="$DIR/.venv/bin/python"

say_error() {  # mostra o erro numa janela quando aberto por 2 cliques
  echo "$1" >&2
  if [ ! -t 1 ]; then
    command -v zenity >/dev/null && zenity --error --title="Legenda ao vivo" --text="$1" && return
    command -v notify-send >/dev/null && notify-send "Legenda ao vivo" "$1"
  fi
}
[ -x "$PY" ] || { say_error "Falta instalar. Abra um terminal e rode: $DIR/install.sh"; exit 1; }
export HF_HUB_DISABLE_TELEMETRY=1  # nada é enviado a lugar nenhum

cd "$DIR"
if [ -t 1 ]; then
  exec "$PY" -m legenda "$@"
fi
# aberto por 2 cliques (sem terminal): guarda as mensagens num log
LOG="${XDG_CACHE_HOME:-$HOME/.cache}/legenda-ao-vivo/legenda.log"
mkdir -p "$(dirname "$LOG")"
exec "$PY" -m legenda "$@" >"$LOG" 2>&1
