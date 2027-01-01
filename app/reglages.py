#!/usr/bin/env python3
"""Reglages : application de configuration du theme Nuit (Hyprland)."""
import copy, json, os, re, shutil, subprocess, sys, threading, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Pango
import generer as G

FONDS = os.path.expanduser("~/.local/share/fonds")
SCRIPTS = os.path.expanduser("~/.config/hypr/scripts/")
ACCENTS = [("Crème", "#dcc9a8"), ("Sauge", "#9cc4b8"), ("Bleu", "#9cc4f0"), ("Cyan", "#84d0d8"), ("Vert", "#8fd0b0"), ("Jaune", "#e6cf9a"), ("Orange", "#f0b890"),
           ("Rose", "#f0a5c0"), ("Violet", "#b5a8f0"), ("Gris", "#c3ccd8")]
CLAVIERS = [("Suisse français", "ch", "fr"), ("Suisse allemand", "ch", ""), ("Français (AZERTY)", "fr", ""), ("Belge", "be", ""),
            ("Canadien français", "ca", ""), ("Anglais US (QWERTY)", "us", ""), ("Anglais UK", "gb", ""), ("Allemand", "de", ""),
            ("Italien", "it", ""), ("Espagnol", "es", ""), ("Portugais", "pt", "")]
LOGOS = [
    ("Linux", [("Arch", ""), ("Hyprland", ""), ("Tux", ""), ("Debian", ""), ("Ubuntu", ""), ("Fedora", ""), ("NixOS", ""), ("Gentoo", ""), ("EndeavourOS", ""), ("CachyOS", ""), ("Manjaro", ""), ("Artix", ""), ("Garuda", ""), ("Void", ""), ("Mint", ""), ("Kali", ""), ("openSUSE", "")]),
    ("Formes", [("Étincelle", "󰫢"), ("Croissant", "󰽥"), ("Hexagone", "󰋙"), ("Ruche", "󱗿"), ("Double cercle", "󰺕"), ("Triangle", "󰔷"), ("Losange", "󰨑"), ("Atome", "󰝨"), ("Orbite", "󰀘"), ("Infini", "󰛤"), ("Yin yang", "󰚀"), ("Flocon", "󰼪"), ("Éclair", "󱐋"), ("Flamme", "󰈸"), ("Couronne", "󱇐"), ("Diamant", "󰇈"), ("Cube", "󰆧"), ("Tuiles", "󰨝"), ("Terminal", "󰞷")]),
    ("Personnages et nature", [("Chat", "󰄛"), ("Hibou", "󰏒"), ("Chauve-souris", "󰭟"), ("Manchot", "󰻀"), ("Lapin", "󱩢"), ("Oiseau", "󱗆"), ("Patte", "󰏩"), ("Alien", "󱃋"), ("Crâne", "󰯈"), ("Ninja", "󰝴"), ("Robot", "󱙺"), ("Épées", "󰞇"), ("Plume", "󰛓"), ("Sapin", "󰐅"), ("Feuille", "󰌪"), ("Tulipe", "󰧲"), ("Montagne", "󰋵")]),
    ("Kanji", [("Nuit", "夜"), ("Lune", "月"), ("Dragon", "龍"), ("Samouraï", "侍"), ("Renard", "狐"), ("Cerisier", "桜"), ("Démon", "鬼"), ("Ombre", "影"), ("Ciel", "空"), ("Cœur", "心"), ("Vent", "風"), ("Neige", "雪")]),
]
CSS = """
.logo { font-family: "JetBrainsMono Nerd Font", "Noto Sans CJK JP"; }
label.logo { font-size: 20px; }
button.logo { font-size: 28px; min-width: 52px; min-height: 52px; padding: 2px; border-radius: 14px; }
button.logo.choisi { background: alpha(@accent_bg_color, 0.55); }
.pastille { min-width: 30px; min-height: 30px; padding: 0; border-radius: 99px; }
.vignette { padding: 4px; border-radius: 14px; }
.vignette picture { border-radius: 10px; }
"""

# telecharge l'installateur du depot, met a jour le theme seulement, puis rouvre les Reglages
MAJ = r"""
u="https://raw.githubusercontent.com/$1/$2/install.sh"; export NUIT_DEPOT="$1" NUIT_BRANCHE="$2"
f="$(mktemp)"
if { curl -fsSL "$u" -o "$f" || wget -qO "$f" "$u"; } && bash "$f" --theme; then
  echo; read -rp "Nuit est à jour. Entrée pour fermer. " _
  setsid -f "$3" "$4" >/dev/null 2>&1
else
  echo; read -rp "La mise à jour n'a pas abouti (voir le message au-dessus). Entrée pour fermer. " _
fi
"""


def numero(v):
    return tuple(int(x) for x in v.split(".")) if re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6}){0,3}", v) else ()


def lire(nom, defaut=""):
    try: return open(os.path.join(G.ICI, nom), encoding="utf-8").read().strip() or defaut
    except OSError: return defaut


def sortie(*a):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError): return ""


