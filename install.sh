#!/usr/bin/env bash
# ============================================================================
#  Nuit - un bureau Hyprland complet, pret a l'emploi
#  https://github.com/Tinaxx223/nuit-hyprland
#
#  bash install.sh                installe tout (Hyprland, pilotes, theme)
#  bash install.sh --voir         montre ce qui serait fait, sans rien changer
#  bash install.sh --theme        met seulement a jour le theme et l'application
#  Options : --sans-pilotes  --oui (ne pose pas de question)
# ============================================================================
set -euo pipefail

DEPOT="${NUIT_DEPOT:-Tinaxx223/nuit-hyprland}"
BRANCHE="${NUIT_BRANCHE:-main}"
VERSION_MIN="0.55.0"            # premiere version de Hyprland avec la configuration Lua
CFG="$HOME/.config"; NUIT="$HOME/.local/share/nuit"; FONDS="$HOME/.local/share/fonds"
VOIR=0; THEME=0; PILOTES=1; OUI=0; TMP=""

titre() { printf '\n\033[1;36m==> %s\033[0m\n' "$*"; }
info()  { printf '    %s\n' "$*"; }
avis()  { printf '\033[1;33m /!\\ %s\033[0m\n' "$*"; }
stop()  { printf '\n\033[1;31m!! %s\033[0m\n' "$*" >&2; exit 1; }
demande() { # demande "question" -> 0 si oui (oui par defaut)
  [ "$OUI" -eq 1 ] && return 0
  local r; read -rp "    $1 [O/n] " r || return 1
  [[ -z "$r" || "$r" =~ ^[oOyY] ]]
}
a() { command -v "$1" >/dev/null 2>&1; }

# ------------------------------------------------------------------- systeme
ID_OS=""; NOM_OS=""; FAMILLE=""; CODE=""
detecter_systeme() {
  local f="${NUIT_OS_RELEASE:-/etc/os-release}" aime=""
  [ -r "$f" ] || stop "Systeme inconnu : /etc/os-release est absent."
  # shellcheck disable=SC1090
  eval "$( . "$f"; printf 'ID_OS=%q NOM_OS=%q CODE=%q aime=%q' "${ID:-}" "${PRETTY_NAME:-${NAME:-}}" "${VERSION_CODENAME:-}" "${ID_LIKE:-}")"
  case " $ID_OS $aime " in
    *" arch "*)                          FAMILLE=arch ;;
    *" ubuntu "*)                        FAMILLE=ubuntu ;;
    *" debian "*)                        FAMILLE=debian ;;
    *" fedora "*)                        FAMILLE=fedora ;;
    *" opensuse-tumbleweed "*|*" opensuse-slowroll "*) FAMILLE=suse ;;
    *" nixos "*) stop "NixOS se configure autrement (configuration.nix) : ce script ne convient pas." ;;
    *) stop "$NOM_OS n'est pas pris en charge. Systemes possibles : Arch, Debian 13+, Ubuntu 26.10+, Fedora, openSUSE Tumbleweed." ;;
  esac
  [ "$ID_OS" != rhel ] && [ "$ID_OS" != centos ] && [ "$ID_OS" != rocky ] && [ "$ID_OS" != almalinux ] || stop "$NOM_OS est trop ancien pour Hyprland."
  if [ -e /run/ostree-booted ]; then stop "Les systemes immuables (Silverblue, Bazzite...) ne sont pas pris en charge."; fi
}

