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
gh auth setup-git
EXISTE=0; if gh repo view "$QUI/$NOM" >/dev/null 2>&1; then EXISTE=1; fi
[ -d .git ] || git init -q -b main
URL="${NUIT_GIT_URL:-https://github.com/$QUI/$NOM.git}"
if [ "$EXISTE" = 1 ]; then
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "$URL"
  git fetch -q origin main || stop "Impossible de lire le depot en ligne."
  # fichiers envoyes par le site web : on repart de l'historique en ligne, avec les fichiers de ce dossier
  if ! git rev-parse -q --verify HEAD >/dev/null || { ! git merge-base --is-ancestor origin/main HEAD && git merge-base --is-ancestor HEAD origin/main; }; then
    git reset -q origin/main
    git ls-files -z --deleted | xargs -0 -r git checkout -q --   # garde ce qui n'existe qu'en ligne
  elif ! git merge-base --is-ancestor origin/main HEAD; then
    stop "Le depot en ligne a change depuis ce PC. Recupere d'abord : git stash && git pull --rebase origin main && git stash pop"
  fi
fi
git config user.name >/dev/null || git config user.name "$QUI"
git config user.email >/dev/null || git config user.email "$NUM+$QUI@users.noreply.github.com"
# tes reglages restent sur ton PC : le depot est le meme pour tout le monde
rm -f reglages-defaut.json outils/exporter-mes-reglages.sh
rm -f fonds/1-lac.jpg fonds/2-brume.jpg   # anciens fonds, remplaces
git add -A
# nouvelle version si le theme a change depuis la derniere : c'est ce que « Verifier » compare dans les Reglages
if git cat-file -e HEAD:VERSION 2>/dev/null && git diff --cached --quiet -- VERSION \
   && ! git diff --cached --quiet -- app modeles fonds install.sh outils/bashrc-nuit.sh; then
  v="$(head -1 VERSION)"; v="${v%.*}.$(( ${v##*.} + 1 ))"
  read -rp "Nouvelle version $v. Qu'est-ce qui change, en une phrase ? " quoi
  printf '%s\n%s\n' "$v" "${quoi:-Petites ameliorations.}" > VERSION; git add VERSION
fi
git diff --cached --quiet || git commit -q -m "${1:-Mise a jour du theme Nuit}"
if [ "$EXISTE" = 1 ]; then echo "Fichiers modifies (A ajoute, M modifie, D supprime) :"; git --no-pager diff --name-status --no-renames origin/main HEAD; fi
read -rp "Publier ce dossier en PUBLIC sur github.com/$QUI/$NOM ? [o/N] " r; [[ "$r" =~ ^[oOyY] ]] || stop "Rien n'a ete publie."
if [ "$EXISTE" = 1 ]; then git push -q -u origin main
else gh repo create "$NOM" --public --source . --remote origin --push --description "Un bureau Hyprland complet : theme, application de reglages et installateur"; fi
# ce PC a deja ces fichiers ? alors il est a jour
N="$HOME/.local/share/nuit"
if diff -rq modeles "$N/modeles" >/dev/null 2>&1 && diff -q app/reglages.py "$N/reglages.py" >/dev/null 2>&1 \
   && diff -q app/generer.py "$N/generer.py" >/dev/null 2>&1 && diff -q app/panneau.py "$N/panneau.py" >/dev/null 2>&1; then
  cp VERSION "$N/VERSION"; echo "$QUI/$NOM main" > "$N/depot"
fi
echo "En ligne : https://github.com/$QUI/$NOM"
