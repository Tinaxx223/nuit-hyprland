#!/usr/bin/env python3
"""Petits panneaux du theme Nuit : son, Wi-Fi et Bluetooth.   usage : panneau.py son|wifi|bluetooth"""
import json, os, re, subprocess, sys, threading
from ctypes import CDLL
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
COUCHE = False
for _l in ("libgtk4-layer-shell.so.0", "libgtk4-layer-shell.so"):   # doit etre charge avant GTK
    try: CDLL(_l); COUCHE = True; break
    except OSError: pass
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
if COUCHE:
    try: gi.require_version("Gtk4LayerShell", "1.0"); from gi.repository import Gtk4LayerShell as LS
    except (ValueError, ImportError): COUCHE = False
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
import generer as G

PAGES = {"son": ("Son", "audio-volume-high-symbolic"), "wifi": ("Wi-Fi", "network-wireless-symbolic"), "bluetooth": ("Bluetooth", "bluetooth-active-symbolic")}
ELEMENT = {"son": "volume", "wifi": "reseau", "bluetooth": "bluetooth"}
CSS = """
window.panneau { background: transparent; }
.cadre { background: alpha(@window_bg_color, %.2f); color: @window_fg_color; border: 1px solid alpha(@accent_color, 0.28); border-radius: 18px; padding: 14px; }
.cadre .onglet { min-width: 34px; min-height: 34px; padding: 0; border-radius: 11px; }
.cadre .onglet.actif { background: alpha(@accent_color, 0.25); color: @accent_color; }
.cadre .titre { font-weight: 800; font-size: 17px; }
.cadre .section { font-weight: 700; font-size: 12px; opacity: 0.65; margin-top: 10px; margin-bottom: 2px; }
.cadre .ligne { padding: 8px 10px; border-radius: 12px; }
.cadre .ligne.actif { background: alpha(@accent_color, 0.18); }
.cadre .nom { font-weight: 600; }
.cadre .detail { font-size: 12px; opacity: 0.68; }
.cadre .pct { font-size: 12px; font-weight: 700; min-width: 40px; }
.cadre .carte { background: alpha(@window_fg_color, 0.06); border-radius: 14px; padding: 6px 10px; }
.cadre .erreur { color: #e58c9a; font-size: 12px; }
"""


def cmd(*a, t=12):
    """Lance une commande ; renvoie (reussi, sortie, erreur)."""
    try:
        r = subprocess.run(a, capture_output=True, text=True, errors="replace", timeout=t, stdin=subprocess.DEVNULL, env={**os.environ, "LC_ALL": "C.UTF-8"})
        return r.returncode == 0, r.stdout, r.stderr
    except FileNotFoundError: return False, "", "« %s » n'est pas installé" % a[0]
    except subprocess.SubprocessError: return False, "", "Pas de réponse"


def fond(f, fini=None):
    """Execute f hors de l'interface puis rend le resultat a fini."""
    def go():
        try: r = f()
        except Exception as e: print("panneau :", e, file=sys.stderr); r = None
        if fini: GLib.idle_add(lambda: fini(r) and False)
    threading.Thread(target=go, daemon=True).start()


