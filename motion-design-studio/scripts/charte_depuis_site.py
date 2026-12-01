"""Tire une charte graphique (couleurs, polices, logo) d'un site scanné par `npx hyperframes capture`.

Usage : python charte_depuis_site.py <dossier-capture> [--sortie charte] [--accent "#hex"] [--fond "#hex"] [--rayon 12px]
  (sous Windows : py charte_depuis_site.py ...)
  <dossier-capture> : le dossier écrit par  npx hyperframes capture https://ton-site -o <dossier> --skip-vision
Écrit dans --sortie :
  charte.css   variables pour les constructeurs (--fond, --surface, --texte, --texte-doux, --accent, --accent-2,
               --accent-texte, --sur-accent, --police-titres, --police-texte, graisses, --rayon, --rayon-pilule) et @font-face
               vers les polices téléchargées (avec le unicode-range du site ; alerte si aucun fichier ne couvre le latin) ;
  charte.md    la charte lisible : chaque valeur avec sa source et son statut, [M] mesuré (lu tel quel sur le site)
               ou [S] supposé, à confirmer ; contrastes WCAG ; bloc à recopier dans regles.md ;
  apercu.html  une page de contrôle qui utilise charte.css (nuancier, titres, bouton, logo) ;
  marque/      le logo retenu, ses variantes et les polices trouvées.
Logique des couleurs (détail dans charte.md) :
  accent : variable CSS nommée brand / primary / accent, distincte du fond ET réellement présente sur la page
  (encre sombre acceptée : marque monochrome), sinon fond des boutons principaux, sinon couleur des liens, sinon
  couleur vive fréquente ; couleurs de service (étoiles d'avis, badges, alertes, pied de page) écartées ;
  logo : image ou SVG du lien vers l'accueil ou de l'en-tête (page.html), icônes écartées ; [M] seulement si nommé
  au nom du site, sinon [S] et des candidats toujours copiés dans marque/candidats/ (ou « aucun candidat » dit) ;
  rayon : cartes et encarts, pilules ignorées (--rayon-pilule à part), plafond 24px ;
  fond : fond des sections pondéré par leur hauteur (jamais de fond imposé : on reprend celui du site).
Ne lit ni ne recopie aucun texte, aucune image de contenu du site : seulement styles, polices et logo.
Besoins : Python 3.7+ ; Pillow (optionnel, pour la fréquence des couleurs dans les captures).
Code de sortie 0 si la charte est écrite, 1 si une couleur de texte reste illisible, 2 en cas d'erreur.
"""
import argparse, colorsys, datetime, glob, json, math, os, re, shutil, sys
from html.parser import HTMLParser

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
    m = re.fullmatch(r"(lab|oklab|oklch)\(\s*([-\d.e]+%?)\s+([-\d.e]+%?)\s+([-\d.e]+)(?:deg)?\s*(?:/\s*([\d.]+%?))?\s*\)", v)
    if m:   # couleurs modernes (Tailwind 4 et navigateurs récents écrivent souvent ainsi)
        if m.group(5):
            a = float(m.group(5).rstrip("%")) / (100 if m.group(5).endswith("%") else 1)
            if a < 0.9:
                return None
        try:
            return depuis_lab(m.group(1), *(m.group(i) for i in (2, 3, 4)))
        except (ValueError, OverflowError):
            return None
    return None


def depuis_lab(espace, x, y, z):
    """lab() (CIE, blanc D50), oklab() ou oklch() vers '#RRGGBB' en sRGB, valeurs hors gamme ramenées."""
    def nombre(t, cent=1.0):
        return float(t[:-1]) / 100 * cent if t.endswith("%") else float(t)
    if espace == "lab":
        L, a, b = nombre(x, 100), nombre(y, 125), nombre(z)
        fy = (L + 16) / 116
        fx, fz = fy + a / 500, fy - b / 200
        e, k = 216 / 24389, 24389 / 27
        inv = lambda t: t ** 3 if t ** 3 > e else (116 * t - 16) / k
        X, Y, Z = 0.96422 * inv(fx), (fy ** 3 if L > k * e else L / k), 0.82521 * inv(fz)
        lin = (3.1341360 * X - 1.6173863 * Y - 0.4906619 * Z,
               -0.9787955 * X + 1.9162546 * Y + 0.0334427 * Z,
               0.0719554 * X - 0.2289768 * Y + 1.4053861 * Z)
    else:
        L = nombre(x, 1.0)
        if espace == "oklch":
            c, h = nombre(y, 0.4), math.radians(float(z))
            a, b = c * math.cos(h), c * math.sin(h)
        else:
            a, b = nombre(y, 0.4), nombre(z, 0.4)
        l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
               -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
               -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
    gamma = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return vers_hex(*(gamma(max(0.0, min(1.0, c))) for c in lin))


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


def lire_page(dossier):
    f = os.path.join(dossier, "extracted", "page.html")
    if not os.path.exists(f):
        return ""
    return open(f, encoding="utf-8", errors="replace").read()


# Couleurs de service, pas de marque : étoiles d'avis, badges, alertes, pied de page.
MOTS_HORS_MARQUE = re.compile(r"star|rating|review|avis|etoile|badge|alert|warn|error|erreur|danger|toast|notif|"
                              r"success|footer|destructive", re.I)
VARIABLES_HORS_MARQUE = re.compile(r"destructive|warning|error|danger|success|star|rating|badge|alert", re.I)
VARIABLES_SECONDAIRES = re.compile(r"chart|ring|sidebar|info|focus|selection|scrollbar", re.I)   # jamais candidates


