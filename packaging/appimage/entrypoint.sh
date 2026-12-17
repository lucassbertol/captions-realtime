#! /bin/bash
# Abre a Legenda ao vivo. Sem terminal (2 cliques), as mensagens vão para um log.
export HF_HUB_DISABLE_TELEMETRY=1
if [ -t 1 ]; then
    exec "$APPDIR/opt/python3.12/bin/python3.12" -I -m legenda "$@"
fi
LOG="${XDG_CACHE_HOME:-$HOME/.cache}/legenda-ao-vivo/legenda.log"
mkdir -p "$(dirname "$LOG")"
exec "$APPDIR/opt/python3.12/bin/python3.12" -I -m legenda "$@" >"$LOG" 2>&1
