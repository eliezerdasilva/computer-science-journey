#!/bin/sh
set -eu
BIN="${1:-./build/sysmonitor}"
[ -x "$BIN" ] || { echo "Binário não encontrado: $BIN"; exit 1; }
command -v ldd >/dev/null 2>&1 && ldd "$BIN" >/dev/null
printf 'Smoke test estrutural concluído. Abra o app em uma sessão gráfica para validar widgets.\n'
