#!/usr/bin/env bash
# Copie tes reglages actuels dans le depot : les nouvelles installations auront le meme rendu.
# Ne sont PAS copies : clavier, ecrans, applications et logo personnel (propres a chaque PC).
set -euo pipefail
ICI="$(cd "$(dirname "$0")/.." && pwd)"; J="$HOME/.config/nuit/reglages.json"
[ -f "$J" ] || { echo "Aucun reglage trouve : ouvre d'abord l'application Reglages."; exit 1; }
python3 - "$J" "$ICI/reglages-defaut.json" <<'PY'
import json, sys
c = json.load(open(sys.argv[1], encoding="utf-8"))
for k in ("clavier", "variante", "ecrans", "logo_image", "accent_auto", "app_terminal", "app_navigateur", "app_fichiers"): c.pop(k, None)
json.dump(c, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("Reglages copies dans reglages-defaut.json")
PY
