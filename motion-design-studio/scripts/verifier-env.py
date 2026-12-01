"""Vérifie l'environnement avant de lancer une vidéo.

Usage : python verifier-env.py [--sans-hyperframes]   (sous Windows : py verifier-env.py)
Contrôle : Python 3.7+, numpy, Pillow, ffmpeg, ffprobe, Node 22+, npx, HyperFrames.
Optionnels (signalés sans faire échouer) : Google Chrome et Playwright (capture des écrans du produit,
scripts/capturer.js), clé GEMINI_API_KEY (voix Gemini, scripts/voix_gemini.py ; la valeur n'est jamais affichée).
  Voix locale (npx hyperframes tts) : Python 3.10 à 3.13 et modules kokoro_onnx, soundfile.
Playwright est cherché depuis le dossier courant : lance ce script depuis ton dossier de projet vidéo.
Code de sortie 0 si tout l'indispensable est là, 1 sinon (avec ce qu'il faut installer).
"""
import json, argparse, os, re, shutil, subprocess, sys

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


VERSION_FIGEE = "0.10.4"   # version testée du skill et du gabarit


def version_hyperframes_voulue():
    """Version de HyperFrames du projet : package.json du dossier courant (dépendance, ou hyperframes@X dans
    ses scripts), sinon la version figée du skill."""
    try:
        with open("package.json", encoding="utf-8") as f:
            pk = json.load(f)
        for cle in ("dependencies", "devDependencies"):
            v = (pk.get(cle) or {}).get("hyperframes")
            m = re.search(r"\d+\.\d+\.\d+", v or "")
            if m:
                return m.group(0), "package.json"
        m = re.search(r"hyperframes@(\d+\.\d+\.\d+)", json.dumps(pk.get("scripts") or {}))
        if m:
            return m.group(1), "package.json"
    except (OSError, ValueError):
        pass
    return VERSION_FIGEE, "version figée du skill"


def version_hyperframes_locale():
    try:
        with open(os.path.join("node_modules", "hyperframes", "package.json"), encoding="utf-8") as f:
            return json.load(f).get("version")
    except (OSError, ValueError):
        return None