LISTE=""
# "a|b" : prend le premier paquet qui existe
existe() {
  case "$FAMILLE" in
    arch)          pacman -Si "$1" >/dev/null 2>&1 || pacman -Sg "$1" >/dev/null 2>&1 ;;
    debian|ubuntu) LC_ALL=C apt-cache policy "$1" 2>/dev/null | grep -q 'Candidate: [^(]' ;;
    fedora|suse)
      if [ -z "$LISTE" ]; then
        info "Lecture de la liste des paquets..."
        if [ "$FAMILLE" = fedora ]; then LISTE="$(dnf -q repoquery --available --qf '%{name}\n' 2>/dev/null | sort -u)"
        else LISTE="$(LC_ALL=C zypper -n -q packages 2>/dev/null | awk -F'|' '{gsub(/ /,"",$3); print $3}' | sort -u)"; fi
      fi
      grep -Fxq -- "$1" <<< "$LISTE" ;;
  esac
}
installer() {
  [ $# -gt 0 ] || return 0
  case "$FAMILLE" in
    arch)   if [ "$OUI" -eq 1 ]; then sudo pacman -S --needed --noconfirm "$@"; else sudo pacman -S --needed "$@"; fi ;;
    debian) if [ "$CODE" = trixie ]; then sudo apt-get install -y -t trixie-backports "$@"; else sudo apt-get install -y "$@"; fi ;;
    ubuntu) sudo apt-get install -y "$@" ;;
    fedora) sudo dnf install -y "$@" ;;
    suse)   sudo zypper -n install "$@" ;;
  esac
}
version_hyprland() { # version proposee par les depots
  local v=""
  case "$FAMILLE" in
    arch)          v="$(LC_ALL=C pacman -Si hyprland 2>/dev/null | sed -n 's/^Version *: //p' | head -1)" ;;
    debian)        if [ "$CODE" = trixie ]; then v="$(apt-cache madison hyprland 2>/dev/null | awk -F'|' '/trixie-backports/{print $2; exit}')"; else v="$(LC_ALL=C apt-cache policy hyprland 2>/dev/null | sed -n 's/.*Candidate: //p')"; fi ;;
    ubuntu)        v="$(LC_ALL=C apt-cache policy hyprland 2>/dev/null | sed -n 's/.*Candidate: //p')" ;;
    fedora)        v="$(dnf -q repoquery --latest-limit=1 --qf '%{version}\n' hyprland 2>/dev/null | sort -V | tail -1)" ;;
    suse)          v="$(LC_ALL=C zypper -n -q info hyprland 2>/dev/null | sed -n 's/^Version *: //p' | head -1)" ;;
  esac
  printf '%s' "$v" | tr -d ' ' | sed 's/^[0-9]*://; s/[^0-9.].*//' || true
}
assez_recent() { [ -n "$1" ] && [ "$(printf '%s\n%s\n' "$VERSION_MIN" "$1" | sort -V | head -1)" = "$VERSION_MIN" ]; }

