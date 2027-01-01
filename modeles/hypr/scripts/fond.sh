#!/usr/bin/env bash
# fond.sh suivant | actuel | /chemin/image
DIR="$HOME/.local/share/fonds"
LIEN="$HOME/.config/hypr/fond-actuel"
CUR="$(readlink -f "$LIEN" 2>/dev/null)"
case "${1:-suivant}" in
  actuel) N="$CUR" ;;
  suivant)
    mapfile -t L < <(find -L "$DIR" -type f \( -iname '*.jpg' -o -iname '*.jpeg' -o -iname '*.png' -o -iname '*.webp' \) | sort)
    [ "${#L[@]}" -gt 0 ] || exit 1
    N="${L[0]}"
    for i in "${!L[@]}"; do
      if [ "${L[$i]}" = "$CUR" ]; then N="${L[$(( (i + 1) % ${#L[@]} ))]}"; fi
    done ;;
  *) N="$(realpath "$1")" ;;
esac
[ -f "$N" ] || N="$DIR/1-montagne.jpg"
[ -f "$N" ] || N="$(find -L "$DIR" -type f | sort | head -1)"
ln -sfn "$N" "$LIEN"
if command -v awww >/dev/null; then awww img "$N" --transition-type grow --transition-duration 1
elif command -v swww >/dev/null; then swww img "$N" --transition-type grow --transition-duration 1
else pkill -x swaybg; setsid -f swaybg -m fill -i "$N" >/dev/null 2>&1; fi
