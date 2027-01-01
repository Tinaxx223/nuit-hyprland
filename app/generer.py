#!/usr/bin/env python3
"""Ecrit la configuration du theme Nuit a partir de reglages.json."""
import colorsys, copy, glob, html, json, os, re, subprocess, sys

H = os.path.expanduser("~")
CFG = os.environ.get("XDG_CONFIG_HOME") or H + "/.config"
ICI = os.path.dirname(os.path.abspath(__file__))
MODELES = ICI + "/modeles"
FICHIER = CFG + "/nuit/reglages.json"


def systeme():
    """Famille du systeme, pour afficher le bon logo."""
    try:
        with open(os.environ.get("NUIT_OS_RELEASE", "/etc/os-release"), encoding="utf-8") as f: t = f.read()
    except OSError: return "arch"
    ids = " ".join(re.findall(r"^(?:ID|ID_LIKE)=(.*)$", t, re.M)).replace('"', " ").split()
    for i in ids:
        for nom in ("arch", "ubuntu", "debian", "fedora", "suse"):
            if nom in i: return nom
    return "arch"


SYSTEME = systeme()
GLYPHE = {"ubuntu": "\uf31b", "debian": "\uf306", "fedora": "\uf30a", "suse": "\uf314"}.get(SYSTEME, "󰣇")
LOGO = {"suse": "opensuse-tumbleweed"}.get(SYSTEME, SYSTEME)

DEFAUT = {
    "version": 2,
    "accent": "#dcc9a8", "accent_auto": True, "fond": "Forêt",
    "arrondi": 12, "espace_int": 5, "espace_ext": 12, "bordure": 2,
    "flou": True, "flou_taille": 7, "flou_passes": 3, "ombre": True,
    "op_terminal": 0.68, "op_barre": 0.72, "op_menus": 0.80, "op_fichiers": 0.88,
    "animations": True, "vitesse": 1.0,
    "disposition": "dwindle", "suivre_souris": True, "bloquer_agrandi": True, "double_bureau": False,
    "barre_position": "top", "barre_hauteur": 38, "barre_police": 13, "numeros": "Japonais", "bureaux": 5,
    "heure": "{:%H:%M   %d.%m}", "barre_forme": "Îlots", "barre_fond": "Normal",
    "barre": {"gauche": ["logo", "heure", "musique"], "centre": ["bureaux"],
              "droite": ["icones", "processeur", "memoire", "temperature", "reseau", "bluetooth", "volume", "batterie", "reglages", "session"]},
    "logo": GLYPHE, "logo_image": "", "logo_taille": 17,
    "term_police": 8.0, "term_marge": 10, "term_trainee": True, "term_accueil": True, "term_logo": "Grand",
    "clavier": "ch", "variante": "fr", "verrnum": True, "repet_delai": 400, "repet_vitesse": 30,
    "sensibilite": 0.0, "accel_plate": False, "defil_naturel": False,
    "pave_naturel": True, "pave_tap": True, "pave_frappe": True, "curseur": 24,
    "ecrans": {}, "vrr": False, "nocturne": False, "nocturne_temp": 4500,
    "verrou": 15, "ecran_off": 20, "veille": 0,
    "app_terminal": "kitty", "app_navigateur": "firefox", "app_fichiers": "thunar",
    "raccourcis": {
        "terminal": "SUPER + Return", "menu": "SUPER + Space", "fichiers": "SUPER + E", "navigateur": "SUPER + B",
        "reglages": "SUPER + I", "rapide": "SUPER + A", "panneau": "SUPER + N", "pressepapiers": "SUPER + C", "fond": "SUPER + W",
        "session": "SUPER + X", "aide": "SUPER + H", "vitrine": "SUPER + D", "verrouiller": "SUPER + L",
        "capture_zone": "SUPER + SHIFT + S", "capture": "Print",
        "fermer": "SUPER + Q", "flottant": "SUPER + V", "plein": "SUPER + F", "sens": "SUPER + J",
    },
}
NOMS = {
    "terminal": "Terminal", "menu": "Applications", "fichiers": "Fichiers", "navigateur": "Navigateur",
    "reglages": "Réglages", "rapide": "Son, Wi-Fi et Bluetooth", "panneau": "Notifications", "pressepapiers": "Presse-papiers", "fond": "Fond d'écran suivant",
    "session": "Éteindre, redémarrer...", "aide": "Liste des raccourcis", "vitrine": "Vitrine du thème",
    "verrouiller": "Verrouiller", "capture_zone": "Capturer une zone", "capture": "Capturer l'écran",
    "fermer": "Fermer la fenêtre", "flottant": "Fenêtre flottante", "plein": "Plein écran", "sens": "Changer le sens de découpe",
}
ZONES = ("gauche", "centre", "droite")
ELEMENTS = {
    "logo": "Logo et menu", "heure": "Horloge", "musique": "Musique en cours", "bureaux": "Bureaux", "fenetre": "Titre de la fenêtre",
    "icones": "Icônes des applications", "processeur": "Processeur", "memoire": "Mémoire", "temperature": "Température", "disque": "Disque",
    "reseau": "Réseau", "bluetooth": "Bluetooth", "volume": "Volume", "luminosite": "Luminosité", "batterie": "Batterie", "langue": "Langue du clavier",
    "eveil": "Garder l'écran allumé", "notifications": "Notifications", "capture": "Capture d'écran", "fond": "Changer le fond d'écran",
    "reglages": "Réglages", "session": "Éteindre",
}
FAMILLES = {**dict.fromkeys(("processeur", "memoire", "temperature", "disque"), "materiel"),
            **dict.fromkeys(("reseau", "bluetooth", "volume", "luminosite", "batterie"), "etat")}