# ------------------------------------------------------------------- paquets
VITAUX=(); CONFORT=()
liste_paquets() {
  case "$FAMILLE" in
    arch)
      VITAUX=(hyprland waybar wofi kitty swaync python python-gobject gtk4 libadwaita libpulse networkmanager pipewire pipewire-pulse wireplumber ttf-jetbrains-mono-nerd "awww|swww|swaybg")
      CONFORT=(hyprlock hypridle hyprsunset "hyprpolkitagent|polkit-gnome" gtk4-layer-shell xdg-desktop-portal-hyprland xdg-desktop-portal-gtk qt5-wayland qt6-wayland fastfetch btop cava starship
        thunar gvfs tumbler thunar-archive-plugin file-roller firefox grim slurp wl-clipboard cliphist playerctl brightnessctl pavucontrol bluez bluez-utils blueman network-manager-applet
        pipewire-alsa libnotify dconf xdg-user-dirs adw-gtk-theme adwaita-icon-theme papirus-icon-theme noto-fonts noto-fonts-cjk noto-fonts-emoji) ;;
    debian|ubuntu)
      VITAUX=(hyprland waybar wofi kitty sway-notification-center python3 python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 pulseaudio-utils network-manager pipewire pipewire-pulse wireplumber "awww|swww|swaybg")
      CONFORT=(hyprlock hypridle hyprsunset "hyprpolkitagent|mate-polkit" gir1.2-gtk4layershell-1.0 xdg-desktop-portal-hyprland xdg-desktop-portal-gtk qtwayland5 qt6-wayland fastfetch btop cava starship
        thunar gvfs tumbler thunar-archive-plugin file-roller "firefox|firefox-esr" grim slurp wl-clipboard cliphist playerctl brightnessctl pavucontrol bluez blueman rfkill "network-manager-applet|network-manager-gnome"
        pipewire-alsa libspa-0.2-bluetooth libnotify-bin dconf-cli dconf-gsettings-backend xdg-user-dirs "adw-gtk3-theme|adw-gtk3" adwaita-icon-theme papirus-icon-theme fonts-noto-core fonts-noto-cjk fonts-noto-color-emoji curl xz-utils fontconfig) ;;
    fedora)
      VITAUX=(hyprland waybar wofi kitty SwayNotificationCenter python3 python3-gobject gtk4 libadwaita pulseaudio-utils NetworkManager pipewire pipewire-pulseaudio wireplumber "awww|swww|swaybg")
      CONFORT=(hyprlock hypridle hyprsunset "hyprpolkitagent|mate-polkit" gtk4-layer-shell xdg-desktop-portal-hyprland xdg-desktop-portal-gtk qt5-qtwayland qt6-qtwayland fastfetch btop cava starship
        Thunar gvfs tumbler thunar-archive-plugin file-roller firefox grim slurp wl-clipboard cliphist playerctl brightnessctl pavucontrol bluez blueman NetworkManager-wifi nm-connection-editor
        pipewire-alsa libnotify dconf xdg-user-dirs adw-gtk3-theme adwaita-icon-theme papirus-icon-theme google-noto-sans-fonts google-noto-sans-cjk-fonts google-noto-color-emoji-fonts curl xz fontconfig) ;;
    suse)
      VITAUX=(hyprland waybar wofi kitty "SwayNotificationCenter|swaync" python3 "python3-gobject|python313-gobject" "typelib-1_0-Gtk-4_0|gtk4" typelib-1_0-Adw-1 pulseaudio-utils NetworkManager pipewire pipewire-pulseaudio wireplumber "awww|swww|swaybg")
      CONFORT=(hyprlock hypridle hyprsunset "hyprpolkitagent|mate-polkit" "typelib-1_0-Gtk4LayerShell-1_0|gtk4-layer-shell" xdg-desktop-portal-hyprland xdg-desktop-portal-gtk fastfetch btop cava starship
        thunar gvfs tumbler file-roller MozillaFirefox grim slurp wl-clipboard cliphist playerctl brightnessctl pavucontrol bluez blueman "NetworkManager-connection-editor|nm-connection-editor"
        pipewire-alsa libnotify-tools dconf xdg-user-dirs adwaita-icon-theme papirus-icon-theme google-noto-sans-cjk-fonts noto-coloremoji-fonts curl xz fontconfig) ;;
  esac
}
CHOIX=(); ABSENTS=()
choisir() { # remplit CHOIX et ABSENTS
  local x p; CHOIX=(); ABSENTS=()
  for x in "$@"; do
    local ok=0 L; IFS='|' read -ra L <<< "$x"
    for p in "${L[@]}"; do if existe "$p"; then CHOIX+=("$p"); ok=1; break; fi; done
    [ "$ok" -eq 1 ] || ABSENTS+=("$x")
  done
}
preparer_depots() {
  case "$FAMILLE" in
    arch) if [ "$OUI" -eq 1 ]; then sudo pacman -Syu --noconfirm; else sudo pacman -Syu; fi ;;
    debian)
      if [ "$CODE" = trixie ] && ! grep -rqs 'trixie-backports' /etc/apt/sources.list /etc/apt/sources.list.d; then
        info "Ajout des backports officiels de Debian (Hyprland n'est pas dans Debian 13 de base)"
        printf 'Types: deb\nURIs: https://deb.debian.org/debian\nSuites: trixie-backports\nComponents: main\nSigned-By: /usr/share/keyrings/debian-archive-keyring.gpg\n' | sudo tee /etc/apt/sources.list.d/nuit-backports.sources >/dev/null
      fi
      sudo apt-get update ;;
    ubuntu) sudo apt-get update ;;
    fedora)
      a dnf || stop "dnf est introuvable."
      sudo dnf -y install dnf-plugins-core
      avis "Fedora ne fournit pas Hyprland : le depot communautaire COPR lionheartp/Hyprland va etre ajoute."
      demande "Ajouter ce depot ?" || stop "Annule."
      sudo dnf -y copr enable lionheartp/Hyprland ;;
    suse) sudo zypper refresh ;;
  esac
}

