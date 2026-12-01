# Rendu, son et livrables

## Avant tout rendu
- `npx hyperframes lint` : aucune erreur.
- `npx hyperframes check --at-transitions` : aucun chevauchement, aucun texte coupé ou hors cadre, aussi aux instants de transition.
- Images fixes de contrôle : `npx hyperframes snapshot --at 1.2,5.8,...` (une image au temps exact).

## Pilote puis brouillon (rapides)
- Pilote : `npx hyperframes render -q draft -f 30 --end 30 -o pilote.mp4`. On le montre à l'humain ; le film complet attend son accord.
- Brouillon du film : `npx hyperframes render -q draft -f 30 -o brouillon.mp4`. Pour les planches des critiques, réduire à 960 px de large en gardant les proportions : `ffmpeg -i brouillon.mp4 -vf scale=960:-2 -an brouillon_960.mp4` (960 × 540 pour un film 16:9). En vertical (9:16), réduire la hauteur à la place : `scale=-2:960` (540 × 960). `-2` calcule l'autre côté et le garde pair, ce qu'exige l'encodeur. Les mesures se font sur le brouillon ; les critiques aussi.

## Rendu final
- `npx hyperframes render -q high -f 60 -o rendu.mp4` (ou la cadence demandée), en arrière-plan si le film est long.
- Regarde ensuite 12 à 18 images de la vidéo finale et retranscris la fin et les passages chiffrés.

## Son : deux passes et aucune image perdue
`python <skill>/scripts/assembler.py rendu.mp4 final_avec_voix.mp4 --audio mix_voix.wav`
- Volume réglé par loudnorm en **deux passes** (mesure, puis correction linéaire) vers −15 LUFS, pic vrai −1,5 dBTP : une seule passe pompe et rate la cible.
- La piste audio est complétée ou coupée pour durer exactement comme la vidéo. **Pas de `-shortest`** : il coupe la vidéo à la fin du son et fait perdre des images.
- Après loudnorm, un limiteur (`alimiter`, suréchantillonné) tient le pic sous −1,5 dBTP : loudnorm seul peut laisser passer des crêtes au-dessus de 0 dBTP.
- Le script compare le nombre d'images avant et après, la durée du son à celle de la vidéo, puis mesure la sortie. REFUS au moindre écart, si le volume sort de −16 à −14 LUFS ou si le pic vrai dépasse −1 dBTP.
- Puis `python <skill>/scripts/mesure.py final_avec_voix.mp4 --fin 3 --coupes ...`.

## Livrables
- Version **avec voix** et version **sans voix** (musique et bruitages seuls : `--audio mix_sans_voix.wav` ; boucle muette : sans `--audio`, puis `mesure.py --muet`).
- Sous-titres `.srt` : mêmes phrases que la voix, chiffres exacts, aucun tiret long. Point de départ : `npx hyperframes transcribe voix.wav --model small --language fr --to srt -o sous-titres.srt`, puis relecture contre le texte (la transcription n'est pas la référence, le texte l'est).
- Le tableau de plans, les mesures, le journal des critiques et la liste de ce qui reste imparfait.

## Série : continuité avec l'épisode précédent
Tout ce qui ne change pas d'un épisode à l'autre (titre, ouverture, récapitulatif, fin) doit être identique à l'image près.
- Avant de construire : extrais les images clés de l'épisode précédent et sers-t'en de gabarit.
- Avant de livrer : `python <skill>/scripts/superposer.py episode_precedent.mp4 episode.mp4 continuite.png --temps 2,58 --temps-nouveau 2,61`. Il pose les deux images côte à côte et superposées à 50 %, et donne l'écart moyen (0-255), la zone qui diffère et le décalage global en pixels. Une fin « qui ressemble » ne suffit pas : corrige jusqu'à un écart moyen quasi nul et un décalage global de moins de 5 px. Le décalage global ne voit qu'un glissement de toute l'image : un seul bloc décalé se lit dans la zone qui diffère et sur la superposition. Si le script affiche ALERTE (formats différents), rends d'abord le nouvel épisode au format de l'ancien.
- Les phrases identiques d'un épisode à l'autre sont reprises mot pour mot.
