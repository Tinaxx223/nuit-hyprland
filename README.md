# Nuit

Un bureau Hyprland complet : thème, barre, application de réglages et installateur en une commande.

![Le bureau](apercus/bureau.jpg)

## Installer

Depuis un terminal, même sans bureau installé, avec ton utilisateur normal (pas root) :

```bash
bash <(curl -fsSL https://raw.githubusercontent.com/Tinaxx223/nuit-hyprland/main/install.sh)
```

Sans `curl` :

```bash
wget -qO nuit.sh https://raw.githubusercontent.com/Tinaxx223/nuit-hyprland/main/install.sh && bash nuit.sh
```

Il faut une connexion Internet et `sudo`. Le script détecte le système et les cartes graphiques, installe Hyprland, les pilotes, les applications et le thème, puis met en place un écran de connexion s'il n'y en a pas.

| Option | Effet |
| --- | --- |
| `--voir` | Affiche ce qui serait fait, sans rien changer |
| `--theme` | Met à jour le thème, sans toucher aux pilotes ni aux services |
| `--sans-pilotes` | Installe tout sauf les pilotes graphiques |
| `--oui` | Ne pose aucune question |

## Systèmes

| Système | État |
| --- | --- |
| Arch et dérivés | Pris en charge, utilisé au quotidien |
| Debian 13 | Via backports, **non testé sur une vraie machine** |
| Debian testing / sid | **Non testé sur une vraie machine** |
| Ubuntu 26.10 et plus | **Non testé sur une vraie machine** |
| Fedora | Via le dépôt communautaire COPR `lionheartp/Hyprland`, **non testé sur une vraie machine** |
| openSUSE Tumbleweed | Pilote NVIDIA à installer à la main, **non testé sur une vraie machine** |
| Ubuntu 26.04 et avant, Void, NixOS, systèmes immuables | Refusés : rien n'est installé |

Il faut Hyprland 0.55 au minimum, car la configuration est en Lua.

## Son, Wi-Fi et Bluetooth

Clique sur l'icône dans la barre, ou `Super + A`.

![Les panneaux](apercus/panneaux.jpg)

## Raccourcis

| Touches | Action |
| --- | --- |
| `Super + Entrée` | Terminal |
| `Super + Espace` | Applications |
| `Super + E` / `B` | Fichiers / navigateur |
| `Super + A` | Son, Wi-Fi, Bluetooth |
| `Super + I` | Réglages |
| `Super + W` | Changer de fond d'écran |
| `Super + Q` / `F` / `V` | Fermer / plein écran / flottant |
| `Super + 1…9` | Changer de bureau |
| `Super + Maj + S` | Capture d'une zone |
| `Super + L` / `X` | Verrouiller / éteindre |
| `Super + H` | Tous les raccourcis |

Ils se changent tous dans l'application Réglages.

## Personnaliser

![Les réglages](apercus/reglages.jpg)

- **Réglages** (`Super + I`) : couleurs, barre, fenêtres, écrans, clavier, raccourcis.
- **Couleur automatique** : Réglages > Apparence > « Couleur selon le fond d'écran » (activée par défaut).
- **Fonds d'écran** : ajoute tes images dans `~/.local/share/fonds`.
- **À la main** : écris dans `~/.config/hypr/perso.lua`, jamais écrasé par l'application. Un exemple est fourni dans `modeles/hypr/perso.exemple.lua`.

## Mettre à jour

**Réglages > Système > Mise à jour de Nuit > Vérifier.** Si une version plus récente existe, elle est proposée et tu choisis. Rien n'est vérifié automatiquement, et tes réglages sont conservés.

## Contenu

```
install.sh     installateur
VERSION        numéro de version et nouveautés
app/           réglages, panneaux, générateur de configuration
modeles/       configurations : Hyprland (Lua), kitty, waybar, wofi...
fonds/         fonds d'écran
outils/        publier le dépôt, exporter ses réglages
```

## Revenir en arrière

Tes anciennes configurations sont rangées dans `~/nuit-sauvegarde-DATE` à chaque passage.

## Bon à savoir

- **Secure Boot** : le pilote NVIDIA peut refuser de démarrer s'il n'est pas signé. Le plus simple est de désactiver Secure Boot.
- **Réseau** : le script active NetworkManager. Sur Debian, une carte déclarée dans `/etc/network/interfaces` reste gérée par ce fichier et n'apparaît pas dans le panneau Wi-Fi.
- **Debian 13** : avec une version ancienne de Waybar, cliquer sur un numéro de bureau peut ne rien faire. Le clavier fonctionne.

## Licence

Code sous licence MIT. Les fonds d'écran n'en font pas partie : ils appartiennent à leurs auteurs. Si l'un d'eux est à toi, ouvre une *issue* pour être crédité ou le faire retirer.
