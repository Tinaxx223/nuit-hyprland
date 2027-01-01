#!/usr/bin/env bash
# Publie ce dossier sur GitHub (cree le depot public la premiere fois).
set -euo pipefail
cd "$(dirname "$0")/.."
NOM="nuit-hyprland"
stop() { echo "!! $*"; exit 1; }
for c in git gh; do command -v "$c" >/dev/null || stop "Installe d'abord : sudo pacman -Syu --needed git github-cli"; done
gh auth status >/dev/null 2>&1 || gh auth login --hostname github.com --git-protocol https --web
QUI="$(gh api user --jq .login)"; NUM="$(gh api user --jq .id)"
echo "Compte GitHub : $QUI"
if [ "$QUI" != Tinaxx223 ]; then
  read -rp "Ce n'est pas Tinaxx223. Adapter les liens a $QUI ? [o/N] " r; [[ "$r" =~ ^[oOyY] ]] || stop "Annule."
  sed -i "s#Tinaxx223#$QUI#g" README.md install.sh
fi
bash outils/exporter-mes-reglages.sh || true
gh auth setup-git
[ -d .git ] || git init -q -b main
git config user.name >/dev/null || git config user.name "$QUI"
git config user.email >/dev/null || git config user.email "$NUM+$QUI@users.noreply.github.com"
git add -A; git diff --cached --quiet || git commit -q -m "${1:-Mise a jour du theme Nuit}"
read -rp "Publier ce dossier en PUBLIC sur github.com/$QUI/$NOM ? [o/N] " r; [[ "$r" =~ ^[oOyY] ]] || stop "Rien n'a ete publie."
if gh repo view "$QUI/$NOM" >/dev/null 2>&1; then
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$QUI/$NOM.git"
  git push -u origin main
else gh repo create "$NOM" --public --source . --remote origin --push --description "Un bureau Hyprland complet : theme, application de reglages et installateur"; fi
echo "En ligne : https://github.com/$QUI/$NOM"