def couleurs_hors_marque(page, couleurs):
    """Couleurs dont la plupart des apparitions dans le balisage sont entourées de mots de service (étoiles, avis,
    alertes, badges, pied de page). Renvoie {hex: raison}."""
    if not page:
        return {}
    balisage = re.sub(r"(?is)<style\b.*?</style>|<script\b.*?</script>", " ", page)
    ecartees = {}
    for h in couleurs:
        r, g, b = rgb(h)
        motif = re.compile(rf"(?i)#{h[1:]}\b|rgba?\(\s*{r}[,\s]+{g}[,\s]+{b}\b")
        vues = [m.start() for m in motif.finditer(balisage)]
        if not vues:
            continue
        touches = [p for p in vues if MOTS_HORS_MARQUE.search(balisage[max(0, p - 400):p + 600])]
        if len(touches) * 2 >= len(vues):
            mot = MOTS_HORS_MARQUE.search(balisage[max(0, touches[0] - 400):touches[0] + 600]).group(0).lower()
            ecartees[h] = f"{len(touches)} apparition(s) sur {len(vues)} près de « {mot} »"
    return ecartees


def en_px(valeur):
    """'12px', '.625rem', '1em', '3.35544e+07px', '12px 12px 0 0' -> 12.0 (premier coin) ou None."""
    m = re.match(r"\s*([\d.]+(?:e[+-]?\d+)?)(px|rem|em)?\b", str(valeur or ""), re.I)
    if not m:
        return None
    try:
        v = float(m.group(1))
    except ValueError:
        return None
    return v * 16 if (m.group(2) or "").lower() in ("rem", "em") else v


# ---------- logo ----------
VIDES = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CLASSES_ICONE = re.compile(r"lucide|icon|feather|heroicon|tabler|phosphor|material-symbols|\bfa-|bi-|octicon|chevron|"
                           r"arrow|caret", re.I)


class ReperesLogo(HTMLParser):
    """Relève les <img> et <svg> de la page avec leur contexte : lien vers l'accueil, en-tête, navigation."""

    def __init__(self, accueil):
        super().__init__(convert_charrefs=True)
        self.accueil, self.pile, self.elements, self.svg, self.titre = accueil, [], [], None, False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if self.svg is not None:
            if tag == "path" and "d" not in self.svg:
                self.svg["d"] = a.get("d", "")
            if tag in ("path", "circle", "rect", "polygon", "polyline", "line", "ellipse"):
                self.svg["formes"] = self.svg.get("formes", 0) + 1
            self.titre = tag == "title"
        dans_accueil = any(p[1] for p in self.pile)
        dans_entete = any(p[2] for p in self.pile)
        if tag in ("img", "svg") and self.svg is None:
            el = {"type": tag, "alt": a.get("alt", ""), "aria": a.get("aria-label", ""), "classe": a.get("class", ""),
                  "cache": a.get("aria-hidden", "") == "true", "largeur": en_px(a.get("width")),
                  "hauteur": en_px(a.get("height")), "viewbox": " ".join(a.get("viewbox", "").split()),
                  "src": a.get("src", ""), "accueil": dans_accueil, "entete": dans_entete,
                  "lien": next((p[3] for p in reversed(self.pile) if p[3]), ""), "titre": ""}
            self.elements.append(el)
            if tag == "svg":
                self.svg = el
        if tag in VIDES:
            return
        lien = " ".join((a.get("aria-label", ""), a.get("title", ""))) if tag == "a" else ""
        accueil = tag == "a" and self.accueil(a.get("href"))
        entete = tag in ("header", "nav") or a.get("role") == "banner" or bool(
            re.search(r"(^|[\s_-])(header|navbar|topbar|site-nav|masthead)([\s_-]|$)", a.get("class", "") + " " +
                      a.get("id", ""), re.I))
        self.pile.append((tag, accueil, entete, lien))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VIDES:
            self.handle_endtag(tag)

    def handle_data(self, data):
        if self.svg is not None and self.titre:
            self.svg["titre"] += data.strip()

    def handle_endtag(self, tag):
        if tag == "title":
            self.titre = False
        if tag == "svg" and self.svg is not None:
            self.svg = None
        if tag in VIDES:
            return
        for i in range(len(self.pile) - 1, -1, -1):
            if self.pile[i][0] == tag:
                del self.pile[i:]
                return


def dims_svg(contenu):
    """(largeur, hauteur) d'un fichier SVG : attributs width/height, sinon viewBox."""
    tete = re.search(r"<svg\b[^>]*>", contenu, re.I | re.S)
    tete = tete.group(0) if tete else ""
    w, h = (en_px((re.search(rf'\b{k}="([^"]+)"', tete) or [None, None])[1]) for k in ("width", "height"))
    vb = re.search(r'viewBox="([^"]+)"', tete)
    vbv = [float(x) for x in re.split(r"[\s,]+", vb.group(1).strip())] if vb else []
    if (not w or not h) and len(vbv) == 4:
        w, h = vbv[2], vbv[3]
    return w, h, (" ".join(vb.group(1).split()) if vb else "")


def est_icone(contenu=None, el=None):
    """Icône d'interface (chevron, flèche, menu...) plutôt que logo. Renvoie la raison ou ''."""
    if contenu is not None:
        tete = (re.search(r"<svg\b[^>]*>", contenu, re.I | re.S) or [""])[0]
        w, h, vb = dims_svg(contenu)
        classe = (re.search(r'class="([^"]*)"', tete) or [None, ""])[1]
        cache = 'aria-hidden="true"' in tete
        formes = len(re.findall(r"<(?:path|circle|rect|polygon|polyline|line|ellipse)\b", contenu))
        d = (re.search(r'<path\b[^>]*\bd="([^"]*)"', contenu) or [None, ""])[1]
        trait = 'stroke="currentColor"' in tete
    else:
        w, h, vb, classe, cache = el["largeur"], el["hauteur"], el["viewbox"], el["classe"], el["cache"]
        formes, d, trait = el.get("formes", 9), el.get("d", "") or "", False
        if vb and (not w or not h):
            try:
                w, h = [float(x) for x in vb.split()[2:4]]
            except ValueError:
                pass
    if CLASSES_ICONE.search(classe or ""):
        return f"classe d'icône ({CLASSES_ICONE.search(classe).group(0)})"
    carre = w and h and abs(w - h) <= 1
    if carre and w <= 24 and (cache or trait):
        return "petit carré de 24 px ou moins, masqué ou en trait : icône d'interface"
    if vb in ("0 0 24 24", "0 0 20 20", "0 0 16 16") and (cache or trait or formes <= 2):
        return f"viewBox {vb} des jeux d'icônes"
    if formes == 1 and len(d) < 40 and carre and w <= 48:
        return "un seul tracé très court (chevron, flèche, croix)"
    return ""


