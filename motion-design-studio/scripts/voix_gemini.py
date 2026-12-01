"""Génère une voix off française par l'API Gemini (synthèse vocale), bloc par bloc, et contrôle chaque bloc.

Usage : python voix_gemini.py <texte.txt> <sortie.wav> [options]   (sous Windows : py voix_gemini.py ...)
  texte.txt : le texte de la voix. Une ligne vide sépare deux blocs (1 à 4 phrases par bloc).
  Chaque bloc est généré seul, transcrit en local (npx hyperframes transcribe), comparé au texte
  avec la logique de ecarts-voix.py, régénéré s'il est en écart (--essais fois au plus), puis
  les blocs sont collés avec un silence de --pause secondes.

Options :
  --modele NOM          modèle de synthèse vocale Gemini. Les noms changent : vérifie le nom actuel
                        dans la documentation Gemini (page « speech generation ») avant le premier essai.
  --voix NOM            voix préenregistrée de Gemini (liste dans la même documentation).
  --style TEXTE         consigne de ton, en anglais : un préréglage (naturel, promo, formation)
                        ou ta propre consigne. Elle doit finir par « Do not read these instructions. »
  --prononcer "A=B"     remplace le mot A par l'écriture B dans le texte envoyé à la voix
                        (exemple : --prononcer "Exemplo=Exemplau"). Répétable.
  --blocs 2,5           ne régénère que ces blocs (numérotés à partir de 1), garde les autres.
  --essais 3            essais au plus par bloc en écart ; le meilleur est gardé.
  --pause 0.6           silence entre deux blocs, en secondes.
  --controle-seul       ne génère rien : recontrôle les blocs déjà présents (pas besoin de clé).
  --lister              affiche les blocs lus et leur durée estimée, sans rien appeler.
  --hyperframes PAQUET  paquet npx pour la transcription (fige la version : hyperframes@<version>).

Contrôle de chaque bloc :
  - mots sautés, ajoutés ou remplacés (même méthode que ecarts-voix.py) ; nombres « à revérifier » ;
  - durée anormale : bien plus longue que prévu (consigne lue à voix haute, improvisation) ou bien
    plus courte (bloc tronqué) : refus.
  Le rapport <sortie>_controle.md ne liste que les blocs à écouter, avec leur temps dans la voix finale.

Clé : lue seulement dans la variable d'environnement GEMINI_API_KEY (ou GOOGLE_API_KEY). Jamais dans un fichier.
Besoins : Python 3.7+, Node et npx (pour le contrôle). ffmpeg doit être dans le PATH pour la transcription.
Code de sortie : 0 si tous les blocs passent le contrôle, 1 s'il reste des blocs à écouter, 2 en cas d'erreur.
"""
import argparse, base64, importlib.util, io, json, os, re, shutil, subprocess, sys, tempfile, time
import urllib.error, urllib.request, wave

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

API = "https://generativelanguage.googleapis.com/v1beta/models/"
MODELE = "gemini-2.5-flash-preview-tts"   # à vérifier dans la documentation Gemini : les noms évoluent
VOIX = "Kore"
MOTS_PAR_SECONDE = 2.4

# La consigne est en anglais et finit par « Do not read these instructions. », puis « TEXT: » et le texte.
# Une consigne en français, ou un préfixe du type « Say ...: », a tendance à être lue à voix haute.
DEBUT = "Read the following French text aloud, word for word, "
STYLES = {
    "naturel": DEBUT + "in a clear, warm and natural tone, native French accent from France, natural pace. "
                       "Do not read these instructions.",
    "promo": DEBUT + "in a warm, engaging and confident tone, smiling, never overacted, native French accent "
                     "from France. Do not read these instructions.",
    "formation": DEBUT + "like a calm trainer: steady, even tone from start to finish, same energy on numbers, "
                         "no advertising tone, native French accent from France. Do not read these instructions.",
}
TIRETS = ("\u2014", "\u2013")   # tirets longs : lus de façon imprévisible, remplacés par une virgule


def charger_ecarts():
    """Réutilise la comparaison de ecarts-voix.py (nom avec tiret : import par chemin)."""
    chemin = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ecarts-voix.py")
    spec = importlib.util.spec_from_file_location("ecarts_voix", chemin)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


EV = charger_ecarts()


def erreur(msg):
    print("ERREUR : " + msg, file=sys.stderr)
    sys.exit(2)


def cle():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not k:
        erreur("aucune clé Gemini trouvée. Définis la variable d'environnement GEMINI_API_KEY dans ton terminal "
               "(voir INSTALLATION.md, section 8), puis ouvre un nouveau terminal. Ne mets jamais la clé dans un "
               "fichier du projet.")
    return k


