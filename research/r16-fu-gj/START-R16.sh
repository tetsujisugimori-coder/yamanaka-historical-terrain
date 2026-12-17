#!/bin/sh
cd "$(dirname "$0")" || exit
printf '%s\n' 'Open http://127.0.0.1:8016/R16-Yamanaka.html (Ctrl-C to stop)'
exec python3 -m http.server 8016 --bind 127.0.0.1
