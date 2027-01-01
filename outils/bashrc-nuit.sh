# shellcheck shell=bash
# >>> theme nuit
if [[ $- == *i* && $TERM == xterm-kitty ]]; then
  command -v starship >/dev/null && eval "$(starship init bash)"
  if [[ $SHLVL -le 2 && -x ~/.local/share/nuit/accueil.sh ]]; then
    # La fenetre peut encore changer de taille pendant l'affichage : on recommence alors
    _nuit_t=""
    while _nuit_n="$(stty size 2>/dev/null)"; [[ $_nuit_n != "$_nuit_t" ]]; do
      [[ -n $_nuit_t ]] && printf '\e[H\e[2J\e[3J'
      _nuit_t="$_nuit_n"; ~/.local/share/nuit/accueil.sh
    done
    # Redessine l'accueil si la fenetre change de taille avant la premiere commande
    _nuit_cmd=0; _nuit_vide=()
    read -r _nuit_h _nuit_l <<< "$_nuit_t"
    _nuit_logo=0; [[ ${_nuit_l:-0} -ge 88 && ${_nuit_h:-0} -ge 23 ]] && _nuit_logo=1
    _nuit_taille() {
      if [[ $_nuit_cmd -ne 0 ]]; then trap - WINCH; return; fi
      # Ne redessine que si l'affichage actuel ne tient plus, ou si le logo peut revenir
      local h l large
      read -r h l <<< "$(stty size 2>/dev/null)"
      large="$(fastfetch --logo none --pipe true 2>/dev/null | wc -L)"
      if [[ $_nuit_logo -eq 1 ]]; then
        [[ $l -ge $((large + 44)) && $h -ge 23 ]] && return
      elif [[ $l -lt $((large + 44)) || $h -lt 23 ]]; then
        [[ $l -ge $large && $h -ge 22 ]] && return
      fi
      _nuit_logo=0; [[ $l -ge 88 && $h -ge 23 ]] && _nuit_logo=1
      printf '\e[H\e[2J\e[3J'; ~/.local/share/nuit/accueil.sh
      printf '%s' "${PS1@P}" | tr -d '\001\002'
    }
    trap _nuit_taille WINCH
    PS0='${_nuit_vide[_nuit_cmd=1]}'"$PS0"
  fi
fi
# <<< theme nuit
