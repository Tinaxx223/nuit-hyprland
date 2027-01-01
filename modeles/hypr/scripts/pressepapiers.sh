#!/usr/bin/env bash
C="$(cliphist list | wofi --cache-file /dev/null --dmenu --prompt 'Presse-papiers')" || exit 0
[ -n "$C" ] && printf '%s' "$C" | cliphist decode | wl-copy
