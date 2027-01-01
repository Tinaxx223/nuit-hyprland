#!/usr/bin/env bash
D="$(xdg-user-dir PICTURES)/Captures"; mkdir -p "$D"
F="$D/$(date +%Y-%m-%d_%H-%M-%S).png"
if [ "$1" = zone ]; then Z="$(slurp)" || exit 0; grim -g "$Z" "$F"; else grim "$F"; fi
wl-copy < "$F" && notify-send "Capture enregistrée" "$F"