# ------------------------------------------------------------------- pilotes
CARTES=(); NV_ID=""; HYBRIDE=0
detecter_cartes() {
  local d v i; CARTES=(); NV_ID=""
  for d in "${NUIT_PCI:-/sys/bus/pci/devices}"/*; do
    [ -r "$d/class" ] || continue
    case "$(cat "$d/class")" in 0x03*) ;; *) continue ;; esac
    v="$(cat "$d/vendor")"; i="$(cat "$d/device")"
    case "$v" in
      0x1002) CARTES+=(amd) ;;
      0x8086) CARTES+=(intel) ;;
      0x10de) CARTES+=(nvidia); NV_ID="$i" ;;
      *)      CARTES+=(autre) ;;
    esac
  done
  if [ "${#CARTES[@]}" -gt 1 ] && [ -n "$NV_ID" ]; then HYBRIDE=1; fi
}
carte() { local c; for c in "${CARTES[@]}"; do [ "$c" = "$1" ] && return 0; done; return 1; }
secure_boot() { local f; for f in /sys/firmware/efi/efivars/SecureBoot-*; do [ -r "$f" ] && [ "$(od -An -t u1 -j4 -N1 "$f" 2>/dev/null | tr -d ' ')" = 1 ] && return 0; done; return 1; }
installer_pilotes() {
  local P=()
  titre "Pilotes graphiques : ${CARTES[*]:-aucune carte detectee}"
  case "$FAMILLE" in
    arch)          P=(mesa); carte amd && P+=(vulkan-radeon); carte intel && P+=(vulkan-intel intel-media-driver) ;;
    debian|ubuntu) P=(libgl1-mesa-dri mesa-vulkan-drivers mesa-va-drivers); carte intel && P+=(intel-media-va-driver) ;;
    fedora)        P=(mesa-dri-drivers mesa-vulkan-drivers) ;;
    suse)          P=(Mesa-dri); carte amd && P+=(libvulkan_radeon); carte intel && P+=(libvulkan_intel intel-media-driver) ;;
  esac
  choisir "${P[@]}"; installer "${CHOIX[@]}"
  [ -n "$NV_ID" ] || return 0
  if modinfo nvidia >/dev/null 2>&1; then info "Le pilote NVIDIA est deja installe."; return 0; fi
  if [ $((NV_ID)) -lt $((0x1e00)) ]; then
    avis "Cette carte NVIDIA date d'avant les RTX / GTX 16 : le pilote libre (nouveau) est conserve."; return 0
  fi
  if secure_boot; then avis "Secure Boot est actif : le pilote NVIDIA risque d'etre bloque s'il n'est pas signe."; fi
  demande "Installer le pilote NVIDIA officiel ?" || return 0
  case "$FAMILLE" in
    arch)
      P=(nvidia-open-dkms nvidia-utils egl-wayland libva-nvidia-driver); [ "$HYBRIDE" -eq 1 ] && P+=(nvidia-prime)
      local k; for k in /usr/lib/modules/*/pkgbase; do [ -r "$k" ] && P+=("$(cat "$k")-headers"); done
      choisir "${P[@]}"; installer "${CHOIX[@]}" ;;
    debian)
      if ! LC_ALL=C apt-cache policy nvidia-driver 2>/dev/null | grep -q 'Candidate: [^(]'; then
        printf 'Types: deb\nURIs: https://deb.debian.org/debian\nSuites: %s\nComponents: contrib non-free non-free-firmware\nSigned-By: /usr/share/keyrings/debian-archive-keyring.gpg\n' "${CODE:-sid}" | sudo tee /etc/apt/sources.list.d/nuit-nonfree.sources >/dev/null
        sudo apt-get update
      fi
      sudo apt-get install -y "linux-headers-$(dpkg --print-architecture)" nvidia-driver firmware-misc-nonfree ;;
    ubuntu) sudo apt-get install -y ubuntu-drivers-common && sudo ubuntu-drivers install ;;
    fedora)
      sudo dnf install -y "https://mirrors.rpmfusion.org/free/fedora/rpmfusion-free-release-$(rpm -E %fedora).noarch.rpm" "https://mirrors.rpmfusion.org/nonfree/fedora/rpmfusion-nonfree-release-$(rpm -E %fedora).noarch.rpm"
      sudo dnf install -y akmod-nvidia ;;
    suse) avis "Sur openSUSE, suis https://en.opensuse.org/SDB:NVIDIA_drivers pour le pilote NVIDIA."; return 0 ;;
  esac || { avis "Le pilote NVIDIA n'a pas pu etre installe. Le bureau marchera avec le pilote libre."; return 0; }
  echo "options nvidia_drm modeset=1" | sudo tee /etc/modprobe.d/nuit-nvidia.conf >/dev/null
}

