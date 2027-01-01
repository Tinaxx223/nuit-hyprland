#!/usr/bin/env bash
C="$(printf '󰌾  Verrouiller\n󰍃  Se déconnecter\n󰒲  Veille\n󰜉  Redémarrer\n󰐥  Éteindre\n' | wofi --cache-file /dev/null --dmenu --prompt 'Session' --width 320 --height 330)" || exit 0
case "$C" in
  *Verrouiller*) pidof hyprlock || hyprlock ;;
  *connecter*)   hyprctl dispatch 'hl.dsp.exit()' ;;
  *Veille*)      systemctl suspend ;;
  *marrer*)      systemctl reboot ;;
  *teindre*)     systemctl poweroff ;;
esac
