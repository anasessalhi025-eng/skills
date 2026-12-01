"""Assemble les blocs de voix contrôlés (bloc_01.wav, bloc_02.wav...) en une seule piste voix.wav.

Usage : python assembler_voix.py <bloc_01.wav> <bloc_02.wav> ... [-o voix.wav] [--silence 0.6] [--silences 0.5,0.8]
        python assembler_voix.py <dossier-des-blocs> [-o voix.wav]       (prend les bloc_*.wav du dossier, dans l'ordre)
  (sous Windows : py assembler_voix.py ...)
Pour chaque bloc, dans l'ordre :
  1. silences du début et de la fin retirés (seuil --seuil dB), puis --marge s de silence gardées de chaque côté ;
     --sans-rognage garde le bloc tel quel ;
  2. niveau égalisé : volume intégré mesuré (loudnorm), puis gain linéaire vers --niveau LUFS, sans compresser la voix ;
     un bloc dont le pic dépasserait -1 dBTP après gain est baissé d'autant (le dire dans le JSON) ;
  3. mis bout à bout avec un silence entre deux blocs : --silence (même écart partout) ou --silences (un écart par
     jointure, autant de valeurs que de blocs moins un).
Écrit : voix.wav (mono, 48 kHz, 16 bits) et voix_blocs.json (ou --json) : début, fin, durée et gain de chaque bloc,
en secondes dans voix.wav. Ces débuts servent à caler les plans ; refais la transcription complète de voix.wav ensuite
(dernier contrôle, et temps des mots).
Le volume final de la vidéo (-16 à -14 LUFS) se règle plus tard, au mixage, par assembler.py : ici on égalise
seulement les blocs entre eux.
Code de sortie 0 si voix.wav est écrit, 2 en cas d'erreur. Besoins : Python 3.7+, ffmpeg (PATH ou variable FFMPEG).
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, wave

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

TAUX = 48000
PIC_MAX = -1.0


def erreur(msg):
    print("ERREUR : " + msg, file=sys.stderr)
    sys.exit(2)


def outil(nom):
    p = os.environ.get(nom.upper()) or shutil.which(nom)
    if not p:
        erreur(f"{nom} introuvable : l'ajouter au PATH ou définir la variable {nom.upper()}")
    return p


def filtre_rognage(seuil, marge):
    """Retire le silence du début, puis (en retournant le son) celui de la fin ; ajoute ensuite la marge."""
    rogne = f"silenceremove=start_periods=1:start_threshold={seuil}dB:start_silence={marge}"
    return f"{rogne},areverse,{rogne},areverse"


def pcm(fichier, filtres):
    """Décode en PCM mono 48 kHz 16 bits, filtres appliqués. Renvoie des octets."""
    cmd = [outil("ffmpeg"), "-v", "error", "-i", fichier, "-af", ",".join(filtres + [f"aresample={TAUX}"]) if filtres
           else f"aresample={TAUX}", "-ac", "1", "-f", "s16le", "-acodec", "pcm_s16le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        erreur(f"{fichier} illisible par ffmpeg : {r.stderr.decode('utf-8', 'replace').strip()[:300]}")
    return r.stdout


def mesure(octets):
    """Volume intégré (LUFS) et pic vrai (dBTP) d'un PCM mono 48 kHz 16 bits."""
    cmd = [outil("ffmpeg"), "-hide_banner", "-f", "s16le", "-ar", str(TAUX), "-ac", "1", "-i", "-",
           "-af", "loudnorm=print_format=json", "-f", "null", "-"]
    r = subprocess.run(cmd, input=octets, capture_output=True)
    texte = r.stderr.decode("utf-8", "replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", texte, re.S)
    if not m:
        return None, None
    d = json.loads(m.group(0))
    try:
        return float(d["input_i"]), float(d["input_tp"])
    except (KeyError, ValueError):
        return None, None