def lire_blocs(chemin, remplacements):
    try:
        brut = open(chemin, encoding="utf-8").read()
    except OSError as e:
        erreur(f"texte illisible ({e})")
    blocs = []
    for b in re.split(r"\n\s*\n", brut):
        b = " ".join(b.split())
        if not b:
            continue
        b = re.sub(r"\s*[" + "".join(TIRETS) + r"]\s*", ", ", b)
        for a, p in remplacements:
            b = re.sub(r"(?<!\w)" + re.escape(a) + r"(?!\w)", p, b)
        blocs.append(b)
    if not blocs:
        erreur("texte vide : écris des blocs séparés par une ligne vide")
    return blocs


def duree_prevue(bloc):
    return len(EV.mots(bloc)) / MOTS_PAR_SECONDE


class Indispo(Exception):
    pass


def appel(modele, corps, k, essais=4):
    req = urllib.request.Request(API + modele + ":generateContent", data=json.dumps(corps).encode(),
                                 headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    for i in range(essais):
        try:
            return json.load(urllib.request.urlopen(req, timeout=300))
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:400]
            if e.code == 404:
                erreur(f"modèle « {modele} » introuvable (HTTP 404). Vérifie le nom actuel du modèle de synthèse "
                       "vocale dans la documentation Gemini et passe-le avec --modele.")
            if e.code in (401, 403):
                erreur(f"clé refusée (HTTP {e.code}) : vérifie GEMINI_API_KEY et les droits du projet. {msg[:200]}")
            if e.code in (429, 500, 503):
                if "limit: 0" in msg:
                    erreur(f"{modele} : quota nul sur ton offre (HTTP 429). Essaie un autre modèle. {msg[:200]}")
                if i < essais - 1:
                    attente = 20 * (i + 1)
                    print(f"  HTTP {e.code} (quota ou service saturé), nouvel essai dans {attente} s", flush=True)
                    time.sleep(attente)
                    continue
                raise Indispo(f"HTTP {e.code}")
            erreur(f"{modele} : HTTP {e.code} {msg}")
        except (urllib.error.URLError, TimeoutError) as e:
            if i < essais - 1:
                time.sleep(10)
                continue
            raise Indispo(str(e))