def choisir_logo(d, site, releves, icones, page, marque_nom):
    """Classe les fichiers candidats. Renvoie (candidats triés [(note, fichier, raisons, sur)], écartés [(f, raison)])."""
    hote = re.sub(r"^www\.", "", re.sub(r"^\w+://", "", site)).split("/")[0].lower()

    def accueil(href):
        if href is None:
            return False
        h = href.strip().lower().split("#")[0].split("?")[0]
        if h in ("/", "./", "", "index.html", "/index.html") and href.strip() not in ("",):
            return True
        if re.fullmatch(r"/[a-z]{2}(-[a-z]{2})?/?", h):   # accueil d'une langue : /fr, /en-us/
            return True
        return bool(hote) and re.sub(r"^www\.", "", re.sub(r"^\w+://", "", h)).rstrip("/") == hote

    def nomme(texte):
        return len(marque_nom) >= 2 and bool(re.search(rf"(?<![a-z0-9]){re.escape(marque_nom)}(?![a-z0-9])",
                                                       (texte or "").lower()))

    elements = []
    if page:
        p = ReperesLogo(accueil)
        try:
            p.feed(page)
        except Exception:   # page très mal formée : on garde ce qui a été lu
            pass
        elements = [e for e in p.elements if e["accueil"] or e["entete"]]
    racine = sorted(glob.glob(os.path.join(d, "assets", "logo-*.*")))
    fichiers = racine + sorted(glob.glob(os.path.join(d, "assets", "svgs", "logo-*.*")))
    autres_svg = sorted(glob.glob(os.path.join(d, "assets", "*.svg")) + glob.glob(os.path.join(d, "assets", "svgs", "*.svg")))
    fichiers += [f for f in autres_svg if f not in fichiers]
    vus_contenu, candidats, ecartes = set(), [], []
    for f in fichiers:
        ext = os.path.splitext(f)[1].lower()
        if ext not in (".svg", ".png", ".webp", ".jpg", ".jpeg", ".avif"):
            continue
        nom = os.path.basename(f).lower()
        contenu, w, h, vb = "", None, None, ""
        if ext == ".svg":
            contenu = open(f, encoding="utf-8", errors="replace").read()
            if contenu in vus_contenu:   # la capture enregistre parfois le même SVG sous deux noms
                continue
            vus_contenu.add(contenu)
            w, h, vb = dims_svg(contenu)
        else:
            try:
                from PIL import Image
                w, h = Image.open(f).size
            except Exception:
                pass
        note, raisons, sur = (1, ["fichier logo-* à la racine des assets"], False) if f in racine else (0, [], False)
        icone = est_icone(contenu) if contenu else ""
        d_fichier = ((re.search(r'<path\b[^>]*\bd="([^"]*)"', contenu) or [None, ""])[1] or "")
        d_fichier = re.sub(r"\s+", "", d_fichier)[:80]
        for el in elements:
            if est_icone(el=el):
                continue
            meme = False
            if el["type"] == "svg" and contenu:
                d_el = re.sub(r"\s+", "", el.get("d", "") or "")[:80]
                meme = (len(d_el) >= 20 and d_el == d_fichier) or (bool(vb) and vb == el["viewbox"] and
                                                                   el["viewbox"] not in ("0 0 24 24",))
            elif el["type"] == "img" and w and h and el["largeur"] and el["hauteur"]:
                tige_src = re.sub(r"[^a-z0-9]", "", os.path.splitext(os.path.basename(el["src"].split("?")[0]))[0].lower())
                tige_f = re.sub(r"[^a-z0-9]", "", re.sub(r"-[0-9a-f]{6,}$", "", os.path.splitext(nom)[0]))
                meme_dims = abs(w - el["largeur"]) <= 1 and abs(h - el["hauteur"]) <= 1
                meme_ratio = abs(w / h - el["largeur"] / el["hauteur"]) <= 0.03 * (w / h)
                meme = meme_dims or (meme_ratio and tige_src and tige_src in tige_f)
            if not meme:
                continue
            libelle = " ".join((el["alt"], el["aria"], el["titre"], el["lien"]))
            if el["accueil"]:
                note, raisons = note + 6, raisons + ["dans le lien vers l'accueil du site"]
            else:
                note, raisons = note + 3, raisons + ["dans l'en-tête ou la navigation"]
            if nomme(libelle) or "logo" in libelle.lower():
                note, raisons, sur = note + 3, raisons + [f"texte alternatif « {libelle.strip()[:40]} »"], True
            break
        if not sur and contenu and nomme(" ".join(re.findall(r'(?:aria-label|<title>)\s*=?\s*"?([^"<]*)', contenu))):
            note, raisons = note + 2, raisons + ["nom de la marque dans le titre du SVG"]
        if icone:
            if note >= 6:   # dans le lien d'accueil malgré tout : on garde, sans certitude
                raisons.append("ressemble à une icône (" + icone + ")")
                sur = False
            else:
                if nom.startswith("logo-"):
                    ecartes.append((f, icone))
                continue
        if (note >= 1 or nom.startswith("logo-")) and w and h and w / h >= 2:
            note, raisons = note + 1, raisons + ["format en longueur, typique d'un logo écrit"]
        if note >= 1 or nom.startswith("logo-"):
            candidats.append((note, f, raisons, sur))
    candidats.sort(key=lambda x: (-x[0], fichiers.index(x[1])))
    return candidats, ecartes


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