def main():
    a = argparse.ArgumentParser(description="Assemble les blocs de voix en voix.wav, niveau égalisé, silences réglables.")
    a.add_argument("blocs", nargs="+", help="fichiers WAV dans l'ordre, ou un dossier qui contient des bloc_*.wav")
    a.add_argument("-o", "--sortie", default="voix.wav", help="fichier écrit (défaut : voix.wav)")
    a.add_argument("--json", help="fichier des débuts de bloc (défaut : <sortie>_blocs.json, ex. voix_blocs.json)")
    a.add_argument("--silence", type=float, default=0.6, help="silence entre deux blocs, en s (défaut : 0.6)")
    a.add_argument("--silences", help="un silence par jointure, séparés par des virgules, ex. 0.5,0.8,0.6")
    a.add_argument("--debut", type=float, default=0.0, help="silence avant le premier bloc, en s (défaut : 0)")
    a.add_argument("--fin", type=float, default=0.0, help="silence après le dernier bloc, en s (défaut : 0)")
    a.add_argument("--niveau", type=float, default=-18.0,
                   help="volume intégré visé pour chaque bloc, en LUFS (défaut : -18, marge pour le mixage)")
    a.add_argument("--seuil", type=float, default=-45.0, help="sous ce niveau (dB), c'est du silence (défaut : -45)")
    a.add_argument("--marge", type=float, default=0.1, help="silence gardé avant et après chaque bloc, en s (défaut : 0.1)")
    a.add_argument("--sans-rognage", action="store_true", help="ne retire pas les silences des blocs")
    o = a.parse_args()

    fichiers = []
    for x in o.blocs:
        if os.path.isdir(x):
            trouves = sorted(glob.glob(os.path.join(x, "bloc_*.wav")))
            if not trouves:
                erreur(f"aucun bloc_*.wav dans {x}")
            fichiers += trouves
        elif os.path.isfile(x):
            fichiers.append(x)
        else:
            erreur(f"{x} introuvable")
    if os.path.abspath(o.sortie) in [os.path.abspath(f) for f in fichiers]:
        erreur("la sortie ne peut pas être un des blocs")
    if o.silences:
        try:
            ecarts = [float(v) for v in o.silences.split(",") if v.strip()]
        except ValueError:
            erreur("--silences attend des nombres séparés par des virgules, ex. 0.5,0.8")
        if len(ecarts) != len(fichiers) - 1:
            erreur(f"--silences donne {len(ecarts)} valeur(s) pour {len(fichiers) - 1} jointure(s)")
    else:
        ecarts = [o.silence] * (len(fichiers) - 1)
    if min(ecarts + [o.debut, o.fin, o.marge]) < 0:
        erreur("les silences et la marge doivent être positifs ou nuls")

    filtres = [] if o.sans_rognage else [filtre_rognage(o.seuil, o.marge)]
    morceaux, infos = [], []
    for i, f in enumerate(fichiers):
        brut = pcm(f, filtres)
        if len(brut) < TAUX * 2 * 0.2:
            erreur(f"{f} : moins de 0,2 s de son après rognage (bloc vide ou --seuil trop haut)")
        lufs, pic = mesure(brut)
        gain = 0.0 if lufs is None or lufs < -70 else o.niveau - lufs
        note = ""
        if pic is not None and pic + gain > PIC_MAX:
            note = f"gain réduit de {pic + gain - PIC_MAX:.1f} dB pour garder le pic sous {PIC_MAX:g} dBTP"
            gain = PIC_MAX - pic
        if lufs is None:
            note = "volume non mesuré : bloc laissé tel quel"
        if gain:
            brut = pcm(f, filtres + [f"volume={gain:.2f}dB"])
        morceaux.append(brut)
        infos.append({"fichier": os.path.basename(f), "volume_mesure_lufs": lufs, "gain_db": round(gain, 2),
                      **({"note": note} if note else {})})

    silence = lambda s: b"\x00\x00" * int(round(s * TAUX))
    sortie, t = bytearray(silence(o.debut)), o.debut
    for i, (m, info) in enumerate(zip(morceaux, infos)):
        duree = len(m) / 2 / TAUX
        info.update({"bloc": i + 1, "debut": round(t, 3), "fin": round(t + duree, 3), "duree": round(duree, 3)})
        sortie += m
        t += duree
        if i < len(ecarts):
            sortie += silence(ecarts[i])
            t += ecarts[i]
    sortie += silence(o.fin)
    t += o.fin

    os.makedirs(os.path.dirname(os.path.abspath(o.sortie)), exist_ok=True)
    with wave.open(o.sortie, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(TAUX)
        w.writeframes(bytes(sortie))
    chemin_json = o.json or os.path.splitext(o.sortie)[0] + "_blocs.json"
    rapport = {"sortie": os.path.basename(o.sortie), "duree": round(t, 3), "taux": TAUX, "niveau_vise_lufs": o.niveau,
               "silences": ecarts, "rognage": not o.sans_rognage, "blocs": infos}
    with open(chemin_json, "w", encoding="utf-8") as f:
        json.dump(rapport, f, ensure_ascii=False, indent=1)

    print(f"{o.sortie} écrit : {len(fichiers)} bloc(s), {t:.2f} s ; débuts dans {chemin_json}")
    for b in infos:
        print(f"  bloc {b['bloc']:>2} {b['fichier']} : de {b['debut']:.2f} à {b['fin']:.2f} s, gain {b['gain_db']:+.1f} dB"
              + (f" ({b['note']})" if b.get("note") else ""))
    print("Ensuite : transcription complète de " + os.path.basename(o.sortie) + " (calage et dernier contrôle).")


if __name__ == "__main__":
    main()
