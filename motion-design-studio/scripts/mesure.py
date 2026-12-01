"""Mesures d'une vidéo avant de la montrer (voir references/qualite.md).

Usage : python mesure.py <video.mp4> [--fin 3.5] [--coupes 12.3,40.1] [--muet] [--json sortie.json]
  (sous Windows : py mesure.py ...)
Sortie : rapport texte + verdict OK, À AMÉLIORER ou BLOQUANT, et la liste « à améliorer en priorité ».
  Rythme (tenues figées) et occupation du cadre : conseils (À AMÉLIORER), la vidéo se montre quand même.
  Sauts d'image, et son hors norme quand la vidéo a une piste audio : BLOQUANT (erreur technique).
  Code de sortie : 0 si OK ou À AMÉLIORER, 1 seulement si BLOQUANT (ou erreur d'utilisation).
Besoins : Python 3.7+, numpy, ffmpeg et ffprobe (PATH, ou variables FFMPEG / FFPROBE).
"""
import argparse, json, os, re, shutil, subprocess, sys
import numpy as np

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass

FPS, COTE_LONG = 10, 320   # image réduite : côté long 320 px, proportions gardées (16:9, 9:16, carré...)
SEUIL_FIGE = 0.35          # écart moyen entre images (0-255) sous lequel l'image est figée
MAX_TENUE, MAX_FIGE_PART = 1.5, 0.08
OCC_MED, OCC_MIN, OCC_MIN_DUREE = 0.40, 0.22, 1.0
LUFS_MIN, LUFS_MAX, PIC_MAX = -16.0, -14.0, -1.0   # mêmes seuils que references/qualite.md


def outil(nom):
    p = os.environ.get(nom.upper()) or shutil.which(nom)
    if not p:
        sys.exit(f"{nom} introuvable : l'ajouter au PATH ou définir la variable {nom.upper()}")
    return p


def taille_reduite(video):
    """(largeur, hauteur) de travail : côté long 320, proportions de la vidéo, multiples de 10 (cases de 10 px)."""
    r = subprocess.run([outil('ffprobe'), '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height:stream_side_data=rotation', '-of', 'json', video], capture_output=True, text=True)
    try:
        flux = json.loads(r.stdout)['streams'][0]
        w, h = int(flux['width']), int(flux['height'])
        if any(abs(int(float(d.get('rotation', 0)))) % 180 == 90 for d in flux.get('side_data_list', [])):
            w, h = h, w
    except (ValueError, KeyError, IndexError):
        sys.exit(f"dimensions illisibles pour {video} (ffprobe)")
    k = COTE_LONG / max(w, h)
    return max(10, round(w * k / 10) * 10), max(10, round(h * k / 10) * 10)


def images(video, w, h):
    cmd = [outil('ffmpeg'), '-v', 'error', '-i', video, '-vf', f'fps={FPS},scale={w}:{h}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    if not raw:
        sys.exit(f"aucune image lue dans {video}")
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3).astype(np.int16)


def sec(x):
    """1.94 -> '1,9 s' (virgule décimale)."""
    return f"{x:.1f}".replace('.', ',') + " s"


