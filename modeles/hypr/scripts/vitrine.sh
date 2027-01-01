#!/usr/bin/env bash
# A lancer sur un bureau vide
focus() { hyprctl dispatch "hl.dsp.focus({ direction = \"$1\" })" >/dev/null; sleep 0.3; }
kitty & sleep 1.2
kitty cava & sleep 1.2
kitty btop & sleep 1.2
focus left
thunar &