ACTIONS = ("fermer", "flottant", "plein", "sens")
RESERVES = {"SUPER + " + x for x in ("LEFT", "RIGHT", "UP", "DOWN", *"0123456789")} | \
           {"SUPER + SHIFT + " + x for x in ("LEFT", "RIGHT", "UP", "DOWN", *"0123456789")}
CHIFFRES = {
    "Japonais": "一二三四五六七八九十", "Chiffres": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"],
    "Points": ["●"] * 10,
}
# teinte, saturation, luminosite appliquees aux bleus fonces du theme
FONDS = {"Forêt": (0.50, 0.42, 0.95), "Bleu nuit": None, "Noir": (0.60, 0.10, 0.70), "Gris": (0.60, 0.18, 1.15), "Violet nuit": (0.73, 0.85, 1.0), "Vert nuit": (0.45, 0.75, 0.95)}
BLEUS = ["0b1220", "111a2b", "0d1525", "0f1828", "14203a", "111c30", "1a2740", "24385a", "2f4668", "2a3a55"]


def norme(t):
    """Met un raccourci en forme ; renvoie None s'il est invalide."""
    m = [x.strip() for x in t.split("+") if x.strip()]
    if not m: return None
    mods = []
    for x in m[:-1]:
        x = {"CONTROL": "CTRL", "MAJ": "SHIFT", "WIN": "SUPER"}.get(x.upper(), x.upper())
        if x not in ("SUPER", "CTRL", "ALT", "SHIFT") or x in mods: return None
        mods.append(x)
    k = m[-1]
    if not re.fullmatch(r"[A-Za-z0-9_]+", k) or k.upper() in ("SUPER", "CTRL", "ALT", "SHIFT"): return None
    k = k.upper() if len(k) == 1 else {"entree": "Return", "espace": "Space", "enter": "Return", "space": "Space", "return": "Return", "print": "Print"}.get(k.lower(), k)
    if not mods and len(k) == 1: return None
    return " + ".join([x for x in ("SUPER", "CTRL", "ALT", "SHIFT") if x in mods] + [k])


def charger():
    c = copy.deepcopy(DEFAUT)
    try:
        with open(FICHIER, encoding="utf-8") as f: lu = json.load(f)
    except (OSError, ValueError): return c
    for k, v in lu.items():
        if k == "raccourcis" and isinstance(v, dict): c[k].update({a: b for a, b in v.items() if a in c[k] and isinstance(b, str)})
        elif k in c:
            d = c[k]
            if isinstance(d, bool) or isinstance(v, bool): ok = type(d) is type(v)
            elif isinstance(d, (int, float)): ok = isinstance(v, (int, float))
            else: ok = isinstance(v, type(d))
            if ok: c[k] = v
    # reglages d'avant cette option : une couleur choisie a la main est gardee
    if "accent_auto" not in lu and c["accent"].lower() != DEFAUT["accent"]: c["accent_auto"] = False
    if "barre" not in lu:   # anciens reglages : interrupteurs b_...
        for cle, ote in (("b_musique", ("musique",)), ("b_systeme", ("processeur", "memoire", "temperature")), ("b_icones", ("icones",)), ("b_volume", ("volume",))):
            if lu.get(cle) is False:
                for z in ZONES: c["barre"][z] = [e for e in c["barre"][z] if e not in ote]
    c["barre"] = elements(c)
    return c


