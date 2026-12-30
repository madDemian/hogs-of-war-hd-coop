#!/bin/bash
# run.sh [program ...] : starts the game (or another Windows program) in the Wine of this folder
base="$(cd "$(dirname "$0")" && pwd)"
export WINEPREFIX="$base/prefix" WINEDEBUG="${WINEDEBUG:--all}" WINEDLLOVERRIDES="ddraw,winmm=n,b;mscoree,mshtml,winegstreamer=${EXTRA:+;$EXTRA}"
export WINE_COMPATDB="exe=warhogs_.exe;dxgi=dxmt"
cd "$base/game" || exit 1
[ $# -gt 0 ] && exec "$base/wine/bin/wine" "$@"
# one copy of the game at a time
if [ -f "$base/pid" ] && ps -p "$(cat "$base/pid")" -o command= 2>/dev/null | grep -qi warhogs; then exit 0; fi
echo $$ > "$base/pid"
# without another server's address the Mac runs one itself while the game is open
if grep -qi '^Server=127\.0\.0\.1' hogs.ini; then /usr/bin/python3 "$base/hogs-server.py" 47800 $$ > "$base/server.log" 2>&1 & fi
exec "$base/wine/bin/wine" warhogs_.exe > "$base/latest.log" 2>&1