def lancer(*a):
    try: subprocess.Popen(a, start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return True
    except OSError: return False


# ---------------------------------------------------------------------- son
SORTIES = {"speaker": ("Haut-parleurs", "audio-speakers-symbolic"), "headphones": ("Casque", "audio-headphones-symbolic"), "headset": ("Micro-casque", "audio-headset-symbolic"),
           "hdmi": ("Écran", "video-display-symbolic"), "line": ("Sortie ligne", "audio-card-symbolic"), "spdif": ("Sortie numérique", "audio-card-symbolic")}
ENTREES = {"mic": ("Micro", "audio-input-microphone-symbolic"), "headset": ("Micro du casque", "audio-headset-symbolic"), "headphones": ("Micro du casque", "audio-headset-symbolic"), "line": ("Entrée ligne", "audio-card-symbolic")}


def nom_son(a, port, ecrans, sortie):
    """Nom clair d'un appareil audio : (nom, detail, icone)."""
    p = a.get("properties", {}); d = a.get("description", ""); T = SORTIES if sortie else ENTREES
    if p.get("device.api") == "bluez5" or "bluez" in a.get("name", ""):
        return p.get("device.alias") or d, "Bluetooth", "audio-headphones-symbolic" if sortie else "audio-headset-symbolic"
    t = (port or {}).get("type", "").lower().replace(" ", ""); txt = ((port or {}).get("description", "") + " " + (port or {}).get("name", "")).lower()
    if t in ("", "unknown", "analog"):
        t = next((k for m, k in (("hdmi", "hdmi"), ("displayport", "hdmi"), ("headset", "headset"), ("headphone", "headphones"), ("speaker", "speaker"), ("mic", "mic"), ("digital", "spdif"), ("line", "line")) if m in txt or (not port and m in a.get("name", ""))), "")
    usb = p.get("device.bus") == "usb"; produit = p.get("device.product.name") or d
    if t.startswith("hdmi") or t == "displayport":
        e = ecrans.get((port or {}).get("name")); return ("Écran " + e if e else "Écran (HDMI)"), "Son par le câble vidéo", "video-display-symbolic"
    nom, ic = T.get(t, ("Haut-parleurs", "audio-speakers-symbolic") if sortie else ("Micro", "audio-input-microphone-symbolic"))
    if usb: return produit, nom + " USB", "audio-headset-symbolic" if sortie else ic
    if not sortie and (t == "mic" or not t) and ("internal" in txt or "digital mic" in (txt + d).lower() or p.get("device.form_factor") == "internal"): nom = "Micro intégré"
    if p.get("node.virtual") == "true" or p.get("device.class") == "filter": return d, "Appareil virtuel", ic
    return nom, "De l'ordinateur" if p.get("device.bus") == "pci" or "pci" in a.get("name", "") else d, ic


def volume_de(a):
    v = [int(x.get("value_percent", "0").strip().rstrip("%") or 0) for x in a.get("volume", {}).values()]
    return round(sum(v) / len(v)) if v else 0


def lire_son():
    def js(*a):
        ok, s, _ = cmd("pactl", "-f", "json", *a)
        try: return json.loads(s) if ok else None
        except ValueError: return None
    inf = js("info"); so = js("list", "sinks"); en = js("list", "sources")
    if inf is None or so is None: return None
    ecrans = {}
    for c in js("list", "cards") or []:
        for n, p in (c.get("ports") or {}).items():
            e = (p.get("properties") or {}).get("device.product.name")
            if e: ecrans[n] = e
    R = {"sortie": [], "entree": [], "apps": []}
    for cle, L, sortie in (("sortie", so, True), ("entree", en or [], False)):
        defaut = inf.get("default_sink_name" if sortie else "default_source_name")
        for a in L:
            if not sortie and (a.get("name", "").endswith(".monitor") or a.get("properties", {}).get("device.class") == "monitor"): continue
            ports = [x for x in a.get("ports") or [] if "not available" not in str(x.get("availability", ""))]
            act = a.get("active_port"); ports = ports or [x for x in a.get("ports") or [] if x.get("name") == act] or [None]
            for p in ports:
                n, d, i = nom_son(a, p, ecrans, sortie)
                R[cle].append({"id": a["name"], "port": p and p.get("name"), "nom": n, "detail": d, "icone": i, "vol": volume_de(a), "muet": bool(a.get("mute")),
                               "actif": a["name"] == defaut and (p is None or p.get("name") == act or len(ports) == 1)})
        noms = [x["nom"] for x in R[cle]]
        for x in R[cle]:
            if noms.count(x["nom"]) > 1:
                src = next(a for a in L if a["name"] == x["id"]); x["detail"] = src.get("description", x["detail"])
    for a in js("list", "sink-inputs") or []:
        p = a.get("properties", {})
        R["apps"].append({"id": str(a["index"]), "nom": p.get("application.name") or p.get("media.name") or "Application", "detail": p.get("media.name", ""),
                          "icone": p.get("application.icon_name") or p.get("application.process.binary") or "", "vol": volume_de(a), "muet": bool(a.get("mute"))})
    return R


# -------------------------------------------------------------------- wi-fi
def champs(l): return [x.replace("\\:", ":").replace("\\\\", "\\") for x in re.split(r"(?<!\\):", l)]


def lire_wifi(scan=False):
    ok, s, e = cmd("nmcli", "-t", "-f", "WIFI", "radio")
    if not ok: return None
    R = {"allume": s.strip() == "enabled", "reseaux": [], "cable": None, "carte": False}
    for l in cmd("nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device")[1].splitlines():
        c = champs(l)
        if len(c) < 4: continue
        if c[1] == "ethernet" and c[2] == "connected": R["cable"] = c[3]
        if c[1] == "wifi": R["carte"] = True
    if not R["allume"]: return R
    connus = {}
    for l in cmd("nmcli", "-t", "-f", "UUID,TYPE", "connection", "show")[1].splitlines():
        c = champs(l)
        if len(c) > 1 and c[1] in ("802-11-wireless", "wifi"):
            n = cmd("nmcli", "-g", "802-11-wireless.ssid", "connection", "show", c[0])[1].rstrip("\n").replace("\\:", ":").replace("\\\\", "\\")
            connus.setdefault(n, c[0])
    vus = {}
    for l in cmd("nmcli", "-t", "-f", "IN-USE,SIGNAL,SECURITY,SSID", "device", "wifi", "list", "--rescan", "yes" if scan else "no", t=25)[1].splitlines():
        c = champs(l)
        if len(c) < 4 or not c[3]: continue
        r = {"ssid": c[3], "signal": int(c[1] or 0), "secu": c[2] if c[2] != "--" else "", "actif": c[0] == "*", "uuid": connus.get(c[3])}
        v = vus.get(c[3])
        if not v or r["actif"] or (r["signal"] > v["signal"] and not v["actif"]): vus[c[3]] = r
    R["reseaux"] = sorted(vus.values(), key=lambda r: (not r["actif"], not r["uuid"], -r["signal"]))
    return R


def connecter_wifi(r, mdp=None):
    if r["uuid"] and mdp is None: ok, s, e = cmd("nmcli", "-w", "25", "connection", "up", "uuid", r["uuid"], t=35)
    else:
        if r["uuid"]: cmd("nmcli", "connection", "delete", "uuid", r["uuid"])
        ok, s, e = cmd("nmcli", "-w", "30", "device", "wifi", "connect", r["ssid"], *(["password", mdp] if mdp else []), t=40)
        if not ok and mdp:   # ne garde pas un profil avec un mauvais mot de passe
            for l in cmd("nmcli", "-t", "-f", "UUID,TYPE,NAME", "connection", "show")[1].splitlines():
                c = champs(l)
                if len(c) > 2 and c[1] in ("802-11-wireless", "wifi") and c[2] == r["ssid"]: cmd("nmcli", "connection", "delete", "uuid", c[0])
    if ok: return None
    m = (e + s).lower()
    if "secrets were required" in m or "802-1x" in m or "password" in m or "psk" in m: return "Mot de passe refusé"
    if "no network" in m or "not found" in m: return "Réseau introuvable"
    return "Connexion impossible"


# ---------------------------------------------------------------- bluetooth
BT_ICONES = {"audio": "audio-headphones-symbolic", "input-gaming": "input-gaming-symbolic", "input-keyboard": "input-keyboard-symbolic", "input-mouse": "input-mouse-symbolic", "phone": "phone-symbolic", "computer": "computer-symbolic"}


def lire_bt():
    ok, s, _ = cmd("bluetoothctl", "show", t=5)
    if not ok or "Powered:" not in s: return {"carte": False, "allume": False, "appareils": []}
    R = {"carte": True, "allume": "Powered: yes" in s, "appareils": []}
    if not R["allume"]: return R
    for l in cmd("bluetoothctl", "devices", t=5)[1].splitlines():
        m = re.match(r"Device ([0-9A-F:]{17}) (.*)", l.strip())
        if not m: continue
        i = cmd("bluetoothctl", "info", m.group(1), t=5)[1]
        nom = (re.search(r"^\s*Alias: (.*)$", i, re.M) or m).group(1) if "Alias:" in i else m.group(2)
        pb = re.search(r"Battery Percentage:.*\((\d+)\)", i); ic = re.search(r"^\s*Icon: (.*)$", i, re.M); ic = ic.group(1) if ic else ""
        sans = bool(re.fullmatch(r"[0-9A-F]{2}([-:][0-9A-F]{2}){5}", nom))
        R["appareils"].append({"mac": m.group(1), "nom": nom, "sans_nom": sans, "associe": "Paired: yes" in i, "actif": "Connected: yes" in i, "batterie": int(pb.group(1)) if pb else None,
                               "icone": next((v for k, v in BT_ICONES.items() if ic.startswith(k)), "bluetooth-active-symbolic")})
    R["appareils"] = sorted((a for a in R["appareils"] if a["associe"] or not a["sans_nom"]), key=lambda a: (not a["actif"], not a["associe"], a["nom"].lower()))
    return R


def agir_bt(a):
    if a["actif"]: return None if cmd("bluetoothctl", "disconnect", a["mac"])[0] else "Déconnexion impossible"
    if not a["associe"]:
        ok, s, e = cmd("bluetoothctl", "--timeout", "30", "pair", a["mac"], t=35)
        if not ok and "AlreadyExists" not in s + e: return "Association refusée. Vérifie que l'appareil est en mode association."
        cmd("bluetoothctl", "trust", a["mac"])
    ok, s, _ = cmd("bluetoothctl", "connect", a["mac"], t=25)
    return None if ok and "Failed" not in s else "Connexion impossible. L'appareil est-il allumé ?"


# ---------------------------------------------------------------- interface
def etiq(t, *c, coupe=True): return Gtk.Label(label=t, xalign=0, hexpand=True, css_classes=list(c), ellipsize=Pango.EllipsizeMode.END if coupe else Pango.EllipsizeMode.NONE, wrap=not coupe)


class Panneau(Gtk.ApplicationWindow):
    def __init__(self, app, page):
        super().__init__(application=app, title="Nuit - panneau", css_classes=["panneau"], decorated=False)
        self.page = None; self.signe = None; self.boites = {}; self.glisse = 0; self.ouvert = None; self.occupe = None; self.scan = None; self.message = {}
        self.c = G.charger()
        self.cadre = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, css_classes=["cadre"], width_request=390)
        t = Gtk.Box(spacing=4, margin_bottom=4); self.titre = etiq("", "titre"); t.append(self.titre); self.onglets = {}
        for k, (n, i) in PAGES.items():
            b = Gtk.Button(icon_name=i, css_classes=["flat", "onglet"], tooltip_text=n); b.connect("clicked", lambda _, k=k: self.aller(k)); t.append(b); self.onglets[k] = b
        self.cadre.append(t)
        self.corps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.defil = Gtk.ScrolledWindow(child=self.corps, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, max_content_height=560); self.cadre.append(self.defil)
        k = Gtk.EventControllerKey(); k.connect("key-pressed", lambda _, v, *a: v == Gdk.KEY_Escape and (self.close() or True)); self.add_controller(k)
        if COUCHE and LS.is_supported():
            LS.init_for_window(self); LS.set_namespace(self, "nuit-panneau"); LS.set_layer(self, LS.Layer.OVERLAY); LS.set_keyboard_mode(self, LS.KeyboardMode.ON_DEMAND)
            for b in (LS.Edge.TOP, LS.Edge.BOTTOM, LS.Edge.LEFT, LS.Edge.RIGHT): LS.set_anchor(self, b, True)
            f = Gtk.Box(hexpand=True, vexpand=True); f.append(self.cadre); self.set_child(f); self.cadre.set_hexpand(True); self.cadre.set_vexpand(True); m = 10
            self.cadre.set_margin_top(m); self.cadre.set_margin_bottom(m); self.cadre.set_margin_start(m); self.cadre.set_margin_end(m)
            g = Gtk.GestureClick(); g.connect("pressed", self.dehors); self.add_controller(g)
        else:
            self.set_child(self.cadre); self.set_resizable(False); self.connect("notify::is-active", lambda *_: self.is_active() or GLib.timeout_add(150, lambda: (self.is_active() or self.close()) and False))
        self.aller(page); GLib.timeout_add(2000, self.tic)

    def dehors(self, _, n, x, y):
        w = self.pick(x, y, Gtk.PickFlags.DEFAULT)
        while w:
            if w is self.cadre: return
            w = w.get_parent()
        self.close()

    def placer(self):
        """A cote de l'icone : suit la position de la barre et la zone de l'element."""
        z = next((z for z in G.ZONES if ELEMENT[self.page] in self.c["barre"][z]), "droite"); A = Gtk.Align
        le = {"gauche": A.START, "centre": A.CENTER, "droite": A.END}[z]; p = self.c["barre_position"]
        if p in ("left", "right"): self.cadre.set_halign(A.START if p == "left" else A.END); self.cadre.set_valign(le)
        else: self.cadre.set_valign(A.END if p == "bottom" else A.START); self.cadre.set_halign(le)

    def aller(self, page):
        if page == self.page: return
        self.page = page; self.signe = None; self.ouvert = None; self.titre.set_label(PAGES[page][0]); self.message.pop(page, None)
        for k, b in self.onglets.items(): (b.add_css_class if k == page else b.remove_css_class)("actif")
        self.placer(); self.vider(); self.corps.append(etiq("Chargement…", "detail")); self.lire()
        if page == "wifi": self.lire(True)
        if page == "bluetooth": self.chercher_bt()
        elif self.scan: self.scan.terminate(); self.scan = None

    def vider(self):
        while (e := self.corps.get_first_child()): self.corps.remove(e)

    def tic(self):
        if not self.glisse and not self.occupe: self.lire()
        return True

    def lire(self, scan=False):
        p = self.page; f = {"son": lire_son, "wifi": lambda: lire_wifi(scan), "bluetooth": lire_bt}[p]
        fond(f, lambda d: self.montrer(p, d))

    def montrer(self, p, d, force=False):
        if p != self.page or self.glisse: return
        if p == "wifi" and self.ouvert and not force: return   # un mot de passe est peut-etre en cours de saisie
        self.donnees = d; s = json.dumps([d, self.occupe, self.message.get(p), self.ouvert], ensure_ascii=False)
        if s == self.signe and not force: return
        self.signe = s; v = self.defil.get_vadjustment().get_value(); self.vider(); getattr(self, "v_" + p)(d)
        if self.message.get(p): self.corps.append(etiq(self.message[p], "erreur", coupe=False))
        GLib.idle_add(lambda: self.defil.get_vadjustment().set_value(v) and False)

    def redessiner(self): self.montrer(self.page, self.donnees, True)
    def section(self, t): self.corps.append(etiq(t, "section"))

    def ligne(self, nom, detail, icone, actif, f, suffixe=None):
        b = Gtk.Box(spacing=12); b.append(Gtk.Image(icon_name=icone, pixel_size=18)); t = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.CENTER); t.append(etiq(nom, "nom"))
        if detail: t.append(etiq(detail, "detail"))
        b.append(t)
        if suffixe: b.append(suffixe)
        k = Gtk.Button(child=b, css_classes=["flat", "ligne"] + (["actif"] if actif else [])); k.connect("clicked", lambda *_: f()); self.corps.append(k); return k

    def interrupteur(self, nom, actif, f):
        b = Gtk.Box(spacing=10, css_classes=["carte"]); b.append(etiq(nom, "nom")); s = Gtk.Switch(active=actif, valign=Gtk.Align.CENTER, margin_top=4, margin_bottom=4); s.connect("notify::active", lambda w, _: f(w.get_active())); b.append(s); self.corps.append(b)

    def pied(self, t, *a):
        b = Gtk.Button(label=t, css_classes=["flat", "detail"], margin_top=6); b.connect("clicked", lambda *_: lancer(*a) and self.close()); self.corps.append(b)

    def reglette(self, d, genre, nom=None, icone=None):
        """Curseur de volume avec bouton muet."""
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, css_classes=["carte"])
        if nom: b.append(etiq(nom, "nom"))
        h = Gtk.Box(spacing=8); cible = {"sink": "@DEFAULT_SINK@", "source": "@DEFAULT_SOURCE@"}.get(genre, d["id"]); son = genre != "source"
        ic = lambda m: ("audio-volume-muted-symbolic" if m else "audio-volume-high-symbolic") if son else ("microphone-sensitivity-muted-symbolic" if m else "audio-input-microphone-symbolic")
        k = Gtk.Button(icon_name=ic(d["muet"]), css_classes=["flat", "circular"], tooltip_text="Remettre le son" if d["muet"] else "Couper")
        k.connect("clicked", lambda *_: fond(lambda: cmd("pactl", "set-%s-mute" % genre, cible, "toggle"), lambda _: self.lire())); h.append(k)
        e = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1); e.set_value(min(100, d["vol"])); e.set_hexpand(True); p = Gtk.Label(label="%d %%" % d["vol"], css_classes=["pct"])
        etat = {"t": 0, "v": None}
        def envoyer():
            etat["t"] = 0; cmd("pactl", "set-%s-volume" % genre, cible, "%d%%" % etat["v"]); self.glisse += 1; GLib.timeout_add(700, rendre); return False
        def rendre(): self.glisse = max(0, self.glisse - 1); return False
        def change(w):
            etat["v"] = round(w.get_value()); p.set_label("%d %%" % etat["v"])
            if not etat["t"]: etat["t"] = GLib.timeout_add(60, envoyer)
        e.connect("value-changed", change); h.append(e); h.append(p); b.append(h); self.corps.append(b)

    # ---------------------------------------------------------------- pages
    def v_son(self, d):
        if d is None: self.corps.append(etiq("Le son n'est pas disponible. Vérifie que pipewire-pulse et pactl sont installés.", "detail", coupe=False)); return
        def choisir(x, sink):
            g = "sink" if sink else "source"
            def f():
                if x["port"]: cmd("pactl", "set-%s-port" % g, x["id"], x["port"])
                cmd("pactl", "set-default-" + g, x["id"])
                if sink:
                    for a in d["apps"]: cmd("pactl", "move-sink-input", a["id"], x["id"])
            fond(f, lambda _: self.lire())
        for cle, sink, titre, vide in (("sortie", True, "Écouter sur", "Aucune sortie"), ("entree", False, "Micro utilisé", "Aucun micro")):
            act = next((x for x in d[cle] if x["actif"]), None)
            if act: self.reglette(act, "sink" if sink else "source", "Volume" if sink else "Niveau du micro")
            self.section(titre)
            for x in d[cle]: self.ligne(x["nom"], x["detail"], x["icone"], x["actif"], lambda x=x, s=sink: choisir(x, s), Gtk.Image(icon_name="object-select-symbolic") if x["actif"] else None)
            if not d[cle]: self.corps.append(etiq(vide, "detail"))
        if d["apps"]:
            self.section("Volume par application")
            for a in d["apps"]: self.reglette(a, "sink-input", a["nom"] + (" · " + a["detail"] if a["detail"] and a["detail"] != a["nom"] else ""))
        self.pied("Options avancées", "pavucontrol")

    def v_wifi(self, d):
        if d is None: self.corps.append(etiq("NetworkManager n'est pas disponible.", "detail", coupe=False)); return
        if d["cable"]: self.ligne("Câble réseau", "Connecté", "network-wired-symbolic", True, lambda: None)
        if not d["carte"]: self.corps.append(etiq("Aucune carte Wi-Fi détectée.", "detail")); self.pied("Options avancées", "nm-connection-editor"); return
        def allumer(v): fond(lambda: (cmd("nmcli", "radio", "wifi", "on" if v else "off"), v and __import__("time").sleep(2.5)), lambda _: self.lire(v))
        self.interrupteur("Wi-Fi", d["allume"], allumer)
        if not d["allume"]: return
        h = Gtk.Box(); h.append(etiq("Réseaux", "section")); a = Gtk.Button(icon_name="view-refresh-symbolic", css_classes=["flat", "circular"], tooltip_text="Actualiser"); a.connect("clicked", lambda *_: (setattr(self, "ouvert", None), self.lire(True))); h.append(a); self.corps.append(h)
        if not d["reseaux"]: self.corps.append(etiq("Recherche des réseaux…", "detail"))
        for r in d["reseaux"][:25]:
            s = r["signal"]; ic = "network-wireless-signal-%s-symbolic" % ("excellent" if s > 75 else "good" if s > 50 else "ok" if s > 25 else "weak")
            det = "Connexion…" if self.occupe == r["ssid"] else "Connecté" if r["actif"] else "Enregistré" if r["uuid"] else "Sécurisé" if r["secu"] else "Ouvert, sans mot de passe"
            suf = Gtk.Spinner(spinning=True) if self.occupe == r["ssid"] else Gtk.Image(icon_name="object-select-symbolic") if r["actif"] else Gtk.Image(icon_name="network-wireless-encrypted-symbolic") if r["secu"] else None
            self.ligne(r["ssid"], det, ic, r["actif"], lambda r=r: self.deplier(r), suf)
            if self.ouvert == r["ssid"]: self.detail_wifi(r)
        self.pied("Options avancées", "nm-connection-editor")

    def deplier(self, r): self.message.pop("wifi", None); self.ouvert = None if self.ouvert == r["ssid"] else r["ssid"]; self.redessiner()

    def detail_wifi(self, r, mdp=False):
        b = Gtk.Box(spacing=8, css_classes=["carte"]); self.corps.append(b)
        def go(m=None):
            self.ouvert = None; self.occupe = r["ssid"]; self.message.pop("wifi", None); self.redessiner()
            def fini(e):
                self.occupe = None
                if e: self.message["wifi"] = "%s : %s" % (r["ssid"], e)
                if e == "Mot de passe refusé": r["uuid"] = None; self.ouvert = r["ssid"]; self.redessiner()
                else: self.lire()
            fond(lambda: connecter_wifi(r, m), fini)
        def bouton(t, f, *c): k = Gtk.Button(label=t, hexpand=True, css_classes=list(c)); k.connect("clicked", lambda *_: f()); b.append(k)
        def agir(*a): self.ouvert = None; fond(lambda: cmd(*a, t=20), lambda _: self.lire())
        if r["actif"]: bouton("Se déconnecter", lambda: agir("nmcli", "connection", "down", "uuid", r["uuid"] or ""))
        elif r["uuid"] or not r["secu"]: bouton("Se connecter", go, "suggested-action")
        elif "802.1X" in r["secu"]: bouton("Configurer ce réseau", lambda: lancer("nm-connection-editor") and self.close())
        else:
            e = Gtk.PasswordEntry(placeholder_text="Mot de passe", show_peek_icon=True, hexpand=True); b.append(e); k = Gtk.Button(label="Connecter", css_classes=["suggested-action"], sensitive=False); b.append(k)
            e.connect("changed", lambda w: k.set_sensitive(len(w.get_text()) >= 5)); v = lambda *_: len(e.get_text()) >= 5 and go(e.get_text()); e.connect("activate", v); k.connect("clicked", v); GLib.idle_add(lambda: e.grab_focus() and False)
        if r["uuid"]: bouton("Oublier", lambda: agir("nmcli", "connection", "delete", "uuid", r["uuid"]), "destructive-action")

    def chercher_bt(self):
        if self.scan and self.scan.poll() is None: return
        try: self.scan = subprocess.Popen(["bluetoothctl", "--timeout", "25", "scan", "on"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError: self.scan = None

    def v_bluetooth(self, d):
        if d is None or not d["carte"]: self.corps.append(etiq("Aucun adaptateur Bluetooth détecté.", "detail")); return
        def allumer(v): fond(lambda: (v and cmd("rfkill", "unblock", "bluetooth"), cmd("bluetoothctl", "power", "on" if v else "off")), lambda _: (v and self.chercher_bt(), self.lire()))
        self.interrupteur("Bluetooth", d["allume"], allumer)
        if not d["allume"]: return
        for titre, L in (("Mes appareils", [a for a in d["appareils"] if a["associe"]]), ("À proximité", [a for a in d["appareils"] if not a["associe"]])):
            if titre == "À proximité":
                h = Gtk.Box(); h.append(etiq(titre, "section")); cherche = self.scan and self.scan.poll() is None
                if cherche: h.append(Gtk.Spinner(spinning=True))
                else: k = Gtk.Button(icon_name="view-refresh-symbolic", css_classes=["flat", "circular"], tooltip_text="Chercher"); k.connect("clicked", lambda *_: (self.chercher_bt(), self.redessiner())); h.append(k)
                self.corps.append(h)
                if not L: self.corps.append(etiq("Mets ton appareil en mode association pour le voir ici.", "detail", coupe=False))
            elif L: self.section(titre)
            for a in L:
                oc = self.occupe == a["mac"]; det = "Patiente…" if oc else ("Connecté" if a["actif"] else "Clique pour connecter" if a["associe"] else "Clique pour associer") + (" · batterie %d %%" % a["batterie"] if a["batterie"] is not None else "")
                suf = Gtk.Spinner(spinning=True) if oc else None
                if a["associe"] and not oc:
                    suf = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat", "circular"], tooltip_text="Oublier", valign=Gtk.Align.CENTER); suf.connect("clicked", lambda _, a=a: fond(lambda: cmd("bluetoothctl", "remove", a["mac"]), lambda _: self.lire()))
                self.ligne(a["nom"], det, a["icone"], a["actif"], lambda a=a: self.agir(a), suf)
        self.pied("Options avancées", "blueman-manager")

    def agir(self, a):
        if self.occupe: return
        self.occupe = a["mac"]; self.message.pop("bluetooth", None); self.redessiner()
        def fini(e):
            self.occupe = None
            if e: self.message["bluetooth"] = e
            self.lire()
        fond(lambda: agir_bt(a), fini)


class App(Adw.Application):
    def __init__(self): super().__init__(application_id="ch.nuit.Panneau", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE); self.w = None

    def do_command_line(self, l):
        a = l.get_arguments()[1:]; page = a[0] if a and a[0] in PAGES else "son"; w = self.w
        if w:   # deuxieme clic : ferme, ou change de panneau
            if w.page == page: w.close()
            else: w.aller(page)
            return 0
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        cp = Gtk.CssProvider(); cp.load_from_string(CSS % max(0.55, G.charger()["op_menus"])); Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), cp, Gtk.STYLE_PROVIDER_PRIORITY_USER + 1)
        self.w = w = Panneau(self, page); w.connect("close-request", self.ferme); w.present(); return 0

    def ferme(self, w):
        if w.scan: w.scan.terminate()
        self.w = None; self.quit(); return False


if __name__ == "__main__": sys.exit(App().run(sys.argv))
