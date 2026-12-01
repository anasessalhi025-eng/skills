"""Compare la transcription d'un bloc de voix au texte attendu.

Usage : python ecarts-voix.py <bloc.txt> <transcript.json|transcription.txt>
  Le JSON peut être une liste de mots ({"text", "start"}), un objet {"words": [...]} ou une liste de chaînes.
  (sous Windows : py ecarts-voix.py ...)
Le transcript vient de : npx hyperframes transcribe bloc.wav --model small --language fr --json
Sortie : mots sautés, ajoutés ou remplacés, avec leur temps quand le transcript en donne ;
premiers mots manquants signalés à part ; écarts sur des nombres marqués « à revérifier »
(la transcription se trompe souvent sur les chiffres : réécouter avant de régénérer).
Code de sortie 0 si aucun écart, 1 sinon. Besoins : Python 3.7+.
"""
import argparse, difflib, json, re, sys, unicodedata

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

NOMBRES = set("zero deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize "
              "vingt vingts trente quarante cinquante soixante cent cents mille million millions milliard milliards "
              "virgule".split())
# « un » et « une » ne comptent comme nombres que suivis d'un mot de nombre ou d'unité (« un an », « une seconde »,
# « un million ») : sinon ce sont des articles (« une vidéo »).
UNITES = set("euro euros centime centimes pourcent pourcents an ans annee annees mois semaine semaines jour jours "
             "heure heures minute minutes seconde secondes fois point points".split())


def norm(m):
    m = unicodedata.normalize("NFD", m.lower())
    return "".join(c for c in m if unicodedata.category(c) != "Mn")


def mots(texte):
    texte = re.sub(r"<[^>]+>", " ", texte)   # balises de pause éventuelles
    return [norm(m) for m in re.findall(r"[\w]+", texte.replace("-", " ").replace("'", " ").replace("’", " "))]


def lire_transcript(chemin):
    brut = open(chemin, encoding="utf-8").read()
    if not chemin.lower().endswith(".json"):
        return [(m, None) for m in mots(brut)]
    data = json.loads(brut)
    if isinstance(data, dict):
        data = data.get("words") or data.get("segments") or data.get("transcript") or []
    out = []
    for w in data:
        if isinstance(w, str):   # liste de chaînes : ["bonjour", "voici", ...], sans temps
            texte, debut = w, None
        elif isinstance(w, dict):
            texte, debut = w.get("text", ""), w.get("start")
        else:
            continue
        for m in mots(str(texte)):
            out.append((m, debut))
    return out


def marque_nombres(liste):
    """Pour chaque mot, dit s'il fait partie d'un nombre (chiffres, mot de nombre, « un »/« une » suivi d'un
    mot de nombre ou d'unité, ou de « pour cent »)."""
    out = []
    for i, m in enumerate(liste):
        suite = liste[i + 1:i + 3]
        if m.isdigit() or m in NOMBRES:
            out.append(True)
        elif m in ("un", "une") and suite and (suite[0].isdigit() or suite[0] in NOMBRES or suite[0] in UNITES
                                               or suite == ["pour", "cent"]):
            out.append(True)
        else:
            out.append(False)
    return out


def comparer(attendu, dit):
    """attendu : liste de mots normalisés ; dit : liste de (mot, temps ou None).
    Renvoie (écarts, nombres à revérifier), deux listes de messages. Utilisé aussi par voix_gemini.py."""
    entendus = [m for m, _ in dit]
    ecarts, a_reverifier = [], []
    nb_att, nb_dit = marque_nombres(attendu), marque_nombres(entendus)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, attendu, entendus, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        t = dit[j1][1] if j1 < len(dit) else (dit[-1][1] if dit else None)
        quand = f" vers {t:.2f} s" if isinstance(t, (int, float)) else ""
        a_txt, d_txt = " ".join(attendu[i1:i2]), " ".join(entendus[j1:j2])
        msg = {"delete": f"sauté : « {a_txt} »", "insert": f"ajouté : « {d_txt} »",
               "replace": f"remplacé : « {a_txt} » entendu « {d_txt} »"}[op] + quand
        if i1 == 0 and op in ("delete", "replace"):
            msg += " (début du bloc : premiers mots peut-être sautés)"
        (a_reverifier if any(nb_att[i1:i2]) or any(nb_dit[j1:j2]) else ecarts).append(msg)
    return ecarts, a_reverifier


def main():
    a = argparse.ArgumentParser(description="Liste les écarts entre le texte d'un bloc de voix et sa transcription.")
    a.add_argument("texte", help="fichier texte du bloc tel qu'il devait être dit")
    a.add_argument("transcript", help="transcript.json de hyperframes transcribe, ou transcription en texte brut")
    o = a.parse_args()
    attendu = mots(open(o.texte, encoding="utf-8").read())
    dit = lire_transcript(o.transcript)
    entendus = [m for m, _ in dit]
    ecarts, a_reverifier = comparer(attendu, dit)
    print(f"Attendu {len(attendu)} mots, entendu {len(entendus)} mots.")
    for e in ecarts:
        print("  ÉCART " + e)
    for e in a_reverifier:
        print("  NOMBRE À REVÉRIFIER À L'OREILLE " + e)
    if not ecarts and not a_reverifier:
        print("Aucun écart.")
    sys.exit(1 if ecarts or a_reverifier else 0)


if __name__ == "__main__":
    main()