def ecrire(p, t):
    """Ecriture atomique ; renvoie True si le contenu a change."""
    try:
        with open(p, encoding="utf-8") as f:
            if f.read() == t: return False
    except OSError: pass
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: f.write(t)
    if p.endswith(".sh"): os.chmod(p + ".tmp", 0o755)
    os.replace(p + ".tmp", p)
    return True


def sauver(c): ecrire(FICHIER, json.dumps(c, ensure_ascii=False, indent=2) + "\n")


def lua(v, n=0):
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return repr(round(v, 4) if isinstance(v, float) else v)
    if isinstance(v, str): return '"' + v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ") + '"'
    i = "    " * (n + 1)
    if isinstance(v, list): return "{" + ", ".join(lua(x, n + 1) for x in v) + "}"
    if not v: return "{}"
    return "{\n" + "".join("%s[%s] = %s,\n" % (i, lua(k), lua(x, n + 1)) for k, x in v.items()) + "    " * n + "}"


def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def hexa(t): return "%02x%02x%02x" % tuple(max(0, min(255, round(x))) for x in t)


def couleur_image(p):
    """Couleur marquante d'une image, eclaircie pour rester lisible ; None si l'image est illisible."""
    try:
        import gi
        gi.require_version("GdkPixbuf", "2.0")
        from gi.repository import GdkPixbuf
        i = GdkPixbuf.Pixbuf.new_from_file_at_scale(p, 96, 96, True)
        o, pas, n = i.get_pixels(), i.get_rowstride(), i.get_n_channels()
        px = [tuple(o[y * pas + x * n:y * pas + x * n + 3]) for y in range(i.get_height()) for x in range(i.get_width())]
    except Exception: return None
    cases = [[0.0, 0.0, 0.0, 0.0] for _ in range(24)]   # par teinte : poids, rouge, vert, bleu
    for t in px:
        vif = (max(t) - min(t)) / 255; clair = max(t) / 255
        if vif < 0.06 or clair < 0.15: continue
        q = cases[int(colorsys.rgb_to_hls(*[v / 255 for v in t])[0] * 24) % 24]; w = vif * clair ** 2
        q[0] += w
        for k in range(3): q[k + 1] += w * t[k]
    force = [cases[k][0] + 0.6 * (cases[k - 1][0] + cases[(k + 1) % 24][0]) for k in range(24)]
    k = max(range(24), key=force.__getitem__)
    if force[k] < 0.002 * max(1, len(px)): return "#c3ccd8"   # image grise
    grp = [cases[k - 1], cases[k], cases[(k + 1) % 24]]; s = sum(g[0] for g in grp)
    h, _, sat = colorsys.rgb_to_hls(*[sum(g[j] for g in grp) / s / 255 for j in (1, 2, 3)])
    return "#" + hexa([v * 255 for v in colorsys.hls_to_rgb(h, 0.75, max(0.42, min(0.80, sat * 1.35)))])


def accent(c):
    """Couleur principale : celle choisie, ou celle du fond d'ecran."""
    return (c["accent_auto"] and couleur_image(CFG + "/hypr/fond-actuel")) or c["accent"]


def teinter(t, nom):
    f = FONDS.get(nom)
    if not f: return t
    for b in BLEUS:
        r = rgb(b); h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in r))
        n = tuple(x * 255 for x in colorsys.hls_to_rgb(f[0], min(1, l * f[2]), s * f[1])); nh = hexa(n)
        t = t.replace(b, nh).replace("%d, %d, %d" % r, "%d, %d, %d" % rgb(nh))
    return t


def sonde():
    for n in sorted(glob.glob("/sys/class/hwmon/hwmon*/name")):
        try:
            if open(n).read().strip() in ("k10temp", "zenpower", "coretemp"):
                d = os.path.dirname(n)
                if os.path.exists(d + "/temp1_input"): return os.path.dirname(os.path.realpath(d))
        except OSError: pass
    return None


