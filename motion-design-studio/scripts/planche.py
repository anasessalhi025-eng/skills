"""Planches contact d'une vidéo pour les critiques.

Usage :
  python planche.py <video.mp4> <sortie.png> --pas 0.25 [--debut 0 --fin 30] [--largeur 480] [--colonnes 6]
  python planche.py <video.mp4> <sortie.png> --autour 12.3,40.1 [--fenetre 0.3]
  (sous Windows : py planche.py ...)
--pas donne une image toutes les N secondes (0.25 = 4 images par seconde).
--autour donne une image toutes les 0,1 s (3 images à 30 i/s) dans une fenêtre de +/- --fenetre secondes
autour de chaque temps : de quoi juger une transition. Les temps sont bornés à la durée de la vidéo.
Chaque vignette porte son temps. Besoins : Python 3.7+, Pillow, ffmpeg et ffprobe (PATH, ou variables FFMPEG / FFPROBE).
"""
import argparse, os, shutil, subprocess, sys, tempfile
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


def duree(video):
    r = subprocess.run([outil('ffprobe'), '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', video],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def image(video, t, w, dossier):
    f = os.path.join(dossier, f'{t:09.3f}.png')
    subprocess.run([outil('ffmpeg'), '-v', 'error', '-y', '-ss', f'{t:.3f}', '-i', video, '-frames:v', '1', '-vf', f'scale={w}:-2', f])
    return f if os.path.exists(f) and os.path.getsize(f) > 0 else None


def main():
    a = argparse.ArgumentParser(description="Assemble des images d'une vidéo en une planche contact datée.")
    a.add_argument('video', help="fichier vidéo source")
    a.add_argument('sortie', help="image PNG à écrire")
    a.add_argument('--pas', type=float, default=1.0, help="écart entre deux images, en secondes (défaut : 1.0)")
    a.add_argument('--debut', type=float, default=0, help="premier temps, en secondes (défaut : 0)")
    a.add_argument('--fin', type=float, help="dernier temps, en secondes (défaut : durée de la vidéo)")
    a.add_argument('--autour', default='', help="temps (s) à examiner de près, séparés par des virgules, ex. 12.3,40.1 (remplace --pas)")
    a.add_argument('--fenetre', type=float, default=.3, help="demi-largeur de la fenêtre autour de chaque temps de --autour, en secondes (défaut : 0.3)")
    a.add_argument('--largeur', type=int, default=480, help="largeur d'une vignette en pixels (défaut : 480 ; 360 pour juger la lecture sur téléphone)")
    a.add_argument('--colonnes', type=int, default=6, help="nombre de vignettes par ligne (défaut : 6)")
    o = a.parse_args()
    if o.pas <= 0:
        sys.exit("--pas doit être positif")
    d_video = duree(o.video)
    if d_video <= 0:
        sys.exit(f"durée illisible pour {o.video} (ffprobe ne renvoie rien) : vérifie le fichier et ffprobe")
    limite = max(0.0, d_video - 0.05)   # dernière image lisible sans tomber après la fin
    if o.autour:
        try:
            centres = [float(x) for x in o.autour.split(',') if x.strip()]   # virgule finale tolérée
        except ValueError:
            sys.exit(f"--autour illisible : « {o.autour} » (attendu : des temps en secondes séparés par des virgules)")
        if not centres:
            sys.exit("--autour ne contient aucun temps")
        # fenêtre symétrique, pas de 3 images (0,1 s) à partir de l'instant demandé, qui est toujours inclus
        m = int(round(o.fenetre * 30)) // 3
        ts = sorted({round(min(max(c + 3 * j / 30, 0), limite), 3) for c in centres for j in range(-m, m + 1)})
    else:
        fin = min(o.fin if o.fin is not None else d_video, d_video)
        ts, t = [], o.debut
        while t < fin:
            ts.append(round(min(t, limite), 3)); t += o.pas
        ts = sorted(set(ts))
    with tempfile.TemporaryDirectory() as d:
        ims, manquees = [], []
        for t in ts:
            f = image(o.video, t, o.largeur, d)
            if f:
                with Image.open(f) as im:
                    ims.append((t, im.convert('RGB')))
            else:
                manquees.append(t)
    if manquees:
        print(f"{len(manquees)} image(s) introuvable(s), ignorée(s) : " + ", ".join(f"{t:.2f} s" for t in manquees[:10]))
    if not ims:
        sys.exit("aucune image extraite")
    w, h = ims[0][1].size; c = max(1, o.colonnes); r = (len(ims) + c - 1) // c
    sh = Image.new('RGB', (w * c, (h + 22) * r), 'white'); dr = ImageDraw.Draw(sh)
    for i, (t, im) in enumerate(ims):
        x, y = (i % c) * w, (i // c) * (h + 22)
        sh.paste(im, (x, y + 22)); dr.text((x + 6, y + 4), f'{t:.2f} s', fill=(40, 40, 40))
    sh.save(o.sortie); print(o.sortie, len(ims), 'images')


if __name__ == '__main__':
    main()