# ------------------------------------------------------------------- fichiers
SRC=""
trouver_sources() {
  local ici; ici="$(cd "$(dirname "${BASH_SOURCE[0]:-.}")" 2>/dev/null && pwd || true)"
  if [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "$ici/app/generer.py" ]; then SRC="$ici"; return; fi
  titre "Telechargement du theme depuis github.com/$DEPOT"
  TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
  local u="https://github.com/$DEPOT/archive/refs/heads/$BRANCHE.tar.gz"
  if a curl; then curl -fsSL "$u" -o "$TMP/n.tgz"; elif a wget; then wget -qO "$TMP/n.tgz" "$u"; else stop "Il faut curl ou wget."; fi || stop "Telechargement impossible : $u"
  mkdir "$TMP/n"; tar xzf "$TMP/n.tgz" -C "$TMP/n" --strip-components=1
  SRC="$TMP/n"; [ -f "$SRC/app/generer.py" ] || stop "Le depot telecharge est incomplet."
}
installer_police() {
  fc-list 2>/dev/null | grep -qi 'JetBrainsMono Nerd Font' && return 0
  info "Police JetBrainsMono Nerd Font"
  local d="$HOME/.local/share/fonts/JetBrainsMonoNerd"; mkdir -p "$d"
  if curl -fsSL https://github.com/ryanoasis/nerd-fonts/releases/latest/download/JetBrainsMono.tar.xz | tar xJ -C "$d"; then fc-cache -f
  else avis "Police non telechargee : certaines icones de la barre manqueront."; fi
}
clavier() { # affiche "disposition variante"
  local f k v m
  for f in "$CFG/kxkbrc" "$HOME"/ancien-bureau-*/config/kxkbrc; do
    [ -f "$f" ] || continue
    k="$(sed -n 's/^LayoutList=//p' "$f" | head -1)"; v="$(sed -n 's/^VariantList=//p' "$f" | head -1)"
    [ -n "$k" ] && { echo "$k $v"; return; }
  done
  k="$(LC_ALL=C localectl status 2>/dev/null | sed -n 's/^ *X11 Layout: //p' || true)"; v="$(LC_ALL=C localectl status 2>/dev/null | sed -n 's/^ *X11 Variant: //p' || true)"
  [ -n "$k" ] && [ "$k" != "(unset)" ] && { echo "$k $v"; return; }
  m="$(sed -n 's/^KEYMAP=//p' /etc/vconsole.conf 2>/dev/null | tr -d '"' || true)"
  case "$m" in
    fr_CH*) echo "ch fr" ;; de_CH*|sg*) echo "ch" ;; fr*) echo "fr" ;; be*) echo "be" ;; de*) echo "de" ;; uk*) echo "gb" ;;
    it*) echo "it" ;; es*) echo "es" ;; pt*) echo "pt" ;; cf*) echo "ca" ;; *) echo "us" ;;
  esac
}
poser_theme() {
  titre "Installation du theme et de l'application"
  local sauve d premier=0; sauve="$HOME/nuit-sauvegarde-$(date +%Y%m%d-%H%M%S)"; mkdir -p "$sauve" "$CFG/nuit" "$NUIT" "$FONDS"
  for d in hypr waybar kitty wofi swaync cava fastfetch btop gtk-3.0 gtk-4.0 starship.toml nuit; do [ -e "$CFG/$d" ] && cp -a "$CFG/$d" "$sauve/"; done
  [ -f "$HOME/.bashrc" ] && cp -a "$HOME/.bashrc" "$sauve/bashrc"
  # une ancienne configuration .conf ou un autre theme ne doit pas se melanger au notre
  if [ -d "$CFG/hypr" ] && [ ! -f "$CFG/hypr/reglages.lua" ]; then mv "$CFG/hypr" "$sauve/hypr-deplace"; fi
  if [ -d "$NUIT/modeles" ]; then mv "$NUIT/modeles" "$sauve/modeles-precedents"; fi
  if [ -f "$NUIT/app.py" ]; then mv "$NUIT/app.py" "$sauve/"; fi
  cp -r "$SRC/modeles" "$NUIT/modeles"; cp "$SRC"/app/*.py "$NUIT/"
  cp "$SRC"/fonds/* "$FONDS/"; if [ -f "$FONDS/1-lac.jpg" ]; then mv "$FONDS/1-lac.jpg" "$sauve/"; fi
  # 2-brume a ete remplace par 2-sommet
  if [ "$(basename "$(readlink "$CFG/hypr/fond-actuel" 2>/dev/null)")" = 2-brume.jpg ]; then ln -sfn "$FONDS/2-sommet.jpg" "$CFG/hypr/fond-actuel"; fi
  if [ -f "$FONDS/2-brume.jpg" ]; then mv "$FONDS/2-brume.jpg" "$sauve/"; fi
  local J="$CFG/nuit/reglages.json" KB KV
  if [ ! -f "$J" ]; then
    premier=1; [ -f "$SRC/reglages-defaut.json" ] && cp "$SRC/reglages-defaut.json" "$J"
    read -r KB KV <<< "$(clavier)"
  fi
  premier="$(python3 - "$J" "$premier" "${KB:-}" "${KV:-}" <<'PY'
import json, os, sys
p, premier, kb, kv = sys.argv[1], sys.argv[2] == "1", sys.argv[3], sys.argv[4]
try: c = json.load(open(p, encoding="utf-8"))
except (OSError, ValueError): c = {}
if premier: c["clavier"], c["variante"], c["accent_auto"] = kb or "us", kv, True
elif c.get("version", 1) < 2:   # premiere mise a jour vers la montagne : couleurs assorties
    c["accent"], c["fond"] = "#dcc9a8", "Forêt"; premier = True
c["version"] = 2
json.dump(c, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print(int(premier))
PY
)"
  mkdir -p "$CFG/hypr"   # le fond d'abord : la couleur principale en depend
  if [ "$premier" = 1 ] || [ ! -e "$CFG/hypr/fond-actuel" ]; then ln -sfn "$FONDS/1-montagne.jpg" "$CFG/hypr/fond-actuel"; fi
  python3 "$NUIT/generer.py" --sans-recharger
  mkdir -p "$HOME/.local/share/applications"
  printf '[Desktop Entry]\nType=Application\nName=Réglages\nComment=Configurer le bureau Nuit\nExec=python3 %s/reglages.py\nIcon=preferences-system\nCategories=Settings;\nKeywords=parametres;reglages;theme;ecran;clavier;\n' "$NUIT" > "$HOME/.local/share/applications/ch.nuit.ReglagesNuit.desktop"
  touch "$HOME/.bashrc"; sed -i '/^# >>> theme nuit$/,/^# <<< theme nuit$/d' "$HOME/.bashrc"; grep -v "^# shellcheck" "$SRC/outils/bashrc-nuit.sh" >> "$HOME/.bashrc"
  rm -f "$HOME/.cache/kitty/main.json"
  # en dernier : une mise a jour interrompue reste ainsi proposee
  cp "$SRC/VERSION" "$NUIT/VERSION"; printf '%s %s\n' "$DEPOT" "$BRANCHE" > "$NUIT/depot"
  info "Anciennes configurations : $sauve"
}
recharger() {
  [ -n "${HYPRLAND_INSTANCE_SIGNATURE:-}" ] || return 0
  hyprctl reload >/dev/null || true
  local e; e="$(hyprctl configerrors 2>/dev/null || true)"
  if [ -n "${e//[[:space:]]/}" ] && [ "$e" != "no errors" ]; then avis "Hyprland signale : $e"; fi
  pkill -x waybar || true; pkill -x hypridle || true; pkill -f nuit/panneau.py || true; sleep 0.5
  setsid -f waybar >/dev/null 2>&1 || true; setsid -f hypridle >/dev/null 2>&1 || true; swaync-client -rs >/dev/null 2>&1 || true
  "$CFG/hypr/scripts/fond.sh" actuel >/dev/null 2>&1 || true
}

# ------------------------------------------------------------------- services
services() {
  titre "Services : reseau, Bluetooth, ecran de connexion"
  if ! systemctl is-active -q NetworkManager; then
    if systemctl is-active -q iwd || systemctl is-active -q systemd-networkd || systemctl is-active -q dhcpcd; then
      avis "Ton reseau est gere par un autre service. Le menu Wi-Fi a besoin de NetworkManager."
      if demande "Passer a NetworkManager au prochain demarrage ? (le Wi-Fi sera a reconnecter une fois)"; then
        sudo systemctl disable iwd.service systemd-networkd.service systemd-networkd.socket dhcpcd.service 2>/dev/null || true
        sudo systemctl enable NetworkManager.service
      fi
    else sudo systemctl enable NetworkManager.service || true; fi
  fi
  sudo systemctl enable bluetooth.service 2>/dev/null || true
  if [ -e /etc/systemd/system/display-manager.service ]; then
    info "Ecran de connexion existant conserve : choisis la session Hyprland."
  else
    choisir greetd "greetd-tuigreet|tuigreet"
    if [ "${#ABSENTS[@]}" -eq 0 ] && installer "${CHOIX[@]}"; then
      local u=greeter; getent passwd greeter >/dev/null || u=_greetd; getent passwd "$u" >/dev/null || u=greetd
      sudo mkdir -p /etc/greetd
      if [ -f /etc/greetd/config.toml ] && [ ! -f /etc/greetd/config.toml.origine ]; then sudo cp /etc/greetd/config.toml /etc/greetd/config.toml.origine; fi
      printf '[terminal]\nvt = 1\n\n[default_session]\ncommand = "tuigreet --time --remember --asterisks --cmd start-hyprland"\nuser = "%s"\n' "$u" | sudo tee /etc/greetd/config.toml >/dev/null
      sudo systemctl enable greetd.service; sudo systemctl set-default graphical.target >/dev/null
    else avis "Pas d'ecran de connexion : apres t'etre connecte en console, tape start-hyprland."; fi
  fi
}

# ------------------------------------------------------------------- programme
main() {
  local x
  for x in "$@"; do case "$x" in
    --voir) VOIR=1 ;; --theme) THEME=1 ;; --sans-pilotes) PILOTES=0 ;; --oui) OUI=1 ;;
    -h|--help|--aide) sed -n '2,12p' "${BASH_SOURCE[0]:-/dev/null}" 2>/dev/null; exit 0 ;;
    *) stop "Option inconnue : $x" ;;
  esac; done
  # lance avec curl | bash : les questions doivent venir du clavier
  if [ ! -t 0 ] && [ "$OUI" -eq 0 ] && [ -z "${NUIT_TEST:-}" ]; then exec < /dev/tty || stop "Pas de clavier disponible. Ajoute --oui."; fi
  [ "$(id -u)" -ne 0 ] || stop "Lance ce script avec ton utilisateur normal, sans sudo."
  detecter_systeme; detecter_cartes; liste_paquets
  titre "Nuit, pour $NOM_OS"
  info "Famille : $FAMILLE   Cartes graphiques : ${CARTES[*]:-inconnues}"
  if [ "$VOIR" -eq 1 ]; then
    info "Version de Hyprland proposee : $(version_hyprland || true) (il faut $VERSION_MIN ou plus)"
    info "Paquets indispensables : ${VITAUX[*]}"; info "Paquets de confort : ${CONFORT[*]}"
    info "Rien n'a ete modifie."; exit 0
  fi
  a sudo || stop "sudo est absent. En root : installe sudo, ajoute $USER au groupe sudo (ou wheel), reconnecte-toi et relance."
  trouver_sources
  if [ "$THEME" -eq 1 ]; then
    choisir "${VITAUX[@]}" "${CONFORT[@]}"
    case "$FAMILLE" in arch) x="$(pacman -T "${CHOIX[@]}" || true)" ;; *) x=check ;; esac
    if [ -n "$x" ]; then titre "Paquets manquants"; if [ "$FAMILLE" = arch ]; then sudo pacman -Syu; fi; installer "${CHOIX[@]}"; fi
    poser_theme; recharger; titre "Theme a jour !"; info "Ferme tes terminaux et l'application Reglages, puis rouvre-les."; exit 0
  fi
  info "Le script installe Hyprland, les pilotes, les applications et le theme."
  info "Tes fichiers personnels ne sont pas touches, tes configurations sont sauvegardees."
  demande "Continuer ?" || stop "Annule."
  titre "Depots et mise a jour"; preparer_depots
  local v; v="$(version_hyprland || true)"
  assez_recent "$v" || stop "Hyprland ${v:-introuvable} : il faut $VERSION_MIN ou plus recent. Ta version de $NOM_OS est trop ancienne. Rien d'autre n'a ete installe."
  info "Hyprland $v"
  choisir "${VITAUX[@]}"; [ "${#ABSENTS[@]}" -eq 0 ] || stop "Paquets indispensables introuvables : ${ABSENTS[*]}"
  local V=("${CHOIX[@]}"); choisir "${CONFORT[@]}"
  [ "${#ABSENTS[@]}" -eq 0 ] || avis "Absents de ton systeme, ignores : ${ABSENTS[*]}"
  titre "Installation de $(( ${#V[@]} + ${#CHOIX[@]} )) paquets"; installer "${V[@]}" "${CHOIX[@]}"
  installer_police
  if [ "$PILOTES" -eq 1 ]; then installer_pilotes; fi
  a xdg-user-dirs-update && { xdg-user-dirs-update || true; }
  poser_theme; services
  for x in start-hyprland waybar kitty wofi; do a "$x" || stop "'$x' est introuvable : ne redemarre pas encore."; done
  recharger
  titre "Termine !"; info "Redemarre avec : sudo reboot"; info "Super+H affiche les raccourcis, Super+I ouvre les reglages."
}
main "$@"; exit
