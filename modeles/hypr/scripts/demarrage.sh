#!/usr/bin/env bash
if command -v awww-daemon >/dev/null; then awww-daemon >/dev/null 2>&1 &
elif command -v swww-daemon >/dev/null; then swww-daemon >/dev/null 2>&1 & fi
waybar >/dev/null 2>&1 &
swaync >/dev/null 2>&1 &
hypridle >/dev/null 2>&1 &
wl-paste --watch cliphist store >/dev/null 2>&1 &
for a in /usr/libexec/hyprpolkitagent /usr/lib/hyprpolkitagent/hyprpolkitagent /usr/lib/hyprpolkitagent \
         /usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1 /usr/libexec/polkit-gnome-authentication-agent-1 \
         /usr/lib/policykit-1-gnome/polkit-gnome-authentication-agent-1 /usr/libexec/polkit-mate-authentication-agent-1 \
         /usr/lib/polkit-kde-authentication-agent-1; do
  if [ -f "$a" ] && [ -x "$a" ]; then "$a" >/dev/null 2>&1 & break; fi
done
gsettings set org.gnome.desktop.interface color-scheme prefer-dark
sleep 0.3
for d in /usr/share/themes ~/.local/share/themes ~/.themes; do
  if [ -d "$d/adw-gtk3-dark" ]; then gsettings set org.gnome.desktop.interface gtk-theme adw-gtk3-dark; fi
done
gsettings set org.gnome.desktop.interface icon-theme Papirus-Dark
sleep 1
python3 ~/.local/share/nuit/generer.py --demarrage
~/.config/hypr/scripts/fond.sh actuel