def elements(c):
    """Elements de la barre, nettoyes : chaque element connu apparait une seule fois."""
    b = c["barre"] if isinstance(c["barre"], dict) else {}
    vus, r = set(), {}
    for z in ZONES:
        r[z] = []
        for e in b.get(z, []) if isinstance(b.get(z), list) else []:
            if e in ELEMENTS and e not in vus: vus.add(e); r[z].append(e)
    return r


def barre(c):
    S = "~/.config/hypr/scripts/"; app = "python3 ~/.local/share/nuit/reglages.py"; pan = "python3 ~/.local/share/nuit/panneau.py "
    n = max(1, int(c["bureaux"])); ch = CHIFFRES.get(c["numeros"], CHIFFRES["Japonais"])
    menu = "pkill -x wofi || wofi --show drun"
    temp = {"format": "󰔏 {temperatureC}°", "critical-threshold": 85}
    s = sonde()
    if s: temp.update({"hwmon-path-abs": s, "input-filename": "temp1_input"})
    M = {
        "logo": ("custom/menu", {"format": html.escape(c["logo"] or "󰣇").replace("{", "{{").replace("}", "}}"), "tooltip": False, "on-click": menu}),
        "heure": ("clock", {"format": c["heure"], "tooltip-format": "<tt>{calendar}</tt>", "on-click": "swaync-client -t -sw"}),
        "musique": ("mpris", {"format": "{status_icon}  {title} · {artist}", "title-len": 26, "artist-len": 18,
                    "status-icons": {"playing": "󰏤", "paused": "󰐊"}, "on-click": "playerctl play-pause"}),
        "bureaux": ("hyprland/workspaces", {"format": "{icon}", "on-click": "activate", "persistent-workspaces": {"*": n},
                    "format-icons": {str(i + 1): ch[i] for i in range(10)}}),
        "fenetre": ("hyprland/window", {"format": "{title}", "max-length": 45, "separate-outputs": True}),
        "icones": ("tray", {"icon-size": 15, "spacing": 8}),
        "processeur": ("cpu", {"format": "󰻠 {usage}%", "interval": 3, "on-click": "kitty btop"}),
        "memoire": ("memory", {"format": "󰍛 {percentage}%", "interval": 5, "on-click": "kitty btop"}),
        "temperature": ("temperature", temp),
        "disque": ("disk", {"format": "󰋊 {percentage_used}%", "path": "/", "interval": 60}),
        "reseau": ("network", {"format-wifi": "󰤨", "format-ethernet": "󰈀", "format-linked": "󰈀", "format-disconnected": "󰤭",
                   "tooltip-format-wifi": "{essid} ({signalStrength}%)", "on-click": pan + "wifi"}),
        "bluetooth": ("bluetooth", {"format": "󰂯", "format-disabled": "󰂲", "format-off": "󰂲", "format-no-controller": "", "on-click": pan + "bluetooth"}),
        "volume": ("pulseaudio", {"format": "{icon} {volume}%", "format-muted": "󰝟", "format-icons": {"default": ["󰕿", "󰖀", "󰕾"]},
                   "on-click": pan + "son", "on-click-right": "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"}),
        "luminosite": ("backlight", {"format": "󰃠 {percent}%", "on-scroll-up": "brightnessctl set +5%", "on-scroll-down": "brightnessctl set 5%-"}),
        "batterie": ("battery", {"format": "{icon} {capacity}%", "format-charging": "󰂄 {capacity}%",
                     "format-icons": ["󰁺", "󰁼", "󰁾", "󰂀", "󰁹"], "states": {"critical": 15}}),
        "langue": ("hyprland/language", {"format": "󰌌 {short}"}),
        "eveil": ("idle_inhibitor", {"format": "{icon}", "format-icons": {"activated": "󰅶", "deactivated": "󰛊"},
                  "tooltip-format-activated": "L'écran reste allumé", "tooltip-format-deactivated": "Mise en veille normale"}),
        "notifications": ("custom/notifications", {"format": "󰂚", "tooltip": False, "on-click": "swaync-client -t -sw", "on-click-right": "swaync-client -d -sw"}),
        "capture": ("custom/capture", {"format": "󰹑", "tooltip": False, "on-click": S + "capture.sh zone"}),
        "fond": ("custom/fond", {"format": "󰸉", "tooltip": False, "on-click": S + "fond.sh suivant"}),
        "reglages": ("custom/reglages", {"format": "󰒓", "tooltip": False, "on-click": app}),
        "session": ("custom/session", {"format": "󰐥", "tooltip": False, "on-click": S + "session.sh"}),
    }
    if c["logo_image"] and os.path.isfile(c["logo_image"]):
        M["logo"] = ("image#logo", {"path": c["logo_image"], "size": int(c["logo_taille"]) + 4, "interval": 3600, "tooltip": False, "on-click": menu})
    pos = c["barre_position"] if c["barre_position"] in ("top", "bottom", "left", "right") else "top"
    colle = c["barre_forme"] == "Entière"; m = 0 if colle else 8; cote = 0 if colle else int(c["espace_ext"])
    debout = pos in ("left", "right")
    if debout:   # barre sur le cote : textes courts, empiles
        M["heure"][1]["format"] = {"{:%H:%M:%S}": "{:%H\n%M\n%S}", "{:%I:%M %p}": "{:%I\n%M\n%p}", "{:%H:%M}": "{:%H\n%M}"}.get(c["heure"], "{:%H\n%M\n──\n%d\n%m}")
        M["musique"][1].update({"format": "{status_icon}", "tooltip-format": "{title}\n{artist}"})
        M["fenetre"][1].update({"rotate": 90 if pos == "left" else 270, "max-length": 30})
        for e, f in (("processeur", "󰻠\n{usage}"), ("memoire", "󰍛\n{percentage}"), ("temperature", "󰔏\n{temperatureC}°"), ("disque", "󰋊\n{percentage_used}"),
                     ("volume", "{icon}\n{volume}"), ("luminosite", "󰃠\n{percent}"), ("batterie", "{icon}\n{capacity}"), ("langue", "󰌌\n{short}")): M[e][1]["format"] = f
        M["batterie"][1]["format-charging"] = "󰂄\n{capacity}"
        for e in M:
            if e != "fenetre": M[e][1]["justify"] = "center"
        if "format" in M["logo"][1] and len(c["logo"]) > 3: M["logo"][1]["rotate"] = 90 if pos == "left" else 270
    r = {"layer": "top", "position": pos, "reload_style_on_change": False, "spacing": 0}
    if debout: r.update({"width": max(44, int(c["barre_hauteur"])), "margin-top": cote, "margin-bottom": cote, "margin-left": m if pos == "left" else 0, "margin-right": m if pos == "right" else 0})
    else: r.update({"height": int(c["barre_hauteur"]), "margin-top": m if pos == "top" else 0, "margin-bottom": m if pos == "bottom" else 0, "margin-left": cote, "margin-right": cote})
    k = 0
    for z, nom in zip(ZONES, ("modules-left", "modules-center", "modules-right")):
        r[nom] = []; suite = elements(c)[z]; i = 0
        while i < len(suite):
            f = FAMILLES.get(suite[i]); j = i + 1
            while f and j < len(suite) and FAMILLES.get(suite[j]) == f: j += 1
            for e in suite[i:j]: r[M[e][0]] = M[e][1]
            if f:   # les elements voisins de la meme famille partagent un ilot
                r["group/ilot%d" % k] = {"orientation": "inherit", "modules": [M[e][0] for e in suite[i:j]]}; r[nom].append("group/ilot%d" % k); k += 1
            else: r[nom].append(M[suite[i]][0])
            i = j
    return r