# Polices que HyperFrames 0.10.4 fournit par leur nom (latin, quelques graisses) : pas besoin de fichier.
POLICES_HYPERFRAMES = {"inter", "montserrat", "outfit", "nunito", "oswald", "league gothic", "archivo black", "space mono",
                       "ibm plex mono", "jetbrains mono", "eb garamond", "playfair display", "source code pro",
                       "noto sans jp", "roboto", "open sans", "lato"}


def faces_du_site(page):
    """@font-face de la page capturée : [{famille, url, fichier, plages, graisse, style}]. La capture garde ces règles
    dans page.html ; c'est là qu'on lit le unicode-range de chaque fichier (un site découpe souvent une police en
    sous-ensembles : latin, cyrillique, grec, vietnamien...)."""
    faces = []
    for bloc in re.findall(r"@font-face\s*\{([^}]*)\}", page or "", flags=re.I):
        def prop(nom):
            m = re.search(rf"(?:^|;)\s*{nom}\s*:\s*([^;]+)", bloc, flags=re.I)
            return m.group(1).strip() if m else ""
        url = re.search(r"url\(\s*['\"]?([^'\")]+)", prop("src"))
        if not url:
            continue
        u = url.group(1).strip()
        faces.append({"famille": prop("font-family").strip("\"'"), "url": u,
                      "fichier": os.path.basename(u.split("?")[0].split("#")[0]),
                      "plages": prop("unicode-range"), "graisse": prop("font-weight"), "style": prop("font-style")})
    return faces


def plages_unicode(texte):
    """« U+0000-00FF, U+0131, U+1F?? » -> [(debut, fin)]."""
    out = []
    for morceau in (texte or "").split(","):
        m = morceau.strip().upper().replace("U+", "")
        if not m:
            continue
        try:
            if "?" in m:
                out.append((int(m.replace("?", "0"), 16), int(m.replace("?", "F"), 16)))
            elif "-" in m:
                a, b = m.split("-", 1)
                out.append((int(a, 16), int(b, 16)))
            else:
                out.append((int(m, 16), int(m, 16)))
        except ValueError:
            continue
    return out


def couvre_latin(plages_texte):
    """True si le unicode-range couvre les lettres latines de base (A à Z, a à z) ; sans unicode-range, tout est couvert."""
    if not plages_texte:
        return True
    plages = plages_unicode(plages_texte)
    return all(any(a <= c <= b for a, b in plages) for c in (0x41, 0x5A, 0x61, 0x7A, 0xE9))


def telecharger(url, cible):
    """Télécharge un fichier de police servi par le site (sous-ensemble latin non enregistré par la capture)."""
    import urllib.request
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (charte_depuis_site)"})
        with urllib.request.urlopen(req, timeout=20) as r:
            donnees = r.read()
        if len(donnees) < 1000:
            return False
        with open(cible, "wb") as f:
            f.write(donnees)
        return True
    except Exception:
        return False


