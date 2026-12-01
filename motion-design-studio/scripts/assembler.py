"""Pose un mix audio sur une vidéo rendue, sans perdre ni ajouter d'image.

Usage : python assembler.py <video.mp4> <sortie.mp4> [--audio mix.wav] [--lufs -15] [--pic -1.5]
  (sous Windows : py assembler.py ...)
- Avec --audio : volume réglé par loudnorm en deux passes (mesure, puis correction linéaire),
  suivi d'un limiteur (alimiter) qui tient le pic sous --pic, puis piste audio complétée par du silence ou coupée pour durer exactement comme la vidéo
  (pas de -shortest, qui peut couper la dernière image), vidéo copiée sans réencodage.
- Sans --audio : copie de la vidéo sans piste audio (version muette).
Vérifie ensuite que la sortie a le même nombre d'images que l'entrée, que l'audio a la même durée,
que le volume intégré est entre -16 et -14 LUFS et que le pic vrai ne dépasse pas -1 dBTP (sinon BLOQUANT : erreur technique, à corriger avant de livrer).
Code de sortie 0 si tout est conforme, 1 sinon. Besoins : ffmpeg et ffprobe (PATH, ou variables FFMPEG / FFPROBE).
"""
import argparse, json, os, re, shutil, subprocess, sys

LUFS_MIN, LUFS_MAX, PIC_MAX = -16.0, -14.0, -1.0   # mêmes seuils que references/qualite.md et mesure.py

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


def sonde(fichier, flux, champ):
    r = subprocess.run([outil('ffprobe'), '-v', 'error', '-select_streams', flux, '-count_packets',
                        '-show_entries', f'stream={champ}', '-of', 'csv=p=0', fichier], capture_output=True, text=True)
    return r.stdout.strip().split('\n')[0].strip().rstrip(',')


def nb_images(fichier):
    v = sonde(fichier, 'v:0', 'nb_read_packets')
    return int(v) if v.isdigit() else -1


def duree_flux(fichier, flux):
    try:
        return float(sonde(fichier, flux, 'duration'))
    except ValueError:
        return -1.0


def main():
    a = argparse.ArgumentParser(description="Pose un mix audio normalisé sur une vidéo rendue et vérifie le nombre d'images.")
    a.add_argument('video', help="vidéo rendue (son ignoré)")
    a.add_argument('sortie', help="MP4 à écrire")
    a.add_argument('--audio', help="mix audio (WAV conseillé) ; sans cette option, la sortie est muette")
    a.add_argument('--lufs', type=float, default=-15.0, help="volume intégré visé en LUFS (défaut : -15, au milieu de -16 à -14)")
    a.add_argument('--pic', type=float, default=-1.5, help="pic vrai maximal en dBTP (défaut : -1.5, marge sous -1)")
    o = a.parse_args()
    ff = outil('ffmpeg')
    n_in = nb_images(o.video)
    d_v = duree_flux(o.video, 'v:0')
    if n_in <= 0 or d_v <= 0:
        sys.exit(f"vidéo illisible : {o.video}")

    if not o.audio:
        subprocess.run([ff, '-v', 'error', '-y', '-i', o.video, '-map', '0:v:0', '-c:v', 'copy', '-an',
                        '-movflags', '+faststart', o.sortie], check=True)
    else:
        # passe 1 : mesure
        r = subprocess.run([ff, '-hide_banner', '-i', o.audio, '-af',
                            f'loudnorm=I={o.lufs}:TP={o.pic}:LRA=11:print_format=json', '-f', 'null', '-'],
                           capture_output=True, text=True)
        m = re.search(r'\{[^{}]*"input_i"[^{}]*\}', r.stderr)
        if not m:
            sys.exit("mesure loudnorm impossible : " + r.stderr[-400:])
        mes = json.loads(m.group(0))
        # passe 2 : correction linéaire, puis durée calée sur la vidéo
        filtre = (f"loudnorm=I={o.lufs}:TP={o.pic}:LRA=11:measured_I={mes['input_i']}:measured_TP={mes['input_tp']}:"
                  f"measured_LRA={mes['input_lra']}:measured_thresh={mes['input_thresh']}:offset={mes['target_offset']}:linear=true,"
                  f"aresample=192000,alimiter=limit={10 ** (o.pic / 20):.4f}:level=disabled:attack=1:release=50,"
                  f"aresample=48000,apad,atrim=0:{d_v:.6f}")
        # alimiter travaille sur les échantillons : suréchantillonné à 192 kHz, il tient aussi le pic vrai
        # (entre les échantillons) ; loudnorm seul peut laisser passer un pic au-dessus de --pic.
        subprocess.run([ff, '-v', 'error', '-y', '-i', o.video, '-i', o.audio, '-map', '0:v:0', '-map', '1:a:0',
                        '-c:v', 'copy', '-af', filtre, '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', o.sortie], check=True)

    n_out = nb_images(o.sortie)
    ok = n_out == n_in
    print(f"Images : entrée {n_in}, sortie {n_out} {'OK' if ok else 'ÉCART'}")
    if o.audio:
        d_a = duree_flux(o.sortie, 'a:0')
        ok_a = abs(d_a - d_v) <= 0.05
        ok = ok and ok_a
        print(f"Durées : vidéo {d_v:.3f} s, audio {d_a:.3f} s {'OK' if ok_a else 'ÉCART'}")
        r = subprocess.run([ff, '-hide_banner', '-i', o.sortie, '-af', 'loudnorm=print_format=summary', '-f', 'null', '-'],
                           capture_output=True, text=True)
        i = re.search(r'Input Integrated:\s*(-?[\d.]+)', r.stderr); tp = re.search(r'Input True Peak:\s*([+-]?[\d.]+)', r.stderr)
        lufs = float(i.group(1)) if i else None
        pic = float(tp.group(1)) if tp else None
        ok_s = lufs is not None and LUFS_MIN <= lufs <= LUFS_MAX and pic is not None and pic <= PIC_MAX
        ok = ok and ok_s
        print(f"Son de la sortie : {lufs if lufs is not None else '?'} LUFS (seuil {LUFS_MIN:g} à {LUFS_MAX:g}), "
              f"pic vrai {pic if pic is not None else '?'} dBTP (seuil {PIC_MAX:g}) {'OK' if ok_s else 'BLOQUANT'}")
    print("VERDICT :", "OK" if ok else "BLOQUANT", "->", o.sortie)
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
