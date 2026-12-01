"""Tire une charte graphique (couleurs, polices, logo) d'un site scanné par `npx hyperframes capture`.

Usage : python charte_depuis_site.py <dossier-capture> [--sortie charte] [--accent "#hex"] [--fond "#hex"]
  (sous Windows : py charte_depuis_site.py ...)
  <dossier-capture> : le dossier écrit par  npx hyperframes capture https://ton-site -o <dossier> --skip-vision
Écrit dans --sortie :
  charte.css   variables pour les constructeurs (--fond, --surface, --texte, --texte-doux, --accent, --accent-2,
               --accent-texte, --sur-accent, --police-titres, --police-texte, graisses, --rayon) et @font-face
               vers les polices téléchargées ;
  charte.md    la charte lisible : chaque valeur avec sa source et son statut, [M] mesuré (lu tel quel sur le site)
               ou [S] supposé, à confirmer ; contrastes WCAG ; bloc à recopier dans regles.md ;
  apercu.html  une page de contrôle qui utilise charte.css (nuancier, titres, bouton, logo) ;
  marque/      le logo retenu, ses variantes et les polices trouvées.
Logique des couleurs (détail dans charte.md) :
  accent : variable CSS nommée brand / primary / accent ET réellement présente sur la page, sinon fond des
  boutons, sinon couleur de lien la plus fréquente, sinon couleur vive la plus fréquente dans les captures ;
  fond : fond des sections pondéré par leur hauteur (jamais de fond imposé : on reprend celui du site).
Ne lit ni ne recopie aucun texte, aucune image de contenu du site : seulement styles, polices et logo.
Besoins : Python 3.7+ ; Pillow (optionnel, pour la fréquence des couleurs dans les captures).
Code de sortie 0 si la charte est écrite, 1 si une couleur de texte reste illisible, 2 en cas d'erreur.
"""
import argparse, colorsys, datetime, glob, json, os, re, shutil, sys

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

M, S = "[M] mesuré", "[S] supposé, à confirmer"
SYSTEME = {"system-ui", "-apple-system", "blinkmacsystemfont", "segoe ui", "roboto", "helvetica", "helvetica neue",
           "arial", "sans-serif", "serif", "monospace", "ui-sans-serif", "ui-serif", "ui-monospace", "sf pro display",
           "sf pro text", "ubuntu", "cantarell", "noto sans", "times new roman", "georgia", "courier new"}
SERIFS = ("serif", "georgia", "times", "garamond", "playfair", "merriweather", "lora", "caslon", "baskerville",
          "tiempos", "freight", "domaine", "canela", "spectral", "fraunces")
MONOS = ("mono", "code", "consol", "courier", "menlo", "sfmono")
REMPLACEMENT = {"sans-serif": "Inter", "serif": "Source Serif 4", "monospace": "JetBrains Mono"}
LIENS_NAVIGATEUR = {"#0000EE", "#551A8B", "#0000FF"}   # liens sans style : pas une couleur de marque


def erreur(msg):
    print("ERREUR : " + msg, file=sys.stderr)
    sys.exit(2)