def lancer(cmd, delai=60):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=delai)
        return (r.stdout + r.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"ERREUR {e}"


def chercher_chrome():
    """Chemin du Chrome installé, ou None. Variable CHROME_PATH prioritaire."""
    if os.environ.get("CHROME_PATH") and os.path.exists(os.environ["CHROME_PATH"]):
        return os.environ["CHROME_PATH"]
    candidats = []
    if sys.platform == "win32":
        for var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            if os.environ.get(var):
                candidats.append(os.path.join(os.environ[var], "Google", "Chrome", "Application", "chrome.exe"))
    elif sys.platform == "darwin":
        candidats.append("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    for nom in ("google-chrome", "google-chrome-stable", "chrome"):
        if shutil.which(nom):
            candidats.append(shutil.which(nom))
    return next((c for c in candidats if c and os.path.exists(c)), None)


def main():
    a = argparse.ArgumentParser(description="Vérifie que tout ce dont le skill a besoin est installé.")
    a.add_argument('--sans-hyperframes', action='store_true',
                   help="ne pas tester HyperFrames (le premier appel à npx peut télécharger le paquet et prendre du temps)")
    o = a.parse_args()
    manque = []

    def ligne(ok, nom, detail, conseil=""):
        print(f"  [{'OK' if ok else 'MANQUE'}] {nom} : {detail}")
        if not ok:
            manque.append(f"{nom} : {conseil}" if conseil else nom)

    v = sys.version_info
    ligne(v >= (3, 7), "Python 3.7+", f"{v.major}.{v.minor}.{v.micro}", "installer Python 3.7 ou plus récent")
    for mod, paquet in (("numpy", "numpy"), ("PIL", "pillow")):
        try:
            m = __import__(mod)
            ligne(True, paquet, getattr(m, "__version__", "présent"))
        except ImportError:
            ligne(False, paquet, "absent", f"python -m pip install {paquet}")

    for nom in ("ffmpeg", "ffprobe"):
        p = os.environ.get(nom.upper()) or shutil.which(nom)
        if p:
            sortie = lancer([p, "-version"])
            ligne(sortie.startswith(nom), nom, sortie.splitlines()[0] if sortie else "aucune réponse",
                  f"vérifier l'installation de {nom}")
        else:
            ligne(False, nom, "introuvable", f"ajouter {nom} au PATH ou définir la variable {nom.upper()}")

    node = shutil.which("node")
    if node:
        sortie = lancer([node, "--version"])
        m = re.match(r"v(\d+)", sortie)
        ligne(bool(m) and int(m.group(1)) >= 22, "Node 22+", sortie or "aucune réponse", "installer Node.js 22 ou plus récent")
    else:
        ligne(False, "Node 22+", "introuvable", "installer Node.js 22 ou plus récent")

    npx = shutil.which("npx")
    if not npx:
        ligne(False, "npx", "introuvable", "fourni avec Node.js")
    elif not o.sans_hyperframes:
        voulue, origine = version_hyperframes_voulue()
        locale = version_hyperframes_locale()
        sortie = lancer([npx, "--yes", f"hyperframes@{voulue}", "--version"], delai=300)
        version = re.search(r"\b\d+\.\d+\.\d+\b", sortie)
        ok = bool(version) and version.group(0) == voulue
        ligne(ok, f"HyperFrames {voulue} ({origine})", version.group(0) if version else sortie[:200],
              f"npx --yes hyperframes@{voulue} --version doit répondre {voulue} (réseau, droits npm)")
        if locale is None:
            print(f"  [INFO] HyperFrames n'est pas installé dans ce dossier : un « npx hyperframes » sans version peut prendre "
                  f"une autre version en cache. Installe-le (npm install hyperframes@{voulue}) ou écris npx --yes hyperframes@{voulue}.")
        else:
            ligne(locale == voulue, "HyperFrames installé dans le projet", locale,
                  f"npm install hyperframes@{voulue} (c'est la version locale que prend « npx hyperframes »)")

    def option(ok, nom, detail, conseil=""):
        print(f"  [{'OK' if ok else 'OPTIONNEL'}] {nom} : {detail}" + ("" if ok or not conseil else f" ({conseil})"))

    print("Optionnels :")
    chrome = chercher_chrome()
    option(bool(chrome), "Google Chrome", chrome or "introuvable",
           "pour capturer le produit : installer Chrome, ou définir CHROME_PATH")
    if node:
        trouve = None
        for paquet in ("playwright", "playwright-core"):
            sortie = lancer([node, "-e", f"console.log(require('{paquet}/package.json').version)"], delai=30)
            if re.match(r"^\d+\.\d+", sortie):
                trouve = f"{paquet} {sortie.splitlines()[0]}"
                break
        option(bool(trouve), "Playwright", trouve or "absent du dossier courant",
               "pour capturer le produit : npm install playwright-core dans ton dossier de projet")
    cle = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    option(bool(cle), "Clé Gemini", "présente dans l'environnement" if cle else "absente",
           "seulement pour la voix Gemini : variable GEMINI_API_KEY")
    # Voix locale (npx hyperframes tts, modèle Kokoro) : kokoro-onnx 0.6 demande Python 3.10 à 3.13.
    kokoro_ok = (3, 10) <= v[:2] <= (3, 13)
    option(kokoro_ok, "Python pour la voix locale", f"{v.major}.{v.minor}",
           "Kokoro (npx hyperframes tts) demande Python 3.10 à 3.13 ; sans lui, voix Gemini ou voix enregistrée")
    for mod, paquet in (("kokoro_onnx", "kokoro-onnx"), ("soundfile", "soundfile")):
        try:
            __import__(mod)
            option(True, f"module {mod}", "présent")
        except Exception:
            option(False, f"module {mod}", "absent",
                   f"voix locale seulement : {os.path.basename(sys.executable)} -m pip install kokoro-onnx soundfile")

    if manque:
        print("À installer avant de commencer :")
        for m in manque:
            print("  - " + m)
        sys.exit(1)
    print("Environnement prêt.")


if __name__ == "__main__":
    main()