# ---------- programme ----------
def main():
    a = argparse.ArgumentParser(description="Charte graphique (couleurs, polices, logo) tirée d'une capture hyperframes.")
    a.add_argument("capture", help="dossier écrit par npx hyperframes capture <url> -o <dossier>")
    a.add_argument("--sortie", default="charte", help="dossier de sortie (défaut : charte)")
    a.add_argument("--accent", help="force la couleur d'accent, par exemple \"#2B6CB0\"")
    a.add_argument("--fond", help="force la couleur de fond, par exemple \"#F5F7FA\"")
    a.add_argument("--rayon", help="force le rayon des coins, par exemple 12px")
    a.add_argument("--sans-reseau", action="store_true",
                   help="ne télécharge pas le sous-ensemble latin d'une police absent de la capture")
    o = a.parse_args()
    if o.rayon and en_px(o.rayon) is None:
        erreur("--rayon attend une longueur, par exemple 12px")
    if o.rayon and re.fullmatch(r"[\d.]+", o.rayon.strip()):
        o.rayon = o.rayon.strip() + "px"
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
    # Une couleur d'accent se distingue du fond : vive, ou encre (marque monochrome) bien contrastée.
    journal = []
    page = lire_page(d)
    surface_c = choix["surface"][0]
    distincte = lambda h: not proche(h, fond, 30) and not proche(h, surface_c, 30) and (
        vive(h) or contraste(h, fond) >= 3)
    hors_marque = {}
    for nom, val in variables.items():   # variables de service (alerte, graphique...) : jamais l'accent
        h = hexa(resoudre(variables, val))
        if h and VARIABLES_HORS_MARQUE.search(nom):
            hors_marque.setdefault(h, f"valeur de la variable {nom}")
    vives_texte = [s["hex"] for s in textes if vive(s["hex"])]
    for h, raison in couleurs_hors_marque(page, set(vives_texte) | {s["hex"] for s in stats if vive(s["hex"])}).items():
        hors_marque.setdefault(h, raison)

    # 1. variables nommées brand, primary, accent (dans cet ordre), présentes sur la page
    vars_marque = []
    for nom, val in variables.items():
        n = nom.lower()
        mot = re.search(r"brand|primary|accent", n)
        if not mot or re.search(r"contrast|light|dark|background|foreground|text|soft|hover|border|shadow|rgb|alpha|"
                                r"muted|subtle", n) or VARIABLES_HORS_MARQUE.search(n) or VARIABLES_SECONDAIRES.search(n):
            continue
        h = hexa(resoudre(variables, val))
        if not h:
            continue
        if not distincte(h):
            journal.append(f"variable {nom} = {h} ignorée : trop proche du fond ou de la surface pour servir d'accent")
            continue
        if not est_presente(h):
            journal.append(f"variable {nom} = {h} ignorée : déclarée mais absente de la page (souvent la valeur "
                           "par défaut d'un modèle de site)")
            continue
        rang = ("brand", "primary", "accent").index(mot.group(0)) + (0 if re.fullmatch(
            r"--(color-)?(brand|primary|accent)(-\d+)?", n) else 3)
        vars_marque.append((rang, nom, h))
    vars_marque.sort()
    # 2. fond des boutons principaux (CTA)
    boutons = {}
    for b in styles.get("buttons", []):
        h = hexa(b.get("background"))
        if h and distincte(h):
            boutons[h] = boutons.get(h, 0) + 1
    for s in stats:
        if s.get("interactiveBg") and distincte(s["hex"]):
            boutons[s["hex"]] = boutons.get(s["hex"], 0) + s["interactiveBg"]
    boutons = sorted(((h, n) for h, n in boutons.items() if h not in hors_marque), key=lambda x: -x[1])
    accents = []
    for rang, nom, h in vars_marque:
        cta = next((n for b, n in boutons if proche(b, h, 24)), 0)
        accents.append((h, M, f"variable CSS {nom}, présente sur la page" +
                        (f", et fond des boutons principaux ({cta} relevés)" if cta else ""), 0))
    vifs_cta = [(h, n) for h, n in boutons if vive(h)]
    if accents and not vive(accents[0][0]) and vifs_cta and vifs_cta[0][1] >= 2:
        h, n = vifs_cta[0]   # variable encre, mais boutons d'une couleur vive : la couleur des boutons l'emporte
        journal.append(f"variable {vars_marque[0][1]} = {accents[0][0]} (encre) passée après {h}, fond vif de "
                       f"{n} boutons")
        accents.insert(0, (h, M, f"fond des boutons principaux ({n} relevés), plus vif que la variable "
                                 f"{vars_marque[0][1]}", 1))
    accents += [(h, M, f"fond des boutons principaux ({n} relevés)", 1) for h, n in boutons]
    # 3. couleur des liens, 4. texte vif fréquent, 5. captures : sans les couleurs de service
    lien = hexa((typo.get("link") or {}).get("color"))
    if lien and vive(lien) and lien not in LIENS_NAVIGATEUR and lien not in hors_marque:
        accents.append((lien, M, "couleur des liens", 2))
    accents += [(s["hex"], S, f"couleur de texte vive fréquente ({s['textCount']} éléments)", 3)
                for s in textes if vive(s["hex"]) and s["hex"] not in LIENS_NAVIGATEUR and s["hex"] not in hors_marque]
    captures = couleurs_des_captures(d)
    if captures is None:
        journal.append("fréquence dans les captures non calculée (Pillow absent ou aucune capture)")
    else:
        accents += [(h, S, f"couleur vive fréquente dans les captures ({100 * p:.2f} % des pixels)", 4)
                    for h, p in captures if not any(proche(h, x, 30) for x in hors_marque)]
    for h, raison in hors_marque.items():
        if vive(h) and any(proche(h, s["hex"], 12) for s in stats):
            journal.append(f"{h} écartée de l'accent : couleur de service ({raison})")
    if o.accent:
        choix["accent"] = (hexa(o.accent), "forcé", "option --accent")
    elif accents:
        choix["accent"] = accents[0][:3]
    else:
        choix["accent"] = ("#2B6CB0", S, "aucune couleur de marque relevée : bleu neutre par défaut")
        alertes.append("Aucune couleur de marque trouvée : donne la tienne avec --accent.")
    accent = choix["accent"][0]
    monochrome = not vive(accent) and choix["accent"][1] != "forcé"
    if monochrome:
        encre = "noir" if luminance(accent) < 0.05 else ("blanc" if luminance(accent) > 0.8 else "gris")
        notes.append(f"Marque monochrome : accent = {encre}/encre ({accent}), comme les boutons principaux du site. "
                     "Le relief vient des tailles, des graisses et des aplats, pas de la couleur. Si tu veux une "
                     "couleur, donne-la avec --accent.")
        choix["accent"] = (accent, choix["accent"][1], choix["accent"][2] + " ; marque monochrome, accent = encre")

    # Accent 2 : une autre teinte vive du site
    seconds = [c for c in accents if vive(c[0]) and (monochrome or (ecart_teinte(c[0], accent) >= 25
                                                                     and not proche(c[0], accent, 60)))]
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
    # Pilule : rayon de 999 px ou plus, ou au moins la moitié de la hauteur. On la garde à part (--rayon-pilule) et on
    # prend le rayon des cartes et encarts, puis des boutons non pilules, puis le rayon médian relevé.
    def rayons_de(liste):
        vals, pilules = [], 0
        for x in liste:
            r, haut = en_px(x.get("borderRadius")), en_px(x.get("height"))
            if r is None or r <= 0:
                continue
            if r >= 999 or (haut and r >= haut / 2 - 0.5):
                pilules += 1
            else:
                vals.append(r)
        return vals, pilules

    def typique(vals):
        repete = [v for v in vals if vals.count(v) > 1]
        return max(repete, key=vals.count) if repete else sorted(vals)[len(vals) // 2]
    v_cartes, _ = rayons_de(styles.get("cards", []))
    v_boutons, pilules = rayons_de(styles.get("buttons", []))
    v_releves = [r for r in (en_px(x) for x in styles.get("radius", [])) if r and 0 < r < 999]
    if o.rayon:
        rayon = (o.rayon, "forcé", "option --rayon")
    elif v_cartes or v_boutons or v_releves:
        vals, src = ((v_cartes, "coins des cartes et encarts") if v_cartes else
                     (v_boutons, "coins des boutons (hors pilules)") if v_boutons else (v_releves, "rayon médian relevé"))
        r = typique(vals)
        rayon = (f"{min(r, 24):g}px", M if r <= 24 else S, src + ("" if r <= 24 else f", {r:g}px ramené au plafond de 24px"))
    else:
        rayon = ("12px", S, "aucun rayon relevé : valeur courante")
    pilule = pilules and pilules * 2 >= len([b for b in styles.get("buttons", []) if en_px(b.get("borderRadius"))])
    if pilule:
        notes.append(f"Boutons en pilule sur le site ({pilules} relevés) : utilise --rayon-pilule pour les boutons, "
                     "--rayon pour les cartes.")

    # Sortie
    sortie = o.sortie
    marque = os.path.join(sortie, "marque")
    os.makedirs(os.path.join(marque, "polices"), exist_ok=True)
    os.makedirs(os.path.join(marque, "variantes"), exist_ok=True)

    # Logo. La capture préfixe « logo- » tout SVG placé dans un en-tête ou un lien d'accueil : on y trouve aussi des
    # icônes (chevrons de menu) et les logos des clients du site. choisir_logo() écarte les icônes et classe les
    # candidats : +6 dans le lien vers l'accueil (repéré dans page.html), +3 dans l'en-tête ou la navigation, +3 texte
    # alternatif au nom du site, +2 nom du site dans le titre du SVG, +1 fichier logo-* à la racine, +1 format en
    # longueur. [M] seulement si le logo est dans l'accueil ou l'en-tête ET nommé au nom du site ; sinon [S], et les
    # 3 premiers candidats sont proposés à l'humain.
    marque_nom = re.sub(r"^www\.", "", re.sub(r"^\w+://", "", site)).split("/")[0].split(".")[0].lower()
    candidats_logo, icones_ecartees = choisir_logo(d, site, releves, icones, page, marque_nom)
    icones_site = []
    tete = (icones.get("headline") or {}).get("file")
    if tete and os.path.exists(os.path.join(d, tete)):
        icones_site.append(os.path.join(d, tete))
    icones_site += sorted(glob.glob(os.path.join(d, "assets", "favicon.*")))
    logo, variantes, note_logo, proposes, logo_sur, raisons_logo = None, [], "", [], False, []
    if candidats_logo:
        _, retenu, raisons_logo, logo_sur = candidats_logo[0]
    elif icones_site:
        retenu, raisons_logo = icones_site[0], ["icône du site, faute de logo trouvé"]
        icones_site = icones_site[1:]
    else:
        retenu = None
    if icones_ecartees:
        journal.append(f"{len(icones_ecartees)} fichier(s) logo-* écarté(s) comme icônes d'interface : " +
                       " ; ".join(f"{os.path.basename(f)} ({r})" for f, r in icones_ecartees[:4]))
    if retenu:
        ext = os.path.splitext(retenu)[1].lower()
        logo = os.path.join(marque, "logo" + ext)
        shutil.copyfile(retenu, logo)
        vus = {os.path.abspath(retenu)}
        if not logo_sur:
            # Logo [S] : toujours des candidats à montrer. D'abord les candidats classés, puis le fichier retenu
            # (icône du site), les fichiers logo-* écartés comme icônes (un logo carré y tombe parfois), les icônes du site.
            os.makedirs(os.path.join(marque, "candidats"), exist_ok=True)
            reserve = [(n, f, rs) for n, f, rs, _ in candidats_logo[:3]]
            reserve += [(0, retenu, raisons_logo)]
            reserve += [(0, f, [f"fichier logo-* écarté comme icône ({r}) : peut être un logo carré"])
                        for f, r in icones_ecartees]
            reserve += [(0, f, ["icône du site"]) for f in icones_site]
            vus_c = set()
            for n, f, rs in reserve:
                if len(proposes) >= 4 or not f or os.path.abspath(f) in vus_c or not os.path.exists(f):
                    continue
                vus_c.add(os.path.abspath(f))
                cible = os.path.join(marque, "candidats", f"candidat-{len(proposes) + 1}{os.path.splitext(f)[1].lower()}")
                shutil.copyfile(f, cible)
                proposes.append((cible, f, n, rs))
            alertes.append(f"Logo deviné, à confirmer : {len(proposes)} candidat(s) dans marque/candidats/, montrés dans "
                           "apercu.html. Fais choisir l'humain et copie le bon en marque/logo.*." if proposes else
                           "Logo deviné, à confirmer : aucun candidat trouvé dans la capture (marque/candidats/ est vide). "
                           "Dépose ton logo (SVG de préférence) en marque/logo.*.")
        for f in [c[1] for c in candidats_logo[1:] if c[0] >= 6] + icones_site:
            if os.path.abspath(f) in vus:
                continue
            vus.add(os.path.abspath(f))
            cible = os.path.join(marque, "variantes", f"variante-{len(variantes) + 1:02d}{os.path.splitext(f)[1].lower()}")
            shutil.copyfile(f, cible)
            variantes.append((cible, f))
        if ext == ".svg":
            contenu = open(retenu, encoding="utf-8", errors="replace").read()
            fills = [hexa(x) for x in re.findall(r"(?:fill|stop-color)\s*[=:]\s*\"?(#[0-9a-fA-F]{3,8}|rgb[^\"; ]+)", contenu)]
            fills = [f for f in fills if f]
            if fills and all(luminance(f) > 0.7 for f in fills):
                note_logo = "logo clair (tracés presque blancs) : prévois-le sur un fond foncé ou une variante sombre"
            elif "currentcolor" in contenu.lower() or not fills:
                note_logo = ("couleur du logo héritée de la page (currentColor ou aucune couleur écrite) : dans la vidéo, insère le "
                             "SVG dans la page avec color: var(--texte), sinon il sort noir (invisible sur un fond sombre)")
    else:
        alertes.append("Aucun logo trouvé dans la capture : dépose ton logo (SVG de préférence) dans marque/.")

    # Polices : copie et @font-face. Chaque fichier garde le unicode-range de sa règle @font-face sur le site :
    # sans lui, un sous-ensemble cyrillique déclaré seul remplace la police pour tout le texte et le latin sort en
    # police système, sans erreur. Si aucun fichier ne couvre le latin, on cherche le sous-ensemble latin déclaré par
    # le site (URL distante), sinon on ne déclare pas de @font-face et on le dit.
    faces, lignes_polices = [], []
    deja, faces_site = set(), faces_du_site(page)
    for role, p in polices.items():
        regles = [f for f in faces_site if cle(f["famille"]) == cle(p["famille"])]
        par_fichier = {f["fichier"]: f for f in regles}
        retenus = []   # (nom_f, info, plages, graisse)
        for chemin, info in p["fichiers"]:
            regle = par_fichier.get(os.path.basename(chemin))
            retenus.append((chemin, info, regle["plages"] if regle else None, regle["graisse"] if regle else ""))
        latin = [r for r in retenus if r[2] is not None and couvre_latin(r[2])]
        inconnus = [r for r in retenus if r[2] is None]
        p["latin"] = "fichier" if latin else ("inconnu" if inconnus else "absent")
        if not latin and not inconnus:
            distants = [f for f in regles if couvre_latin(f["plages"]) and re.match(r"https?://", f["url"])]
            for f in distants[:1]:
                cible = os.path.join(marque, "polices", f["fichier"])
                if not o.sans_reseau and telecharger(f["url"], cible):
                    retenus.append((cible, {"weight": None, "style": f["style"]}, f["plages"], f["graisse"]))
                    p["latin"] = "telecharge"
                    journal.append(f"Police {p['famille']} : sous-ensemble latin absent de la capture, téléchargé depuis "
                                   f"{f['url']}.")
        if p["latin"] == "absent":
            retenus = []   # aucun @font-face : sinon la vidéo passe en police système sans le dire
        p["fichiers_retenus"] = retenus
        for chemin, info, plages, graisse_regle in retenus:
            nom_f = os.path.basename(chemin)
            if nom_f in deja:
                continue
            if os.path.abspath(chemin) != os.path.abspath(os.path.join(marque, "polices", nom_f)):
                shutil.copyfile(chemin, os.path.join(marque, "polices", nom_f))
            deja.add(nom_f)
            fmt = {".woff2": "woff2", ".woff": "woff", ".ttf": "truetype", ".otf": "opentype"}.get(
                os.path.splitext(nom_f)[1].lower(), "woff2")
            var = next((f for f in releves.get("fonts", []) if cle(f.get("family", "")) == cle(p["famille"])), {})
            graisse = graisse_regle or (" ".join(str(x) for x in var.get("weightRange", [])) if var.get("variable") else
                                        str(info.get("weight") or 400))
            faces.append(f"@font-face {{\n  font-family: \"{p['famille']}\";\n  src: url(\"marque/polices/{nom_f}\") "
                         f"format(\"{fmt}\");\n  font-weight: {graisse};\n  font-style: {info.get('style') or 'normal'};\n"
                         + (f"  unicode-range: {plages};\n" if plages else "") + "  font-display: block;\n}")
            licence = " ".join(str(info.get(k, "")) for k in ("family", "subfamily", "rawFamily")).lower()
            if "licen" in licence or "copyright" in licence:
                alertes.append(f"La police {p['famille']} ({nom_f}) est sous licence commerciale d'après ses "
                               "métadonnées : vérifie que ta licence couvre la vidéo, sinon utilise une police libre proche.")
    for role, p in polices.items():
        rempl = REMPLACEMENT[p["generique"]]
        fournie = p["famille"].lower() in POLICES_HYPERFRAMES
        if p.get("latin") == "absent":
            p["fichiers"] = []
            statut = (f"{S} : fichiers du site sans le latin (sous-ensembles cyrillique, grec ou vietnamien seulement) ; "
                      + ("police à fournir ; aucun @font-face écrit (HyperFrames la connaît par son nom, mais un rendu "
                         "0.10.4 testé est sorti en police système sans fichier)"
                         if fournie else f"police à fournir, ou police HyperFrames équivalente {rempl}"))
            alertes.append(f"Police {'des titres' if role == 'titres' else 'du texte'} « {p['famille']} » : aucun fichier téléchargé ne couvre le latin de base "
                           "(A à Z). " + ("Aucun @font-face écrit. HyperFrames la connaît par son nom (aperçu et "
                                          "snapshots), mais un rendu 0.10.4 testé est sorti en police système : "
                                          "police à fournir (fichier latin dans marque/polices/, avec son @font-face), "
                                          "puis vérifie une image du RENDU, pas seulement un snapshot." if fournie else
                                          f"Police à fournir (fichier latin sous licence dans marque/polices/), sinon la "
                                          f"vidéo utilise {rempl}, police HyperFrames équivalente."))
        elif p["fichiers"]:
            statut = f"{M}, fichier téléchargé" + (" (sous-ensemble latin récupéré sur le site)"
                                                   if p.get("latin") == "telecharge" else "")
            if p.get("latin") == "inconnu":
                statut += f" ; couverture du latin non vérifiée {S}"
                alertes.append(f"Police {'des titres' if role == 'titres' else 'du texte'} « {p['famille']} » : le site ne dit pas quels caractères couvrent ses "
                               "fichiers. Vérifie dans apercu.html que les accents s'affichent dans la bonne police.")
        elif p["systeme"]:
            statut = f"{M}, police système : rien à télécharger, le rendu dépend de la machine ({S} : {rempl} si tu veux un rendu identique partout)"
        else:
            statut = f"non téléchargée (police payante ou servie à part) : remplacement proche {rempl} {S}"
            alertes.append(f"Police {'des titres' if role == 'titres' else 'du texte'} « {p['famille']} » non téléchargée : la vidéo utilisera {rempl} "
                           "(à charger dans shared/) tant que tu n'as pas le fichier sous licence.")
        p["statut"], p["pile"] = statut, (f"\"{p['famille']}\", " if p["famille"] not in ("system-ui",) else "") + \
            ("" if p["fichiers"] or p["systeme"] or fournie else f"\"{rempl}\", ") + \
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
    if pilule:
        css.append(f"  --rayon-pilule: 999px; /* {M.split(',')[0]} : boutons en pilule sur le site */")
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
           "- Accent, dans cet ordre : variable CSS nommée brand, primary ou accent, distincte du fond et réellement "
           "présente sur la page (une encre sombre est acceptée : marque monochrome) ; fond des boutons principaux ; "
           "couleur des liens ; couleur de texte vive fréquente ; couleur vive des captures. Les couleurs de service "
           "(étoiles d'avis, badges, alertes, pied de page, variables destructive, warning, chart) sont écartées.",
           f"- Coins : rayon des cartes et encarts, sinon des boutons hors pilules, sinon médian ; pilules (999px ou "
           f"moitié de la hauteur) ignorées ; plafond 24px ; défaut 12px [S]. Retenu : {rayon[0]} ({rayon[1].split(',')[0]}, "
           f"{rayon[2]}).",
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
        md.append(f"- Retenu : `marque/{os.path.basename(logo)}` (copié de `{os.path.relpath(retenu, d).replace(os.sep, '/')}`) "
                  f"{M if logo_sur else S} : {', '.join(raisons_logo) or 'aucun signe sûr'}.")
        if note_logo:
            md.append(f"- {note_logo}.")
        if proposes:
            md += ["", "**Logo à faire choisir par l'humain** (candidats, du plus probable au moins probable, aussi dans apercu.html) :", ""]
            for i, (cible, src, n, rs) in enumerate(proposes, 1):
                md.append(f"{i}. `marque/candidats/{os.path.basename(cible)}` (de `{os.path.relpath(src, d).replace(os.sep, '/')}`, "
                          f"note {n}) : {', '.join(rs) or 'fichier logo-* sans autre signe'}")
            md.append("")
        for cible, src in variantes:
            md.append(f"- Variante : `marque/variantes/{os.path.basename(cible)}` (de `{os.path.relpath(src, d).replace(os.sep, '/')}`).")
        md.append("- Choix : icônes d'interface écartées (classes lucide ou icon, carrés de 24 px, chevrons) ; puis image "
                  "ou SVG du lien vers l'accueil, puis de l'en-tête ou de la navigation, avec un texte alternatif au nom "
                  "du site ; puis fichier logo-* à la racine ; puis l'icône du site. [M] seulement si le logo est dans "
                  "l'accueil ou l'en-tête et porte le nom du site. Si ce n'est pas ton logo principal, remplace "
                  "`marque/logo.*` par le bon fichier.")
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
           f"- Coins arrondis : {rayon[0]}" + (" (boutons en pilule : 999px)" if pilule else ""), "- Logo : marque/" + (os.path.basename(logo) if logo else "(à fournir)"),
           "- Feuille de style : charte.css, copiée dans shared/ du projet", "```", ""]
    open(os.path.join(sortie, "charte.md"), "w", encoding="utf-8").write("\n".join(md))

    # Page de contrôle
    logo_html = f'<img src="marque/{os.path.basename(logo)}" alt="logo" class="logo">' if logo else ""
    if logo and logo.endswith(".svg") and note_logo.startswith("couleur du logo héritée"):
        # Logo en currentColor : en <img> il sortirait noir, invisible sur un fond sombre. Inséré tel quel, il prend
        # la couleur du texte, comme sur le site.
        brut = re.sub(r"<\?xml[^>]*>|<!DOCTYPE[^>]*>", "", open(logo, encoding="utf-8", errors="replace").read())
        logo_html = f'<div class="logo logo-svg" style="color:var(--texte)">{brut}</div>'
    if proposes:
        logo_html += ('<div class="candidats"><p>Logo deviné : lequel est le bon ?</p>' + "".join(
            f'<figure><img src="marque/candidats/{os.path.basename(c)}" alt="candidat {i}"><figcaption>{i}. '
            f'{os.path.basename(c)}</figcaption></figure>' for i, (c, _, _, _) in enumerate(proposes, 1)) + "</div>")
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
.logo-svg svg{{height:64px;width:auto;max-width:320px;display:block}}
.candidats{{display:flex;gap:16px;align-items:flex-end;margin:16px 0;padding:16px;border:2px dashed var(--texte-doux);border-radius:var(--rayon)}}
.candidats p{{margin:0 16px 0 0;font-size:18px}}
.candidats figure{{margin:0;text-align:center;font-size:13px;color:var(--texte-doux)}}
.candidats img{{height:48px;max-width:240px;object-fit:contain;display:block;margin:0 auto 6px}}
.pilule{{background:var(--accent);color:var(--sur-accent);border-radius:var(--rayon-pilule,var(--rayon));padding:16px 28px;font-size:22px;font-weight:600}}
</style></head><body><main>
{logo_html}
<h1>Titre de démonstration</h1>
<p class="doux">Texte doux : une phrase de contrôle pour juger la lisibilité.</p>
<div class="carte"><span class="chiffre">42 %</span><span>Une carte posée sur la surface, avec un chiffre en accent.</span>
<span class="bouton">Bouton principal</span>{'<span class="pilule">Bouton pilule</span>' if pilule else ''}</div>
<div class="nuancier">{nuancier}</div>
</main></body></html>
"""
    open(os.path.join(sortie, "apercu.html"), "w", encoding="utf-8").write(html)

    print(f"Charte écrite dans {sortie} : charte.css, charte.md, apercu.html, marque/")
    for role in ("fond", "texte", "accent"):
        h, st, src = choix[role]
        print(f"  --{role}: {h} ({st.split(',')[0]}, {src})")
    print(f"  --rayon: {rayon[0]} ({rayon[1].split(',')[0]}, {rayon[2]})" + ("  --rayon-pilule: 999px" if pilule else ""))
    if logo:
        print(f"  logo : {os.path.relpath(retenu, d)} ({'[M]' if logo_sur else '[S]'}, {', '.join(raisons_logo)})")
    for x in alertes:
        print("  À REGARDER : " + x)
    sys.exit(1 if illisible else 0)


if __name__ == "__main__":
    main()