# ---------- couleurs ----------
def hexa(valeur):
    """'#abc', '#aabbcc', '#aabbccdd', 'rgb(1, 2, 3)', 'rgba(...)' -> '#AABBCC' ou None (transparent, dégradé...)."""
    if not isinstance(valeur, str):
        return None
    v = valeur.strip().lower()
    m = re.fullmatch(r"#([0-9a-f]{3,8})", v)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            if len(h) == 4 and h[3] != "f":
                return None
            h = "".join(c * 2 for c in h[:3])
        elif len(h) == 8:
            if int(h[6:], 16) < 230:
                return None
            h = h[:6]
        elif len(h) != 6:
            return None
        return "#" + h.upper()
    m = re.fullmatch(r"rgba?\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)(?:[,\s/]+([\d.]+%?))?\s*\)", v)
    if m:
        if m.group(4):
            a = float(m.group(4).rstrip("%")) / (100 if m.group(4).endswith("%") else 1)
            if a < 0.9:
                return None
        return "#" + "".join(f"{min(255, int(x)):02X}" for x in m.group(1, 2, 3))
    return None


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def luminance(h):
    def canal(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (canal(c) for c in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def hls(h):
    return colorsys.rgb_to_hls(*(c / 255 for c in rgb(h)))


def vive(h):
    """Couleur de marque possible : saturée, ni presque blanche ni presque noire."""
    t, l, s = hls(h)
    return s >= 0.3 and 0.12 <= l <= 0.9


def ecart_teinte(a, b):
    d = abs(hls(a)[0] - hls(b)[0]) * 360
    return min(d, 360 - d)


def proche(a, b, seuil=18):
    return sum(abs(x - y) for x, y in zip(rgb(a), rgb(b))) <= seuil


def vers_hex(r, g, b):
    return "#" + "".join(f"{max(0, min(255, round(c * 255))):02X}" for c in (r, g, b))


def lisible_sur(couleur, fond, cible=4.5):
    """Même teinte, luminosité poussée (plus sombre sur fond clair, plus claire sur fond sombre) jusqu'au ratio cible."""
    t, l, s = hls(couleur)
    sens = -1 if luminance(fond) > 0.18 else 1
    for _ in range(100):
        if contraste(couleur, fond) >= cible:
            return couleur
        l = min(1, max(0, l + sens * 0.01))
        couleur = vers_hex(*colorsys.hls_to_rgb(t, l, s))
    return couleur


# ---------- lecture de la capture ----------
def lire_json(dossier, nom, defaut):
    f = os.path.join(dossier, "extracted", nom)
    if not os.path.exists(f):
        return defaut
    try:
        return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError):
        return defaut


def resoudre(variables, valeur, profondeur=0):
    m = re.fullmatch(r"\s*var\(\s*(--[\w-]+)\s*(?:,\s*(.+))?\)\s*", valeur or "")
    if not m or profondeur > 8:
        return valeur
    suite = variables.get(m.group(1), m.group(2) or "")
    return resoudre(variables, suite, profondeur + 1)


def source_du_site(dossier):
    for nom in ("CLAUDE.md", "AGENTS.md"):
        f = os.path.join(dossier, nom)
        if os.path.exists(f):
            m = re.search(r"^Source:\s*(\S+)", open(f, encoding="utf-8", errors="replace").read(), re.M)
            if m:
                return m.group(1)
    return os.path.basename(os.path.abspath(dossier))


def couleurs_des_captures(dossier):
    """Fréquence des couleurs vives dans les captures d'écran (Pillow). Renvoie [(hex, part)] ou None."""
    try:
        from PIL import Image
    except ImportError:
        return None
    fichiers = sorted(glob.glob(os.path.join(dossier, "screenshots", "scroll-*.png")))[:8]
    compte, total = {}, 0
    for f in fichiers:
        try:
            im = Image.open(f).convert("RGB")
        except OSError:
            continue
        im.thumbnail((320, 320))
        for n, c in im.getcolors(320 * 320) or []:
            total += n
            q = "#" + "".join(f"{(x // 8) * 8 + 4:02X}" for x in c)   # regroupe les nuances proches
            compte[q] = compte.get(q, 0) + n
    if not total:
        return None
    return [(h, n / total) for h, n in sorted(compte.items(), key=lambda x: -x[1]) if vive(h)][:12]


# ---------- polices ----------
def nom_police(pile):
    """Première famille d'une pile CSS, sans guillemets."""
    return (pile or "").split(",")[0].strip().strip("\"'")


def generique(famille, pile=""):
    t = (famille + " " + pile).lower()
    if any(m in t for m in MONOS):
        return "monospace"
    if any(m in t for m in SERIFS) and "sans" not in t:
        return "serif"
    return "sans-serif"


def cle(nom):
    return re.sub(r"[^a-z0-9]", "", nom.lower())


def fichiers_de_police(dossier, famille, manifeste):
    """Fichiers téléchargés qui correspondent à la famille (nom de fichier ou nom interne)."""
    k = cle(famille)
    trouves = []
    for f in manifeste.get("files", []):
        tige = cle(re.sub(r"\.[0-9a-f]{6,}$", "", os.path.splitext(f.get("file", ""))[0]))
        noms = [tige, cle(f.get("family", "")), cle(f.get("postscript", ""))]
        if any(len(n) >= 4 and len(k) >= 4 and (k.startswith(n) or n.startswith(k)) for n in noms):
            chemin = os.path.join(dossier, "assets", "fonts", f["file"])
            if os.path.exists(chemin):
                trouves.append((chemin, f))
    return trouves


# ---------- programme ----------
def main():
    a = argparse.ArgumentParser(description="Charte graphique (couleurs, polices, logo) tirée d'une capture hyperframes.")
    a.add_argument("capture", help="dossier écrit par npx hyperframes capture <url> -o <dossier>")
    a.add_argument("--sortie", default="charte", help="dossier de sortie (défaut : charte)")
    a.add_argument("--accent", help="force la couleur d'accent, par exemple \"#2B6CB0\"")
    a.add_argument("--fond", help="force la couleur de fond, par exemple \"#F5F7FA\"")
    o = a.parse_args()
    d = o.capture
    if not os.path.isdir(os.path.join(d, "extracted")):
        erreur(f"{d} ne ressemble pas à une capture hyperframes (dossier extracted/ absent). "
               "Lance d'abord : npx hyperframes capture https://ton-site -o capture-site --skip-vision")
    for nom, val in (("--accent", o.accent), ("--fond", o.fond)):
        if val and not hexa(val):
            erreur(f"{nom} attend une couleur hexadécimale, par exemple \"#2B6CB0\"")

    site = source_du_site(d)
    releves = lire_json(d, "tokens.json", {})
    styles = lire_json(d, "design-styles.json", {})
    manifeste = lire_json(d, "fonts-manifest.json", {})
    icones = lire_json(d, "icons-manifest.json", {})
    variables = releves.get("cssVariables") or {}
    typo = {t.get("role"): t for t in styles.get("typography", []) if isinstance(t, dict)}
    stats = [s for s in releves.get("colorStats", []) if hexa(s.get("hex"))]
    for s in stats:
        s["hex"] = hexa(s["hex"])
    presentes = {s["hex"] for s in stats} | {hexa(c) for c in releves.get("colors", []) if hexa(c)}
    for t in typo.values():
        if hexa(t.get("color")):
            presentes.add(hexa(t["color"]))
    for b in styles.get("buttons", []) + styles.get("cards", []):
        for k in ("background", "color"):
            if hexa(b.get(k)):
                presentes.add(hexa(b[k]))
    est_presente = lambda h: any(proche(h, p) for p in presentes)
    notes, alertes = [], []
    choix = {}   # rôle -> (couleur, statut, source)

    # Fond : fond des sections pondéré par la hauteur
    poids = {}
    for sec in releves.get("sections", []):
        h = hexa(sec.get("backgroundColor"))
        if h:
            poids[h] = poids.get(h, 0) + (sec.get("height") or 0)
    if o.fond:
        choix["fond"] = (hexa(o.fond), "forcé", "option --fond")
    elif poids:
        h, p = max(poids.items(), key=lambda x: x[1])
        part = 100 * p / max(1, sum(poids.values()))
        choix["fond"] = (h, M, f"fond des sections, {part:.0f} % de la hauteur de la page")
    else:
        bgs = sorted((s for s in stats if s.get("areaBg")), key=lambda s: -s.get("maxArea", 0))
        if bgs:
            choix["fond"] = (bgs[0]["hex"], S, "plus grande surface de fond relevée")
        else:
            choix["fond"] = ("#FFFFFF", S, "aucun fond lu : blanc par défaut")
    fond = choix["fond"][0]
    sombre = luminance(fond) < 0.18
    if sombre:
        notes.append("Le site a un fond sombre : la charte le reprend tel quel. Change-le avec --fond si tes vidéos "
                     "doivent être claires.")

    # Surface : autre fond de même famille (cartes, sections alternées)
    cands = [(h, p, "fond de section alterné") for h, p in poids.items() if h != fond]
    cands += [(s["hex"], s.get("maxArea", 0), "fond d'élément relevé") for s in stats if s.get("bgCount")]
    cands += [(hexa(c.get("background")), 1, "fond de carte") for c in styles.get("cards", []) if hexa(c.get("background"))]
    cands = [c for c in cands if c[0] and c[0] != fond and not vive(c[0]) and 1.02 <= contraste(c[0], fond) <= 1.6]
    if cands:
        h, _, src = max(cands, key=lambda c: c[1])
        choix["surface"] = (h, M, src)
    else:
        t, l, s = hls(fond)
        choix["surface"] = (vers_hex(*colorsys.hls_to_rgb(t, l + (0.06 if sombre else -0.035), s)), S,
                            "dérivée du fond (aucune surface distincte relevée)")

    # Texte : couleur des titres si lisible, sinon couleur de texte la plus fréquente et lisible
    textes = sorted((s for s in stats if s.get("textCount")), key=lambda s: -s["textCount"])
    candidats = []
    for role in ("heading", "heading-2", "body", "display"):
        h = hexa(typo.get(role, {}).get("color"))
        if h:
            candidats.append((h, f"couleur des textes de rôle {role}"))
    candidats += [(s["hex"], f"texte le plus fréquent ({s['textCount']} éléments)") for s in textes]
    lisibles = [(h, src) for h, src in candidats if not vive(h) and contraste(h, fond) >= 7]
    if lisibles:
        choix["texte"] = (lisibles[0][0], M, lisibles[0][1])
    else:
        choix["texte"] = ("#FFFFFF" if sombre else "#1A1A1A", S, "aucun texte assez lisible relevé : valeur neutre")
    texte = choix["texte"][0]

    # Texte doux : gris lisible, moins contrasté que le texte
    doux = [s for s in textes if s["hex"] != texte and not vive(s["hex"])
            and 4.5 <= contraste(s["hex"], fond) < contraste(texte, fond)]
    if doux:
        choix["texte-doux"] = (doux[0]["hex"], M, f"texte secondaire le plus fréquent ({doux[0]['textCount']} éléments)")
    else:
        t, l, s = hls(texte)
        choix["texte-doux"] = (lisible_sur(vers_hex(*colorsys.hls_to_rgb(t, 0.45, s * 0.5)), fond), S,
                               "dérivé du texte (aucun texte secondaire relevé)")

    # Accent : variables nommées présentes sur la page, puis boutons, puis liens, puis captures
    journal = []
    accents = []
    for nom, val in variables.items():
        n = nom.lower()
        if not re.search(r"brand|primary|accent", n) or re.search(r"contrast|light|dark|background|foreground|text|"
                                                                     r"soft|hover|border|shadow|rgb|alpha", n):
            continue
        h = hexa(resoudre(variables, val))
        if not h or not vive(h):
            continue
        if est_presente(h):
            accents.append((h, M, f"variable CSS {nom}, présente sur la page", 0))
        else:
            journal.append(f"variable {nom} = {h} ignorée : déclarée mais absente de la page (souvent la valeur "
                           "par défaut d'un modèle de site)")
    boutons = {}
    for b in styles.get("buttons", []):
        h = hexa(b.get("background"))
        if h and vive(h):
            boutons[h] = boutons.get(h, 0) + 1
    for s in stats:
        if s.get("interactiveBg") and vive(s["hex"]):
            boutons[s["hex"]] = boutons.get(s["hex"], 0) + s["interactiveBg"]
    accents += [(h, M, f"fond des boutons ({n} relevés)", 1) for h, n in sorted(boutons.items(), key=lambda x: -x[1])]
    accents += [(s["hex"], M, f"couleur de texte vive la plus fréquente, liens ({s['textCount']} éléments)", 2)
                for s in textes if vive(s["hex"]) and s["hex"] not in LIENS_NAVIGATEUR]
    captures = couleurs_des_captures(d)
    if captures is None:
        journal.append("fréquence dans les captures non calculée (Pillow absent ou aucune capture)")
    else:
        accents += [(h, S, f"couleur vive fréquente dans les captures ({100 * p:.2f} % des pixels)", 3)
                    for h, p in captures]
    if o.accent:
        choix["accent"] = (hexa(o.accent), "forcé", "option --accent")
    elif accents:
        choix["accent"] = accents[0][:3]
    else:
        choix["accent"] = ("#2B6CB0", S, "aucune couleur vive relevée : bleu neutre par défaut")
        alertes.append("Aucune couleur de marque trouvée : donne la tienne avec --accent.")
    accent = choix["accent"][0]

    # Accent 2 : une autre teinte vive du site
    seconds = [c for c in accents if ecart_teinte(c[0], accent) >= 25 and not proche(c[0], accent, 60)]
    if seconds:
        h, _, src, _ = seconds[0]
        choix["accent-2"] = (h, S, src + " ; rôle d'accent secondaire déduit")
    else:
        t, l, s = hls(accent)
        choix["accent-2"] = (vers_hex(*colorsys.hls_to_rgb((t + 0.5) % 1, l, s)), S,
                             "complémentaire de l'accent (aucune autre teinte vive relevée)")

    # Contrastes
    r_acc = contraste(accent, fond)
    accent_texte = accent if r_acc >= 4.5 else lisible_sur(accent, fond)
    if r_acc < 4.5:
        alertes.append(f"L'accent {accent} n'atteint que {r_acc:.2f}:1 sur le fond : illisible pour du texte courant "
                       f"(4,5:1 demandé). Utilise --accent-texte = {accent_texte} "
                       f"({contraste(accent_texte, fond):.2f}:1) pour les mots et chiffres en accent ; garde {accent} "
                       "pour les formes, contours et grands aplats.")
    sur = max(("#FFFFFF", texte, fond), key=lambda c: contraste(c, accent))
    controles = [("texte", texte, "fond", fond, 4.5), ("texte-doux", choix["texte-doux"][0], "fond", fond, 4.5),
                 ("texte", texte, "surface", choix["surface"][0], 4.5),
                 ("accent-texte", accent_texte, "fond", fond, 4.5), ("sur-accent", sur, "accent", accent, 4.5),
                 ("accent", accent, "fond", fond, 3.0)]
    illisible = False
    for a_nom, a_c, b_nom, b_c, mini in controles:
        if contraste(a_c, b_c) < mini and a_nom != "accent":
            illisible = True
            alertes.append(f"--{a_nom} sur --{b_nom} : {contraste(a_c, b_c):.2f}:1, sous {mini}:1.")

    # Polices
    def pile_de(role_ou_var):
        t = typo.get(role_ou_var) or {}
        return t.get("fontFamily") or ""
    polices = {}
    for role, roles in (("titres", ("heading", "display", "heading-2")), ("texte", ("body", "label", "heading-4"))):
        famille, src_role = "", ""
        for r in roles:
            if pile_de(r):
                famille, src_role = nom_police(pile_de(r)), r
                break
        if not famille and releves.get("fonts"):
            famille, src_role = releves["fonts"][0].get("family", ""), "polices relevées"
        pile_var = ""
        for nom, val in variables.items():
            if "font-family" in nom and famille and famille.lower() in resoudre(variables, val).lower():
                pile_var = resoudre(variables, val)
                break
        gen = generique(famille, pile_var)
        fichiers = fichiers_de_police(d, famille, manifeste) if famille else []
        poids_role = (typo.get(src_role) or {}).get("fontWeight") or ("700" if role == "titres" else "400")
        polices[role] = {"famille": famille or "system-ui", "source": src_role, "generique": gen,
                         "fichiers": fichiers, "graisse": poids_role, "systeme": famille.lower() in SYSTEME,
                         "pile_site": pile_var}

    # Rayon des coins
    rayons = [b.get("borderRadius") for b in styles.get("buttons", []) if b.get("borderRadius") not in (None, "0px")]
    if rayons:
        rayon = (max(rayons, key=rayons.count), M, "coins des boutons")   # à égalité : le premier relevé
    elif styles.get("radius"):
        r = sorted(styles["radius"], key=lambda x: float(re.sub(r"[^\d.]", "", x) or 0))
        rayon = (r[len(r) // 2], M, "rayon médian relevé")
    else:
        rayon = ("8px", S, "aucun rayon relevé : valeur courante")

    # Sortie
    sortie = o.sortie
    marque = os.path.join(sortie, "marque")
    os.makedirs(os.path.join(marque, "polices"), exist_ok=True)
    os.makedirs(os.path.join(marque, "variantes"), exist_ok=True)

    # Logo. La capture préfixe « logo- » tout SVG placé dans un en-tête ou un lien d'accueil : on y trouve aussi les
    # logos des clients du site (bandeau de références). On classe donc les candidats :
    #   +5 même viewBox qu'un SVG de la page dont le libellé contient « logo » ou le nom de la marque ;
    #   +3 nom de la marque écrit dans le fichier ; +1 fichier logo-* à la racine des assets.
    # Variantes copiées : candidats notés 3 ou plus, plus l'icône du site. Le reste n'est pas copié.
    marque_nom = re.sub(r"^www\.", "", re.sub(r"^\w+://", "", site)).split("/")[0].split(".")[0].lower()
    vbs_logo = set()
    for sv in releves.get("svgs", []):
        lib = str(sv.get("label", "")).lower()
        if sv.get("viewBox") and ("logo" in lib or (len(marque_nom) >= 3 and marque_nom in lib)):
            vbs_logo.add(" ".join(str(sv["viewBox"]).split()))
    racine = sorted(glob.glob(os.path.join(d, "assets", "logo-*.*")))
    candidats_logo = []
    for f in racine + sorted(glob.glob(os.path.join(d, "assets", "svgs", "logo-*.*"))):
        note = 1 if f in racine else 0
        if f.lower().endswith(".svg"):
            contenu = open(f, encoding="utf-8", errors="replace").read()
            vb = re.search(r'viewBox="([^"]+)"', contenu)
            if vb and " ".join(vb.group(1).split()) in vbs_logo:
                note += 5
            if len(marque_nom) >= 3 and marque_nom in contenu.lower():
                note += 3
        candidats_logo.append((note, f))
    candidats_logo.sort(key=lambda x: -x[0])   # tri stable : à note égale, l'ordre de la capture
    icones_site = []
    tete = (icones.get("headline") or {}).get("file")
    if tete and os.path.exists(os.path.join(d, tete)):
        icones_site.append(os.path.join(d, tete))
    icones_site += sorted(glob.glob(os.path.join(d, "assets", "favicon.*")))
    if candidats_logo:
        retenu, note_retenu = candidats_logo[0][1], candidats_logo[0][0]
        autres = [f for n, f in candidats_logo[1:] if n >= 3]
        ecartes = len(candidats_logo) - 1 - len(autres)
    elif icones_site:
        retenu, note_retenu, autres, ecartes = icones_site[0], 0, [], 0
        icones_site = icones_site[1:]
    else:
        retenu = None
    logo, variantes, note_logo = None, [], ""
    if retenu:
        if note_retenu < 3 and len(candidats_logo) > 1:
            alertes.append(f"Logo incertain : {len(candidats_logo)} candidats sans signe sûr de la marque, dont "
                           "peut-être des logos de clients du site. Ouvre marque/logo.* et remplace-le si besoin.")
        uniques = [retenu]
        ext = os.path.splitext(retenu)[1].lower()
        logo = os.path.join(marque, "logo" + ext)
        shutil.copyfile(retenu, logo)
        vus = {os.path.abspath(retenu)}
        for f in autres + icones_site:
            if os.path.abspath(f) in vus:
                continue
            vus.add(os.path.abspath(f))
            cible = os.path.join(marque, "variantes", f"variante-{len(variantes) + 1:02d}{os.path.splitext(f)[1].lower()}")
            shutil.copyfile(f, cible)
            variantes.append((cible, f))
        if ecartes:
            notes.append(f"{ecartes} autre(s) SVG marqué(s) logo par la capture non copié(s) : sans signe de la marque, "
                         "ce sont souvent des logos de clients ou des icônes. Ne les utilise pas.")
        if ext == ".svg":
            contenu = open(retenu, encoding="utf-8", errors="replace").read()
            fills = [hexa(x) for x in re.findall(r"(?:fill|stop-color)\s*[=:]\s*\"?(#[0-9a-fA-F]{3,8}|rgb[^\"; ]+)", contenu)]
            fills = [f for f in fills if f]
            if fills and all(luminance(f) > 0.7 for f in fills):
                note_logo = "logo clair (tracés presque blancs) : prévois-le sur un fond foncé ou une variante sombre"
            elif "currentcolor" in contenu.lower() or not fills:
                note_logo = "couleur du logo héritée de la page (currentColor ou aucune couleur écrite) : vérifie-le sur le fond"
    else:
        alertes.append("Aucun logo trouvé dans la capture : dépose ton logo (SVG de préférence) dans marque/.")

    # Polices : copie et @font-face
    faces, lignes_polices = [], []
    deja = set()
    for role, p in polices.items():
        for chemin, info in p["fichiers"]:
            nom_f = os.path.basename(chemin)
            if nom_f not in deja:
                shutil.copyfile(chemin, os.path.join(marque, "polices", nom_f))
                deja.add(nom_f)
                fmt = {".woff2": "woff2", ".woff": "woff", ".ttf": "truetype", ".otf": "opentype"}.get(
                    os.path.splitext(nom_f)[1].lower(), "woff2")
                var = next((f for f in releves.get("fonts", []) if cle(f.get("family", "")) == cle(p["famille"])), {})
                graisse = " ".join(str(x) for x in var.get("weightRange", [])) if var.get("variable") else \
                    str(info.get("weight") or 400)
                faces.append(f"@font-face {{\n  font-family: \"{p['famille']}\";\n  src: url(\"marque/polices/{nom_f}\") "
                             f"format(\"{fmt}\");\n  font-weight: {graisse};\n  font-style: {info.get('style') or 'normal'};\n"
                             "  font-display: block;\n}")
            licence = " ".join(str(info.get(k, "")) for k in ("family", "subfamily", "rawFamily")).lower()
            if "licen" in licence or "copyright" in licence:
                alertes.append(f"La police {p['famille']} ({nom_f}) est sous licence commerciale d'après ses "
                               "métadonnées : vérifie que ta licence couvre la vidéo, sinon utilise une police libre proche.")
    for role, p in polices.items():
        rempl = REMPLACEMENT[p["generique"]]
        if p["fichiers"]:
            statut = f"{M}, fichier téléchargé"
        elif p["systeme"]:
            statut = f"{M}, police système : rien à télécharger, le rendu dépend de la machine ({S} : {rempl} si tu veux un rendu identique partout)"
        else:
            statut = f"non téléchargée (police payante ou servie à part) : remplacement proche {rempl} {S}"
            alertes.append(f"Police des {role} « {p['famille']} » non téléchargée : la vidéo utilisera {rempl} "
                           "(à charger dans shared/) tant que tu n'as pas le fichier sous licence.")
        p["statut"], p["pile"] = statut, (f"\"{p['famille']}\", " if p["famille"] not in ("system-ui",) else "") + \
            ("" if p["fichiers"] or p["systeme"] else f"\"{rempl}\", ") + \
            ("system-ui, " if p["generique"] == "sans-serif" else "") + p["generique"]
        lignes_polices.append((role, p))

    alertes = list(dict.fromkeys(alertes))   # une alerte par fichier, même si la police sert à deux rôles
    surface = choix["surface"][0]
    date = datetime.date.today().isoformat()
    css = [f"/* Charte tirée de {site} le {date} par charte_depuis_site.py.",
           "   [M] mesuré sur le site, [S] supposé : relis charte.md et valide avec l'humain avant de l'utiliser.",
           "   Les constructeurs n'écrivent aucune couleur en dur : seulement ces variables. */", ""]
    css += faces + ([""] if faces else [])
    css.append(":root {")
    for role in ("fond", "surface", "texte", "texte-doux", "accent", "accent-2"):
        h, st, src = choix[role]
        css.append(f"  --{role}: {h}; /* {st.split(',')[0]} : {src} */")
    css.append(f"  --accent-texte: {accent_texte}; /* accent lisible pour du texte sur le fond, "
               f"{contraste(accent_texte, fond):.2f}:1 */")
    css.append(f"  --sur-accent: {sur}; /* texte posé sur un aplat d'accent, {contraste(sur, accent):.2f}:1 */")
    for role, p in lignes_polices:
        css.append(f"  --police-{role}: {p['pile']};")
        css.append(f"  --graisse-{role}: {p['graisse']};")
    css.append(f"  --rayon: {rayon[0]}; /* {rayon[1].split(',')[0]} : {rayon[2]} */")
    css.append("}")
    open(os.path.join(sortie, "charte.css"), "w", encoding="utf-8").write("\n".join(css) + "\n")

    # charte.md
    md = [f"# Charte tirée de {site}", "",
          f"Générée le {date} par `charte_depuis_site.py`. **[M]** mesuré : lu tel quel sur le site. "
          "**[S]** supposé, à confirmer : déduit, à valider avec l'humain.", ""]
    if alertes:
        md += ["## À regarder d'abord", ""] + [f"- {x}" for x in alertes] + [""]
    md += ["## Couleurs", "", "| Variable | Couleur | Statut | Source | Contraste sur le fond |", "|---|---|---|---|---|"]
    for role in ("fond", "surface", "texte", "texte-doux", "accent", "accent-2"):
        h, st, src = choix[role]
        r = "" if role == "fond" else f"{contraste(h, fond):.2f}:1"
        md.append(f"| `--{role}` | {h} | {st} | {src} | {r} |")
    md.append(f"| `--accent-texte` | {accent_texte} | {'identique à l accent' if accent_texte == accent else S} | "
              f"accent rendu lisible pour du texte | {contraste(accent_texte, fond):.2f}:1 |")
    md.append(f"| `--sur-accent` | {sur} | {M} | meilleur contraste sur un aplat d'accent | "
              f"{contraste(sur, accent):.2f}:1 sur l'accent |")
    md += ["", "Seuils WCAG : 4,5:1 pour le texte courant, 3:1 pour le texte de plus de 24 px et les formes.", "",
           "### Comment les couleurs ont été choisies", "",
           "- Fond : couleur de fond des sections, pondérée par leur hauteur. Jamais de fond imposé : on reprend celui du site.",
           "- Surface : autre fond proche du fond (sections alternées, cartes), sinon dérivée du fond.",
           "- Texte : couleur des titres si elle atteint 7:1 sur le fond, sinon texte le plus fréquent assez lisible.",
           "- Texte doux : gris le plus fréquent entre 4,5:1 et le contraste du texte.",
           "- Accent, dans cet ordre : variable CSS nommée brand, primary ou accent et réellement présente sur la page ; "
           "fond des boutons ; couleur de lien la plus fréquente ; couleur vive la plus fréquente dans les captures.",
           "- Accent 2 : la couleur vive suivante dont la teinte diffère d'au moins 25 degrés. Toujours à confirmer.", ""]
    if journal:
        md += ["Écarté en route :", ""] + [f"- {x}" for x in journal] + [""]
    if notes:
        md += [f"- {x}" for x in notes] + [""]
    md += ["## Polices", "", "| Variable | Famille | Graisse | Statut |", "|---|---|---|---|"]
    for role, p in lignes_polices:
        md.append(f"| `--police-{role}` | {p['famille']} (rôle {p['source'] or 'inconnu'}) | {p['graisse']} | {p['statut']} |")
    md += ["", "Une police téléchargée depuis un site reste sous sa licence : vérifie que tu as le droit de l'utiliser "
           "en vidéo avant de publier.", "", "## Logo", ""]
    if logo:
        md.append(f"- Retenu : `marque/{os.path.basename(logo)}` (copié de `{os.path.relpath(retenu, d).replace(os.sep, '/')}`) {M if note_retenu >= 5 else S}.")
        if note_logo:
            md.append(f"- {note_logo}.")
        for cible, src in variantes:
            md.append(f"- Variante : `marque/variantes/{os.path.basename(cible)}` (de `{os.path.relpath(src, d).replace(os.sep, '/')}`).")
        md.append("- Choix : SVG de même viewBox qu'un élément de la page libellé « logo » ou au nom de la marque, puis "
                  "nom de la marque dans le fichier, puis fichier logo-* à la racine, puis l'icône du site. Si ce n'est "
                  "pas ton logo principal, remplace `marque/logo.*` par le bon fichier.")
    else:
        md.append("- Aucun logo trouvé : dépose le tien dans `marque/`.")
    md += ["", "## Captures de référence", ""]
    refs = sorted(glob.glob(os.path.join(d, "screenshots", "*")))
    md += [f"- `{os.path.relpath(f, d).replace(os.sep, '/')}`" for f in refs] or ["- aucune"]
    md += ["", "Elles servent à comparer l'ambiance, pas à être montrées : ne reprends ni les textes ni les images du site.",
           "", "## À recopier dans la section Charte de regles.md", "", "```",
           f"- Couleur de fond : {fond}", f"- Surface (cartes) : {surface}", f"- Texte : {texte} ; texte doux : {choix['texte-doux'][0]}",
           f"- Couleur d'accent, une seule par image : {accent} (en texte : {accent_texte})",
           f"- Accent secondaire, rare : {choix['accent-2'][0]}",
           f"- Polices : titres {polices['titres']['famille']} {polices['titres']['graisse']}, "
           f"texte {polices['texte']['famille']} {polices['texte']['graisse']}",
           f"- Coins arrondis : {rayon[0]}", "- Logo : marque/" + (os.path.basename(logo) if logo else "(à fournir)"),
           "- Feuille de style : charte.css, copiée dans shared/ du projet", "```", ""]
    open(os.path.join(sortie, "charte.md"), "w", encoding="utf-8").write("\n".join(md))

    # Page de contrôle
    logo_html = f'<img src="marque/{os.path.basename(logo)}" alt="logo" class="logo">' if logo else ""
    nuancier = "".join(f'<div class="pastille" style="background:var(--{r})"><span>--{r}</span></div>'
                       for r in ("fond", "surface", "texte", "texte-doux", "accent", "accent-2", "accent-texte"))
    html = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8"><title>Aperçu de la charte</title>
<link rel="stylesheet" href="charte.css">
<style>
body{{margin:0;background:var(--fond);color:var(--texte);font-family:var(--police-texte);font-weight:var(--graisse-texte)}}
main{{width:1200px;margin:0 auto;padding:48px 0}}
h1{{font-family:var(--police-titres);font-weight:var(--graisse-titres);font-size:64px;margin:24px 0 8px}}
.doux{{color:var(--texte-doux);font-size:24px}}
.carte{{background:var(--surface);border-radius:var(--rayon);padding:32px;margin:32px 0;display:flex;gap:24px;align-items:center}}
.bouton{{background:var(--accent);color:var(--sur-accent);border-radius:var(--rayon);padding:16px 28px;font-size:22px;font-weight:600}}
.chiffre{{color:var(--accent-texte);font-family:var(--police-titres);font-weight:var(--graisse-titres);font-size:56px}}
.nuancier{{display:grid;grid-template-columns:repeat(7,1fr);gap:12px}}
.pastille{{height:120px;border-radius:var(--rayon);display:flex;align-items:flex-end;padding:8px;outline:1px solid var(--surface)}}
.pastille span{{background:var(--fond);color:var(--texte);font-size:14px;padding:2px 6px;border-radius:4px}}
.logo{{height:64px;max-width:320px;object-fit:contain}}
</style></head><body><main>
{logo_html}
<h1>Titre de démonstration</h1>
<p class="doux">Texte doux : une phrase de contrôle pour juger la lisibilité.</p>
<div class="carte"><span class="chiffre">42 %</span><span>Une carte posée sur la surface, avec un chiffre en accent.</span>
<span class="bouton">Bouton principal</span></div>
<div class="nuancier">{nuancier}</div>
</main></body></html>
"""
    open(os.path.join(sortie, "apercu.html"), "w", encoding="utf-8").write(html)

    print(f"Charte écrite dans {sortie} : charte.css, charte.md, apercu.html, marque/")
    for role in ("fond", "texte", "accent"):
        h, st, src = choix[role]
        print(f"  --{role}: {h} ({st.split(',')[0]}, {src})")
    for x in alertes:
        print("  À REGARDER : " + x)
    sys.exit(1 if illisible else 0)


if __name__ == "__main__":
    main()