def a_une_piste_audio(video):
    r = subprocess.run([outil('ffprobe'), '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0', video],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def occupation(f):
    bord = np.concatenate([f[:6].reshape(-1, 3), f[-6:].reshape(-1, 3), f[:, :6].reshape(-1, 3), f[:, -6:].reshape(-1, 3)])
    fond = np.median(bord, axis=0)
    lignes, colonnes = f.shape[0] // 10, f.shape[1] // 10   # cases de 10 x 10 px
    cases = f.reshape(lignes, 10, colonnes, 10, 3).transpose(0, 2, 1, 3, 4).reshape(lignes, colonnes, -1, 3)
    ecart = np.abs(cases - fond).max(axis=3).mean(axis=2)
    texture = cases.std(axis=2).mean(axis=2)
    return float(((ecart > 14) | (texture > 7)).mean())


def runs(mask):
    out, start = [], None
    for i, m in enumerate(list(mask) + [False]):
        if m and start is None:
            start = i
        if not m and start is not None:
            out.append((start, i)); start = None
    return out


def loudness(video):
    r = subprocess.run([outil('ffmpeg'), '-hide_banner', '-i', video, '-af', 'loudnorm=print_format=summary', '-f', 'null', '-'], capture_output=True, text=True)
    i = re.search(r'Input Integrated:\s*(-?[\d.]+)', r.stderr); tp = re.search(r'Input True Peak:\s*([+-]?[\d.]+)', r.stderr)
    return (float(i.group(1)) if i else None, float(tp.group(1)) if tp else None)


def main():
    a = argparse.ArgumentParser(description="Mesure une vidéo avant de la montrer : tenues figées, occupation du cadre, sauts d'image, volume.")
    a.add_argument('video', help="fichier vidéo à mesurer (MP4)")
    a.add_argument('--fin', type=float, default=3.5,
                   help="secondes de fin exclues des tests de tenue et d'occupation (écran de fin). Mets 0 sur un extrait qui n'est pas la fin du film. Défaut : 3.5")
    a.add_argument('--coupes', default='',
                   help="temps (s) des coupes franches voulues, séparés par des virgules, ex. 12.3,40.1 : un saut d'image à moins de 0,25 s d'une coupe n'est pas compté")
    a.add_argument('--muet', action='store_true',
                   help="vidéo sans son voulue (boucle muette, version sans voix) : le test du son est ignoré")
    a.add_argument('--json', metavar='FICHIER', help="écrit aussi le rapport en JSON dans ce fichier")
    o = a.parse_args()
    if o.fin < 0:
        sys.exit("ERREUR : --fin doit être positif ou nul")
    w, h = taille_reduite(o.video)
    fr = images(o.video, w, h); n = len(fr); dur = n / FPS
    diff = np.r_[99.0, np.abs(fr[1:] - fr[:-1]).mean(axis=(1, 2, 3))]
    fige = diff < SEUIL_FIGE
    fin_i = int(max(0, dur - o.fin) * FPS)
    if fin_i < FPS:
        print(f"ERREUR : --fin {o.fin:g} s laisse {max(0.0, dur - o.fin):.1f} s à analyser sur {dur:.1f} s de vidéo "
              f"(il faut au moins 1 s). Sur un extrait court ou qui n'est pas la fin du film, utilise --fin 0.")
        sys.exit(1)
    tenues = [(s / FPS, (e - s) / FPS) for s, e in runs(fige[:fin_i])]
    pire = max(tenues, key=lambda x: x[1], default=(0, 0))
    part = float(fige[:fin_i].mean()) if fin_i else 0.0
    occ = np.array([occupation(f) for f in fr])
    # occupation par tranche de 3 s (médiane) et creux longs
    tranches = [(i / FPS, float(np.median(occ[i:min(i + 3 * FPS, fin_i)]))) for i in range(0, fin_i, 3 * FPS)]
    creux = [(s / FPS, (e - s) / FPS) for s, e in runs(occ[:fin_i] < OCC_MIN) if (e - s) / FPS >= OCC_MIN_DUREE]
    coupes = [float(x) for x in o.coupes.split(',') if x.strip()]
    sauts = [i / FPS for i in range(1, n - 1) if diff[i] > 8 and diff[i] > 3 * max(diff[i - 1], diff[i + 1]) and not any(abs(i / FPS - c) < .25 for c in coupes)]
    occ_min = min((m for _, m in tranches), default=0)
    # (ok, message, bloquant, écart relatif au seuil pour classer, conseil)
    tests = {
        'tenue_max': (pire[1] <= MAX_TENUE, f"plus longue tenue figée {sec(pire[1])}, à partir de {sec(pire[0])} (seuil {sec(MAX_TENUE)})",
                      False, pire[1] / MAX_TENUE, f"faire vivre la tenue de {sec(pire[0])} : poussée de caméra avec dérive (references/qualite.md, « Mouvement continu »)"),
        'fige_total': (part <= MAX_FIGE_PART, f"temps figé total {part * 100:.1f} %".replace('.', ',') + f" (seuil {MAX_FIGE_PART * 100:.0f} %)",
                       False, part / MAX_FIGE_PART, "accélérer les poussées (dérive de 20 à 30 px/s) sur les tenues listées plus bas"),
        'occupation': (all(m >= OCC_MED for _, m in tranches), f"occupation médiane par tranche de 3 s : min {occ_min * 100:.0f} % (seuil {OCC_MED * 100:.0f} %)",
                       False, OCC_MED / max(occ_min, 0.01), "grossir le sujet ou poser la scène sur un panneau teinté dans les tranches peu remplies"),
        'creux': (not creux, f"{len(creux)} creux sous {OCC_MIN * 100:.0f} % de plus de {sec(OCC_MIN_DUREE)}",
                  False, 1 + len(creux), "remplir les creux listés plus bas (le sujet reste à l'écran)"),
        'sauts': (not sauts, f"{len(sauts)} saut(s) d'image" + (f" (hors {len(coupes)} coupe(s) voulue(s))" if coupes else ""),
                  True, 99, "corriger chaque saut (élément qui apparaît d'un coup) ou déclarer la coupe voulue avec --coupes"),
    }
    print(f"Vidéo : {o.video} ({sec(dur)}, analysée en {w} x {h})")
    if o.muet or not a_une_piste_audio(o.video):
        print(f"  (test du son ignoré : {'option --muet' if o.muet else 'aucune piste audio'})")
    else:
        lufs, tp = loudness(o.video)
        tests['son'] = (lufs is not None and LUFS_MIN <= lufs <= LUFS_MAX and tp is not None and tp <= PIC_MAX,
                        f"son {lufs} LUFS (seuil {LUFS_MIN:g} à {LUFS_MAX:g}), pic vrai {tp} dBTP (seuil {PIC_MAX:g})",
                        True, 99, "passer la vidéo par scripts/assembler.py --audio voix.wav (il règle le volume)")
    def etat(t):
        return 'OK' if t[0] else ('BLOQUANT' if t[2] else 'À AMÉLIORER')
    for k, t in tests.items():
        print(f"  [{etat(t)}] {t[1]}")
    longues = sorted(tenues, key=lambda x: -x[1])[:8]
    print("  Tenues figées les plus longues : " + (" ; ".join(f"{sec(d)}, à partir de {sec(s)}" for s, d in longues if d > .8) or "aucune de plus de 0,8 s"))
    print("  Tranches peu remplies : " + (" ; ".join(f"de {s:.0f} à {min(s + 3, fin_i / FPS):.0f} s ({m * 100:.0f} %)" for s, m in tranches if m < OCC_MED) or "aucune"))
    if creux: print("  Creux : " + " ; ".join(f"{sec(d)}, à partir de {sec(s)}" for s, d in creux))
    if sauts: print("  Sauts : " + " ; ".join(sec(t) for t in sauts[:20]))
    rates = sorted([(k, t) for k, t in tests.items() if not t[0]], key=lambda kt: (-kt[1][2], -kt[1][3]))
    if rates:
        print("  À améliorer en priorité :")
        for i, (k, t) in enumerate(rates, 1):
            print(f"    {i}. {'[BLOQUANT] ' if t[2] else ''}{t[4]}")
    bloque = any(not t[0] and t[2] for t in tests.values())
    verdict = 'BLOQUANT' if bloque else ('OK' if not rates else 'À AMÉLIORER')
    print("VERDICT :", verdict + ("" if verdict != 'À AMÉLIORER' else " (la vidéo peut se montrer, avec cette liste)"))
    if o.json:
        rapport = {'video': o.video, 'duree': dur, 'verdict': verdict,
                   'tests': {k: {'ok': bool(v[0]), 'etat': etat(v), 'detail': v[1], 'conseil': v[4]} for k, v in tests.items()},
                   'a_ameliorer': [v[4] for k, v in rates],
                   'taille_analyse': [w, h],
                   'tenues': [{'debut': s, 'duree': d} for s, d in longues],
                   'tranches': [{'debut': s, 'occupation': m} for s, m in tranches],
                   'creux': [{'debut': s, 'duree': d} for s, d in creux], 'sauts': sauts}
        with open(o.json, 'w', encoding='utf-8') as f:
            json.dump(rapport, f, ensure_ascii=False, indent=1)
    sys.exit(1 if bloque else 0)


if __name__ == '__main__':
    main()