class Fenetre(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Réglages", default_width=940, default_height=680)
        self.set_size_request(360, 400)
        self.c = G.charger(); self.attente = 0; self.applique = copy.deepcopy(self.c)
        self.toasts = Adw.ToastOverlay(); self.set_content(self.toasts)
        self.construire()
        self.connect("close-request", self.fermer)

    def construire(self, page=0):
        self.pile = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.liste = Gtk.ListBox(css_classes=["navigation-sidebar"])
        self.pages = [("Apparence", "preferences-desktop-appearance-symbolic", self.p_apparence), ("Fond d'écran", "preferences-desktop-wallpaper-symbolic", self.p_fond),
                      ("Fenêtres", "view-grid-symbolic", self.p_fenetres), ("Barre", "view-more-horizontal-symbolic", self.p_barre),
                      ("Terminal", "utilities-terminal-symbolic", self.p_terminal), ("Écrans", "video-display-symbolic", self.p_ecrans),
                      ("Clavier et souris", "input-keyboard-symbolic", self.p_entrees), ("Raccourcis", "preferences-desktop-keyboard-shortcuts-symbolic", self.p_raccourcis),
                      ("Son et réseau", "audio-volume-high-symbolic", self.p_son), ("Veille et lumière", "night-light-symbolic", self.p_veille),
                      ("Système", "emblem-system-symbolic", self.p_systeme)]
        for i, (nom, icone, f) in enumerate(self.pages):
            b = Gtk.Box(spacing=12, margin_top=4, margin_bottom=4)
            b.append(Gtk.Image(icon_name=icone)); b.append(Gtk.Label(label=nom, xalign=0))
            self.liste.append(b)
            p = Adw.PreferencesPage(); f(p); self.pile.add_named(p, str(i))
        g = Adw.ToolbarView(); g.add_top_bar(Adw.HeaderBar())
        g.set_content(Gtk.ScrolledWindow(child=self.liste, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        d = Adw.ToolbarView(); self.titre = Adw.WindowTitle(); d.add_top_bar(Adw.HeaderBar(title_widget=self.titre)); d.set_content(self.pile)
        self.split = Adw.NavigationSplitView(min_sidebar_width=200, max_sidebar_width=240,
            sidebar=Adw.NavigationPage(title="Réglages", child=g), content=Adw.NavigationPage(title="Réglages", child=d))
        self.toasts.set_child(self.split)
        pt = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 620px")); pt.add_setter(self.split, "collapsed", True)
        if not getattr(self, "pt", None): self.pt = pt; self.add_breakpoint(pt)
        self.liste.connect("row-selected", self.choisir); self.liste.connect("row-activated", lambda *_: self.split.set_show_content(True))
        self.liste.select_row(self.liste.get_row_at_index(page))

    def choisir(self, _, r):
        if r: self.pile.set_visible_child_name(str(r.get_index())); self.titre.set_title(self.pages[r.get_index()][0])

    def dire(self, t): self.toasts.add_toast(Adw.Toast(title=t, timeout=3))

    # ------------------------------------------------------------ enregistrement
    def mettre(self, cle, v):
        if self.c[cle] == v: return
        self.c[cle] = v; self.planifier()

    def planifier(self):
        if self.attente: GLib.source_remove(self.attente)
        self.attente = GLib.timeout_add(350, self.enregistrer)

    def enregistrer(self):
        self.attente = 0
        try:
            G.sauver(self.c); G.appliquer(self.c, True, self.applique); self.applique = copy.deepcopy(self.c)
        except Exception as e: self.dire("Erreur : %s" % e)
        return False

    def fermer(self, *_):
        if self.attente: GLib.source_remove(self.attente); self.enregistrer()
        return False

    # ------------------------------------------------------------ briques
    def groupe(self, p, titre, desc=None):
        g = Adw.PreferencesGroup(title=titre)
        if desc: g.set_description(desc)
        p.add(g); return g

    def inter(self, g, cle, titre, sous=None):
        r = Adw.SwitchRow(title=titre, active=self.c[cle])
        if sous: r.set_subtitle(sous)
        r.connect("notify::active", lambda w, _: self.mettre(cle, w.get_active())); g.add(r); return r

    def nombre(self, g, cle, titre, bas, haut, pas=1, dec=0, sous=None):
        r = Adw.SpinRow(title=titre, digits=dec, adjustment=Gtk.Adjustment(lower=bas, upper=haut, step_increment=pas, page_increment=pas * 5, value=self.c[cle]))
        if sous: r.set_subtitle(sous)
        r.connect("notify::value", lambda w, _: self.mettre(cle, round(w.get_value(), dec) if dec else int(round(w.get_value())))); g.add(r); return r

    def curseur(self, g, titre, v, bas, haut, pas, f, fmt):
        r = Adw.ActionRow(title=titre); e = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, bas, haut, pas)
        e.set_value(v); e.set_size_request(220, -1); e.set_valign(Gtk.Align.CENTER); e.set_draw_value(True); e.set_value_pos(Gtk.PositionType.LEFT)
        e.set_format_value_func(lambda _, x: fmt(x)); e.connect("value-changed", lambda w: f(w.get_value())); r.add_suffix(e); g.add(r); return r

    def pourcent(self, g, cle, titre, bas=0.2):
        return self.curseur(g, titre, self.c[cle], bas, 1, 0.01, lambda x: self.mettre(cle, round(x, 2)), lambda x: "%d %%" % round(x * 100))

    def choix(self, g, titre, noms, i, f, sous=None):
        r = Adw.ComboRow(title=titre, model=Gtk.StringList.new(noms), selected=max(0, i))
        if sous: r.set_subtitle(sous)
        r.connect("notify::selected", lambda w, _: f(w.get_selected())); g.add(r); return r

    def parmi(self, g, cle, titre, options, sous=None):
        v = [o[1] for o in options]
        if self.c[cle] not in v: options = options + [(str(self.c[cle]), self.c[cle])]; v.append(self.c[cle])
        return self.choix(g, titre, [o[0] for o in options], v.index(self.c[cle]), lambda i: self.mettre(cle, v[i]), sous)

    def texte(self, g, cle, titre):
        r = Adw.EntryRow(title=titre, text=self.c[cle], show_apply_button=True)
        r.connect("apply", lambda w: self.mettre(cle, w.get_text().strip() or G.DEFAUT[cle])); g.add(r); return r

    def bouton(self, g, titre, sous, f, rouge=False):
        r = Adw.ActionRow(title=titre, subtitle=sous, activatable=True); r.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        if rouge: r.add_css_class("error")
        r.connect("activated", lambda *_: f()); g.add(r); return r

    def lancer(self, *a):
        if not shutil.which(a[0]): self.dire("« %s » n'est pas installé" % a[0]); return
        subprocess.Popen(a, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def panneau(self, p): self.lancer(sys.executable or "python3", os.path.join(G.ICI, "panneau.py"), p)

    # ------------------------------------------------------------ pages
    def p_apparence(self, p):
        g = self.groupe(p, "Couleurs")
        r = Adw.ActionRow(title="Couleur d'accent"); b = Gtk.Box(spacing=6, valign=Gtk.Align.CENTER)
        perso = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), tooltip_text="Autre couleur", valign=Gtk.Align.CENTER)
        x = Gdk.RGBA(); x.parse(self.c["accent"]); perso.set_rgba(x)
        for nom, h in ACCENTS:
            k = Gtk.Button(css_classes=["pastille"], tooltip_text=nom, valign=Gtk.Align.CENTER); cp = Gtk.CssProvider(); cp.load_from_string("button { background: %s; }" % h)
            k.get_style_context().add_provider(cp, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
            def clic(_, h=h): z = Gdk.RGBA(); z.parse(h); perso.set_rgba(z)
            k.connect("clicked", clic); b.append(k)
        perso.connect("notify::rgba", lambda w, _: self.mettre("accent", "#" + G.hexa([y * 255 for y in (w.get_rgba().red, w.get_rgba().green, w.get_rgba().blue)])))
        b.append(perso); r.add_suffix(b)
        auto = self.inter(g, "accent_auto", "Couleur selon le fond d'écran", "Change toute seule avec l'image"); g.add(r)
        auto.bind_property("active", r, "sensitive", GObject.BindingFlags.SYNC_CREATE | GObject.BindingFlags.INVERT_BOOLEAN)
        self.parmi(g, "fond", "Teinte du fond", [(n, n) for n in G.FONDS])
        g = self.groupe(p, "Transparence")
        self.pourcent(g, "op_terminal", "Terminal"); self.pourcent(g, "op_barre", "Barre"); self.pourcent(g, "op_menus", "Menus et notifications"); self.pourcent(g, "op_fichiers", "Gestionnaire de fichiers", 0.4)
        g = self.groupe(p, "Flou et ombres")
        self.inter(g, "flou", "Flou derrière les fenêtres"); self.nombre(g, "flou_taille", "Taille du flou", 1, 20); self.nombre(g, "flou_passes", "Qualité du flou", 1, 5, sous="Plus haut : plus doux, mais plus gourmand"); self.inter(g, "ombre", "Ombres")
        g = self.groupe(p, "Animations")
        self.inter(g, "animations", "Animations")
        self.curseur(g, "Vitesse", self.c["vitesse"], 0.5, 2.5, 0.1, lambda x: self.mettre("vitesse", round(x, 1)), lambda x: "× %.1f" % x)

    def p_fond(self, p):
        g = self.groupe(p, "Fond d'écran", "Clique sur une image pour l'appliquer")
        b = Gtk.Button(icon_name="list-add-symbolic", css_classes=["flat"], tooltip_text="Ajouter des images"); b.connect("clicked", lambda *_: self.ajouter_fond()); g.set_header_suffix(b)
        self.grille = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=3, min_children_per_line=1, row_spacing=8, column_spacing=8, homogeneous=True)
        g.add(self.grille); self.remplir_fonds()

    def remplir_fonds(self):
        while (e := self.grille.get_first_child()): self.grille.remove(e)
        L = sorted(f for f in os.listdir(FONDS) if f.lower().endswith((".jpg", ".jpeg", ".png", ".webp"))) if os.path.isdir(FONDS) else []
        for f in L:
            ch = os.path.join(FONDS, f); i = Gtk.Picture.new_for_filename(ch); i.set_content_fit(Gtk.ContentFit.COVER); i.set_size_request(200, 118); i.set_can_shrink(True)
            b = Gtk.Button(child=i, css_classes=["flat", "vignette"], tooltip_text=f); b.connect("clicked", lambda _, ch=ch: self.lancer(SCRIPTS + "fond.sh", ch)); self.grille.append(b)

    def ajouter_fond(self):
        d = Gtk.FileDialog(title="Ajouter des images"); f = Gtk.FileFilter(name="Images")
        for m in ("image/jpeg", "image/png", "image/webp"): f.add_mime_type(m)
        l = Gio.ListStore.new(Gtk.FileFilter); l.append(f); d.set_filters(l)
        def fini(d, res):
            try: fs = d.open_multiple_finish(res)
            except GLib.Error: return
            os.makedirs(FONDS, exist_ok=True); n = 0
            for i in range(fs.get_n_items()):
                s = fs.get_item(i).get_path()
                if not s: continue
                b, e = os.path.splitext(os.path.basename(s)); t = os.path.join(FONDS, b + e); k = 2
                while os.path.exists(t): t = os.path.join(FONDS, "%s-%d%s" % (b, k, e)); k += 1
                try: shutil.copy(s, t); n += 1
                except OSError as x: self.dire(str(x))
            self.remplir_fonds(); self.dire("%d image(s) ajoutée(s)" % n)
        d.open_multiple(self, None, fini)

    def p_fenetres(self, p):
        g = self.groupe(p, "Disposition")
        self.parmi(g, "disposition", "Rangement", [("Côte à côte (classique)", "dwindle"), ("Une grande et une pile", "master"), ("Défilement horizontal", "scrolling")])
        self.inter(g, "bloquer_agrandi", "Toujours ranger côte à côte", "Empêche les applications de s'ouvrir agrandies"); self.inter(g, "suivre_souris", "Activer la fenêtre sous la souris")
        self.inter(g, "double_bureau", "Retour au bureau précédent", "En refaisant le raccourci du bureau actuel")
        g = self.groupe(p, "Forme")
        self.nombre(g, "espace_int", "Espace entre les fenêtres", 0, 40); self.nombre(g, "espace_ext", "Espace au bord de l'écran", 0, 60); self.nombre(g, "bordure", "Épaisseur du contour", 0, 10); self.nombre(g, "arrondi", "Arrondi des coins", 0, 30)

    def p_barre(self, p):
        g = self.groupe(p, "Style")
        self.parmi(g, "barre_forme", "Forme", [("Petits îlots", "Îlots"), ("Barre entière", "Entière"), ("Barre entière arrondie", "Entière arrondie")])
        self.parmi(g, "barre_fond", "Fond", [("Coloré", "Normal"), ("Flou", "Flou"), ("Complètement transparent", "Transparent")], "L'opacité du fond coloré se règle dans Apparence")
        g = self.groupe(p, "Logo du menu")
        r = Adw.ActionRow(title="Choisir un logo", subtitle="Distributions, formes, personnages, kanji", activatable=True)
        self.logo_actuel = Gtk.Label(css_classes=["logo"]); r.add_suffix(self.logo_actuel); r.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
        r.connect("activated", lambda *_: self.galerie_logos()); g.add(r); self.montrer_logo()
        r = Adw.EntryRow(title="Ou ton propre texte", text="" if len(self.c["logo"]) < 2 else self.c["logo"], show_apply_button=True)
        r.connect("apply", lambda w: w.get_text().strip() and self.choisir_logo(w.get_text().strip()[:20])); g.add(r)
        self.bouton(g, "Utiliser une image", "PNG, SVG, JPEG ou WebP", self.logo_fichier); self.nombre(g, "logo_taille", "Taille du logo", 10, 32)
        g = self.groupe(p, "Dimensions")
        self.parmi(g, "barre_position", "Position", [("En haut", "top"), ("En bas", "bottom"), ("À gauche", "left"), ("À droite", "right")], "Sur le côté : gauche, centre et droite deviennent haut, milieu et bas"); self.nombre(g, "barre_hauteur", "Épaisseur", 26, 70, sous="Au moins 44 sur le côté"); self.nombre(g, "barre_police", "Taille du texte", 9, 20)
        g = self.groupe(p, "Bureaux"); self.parmi(g, "numeros", "Style des numéros", [(x, x) for x in G.CHIFFRES]); self.nombre(g, "bureaux", "Bureaux toujours affichés", 1, 10)
        g = self.groupe(p, "Horloge")
        self.parmi(g, "heure", "Horloge", [("14:30   01.01", "{:%H:%M   %d.%m}"), ("14:30", "{:%H:%M}"), ("14:30:25", "{:%H:%M:%S}"), ("2:30 PM", "{:%I:%M %p}")])
        self.p_elements(p)

    # ---- elements de la barre
    def p_elements(self, p):
        self.zones = {}
        for z, nom in zip(G.ZONES, ("Éléments à gauche", "Éléments au centre", "Éléments à droite")):
            g = self.groupe(p, nom, "Les flèches déplacent un élément, aussi d'une zone à l'autre." if z == "gauche" else None)
            b = Gtk.MenuButton(icon_name="list-add-symbolic", css_classes=["flat"], tooltip_text="Ajouter un élément", valign=Gtk.Align.CENTER)
            g.set_header_suffix(b); self.zones[z] = (g, b, [])
        self.remplir_elements()

    def remplir_elements(self):
        B = self.c["barre"]; libres = [e for e in G.ELEMENTS if not any(e in B[z] for z in G.ZONES)]
        tout = [(z, e) for z in G.ZONES for e in B[z]]
        for z, (g, b, lignes) in self.zones.items():
            for r in lignes: g.remove(r)
            lignes.clear()
            for e in B[z]:
                r = Adw.ActionRow(title=GLib.markup_escape_text(G.ELEMENTS[e]))
                for ic, aide, d in (("go-up-symbolic", "Monter", -1), ("go-down-symbolic", "Descendre", 1)):
                    k = Gtk.Button(icon_name=ic, css_classes=["flat"], tooltip_text=aide, valign=Gtk.Align.CENTER)
                    k.set_sensitive(not ((d < 0 and z == "gauche" and B[z][0] == e) or (d > 0 and z == "droite" and B[z][-1] == e)))
                    k.connect("clicked", lambda _, e=e, d=d: self.deplacer(e, d)); r.add_suffix(k)
                k = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"], tooltip_text="Enlever", valign=Gtk.Align.CENTER)
                k.connect("clicked", lambda _, e=e: self.enlever(e)); r.add_suffix(k); g.add(r); lignes.append(r)
            if not B[z]:
                r = Adw.ActionRow(title="Vide", sensitive=False); g.add(r); lignes.append(r)
            l = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); pop = Gtk.Popover(child=Gtk.ScrolledWindow(child=l, propagate_natural_height=True, max_content_height=360, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_width=True))
            for e in libres:
                k = Gtk.Button(child=Gtk.Label(label=G.ELEMENTS[e], xalign=0), css_classes=["flat"])
                k.connect("clicked", lambda _, e=e, z=z, pop=pop: (pop.popdown(), self.ajouter(e, z))); l.append(k)
            b.set_popover(pop); b.set_sensitive(bool(libres))

    def changer_elements(self, n): self.mettre("barre", n); GLib.idle_add(lambda: self.remplir_elements() and False)
    def ajouter(self, e, z): n = copy.deepcopy(self.c["barre"]); n[z].append(e); self.changer_elements(n)
    def enlever(self, e): self.changer_elements({z: [x for x in l if x != e] for z, l in self.c["barre"].items()})

    def deplacer(self, e, d):
        n = copy.deepcopy(self.c["barre"]); z = next(z for z in G.ZONES if e in n[z]); i = n[z].index(e); j = i + d; n[z].pop(i)
        if 0 <= j <= len(n[z]): n[z].insert(j, e)
        else:
            v = G.ZONES.index(z) + d
            if not 0 <= v < 3: return
            n[G.ZONES[v]].insert(len(n[G.ZONES[v]]) if d < 0 else 0, e)
        self.changer_elements(n)

    def choisir_logo(self, t): self.c["logo_image"] = ""; self.c["logo"] = t; self.planifier(); self.montrer_logo()
    def montrer_logo(self): self.logo_actuel.set_label("Image" if self.c["logo_image"] else self.c["logo"])

    def galerie_logos(self):
        d = Adw.Dialog(title="Choisir un logo", content_width=620, content_height=560); v = Adw.ToolbarView(); v.add_top_bar(Adw.HeaderBar())
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_start=18, margin_end=18, margin_bottom=18)
        for nom, L in LOGOS:
            b.append(Gtk.Label(label=nom, xalign=0, css_classes=["heading"], margin_top=12))
            f = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, max_children_per_line=9, min_children_per_line=4, row_spacing=4, column_spacing=4)
            for aide, t in L:
                k = Gtk.Button(label=t, css_classes=["flat", "logo"], tooltip_text=aide, halign=Gtk.Align.CENTER)
                if t == self.c["logo"] and not self.c["logo_image"]: k.add_css_class("choisi")
                k.connect("clicked", lambda _, t=t: (self.choisir_logo(t), d.close())); f.append(k)
            b.append(f)
        v.set_content(Gtk.ScrolledWindow(child=b, hscrollbar_policy=Gtk.PolicyType.NEVER)); d.set_child(v); d.present(self); self.dialogue = d

    def logo_fichier(self):
        d = Gtk.FileDialog(title="Choisir un logo"); f = Gtk.FileFilter(name="Images")
        for m in ("image/png", "image/svg+xml", "image/jpeg", "image/webp"): f.add_mime_type(m)
        l = Gio.ListStore.new(Gtk.FileFilter); l.append(f); d.set_filters(l)
        def fini(d, res):
            try: s = d.open_finish(res).get_path()
            except GLib.Error: return
            if s: self.logo_image(s)
        d.open(self, None, fini)

    def logo_image(self, s):
        import time
        t = os.path.join(G.CFG, "nuit", "logo-%d%s" % (time.time(), os.path.splitext(s)[1].lower()))
        try: shutil.copy(s, t)
        except OSError as x: self.dire(str(x)); return
        v = self.c["logo_image"]; self.c["logo_image"] = t; self.planifier(); self.montrer_logo(); self.dire("Logo changé")
        if v and os.path.dirname(v) == os.path.join(G.CFG, "nuit") and os.path.isfile(v): os.remove(v)

    def p_terminal(self, p):
        g = self.groupe(p, "Texte"); self.nombre(g, "term_police", "Taille du texte", 6, 24, 0.5, 1); self.nombre(g, "term_marge", "Marge intérieure", 0, 40); self.inter(g, "term_trainee", "Traînée du curseur")
        g = self.groupe(p, "Accueil (fastfetch)", "S'adapte à la taille de la fenêtre. Visible au prochain terminal."); self.inter(g, "term_accueil", "Afficher à l'ouverture"); self.parmi(g, "term_logo", "Logo Arch", [(x, x) for x in ("Petit", "Grand", "Aucun")])

    def p_ecrans(self, p):
        try: L = json.loads(sortie("hyprctl", "monitors", "-j") or "[]")
        except ValueError: L = []
        if not L: self.groupe(p, "Aucun écran détecté", "Ouvre cette application depuis Hyprland.")
        for m in L:
            n = m["name"]; e = self.c["ecrans"].get(n, {}); modes = []
            for x in m.get("availableModes", []):
                x = x.removesuffix("Hz")
                if x not in modes: modes.append(x)
            modes.sort(key=lambda x: [-float(y) for y in re.split("[x@]", x)])
            act = "%dx%d@%.2f" % (m["width"], m["height"], m["refreshRate"])
            if act not in modes: modes.insert(0, act)
            g = self.groupe(p, n, GLib.markup_escape_text(m.get("description", "")))
            ech = [1, 1.25, 1.5, 1.6, 2]; s = m.get("scale", 1)
            if not any(abs(z - s) < 0.01 for z in ech): ech = sorted(ech + [round(s, 2)])
            pos = [("Automatique", "auto"), ("À droite des autres", "auto-right"), ("À gauche des autres", "auto-left"), ("Au-dessus", "auto-up"), ("En dessous", "auto-down")]; pv = [z[1] for z in pos]
            w = [self.choix(g, "Résolution", [z.replace("x", " × ").replace("@", "  à  ") + " Hz" for z in modes], modes.index(act), lambda i: None),
                 self.choix(g, "Échelle", ["%d %%" % round(z * 100) for z in ech], min(range(len(ech)), key=lambda i: abs(ech[i] - s)), lambda i: None)]
            w.append(self.choix(g, "Position", [z[0] for z in pos], pv.index(e["position"]) if e.get("position") in pv else 0, lambda i: None) if len(L) > 1 else None)
            b = Gtk.Button(label="Appliquer", css_classes=["suggested-action"], valign=Gtk.Align.CENTER); g.set_header_suffix(b)
            b.connect("clicked", lambda _, n=n, w=w, modes=modes, ech=ech, pv=pv: self.essai_ecran(n, {"mode": modes[w[0].get_selected()], "scale": ech[w[1].get_selected()], "position": pv[w[2].get_selected()] if w[2] else "auto"}))
        g = self.groupe(p, "Options"); self.inter(g, "vrr", "Fréquence variable (VRR)", "En plein écran, pour les jeux")

    def essai_ecran(self, n, e):
        ancien = copy.deepcopy(self.c["ecrans"]); self.c["ecrans"] = {**ancien, n: e}; self.enregistrer()
        d = Adw.MessageDialog(transient_for=self, heading="Garder cet affichage ?", body="Retour automatique dans 12 secondes."); d.add_response("non", "Revenir"); d.add_response("oui", "Garder")
        d.set_response_appearance("oui", Adw.ResponseAppearance.SUGGESTED); d.set_close_response("non"); t = {"s": 12, "fini": False}
        def rep(_, r):
            if t["fini"]: return
            t["fini"] = True
            if r != "oui": self.c["ecrans"] = ancien; self.enregistrer()
        def tic():
            if t["fini"]: return False
            t["s"] -= 1; d.set_body("Retour automatique dans %d secondes." % t["s"])
            if t["s"] <= 0: d.response("non"); d.close(); return False
            return True
        d.connect("response", rep); GLib.timeout_add_seconds(1, tic); d.present()

    def p_entrees(self, p):
        g = self.groupe(p, "Clavier"); act = (self.c["clavier"], self.c["variante"]); L = list(CLAVIERS)
        if act not in [x[1:] for x in L]: L.append(("Actuel : %s %s" % act, *act))
        def clav(i): self.c["clavier"], self.c["variante"] = L[i][1:]; self.planifier()
        self.choix(g, "Disposition", [x[0] for x in L], [x[1:] for x in L].index(act), clav)
        self.inter(g, "verrnum", "Verr. num. au démarrage"); self.nombre(g, "repet_delai", "Délai avant répétition (ms)", 150, 1000, 25); self.nombre(g, "repet_vitesse", "Vitesse de répétition", 5, 80)
        g = self.groupe(p, "Souris")
        self.curseur(g, "Vitesse du pointeur", self.c["sensibilite"], -1, 1, 0.05, lambda x: self.mettre("sensibilite", round(x, 2)), lambda x: "%+.2f" % x)
        self.inter(g, "accel_plate", "Sans accélération", "Mieux pour les jeux de tir"); self.inter(g, "defil_naturel", "Inverser le défilement"); self.nombre(g, "curseur", "Taille du curseur", 16, 64, 4, sous="Au prochain démarrage de la session")
        g = self.groupe(p, "Pavé tactile"); self.inter(g, "pave_naturel", "Inverser le défilement"); self.inter(g, "pave_tap", "Toucher pour cliquer"); self.inter(g, "pave_frappe", "Désactiver pendant la frappe")

    def p_raccourcis(self, p):
        g = self.groupe(p, "Raccourcis", "Écris par exemple SUPER + SHIFT + A, puis valide avec la coche. Vide : désactivé.")
        for k, nom in G.NOMS.items():
            r = Adw.EntryRow(title=GLib.markup_escape_text(nom), text=self.c["raccourcis"][k], show_apply_button=True)
            r.connect("apply", lambda w, k=k: self.raccourci(w, k)); r.connect("changed", lambda w: w.remove_css_class("error")); g.add(r)
        g = self.groupe(p, "Applications ouvertes"); self.texte(g, "app_terminal", "Terminal"); self.texte(g, "app_navigateur", "Navigateur"); self.texte(g, "app_fichiers", "Fichiers")

    def raccourci(self, w, k):
        t = w.get_text().strip(); n = G.norme(t) if t else ""
        if n is None: w.add_css_class("error"); self.dire("Raccourci non valide"); return
        if n.upper() in G.RESERVES: w.add_css_class("error"); self.dire("Réservé aux fenêtres et aux bureaux"); return
        for a, b in self.c["raccourcis"].items():
            if n and a != k and b and G.norme(b) == n: w.add_css_class("error"); self.dire("Déjà utilisé par « %s »" % G.NOMS[a]); return
        self.c["raccourcis"][k] = n; self.planifier(); self.dire("Raccourci enregistré")

    def p_son(self, p):
        g = self.groupe(p, "Son")
        for cible, nom in (("@DEFAULT_AUDIO_SINK@", "Volume"), ("@DEFAULT_AUDIO_SOURCE@", "Micro")):
            m = re.search(r"([0-9.]+)", sortie("wpctl", "get-volume", cible))
            if m: self.curseur(g, nom, min(1, float(m.group(1))), 0, 1, 0.01, lambda x, c=cible: subprocess.Popen(["wpctl", "set-volume", c, "%.2f" % x]), lambda x: "%d %%" % round(x * 100))
        self.bouton(g, "Sorties, micro et applications", "Choisir le casque, l'écran, les enceintes...", lambda: self.panneau("son"))
        g = self.groupe(p, "Réseau"); self.bouton(g, "Wi-Fi", "Choisir un réseau", lambda: self.panneau("wifi")); self.bouton(g, "Bluetooth", "Associer ou connecter un appareil", lambda: self.panneau("bluetooth")); self.bouton(g, "Connexions avancées", "Adresse IP, VPN, partage...", lambda: self.lancer("nm-connection-editor"))

    def p_veille(self, p):
        g = self.groupe(p, "Inactivité", "En minutes. 0 : jamais."); self.nombre(g, "verrou", "Verrouiller après", 0, 180); self.nombre(g, "ecran_off", "Éteindre l'écran après", 0, 180); self.nombre(g, "veille", "Mettre en veille après", 0, 300, 5)
        g = self.groupe(p, "Lumière nocturne"); self.inter(g, "nocturne", "Réduire la lumière bleue"); self.nombre(g, "nocturne_temp", "Température (K)", 2000, 6500, 100, sous="Plus bas : plus orangé")

    def p_systeme(self, p):
        self.version = (lire("VERSION").splitlines() or [""])[0].strip()
        g = self.groupe(p, "Nuit", "Rien n'est vérifié ni installé sans ton accord.")
        self.maj = Adw.ActionRow(title="Mise à jour de Nuit", subtitle="Version installée : %s" % (self.version or "inconnue"))
        self.maj_attente = Gtk.Spinner(valign=Gtk.Align.CENTER); self.maj.add_suffix(self.maj_attente)
        self.maj_bouton = Gtk.Button(label="Vérifier", valign=Gtk.Align.CENTER); self.maj_bouton.connect("clicked", lambda *_: self.verifier_maj())
        self.maj.add_suffix(self.maj_bouton); g.add(self.maj)
        g = self.groupe(p, "Entretien")
        for prog, cmd in (("pacman", ["pacman", "-Syu"]), ("apt", ["sh", "-c", "apt update && apt full-upgrade"]), ("dnf", ["dnf", "upgrade"]), ("zypper", ["zypper", "dup"])):
            if shutil.which(prog):
                self.bouton(g, "Mettre le système à jour", "Ouvre un terminal et lance %s" % prog, lambda c=cmd: self.lancer("kitty", "--hold", "sudo", *c)); break
        self.bouton(g, "Activité du système", "Processeur, mémoire et programmes", lambda: self.lancer("kitty", "btop"))
        self.bouton(g, "Recharger le bureau", "Si quelque chose s'affiche mal", self.recharger)
        g = self.groupe(p, "Session"); self.bouton(g, "Éteindre, redémarrer...", "Ouvre le menu de session", lambda: self.lancer(SCRIPTS + "session.sh"))
        g = self.groupe(p, "Remise à zéro"); self.bouton(g, "Rétablir les réglages d'origine", "Le clavier et les écrans sont conservés", self.reinit, True)

    # mise a jour de Nuit : seulement quand on clique sur « Vérifier »
    def verifier_maj(self):
        self.maj_bouton.set_sensitive(False); self.maj_attente.start(); self.maj.set_subtitle("Vérification...")
        depot = lire("depot", "Tinaxx223/nuit-hyprland main").split()
        if len(depot) != 2 or not re.fullmatch(r"[\w.-]+/[\w.-]+", depot[0]) or not re.fullmatch(r"[\w./-]+", depot[1]): depot = ["Tinaxx223/nuit-hyprland", "main"]
        def chercher():
            texte, erreur = "", ""
            try:
                with urllib.request.urlopen("https://raw.githubusercontent.com/%s/%s/VERSION" % tuple(depot), timeout=10) as r: texte = r.read(4000).decode("utf-8", "replace")
            except urllib.error.HTTPError as e: erreur = "Le dépôt GitHub est introuvable." if e.code == 404 else "GitHub a répondu par une erreur (%d)." % e.code
            except (OSError, ValueError): erreur = "Impossible de joindre GitHub. Vérifie ta connexion."
            GLib.idle_add(lambda: self.resultat_maj(depot, texte, erreur) and False)
        threading.Thread(target=chercher, daemon=True).start()

    def resultat_maj(self, depot, texte, erreur):
        self.maj_attente.stop(); self.maj_bouton.set_sensitive(True)
        lignes = [l.strip() for l in texte.splitlines() if l.strip()]; neuve = lignes[0] if lignes else ""
        if not erreur and not numero(neuve): erreur = "Le numéro de version en ligne est illisible."
        if erreur: self.maj.set_subtitle(erreur); return
        if numero(neuve) <= numero(self.version): self.maj.set_subtitle("Nuit est à jour (version %s)" % self.version); return
        self.maj.set_subtitle("Version %s disponible" % neuve)
        d = Adw.MessageDialog(transient_for=self, heading="Nuit %s est disponible" % neuve,
            body="\n".join(lignes[1:12] + ([""] if lignes[1:] else []) + ["Tes réglages sont conservés et tes fichiers actuels sont sauvegardés. Un terminal s'ouvre pour l'installation."]))
        d.add_response("non", "Plus tard"); d.add_response("oui", "Mettre à jour")
        d.set_response_appearance("oui", Adw.ResponseAppearance.SUGGESTED); d.set_default_response("oui"); d.set_close_response("non")
        d.connect("response", lambda _, r: self.installer_maj(depot) if r == "oui" else None); d.present()

    def installer_maj(self, depot):
        if not shutil.which("kitty"): self.dire("« kitty » n'est pas installé"); return
        self.lancer("kitty", "--title", "Mise à jour de Nuit", "bash", "-c", MAJ, "nuit", *depot, sys.executable or "python3", os.path.join(G.ICI, "reglages.py"))
        self.close()   # l'ancienne version de l'application ne doit plus ecrire pendant la mise a jour

    def recharger(self):
        self.enregistrer(); subprocess.run(["pkill", "-x", "waybar"]); GLib.timeout_add(400, lambda: self.lancer("waybar") and False)
        self.lancer("hyprctl", "reload"); self.dire("Bureau rechargé")

    def reinit(self):
        d = Adw.MessageDialog(transient_for=self, heading="Tout rétablir ?", body="Tes réglages d'apparence et tes raccourcis seront remplacés par ceux d'origine."); d.add_response("non", "Annuler"); d.add_response("oui", "Rétablir")
        d.set_response_appearance("oui", Adw.ResponseAppearance.DESTRUCTIVE); d.set_close_response("non")
        def rep(_, r):
            if r != "oui": return
            n = copy.deepcopy(G.DEFAUT)
            for k in ("clavier", "variante", "ecrans"): n[k] = self.c[k]
            self.c = n; self.enregistrer(); self.construire(len(self.pages) - 1); self.dire("Réglages d'origine rétablis")
        d.connect("response", rep); d.present()


class App(Adw.Application):
    def __init__(self): super().__init__(application_id="ch.nuit.ReglagesNuit", flags=Gio.ApplicationFlags.DEFAULT_FLAGS)

    def do_activate(self):
        w = self.get_active_window()
        if not w:
            Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
            cp = Gtk.CssProvider(); cp.load_from_string(CSS); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), cp, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            w = Fenetre(self)
        w.present()


if __name__ == "__main__": sys.exit(App().run(sys.argv[:1]))