def barre_css(c):
    a = "@ACCENT@"; forme, fond = c["barre_forme"], c["barre_fond"]; h = int(c["barre_hauteur"])
    alpha = {"Transparent": 0, "Flou": 0.30}.get(fond, max(0.05, c["op_barre"]))
    cadre = "0" if fond == "Transparent" else "0.18"
    seuls = ["#custom-menu", "#image.logo", "#clock", "#mpris", "#workspaces", "#window", "#tray", "#language", "#idle_inhibitor",
             "#custom-notifications", "#custom-capture", "#custom-fond", "#custom-reglages", "#custom-session"]
    ilots = ["#ilot%d" % i for i in range(12)]
    R = min(14, h // 2)
    css = """* {
  font-family: "JetBrainsMono Nerd Font", "Noto Sans CJK JP";
  font-size: %dpx; font-weight: bold; min-height: 0; border: none;
}
""" % int(c["barre_police"])
    if forme == "Îlots":
        css += "window#waybar { background: transparent; color: #cfdcf0; }\n"
        css += "%s {\n  background: rgba(13, 21, 37, %.2f);\n  border: 1px solid rgba(@ARGB@, %s);\n  border-radius: %dpx;\n  margin: 0 4px;\n  padding: 0 14px;\n}\n" % (", ".join(seuls + ilots), alpha, cadre, R)
        css += "window#waybar.empty #window { background: transparent; border-color: transparent; }\n"
    else:
        bord = "border: 1px solid rgba(@ARGB@, %s); border-radius: %dpx;" % (cadre, R) if forme == "Entière arrondie" else \
               "border-%s: 1px solid rgba(@ARGB@, %s);" % ({"bottom": "top", "left": "right", "right": "left"}.get(c["barre_position"], "bottom"), cadre)
        css += "window#waybar { background: rgba(13, 21, 37, %.2f); color: #cfdcf0; %s }\n" % (alpha, bord)
        css += "%s { background: transparent; margin: 0 2px; padding: 0 10px; }\n" % ", ".join(seuls + ilots)
    if fond != "Normal": css += "window#waybar { text-shadow: 0 1px 2px rgba(0, 0, 0, 0.95), 0 0 5px rgba(0, 0, 0, 0.7); }\n"
    # barre transparente : voile sombre degrade, sinon le texte disparait sur un ciel clair
    if fond == "Transparent" and forme == "Entière":
        sens = {"bottom": "top", "left": "right", "right": "left"}.get(c["barre_position"], "bottom")
        css += "window#waybar { background: linear-gradient(to %s, rgba(13, 21, 37, 0.72), rgba(13, 21, 37, 0.55) 60%%, rgba(13, 21, 37, 0)); }\n" % sens
    css += """%s { padding: 0 6px; }
#custom-menu { color: #@ACCENT@; font-size: %dpx; }
#mpris, #window { color: #8fa9cc; }
#mpris.paused { color: #7d92b5; }
#language, #idle_inhibitor, #custom-notifications, #custom-capture, #custom-fond, #custom-reglages { color: #@ACCENT@; }
#idle_inhibitor.activated { color: #e6cf9a; }
#idle_inhibitor, #custom-notifications, #custom-capture, #custom-fond, #custom-reglages, #custom-session { font-size: %dpx; }
#custom-session { color: #e58c9a; }

#workspaces { padding: 0 5px; }
#workspaces button {
  color: %s; background: transparent; border-radius: 10px;
  padding: 0 9px; margin: 5px 1px; transition: all 0.25s ease;
}
#workspaces button:hover { background: rgba(@ARGB@, 0.15); color: #cfdcf0; box-shadow: none; }
#workspaces button.active, #workspaces button.focused { background: #@ACCENT@; color: #0b1220; padding: 0 16px; text-shadow: none; }

#cpu, #memory, #temperature, #disk, #network, #bluetooth, #pulseaudio, #backlight, #battery { padding: 0 8px; }
#cpu { color: #@ACCENT@; } #memory { color: #84d0d8; } #temperature { color: #b5b8f0; } #disk { color: #8fd0b0; } #backlight { color: #e6cf9a; }
#temperature.critical, #battery.critical { color: #e58c9a; }
tooltip { background: #0f1828; border: 1px solid #2f4668; border-radius: 12px; }
tooltip label { color: #cfdcf0; text-shadow: none; }
""" % (", ".join(ilots), int(c["logo_taille"]), int(c["barre_police"]) + 2, "#61769a" if fond == "Normal" else "#b8c8e0")
    if c["barre_position"] in ("left", "right"):
        css += """
%s { margin: 4px 0; padding: 10px 0; }
%s, #workspaces { padding: 5px 0; }
#workspaces button { padding: 5px 0; margin: 1px 5px; min-width: 0; }
#workspaces button.active, #workspaces button.focused { padding: 12px 0; }
#cpu, #memory, #temperature, #disk, #network, #bluetooth, #pulseaudio, #backlight, #battery { padding: 6px 0; }
""" % (", ".join(seuls + ilots), ", ".join(ilots))
    return css


def hypr(c, a, a2):
    S = "~/.config/hypr/scripts/"
    cmd = {"terminal": c["app_terminal"], "menu": "pkill -x wofi || wofi --show drun", "fichiers": c["app_fichiers"],
           "navigateur": c["app_navigateur"], "reglages": "python3 ~/.local/share/nuit/reglages.py", "rapide": "python3 ~/.local/share/nuit/panneau.py son", "panneau": "swaync-client -t -sw",
           "pressepapiers": S + "pressepapiers.sh", "fond": S + "fond.sh suivant", "session": S + "session.sh", "aide": S + "aide.sh",
           "vitrine": S + "vitrine.sh", "verrouiller": "pidof hyprlock || hyprlock", "capture_zone": S + "capture.sh zone", "capture": S + "capture.sh ecran"}
    lancer, actions, pris = {}, {}, set()
    for k, t in c["raccourcis"].items():
        t = norme(t) if t else None
        if not t or t.upper() in RESERVES or t.upper() in pris: continue
        pris.add(t.upper())
        if k in ACTIONS: actions[t] = k
        else: lancer[t] = cmd[k]
    if "SUPER + T" not in pris: lancer["SUPER + T"] = c["app_terminal"]
    ecrans = [{"output": n, "mode": e.get("mode", "preferred"), "position": e.get("position", "auto"), "scale": e.get("scale", 1)} for n, e in c["ecrans"].items()]
    o = round(c["op_fichiers"], 2)
    return {
        "ecrans": ecrans, "curseur": int(c["curseur"]), "vitesse": max(0.2, float(c["vitesse"])), "bloquer_agrandi": c["bloquer_agrandi"], "flou_barre": c["barre_fond"] != "Transparent",
        "op_fichiers": "%.2f %.2f" % (o, max(0.1, o - 0.06)), "lancer": lancer, "actions": actions,
        "config": {
            "general": {"gaps_in": int(c["espace_int"]), "gaps_out": int(c["espace_ext"]), "border_size": int(c["bordure"]), "layout": c["disposition"],
                        "col": {"active_border": {"colors": ["rgba(%see)" % a, "rgba(%see)" % a2], "angle": 45}, "inactive_border": teinter("rgba(2a3a5588)", c["fond"])}},
            "decoration": {"rounding": int(c["arrondi"]), "blur": {"enabled": c["flou"], "size": int(c["flou_taille"]), "passes": int(c["flou_passes"])},
                           "shadow": {"enabled": c["ombre"], "range": 18, "render_power": 3, "color": "rgba(04081099)"}},
            "animations": {"enabled": c["animations"]},
            "dwindle": {"preserve_split": True, "force_split": 2},
            "binds": {"workspace_back_and_forth": 1 if c["double_bureau"] else 0},
            "misc": {"force_default_wallpaper": 0, "disable_hyprland_logo": True, "vrr": 2 if c["vrr"] else 0,
                     "mouse_move_enables_dpms": True, "key_press_enables_dpms": True},
            "input": {"kb_layout": c["clavier"], "kb_variant": c["variante"], "numlock_by_default": c["verrnum"],
                      "repeat_delay": int(c["repet_delai"]), "repeat_rate": int(c["repet_vitesse"]), "follow_mouse": 1 if c["suivre_souris"] else 2,
                      "sensitivity": round(float(c["sensibilite"]), 2), "accel_profile": "flat" if c["accel_plate"] else "adaptive", "natural_scroll": c["defil_naturel"],
                      "touchpad": {"natural_scroll": c["pave_naturel"], "tap_to_click": c["pave_tap"], "disable_while_typing": c["pave_frappe"]}},
        },
    }


def appel(*a):
    try: return subprocess.run(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode if a else 1
    except OSError: return 1   # programme absent
def fond(*a):
    try: subprocess.Popen(a, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError: pass


def nocturne(c):
    appel("pkill", "-x", "hyprsunset")
    if c["nocturne"]: fond("hyprsunset", "-t", str(int(c["nocturne_temp"])))


def appliquer(c, direct=True, avant=None):
    a = accent(c).lstrip("#").lower()
    if not re.fullmatch(r"[0-9a-f]{6}", a): a = "9cc4f0"
    a2 = hexa([x * 0.62 for x in rgb(a)])
    ecoute = []
    for cle, act in (("verrou", "    on-timeout = loginctl lock-session\n"),
                     ("ecran_off", "    on-timeout = hyprctl dispatch 'hl.dsp.dpms({ action = \"off\" })'\n    on-resume = hyprctl dispatch 'hl.dsp.dpms({ action = \"on\" })'\n"),
                     ("veille", "    on-timeout = systemctl suspend\n")):
        if int(c[cle]) > 0: ecoute.append("listener {\n    timeout = %d\n%s}\n" % (int(c[cle]) * 60, act))
    petit = c["term_logo"] != "Grand"
    V = {"ACCENT": a, "ACCENT2": a2, "ARGB": "%d, %d, %d" % rgb(a), "OPBARRE": "%.2f" % c["op_barre"], "OPMENU": "%.2f" % c["op_menus"],
         "OPTERM": "%.2f" % c["op_terminal"], "POLICEBARRE": str(int(c["barre_police"])), "TPOLICE": str(c["term_police"]), "TMARGE": str(int(c["term_marge"])),
         "TRAINEE": "1" if c["term_trainee"] else "0", "LISTENERS": "\n".join(ecoute),
         "LOGO": {"Petit": LOGO + "_small", "Grand": LOGO}.get(c["term_logo"], "none"), "GLYPHE": GLYPHE, "ACCUEIL": "oui" if c["term_accueil"] else "non",
         "LMIN": "70" if petit else {"ubuntu": "95", "suse": "95"}.get(SYSTEME, "88")}
    remplir = lambda t: re.sub(r"@([A-Z0-9]+)@", lambda m: V.get(m.group(1), m.group(0)), teinter(t, c["fond"]))
    change = set()
    for d, _, fs in os.walk(MODELES):
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, MODELES)
            with open(p, encoding="utf-8") as g: t = g.read()
            t = remplir(t)
            but = ICI + "/accueil.sh" if rel == "accueil.sh" else os.path.join(CFG, rel)
            if ecrire(but, t): change.add(rel.split("/")[0] if not rel.startswith("hypr/hypridle") else "hypridle")
    if ecrire(CFG + "/waybar/config.jsonc", json.dumps(barre(c), ensure_ascii=False, indent=2) + "\n"): change.add("waybar")
    if ecrire(CFG + "/waybar/style.css", remplir(barre_css(c))): change.add("waybar")
    if ecrire(CFG + "/hypr/reglages.lua", "-- Ecrit par l'application Reglages : ne pas modifier a la main\nreturn " + lua(hypr(c, a, a2)) + "\n"): change.add("hypr")
    lignes = ["%-26s %s" % (c["raccourcis"][k].replace("Return", "Entrée").replace("Space", "Espace").replace("SHIFT", "Maj").replace("SUPER", "Super"), NOMS[k]) for k in NOMS if c["raccourcis"].get(k)]
    lignes += ["%-26s %s" % x for x in (("Super + flèches", "Changer de fenêtre"), ("Super + Maj + flèches", "Déplacer la fenêtre"), ("Super + 1 à 0", "Changer de bureau"),
               ("Super + Maj + 1 à 0", "Envoyer la fenêtre au bureau"), ("Super + clic gauche", "Déplacer à la souris"), ("Super + clic droit", "Redimensionner"))]
    ecrire(ICI + "/aide.txt", "\n".join(lignes) + "\n")
    if not direct or not os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"): return change
    if "hypr" in change: appel("hyprctl", "reload")
    if "waybar" in change and appel("pkill", "-USR2", "-x", "waybar") != 0: fond("waybar")
    if "kitty" in change: appel("pkill", "-USR1", "-x", "kitty")
    if "cava" in change: appel("pkill", "-USR2", "-x", "cava")
    if "btop" in change: appel("pkill", "-USR2", "-x", "btop")
    if "swaync" in change: appel("swaync-client", "-rs")
    if "hypridle" in change: appel("pkill", "-x", "hypridle"); fond("hypridle")
    if avant is None or any(avant.get(k) != c[k] for k in ("nocturne", "nocturne_temp")): nocturne(c)
    return change


if __name__ == "__main__":
    c = charger()
    if "--demarrage" in sys.argv: nocturne(c)
    elif "--fond" in sys.argv: appliquer(c, True, c)   # le fond d'ecran vient de changer
    else:
        sauver(c); appliquer(c, "--sans-recharger" not in sys.argv); print("Configuration ecrite.")
