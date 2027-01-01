#!/usr/bin/env bash
wofi --cache-file /dev/null --dmenu --prompt Raccourcis --width 560 --height 620 >/dev/null < "$HOME/.local/share/nuit/aide.txt"
