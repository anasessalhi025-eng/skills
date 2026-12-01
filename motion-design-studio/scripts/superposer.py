"""Compare un épisode à l'épisode précédent d'une série (continuité à l'image près).

Usage : python superposer.py <ancien.mp4> <nouveau.mp4> <sortie.png> --temps 2.5,61 [--temps-nouveau 2.5,64.2]
  (sous Windows : py superposer.py ...)
Pour chaque paire de temps : l'image de l'ancien, celle du nouveau et leur superposition à 50 %,
plus l'écart moyen (0-255), la boîte où les images diffèrent et le décalage global (en pixels de
l'ancien, mesuré par corrélation de phase). Un titre, un récapitulatif ou une fin censés être
identiques doivent montrer un écart quasi nul et un décalage de moins de 5 px.
Si les deux vidéos n'ont pas le même format, le script le signale (ALERTE) et sort en code 1 :
la comparaison est alors faussée, rends le nouvel épisode au format de l'ancien.
Besoins : Python 3.7+, numpy, Pillow, ffmpeg (PATH, ou variable FFMPEG).
"""
import argparse, os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

for _flux in (sys.stdout, sys.stderr):
    try:
        _flux.reconfigure(encoding="utf-8")
    except AttributeError:
        pass


def outil(nom):
    p = os.environ.get(nom.upper()) or shutil.which(nom)
    if not p:
        sys.exit(f"{nom} introuvable : l'ajouter au PATH ou définir la variable {nom.upper()}")
    return p


def image(video, t, dossier, nom):
    f = os.path.join(dossier, nom)
    subprocess.run([outil('ffmpeg'), '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', f])
    if not os.path.exists(f):
        sys.exit(f"aucune image à {t:.2f} s dans {video}")
    with Image.open(f) as im:
        return im.convert('RGB')


def decalage(A, B):
    """Décalage global (dx, dy) en pixels de B par rapport à A, par corrélation de phase sur les niveaux de gris."""
    a = np.asarray(A.convert('L'), np.float64); b = np.asarray(B.convert('L'), np.float64)
    fa, fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    r = fb * np.conj(fa); r /= np.abs(r) + 1e-9
    c = np.abs(np.fft.ifft2(r))
    dy, dx = np.unravel_index(int(c.argmax()), c.shape)
    h, w = c.shape
    return (dx - w if dx > w // 2 else dx), (dy - h if dy > h // 2 else dy)


def main():
    a = argparse.ArgumentParser(description="Superpose des images de deux épisodes pour vérifier la continuité.")
    a.add_argument('ancien', help="vidéo de l'épisode précédent (référence)")
    a.add_argument('nouveau', help="vidéo de l'épisode en cours")
    a.add_argument('sortie', help="planche PNG à écrire")
    a.add_argument('--temps', required=True, help="temps (s) dans l'ancien, séparés par des virgules, ex. 2.5,61")
    a.add_argument('--temps-nouveau', help="temps correspondants dans le nouveau (défaut : les mêmes que --temps)")
    a.add_argument('--largeur', type=int, default=640, help="largeur d'une vignette dans la planche (défaut : 640)")
    a.add_argument('--seuil', type=float, default=24, help="écart d'un pixel (0-255) à partir duquel il compte comme différent (défaut : 24)")
    o = a.parse_args()
    ta = [float(x) for x in o.temps.split(',') if x.strip()]
    tn = [float(x) for x in o.temps_nouveau.split(',') if x.strip()] if o.temps_nouveau else ta
    if len(ta) != len(tn):
        sys.exit("--temps et --temps-nouveau doivent avoir le même nombre de valeurs")
    lignes, alerte = [], False
    with tempfile.TemporaryDirectory() as d:
        for k, (x, y) in enumerate(zip(ta, tn)):
            A = image(o.ancien, x, d, f'a{k}.png'); B = image(o.nouveau, y, d, f'b{k}.png')
            if B.size != A.size:
                alerte = True
                print(f"ALERTE : formats différents (ancien {A.size[0]}x{A.size[1]}, nouveau {B.size[0]}x{B.size[1]}) : "
                      "le nouveau est redimensionné pour la planche, mais l'écart et le décalage ne valent rien tant que "
                      "le format n'est pas le même.")
                B = B.resize(A.size)
            ecart_px = np.abs(np.asarray(A, np.int16) - np.asarray(B, np.int16)).max(axis=2)
            moyen = float(ecart_px.mean())
            ys, xs = np.nonzero(ecart_px > o.seuil)
            boite = f"x {xs.min()}-{xs.max()}, y {ys.min()}-{ys.max()}" if len(xs) else "aucune"
            part = 100.0 * len(xs) / ecart_px.size
            dx, dy = decalage(A, B)
            print(f"ancien {x:.2f} s / nouveau {y:.2f} s : écart moyen {moyen:.2f}, pixels différents {part:.2f} %, "
                  f"zone {boite}, décalage global {dx:+d} px en x, {dy:+d} px en y")
            h = round(A.size[1] * o.largeur / A.size[0])
            trio = [im.resize((o.largeur, h)) for im in (A, B, Image.blend(A, B, 0.5))]
            lignes.append((f"{x:.2f} s / {y:.2f} s  écart {moyen:.2f}", trio))
    w, h = lignes[0][1][0].size
    sh = Image.new('RGB', (w * 3, (h + 22) * len(lignes)), 'white'); dr = ImageDraw.Draw(sh)
    for i, (titre, trio) in enumerate(lignes):
        y = i * (h + 22)
        for j, (im, nom) in enumerate(zip(trio, ('ancien', 'nouveau', 'superposition 50 %'))):
            sh.paste(im, (j * w, y + 22)); dr.text((j * w + 6, y + 4), f"{nom}  {titre}", fill=(40, 40, 40))
    sh.save(o.sortie); print(o.sortie)
    sys.exit(1 if alerte else 0)


if __name__ == '__main__':
    main()