def synthese(texte, style, voix, modele, k, temperature):
    corps = {"contents": [{"parts": [{"text": f"{style}\n\nTEXT:\n{texte}"}]}],
             "generationConfig": {"responseModalities": ["AUDIO"], "temperature": temperature,
                                  "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voix}}}}}
    r = appel(modele, corps, k)
    try:
        parts = r["candidates"][0]["content"]["parts"]
    except (KeyError, IndexError):
        raise Indispo("réponse sans audio : " + json.dumps(r)[:300])
    for p in parts:
        d = p.get("inlineData") or p.get("inline_data")
        if d:
            raw = base64.b64decode(d["data"])
            if raw[:4] == b"RIFF":   # déjà un WAV
                with wave.open(io.BytesIO(raw)) as w:
                    return w.readframes(w.getnframes()), w.getframerate()
            m = re.search(r"rate=(\d+)", (d.get("mimeType") or d.get("mime_type") or "").lower())
            return raw, int(m.group(1)) if m else 24000   # PCM 16 bits mono, 24 kHz par défaut
    raise Indispo("réponse sans audio : " + json.dumps(r)[:300])


def ecrire_wav(chemin, pcm, rate):
    with wave.open(chemin, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm)


def lire_wav(chemin):
    with wave.open(chemin) as w:
        if w.getnchannels() != 1 or w.getsampwidth() != 2:
            erreur(f"{chemin} : WAV attendu en mono 16 bits")
        return w.readframes(w.getnframes()), w.getframerate()


def transcrire(pcm, rate, paquet):
    """Transcription locale par HyperFrames. Renvoie [(mot, temps)] ou None si elle échoue."""
    npx = shutil.which("npx")
    if not npx:
        return None, "npx introuvable (installer Node.js)"
    d = tempfile.mkdtemp(prefix="voix_controle_")
    try:
        ecrire_wav(os.path.join(d, "bloc.wav"), pcm, rate)
        try:
            r = subprocess.run([npx, "--yes", paquet, "transcribe", "bloc.wav", "--model", "small",
                                "--language", "fr", "--json", "-d", "."],
                               cwd=d, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        except (OSError, subprocess.TimeoutExpired) as e:
            return None, f"transcription impossible ({e})"
        f = os.path.join(d, "transcript.json")
        if not os.path.exists(f):
            fin = (r.stdout + r.stderr).strip().splitlines()[-1:] or ["aucune sortie"]
            return None, "transcription impossible (ffmpeg dans le PATH ?) : " + fin[0][:200]
        return EV.lire_transcript(f), ""
    finally:
        shutil.rmtree(d, ignore_errors=True)


def controler(pcm, rate, bloc, paquet):
    duree = len(pcm) / 2 / rate
    prevue = duree_prevue(bloc)
    v = {"duree": duree, "ecarts": [], "nombres": [], "entendu": "", "fait": True}
    if duree > prevue * 1.5 + 1.5:
        v["ecarts"].append(f"audio trop long ({duree:.1f} s pour environ {prevue:.0f} s prévues) : "
                           "consigne lue à voix haute ou improvisation")
    elif duree < prevue * 0.45:
        v["ecarts"].append(f"audio trop court ({duree:.1f} s pour environ {prevue:.0f} s prévues) : bloc tronqué")
    dit, pb = transcrire(pcm, rate, paquet)
    if dit is None:
        v["fait"] = False
        v["ecarts"].append("contrôle non fait : " + pb)
    else:
        v["entendu"] = " ".join(m for m, _ in dit)
        e, n = EV.comparer(EV.mots(bloc), dit)
        v["ecarts"] += e
        v["nombres"] = n
    v["valide"] = v["fait"] and not v["ecarts"] and not v["nombres"]
    return v


def score(v):
    return (v["fait"], -len(v["ecarts"]) * 2 - len(v["nombres"]))


def main():
    a = argparse.ArgumentParser(
        description="Voix off par l'API Gemini, générée et contrôlée bloc par bloc.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Avant le premier essai, vérifie dans la documentation Gemini (page « speech generation ») le nom "
               "actuel du modèle de synthèse vocale et la liste des voix. Clé : variable d'environnement "
               "GEMINI_API_KEY (ou GOOGLE_API_KEY), jamais dans un fichier.")
    a.add_argument("texte", help="fichier texte, blocs séparés par une ligne vide")
    a.add_argument("sortie", help="WAV final (les blocs vont dans <sortie>_blocs/)")
    a.add_argument("--modele", default=MODELE,
                   help=f"modèle de synthèse vocale Gemini (défaut {MODELE} ; vérifie le nom actuel dans la doc Gemini)")
    a.add_argument("--voix", default=VOIX, help=f"voix préenregistrée Gemini (défaut {VOIX})")
    a.add_argument("--style", default="naturel",
                   help="préréglage (naturel, promo, formation) ou consigne libre en anglais finissant par "
                        "« Do not read these instructions. »")
    a.add_argument("--prononcer", action="append", default=[], metavar="MOT=ECRITURE",
                   help="écriture phonétique envoyée à la voix, répétable (exemple : \"SaaS=Sasse\")")
    a.add_argument("--blocs", default="", help="numéros des blocs à régénérer, séparés par des virgules")
    a.add_argument("--essais", type=int, default=3, help="essais au plus par bloc en écart (défaut 3)")
    a.add_argument("--pause", type=float, default=0.6, help="silence entre deux blocs en secondes (défaut 0.6)")
    a.add_argument("--temperature", type=float, default=0.6, help="variabilité de la voix (défaut 0.6)")
    a.add_argument("--controle-seul", action="store_true", help="recontrôle les blocs existants sans rien générer")
    a.add_argument("--lister", action="store_true", help="affiche les blocs et leur durée estimée, sans appel")
    a.add_argument("--hyperframes", default="hyperframes",
                   help="paquet npx utilisé pour la transcription ; fige la version (hyperframes@<version>)")
    o = a.parse_args()

    remplacements = []
    for r in o.prononcer:
        if "=" not in r:
            erreur(f"--prononcer attend MOT=ECRITURE, reçu « {r} »")
        mot, ecr = r.split("=", 1)
        if mot.strip() and ecr.strip():
            remplacements.append((mot.strip(), ecr.strip()))
    blocs = lire_blocs(o.texte, remplacements)
    style = STYLES.get(o.style, o.style)
    if o.style not in STYLES and "do not read these instructions" not in style.lower():
        print("ATTENTION : la consigne de style ne finit pas par « Do not read these instructions. » : "
              "elle risque d'être lue à voix haute.", flush=True)

    if o.lister:
        total = 0.0
        for i, b in enumerate(blocs, 1):
            d = duree_prevue(b)
            total += d
            print(f"Bloc {i} ({len(EV.mots(b))} mots, environ {d:.1f} s) : {b}")
        print(f"{len(blocs)} bloc(s), environ {total + o.pause * (len(blocs) - 1):.0f} s au total.")
        return

    try:
        choisis = {int(x) for x in o.blocs.split(",") if x.strip()} or set(range(1, len(blocs) + 1))
    except ValueError:
        erreur("--blocs attend des numéros séparés par des virgules, par exemple 2,5")
    hors = sorted(n for n in choisis if n < 1 or n > len(blocs))
    if hors:
        erreur(f"bloc(s) {hors} inexistant(s) : le texte compte {len(blocs)} bloc(s)")

    k = None if o.controle_seul else cle()
    dossier = os.path.splitext(o.sortie)[0] + "_blocs"
    os.makedirs(dossier, exist_ok=True)
    rate, sons, rapport = None, [], []

    for i, b in enumerate(blocs, 1):
        f = os.path.join(dossier, f"bloc_{i:02d}.wav")
        open(os.path.join(dossier, f"bloc_{i:02d}.txt"), "w", encoding="utf-8").write(b + "\n")
        if i in choisis and not o.controle_seul:
            meilleur = None
            for e in range(1, o.essais + 1):
                try:
                    pcm, r = synthese(b, style, o.voix, o.modele, k, o.temperature)
                except Indispo as x:
                    print(f"bloc {i} essai {e} : voix indisponible ({x})", flush=True)
                    if meilleur is None:
                        erreur(f"voix indisponible ({x}) : relance plus tard avec --blocs {i}")
                    break
                v = controler(pcm, r, b, o.hyperframes)
                v["essai"] = e
                if meilleur is None or score(v) > score(meilleur[0]):
                    meilleur = (v, pcm, r)
                print(f"bloc {i} essai {e} : " + ("OK" if v["valide"] else "à revoir : " + " ; ".join(
                    v["ecarts"] + v["nombres"])[:300]), flush=True)
                if v["valide"] or not v["fait"]:
                    break
            v, pcm, r = meilleur
            ecrire_wav(f, pcm, r)
        else:
            if not os.path.exists(f):
                erreur(f"{f} absent : lance d'abord la génération complète (sans --blocs ni --controle-seul)")
            pcm, r = lire_wav(f)
            if o.controle_seul:
                v = controler(pcm, r, b, o.hyperframes)
                print(f"bloc {i} : " + ("OK" if v["valide"] else "à écouter"), flush=True)
            else:
                v = None   # repris tel quel
        if rate is None:
            rate = r
        elif r != rate:
            erreur(f"bloc {i} en {r} Hz, les autres en {rate} Hz : régénère tous les blocs avec le même modèle")
        sons.append(pcm)
        rapport.append((i, b, v))

    silence = b"\x00\x00" * int(rate * o.pause)
    ecrire_wav(o.sortie, silence.join(sons), rate)

    # Temps de début de chaque bloc dans la voix finale, pour que l'humain n'écoute que les passages douteux
    debuts, t = [], 0.0
    for pcm in sons:
        debuts.append(t)
        t += len(pcm) / 2 / rate + o.pause
    a_ecouter = [(i, b, v) for i, b, v in rapport if v is not None and not v["valide"]]
    repris = [i for i, _, v in rapport if v is None]
    lignes = [f"# Contrôle de la voix : {os.path.basename(o.sortie)}", "",
              f"Modèle {o.modele}, voix {o.voix}. Contrôle automatique par transcription locale : il est imparfait, "
              "il ne remplace pas l'oreille.", ""]
    if a_ecouter:
        lignes += [f"**{len(a_ecouter)} bloc(s) à écouter.** Les autres passent le contrôle. "
                   "Le temps d'un écart (« vers 4.00 s ») se compte depuis le début de son bloc.", ""]
    else:
        lignes += ["**Aucun bloc signalé par le contrôle automatique.** Une écoute rapide des noms propres reste conseillée.", ""]
    if repris:
        lignes += [f"Blocs repris sans nouveau contrôle : {', '.join(map(str, repris))}.", ""]
    for i, b, v in a_ecouter:
        lignes += [f"## Bloc {i}, à {debuts[i - 1]:.1f} s dans la voix ({v['duree']:.1f} s)", "",
                   f"Texte : {b}", "", f"Entendu : {v['entendu'] or '(pas de transcription)'}", ""]
        lignes += [f"- Écart : {x}" for x in v["ecarts"]]
        lignes += [f"- Nombre à revérifier à l'oreille : {x}" for x in v["nombres"]]
        lignes.append("")
    controle = os.path.splitext(o.sortie)[0] + "_controle.md"
    open(controle, "w", encoding="utf-8").write("\n".join(lignes))
    print(f"{o.sortie} écrit ({t - o.pause:.1f} s) ; {len(a_ecouter)} bloc(s) à écouter ; rapport : {controle}")
    sys.exit(1 if a_ecouter else 0)


if __name__ == "__main__":
    main()
