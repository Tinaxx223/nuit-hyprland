#!/usr/bin/env bash
# Affiche fastfetch ; attend d'abord que la fenetre ait sa taille definitive
[ "@ACCUEIL@" = oui ] || exit 0
avant=""; pareil=0
for _ in {1..15}; do
  t="$(stty size 2>/dev/null)"
  if [ "$t" = "$avant" ]; then pareil=$((pareil + 1)); else pareil=0; fi
  [ "$pareil" -ge 3 ] && break
  avant="$t"; sleep 0.05
done
read -r H L <<< "${t:-24 80}"
if [ "$L" -ge @LMIN@ ] && [ "$H" -ge 23 ]; then exec fastfetch; fi
if [ "$L" -ge 44 ] && [ "$H" -ge 22 ]; then exec fastfetch --logo none; fi
if [ "$L" -ge 36 ] && [ "$H" -ge 9 ]; then exec fastfetch --logo none --structure title:os:wm:memory; fi
