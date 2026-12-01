# Gabarit de départ HyperFrames

Un projet HyperFrames neutre, prêt à copier, qui passe `lint`, `check` et `scripts/mesure.py` tel quel. Le but : avoir vite une première vidéo qui tourne, puis l'améliorer. Il contient une pub d'exemple de 15 s en 9:16 pour une marque fictive (« Exemple », monapp.exemple) et les briques pour construire une pub, une démo fidèle, une formation ou une explicative. Écran d'app, chiffre, logo et transcription sont FICTIFS : tu les remplaces tous.

```
gabarit/
  index.html              racine : format, hôtes des scènes (rien d'autre)
  compositions/
    monde.html            fond, fenêtre d'app (acteur persistant), caméra, curseur, saisie, encart
    accroche.html         brique 1 : gros texte composé dès la première image
    etapes.html           brique 6 : rail d'étapes 1, 2, 3
    preuve.html           brique 7 : chiffre sourcé (compteur)
    fin.html              brique 8 : logo, phrase, bouton, adresse
    sous-titres.html      brique 9 : sous-titres incrustés calés sur une transcription
  shared/
    charte.css            TA charte (mêmes variables que scripts/charte_depuis_site.py)
    formats.css           mise en page et zones sûres des formats 9x16, 1x1, 16x9
    briques.css           styles des briques (seulement des variables)
    briques.js            mouvements des briques (fonctions qui ajoutent des tweens)
    marque/logo.svg       logo FICTIF
  assets/captures/tableau.png   capture FICTIVE (dessinée dans outils/ecran-fictif.html)
  ZONES-SURES.md          zones sûres chiffrées par format
  package.json            commandes avec HyperFrames 0.10.4 figé
```

HyperFrames : installe une fois la version figée dans le projet (`npm install`, qui lit le `package.json` du gabarit, ou `npm install hyperframes@0.10.4`) ; ensuite `npx hyperframes ...` prend cette version locale, quelle que soit celle en cache. Sans installation, écris toujours `npx --yes hyperframes@0.10.4 ...` (un `npx hyperframes` nu peut prendre une autre version).

## 1. Copier
Copie le dossier entier dans ton projet vidéo, puis travaille dedans :
```
cp -r <skill>/gabarit mon-projet-video     # Windows : Copy-Item -Recurse <skill>\gabarit mon-projet-video
cd mon-projet-video
npm install                                 # installe HyperFrames 0.10.4 (package.json) : ensuite « npx hyperframes » prend cette version
npx --yes hyperframes@0.10.4 lint
npx --yes hyperframes@0.10.4 check
npx --yes hyperframes@0.10.4 preview        # aperçu dans le navigateur
```
Pourquoi copier plutôt que `npx hyperframes init` : `init <dossier> --example blank` donne une page vide ; le gabarit donne la charte branchée, les formats, les zones sûres et les briques. HyperFrames refuse les chemins qui sortent du projet (`../`) : tout ce qu'utilise la vidéo vit dans ce dossier.

## 2. Brancher ta charte et ta marque
- Remplace `shared/charte.css` par celui de `charte_depuis_site.py` (ou écris-le avec les mêmes noms : `--fond`, `--surface`, `--texte`, `--texte-doux`, `--accent`, `--accent-2`, `--accent-texte`, `--sur-accent`, `--police-titres`, `--graisse-titres`, `--police-texte`, `--graisse-texte`, `--rayon`).
- Copie son dossier `marque/` dans `shared/marque/` (logo, `polices/`). Les `@font-face` de `charte.css` pointent vers `marque/polices/`, relatif à `shared/` : ça marche tel quel.
- Change `shared/marque/logo.svg` dans `compositions/fin.html` si ton logo a un autre nom. Logo deviné ([S] dans `charte.md`) : l'humain choisit parmi `marque/candidats/`. Logo clair : prévois un fond sombre ou sa variante sombre. Logo en `currentColor` : une balise `<img>` le dessine en noir ; colle plutôt le SVG dans `fin.html` avec `color: var(--texte)`.
- Boutons en pilule sur le site : `charte.css` porte `--rayon-pilule`, que le bouton de fin utilise ; sinon il prend `--rayon`.
- Police hors des polices fournies par HyperFrames (Inter, Montserrat, Roboto…) : sans fichier dans `marque/polices/`, le lint refuse (`font_family_without_font_face`).
- **Polices : toujours un fichier.** Le rendu vidéo n'utilise que les polices déclarées par un fichier : une police appelée par son nom seul sort en police système, sans erreur (constaté avec HyperFrames 0.10.4). Le gabarit fournit Manrope (licence libre SIL OFL, `assets/fonts/`, déclarée dans `shared/polices.css`). Pour la police de ta marque, mets ses fichiers .woff2 (sous-ensemble latin) dans `assets/fonts/` et déclare-les dans `shared/polices.css` sur le même modèle ; `charte_depuis_site.py` les récupère dans `marque/` quand le site les sert. Contrôle la police sur une image extraite du rendu (`ffmpeg -ss 13 -i pilote.mp4 -frames:v 1 image.png`), pas seulement sur un snapshot.
- Aucune couleur en dur dans les scènes. Les teintes (panneau, ombres, trame) sont tirées de la charte avec `color-mix()`. Seule exception : la couleur du texte tapé DANS ton application (`#monde-saisie`), relevée sur ta capture.

Testé avec deux chartes opposées (blanche à accent bleu et police Manrope ; sombre à accent orange, Playfair Display et Space Mono) : rien ne casse.

## 3. Remplacer les captures
- Mets tes captures dans `assets/captures/` (méthode : `<skill>/references/prompt-captures.md`, ou `captures.md` pour le script). Rapport 16:10 conseillé ; sinon change `0.625` dans `cadrer()` de `shared/briques.js` et `aspect-ratio` de `.camera` dans `briques.css`.
- Dans `compositions/monde.html`, change `src` puis les repères en % de l'image : contours (`#monde-contour-*`), points du curseur, position de la saisie, point de l'encart. Ouvre la capture dans un éditeur d'images : x / largeur × 100, y / hauteur × 100.
- Libellés de la voix et des encarts identiques à l'écran.

## 4. Ajouter ou changer des plans
- Un plan de texte = un fichier dans `compositions/` + un hôte dans `index.html` (mêmes `id`, `data-composition-id` et clé de `window.__timelines`). Copie `accroche.html` ou `preuve.html` comme modèle.
- Ce qui se passe SUR l'écran de l'app (caméra, clic, saisie, encart) va dans `monde.html`, sur la même fenêtre : c'est elle l'acteur persistant, elle ne disparaît jamais, elle change d'état (accroche, produit, preuve, fin ; décalages `--fen-*` de `formats.css`).
- Briques disponibles dans `shared/briques.js` : `accroche`, `cadrer` (punch-in : zoom 1 ou 1,25 et plus ; option `garder: [x0, y0, x1, y1]` pour qu'un texte ou un champ ne soit jamais coupé au bord de la fenêtre, le zoom baisse s'il le faut), `pointFenetre` (position d'un point de la capture quand la fenêtre a changé d'état), `pousser` (caméra lente sur une tenue : zoom et dérive, vitesses dans `<skill>/references/qualite.md`), `curseur`, `clic`, `contour`, `saisie`, `encart` / `encartSortie` (l'encart se pose hors de la fenêtre, le trait se raccroche seul au bon bord), `etape`, `compteur`, `sousTitres` (avec des bornes de temps).
- Fenêtre d'app : cinq états (accroche, produit, encart, preuve, fin) réglés par les variables `--fen-*` de `formats.css`. Au plan encart, en 9:16 et 1:1, la fenêtre descend et rétrécit pour laisser la place de l'encart sous le rail ; en 16:9, l'encart est dans la colonne de droite.

### Retirer le plan « preuve » (pas de chiffre sourcé)
Pas de source, pas de chiffre : retire le plan, le minutage ne casse pas.
1. Dans `index.html`, supprime l'hôte `<div id="preuve" ...></div>` (tu peux garder `compositions/preuve.html`, il ne sert plus).
2. Dans `compositions/monde.html`, remplace l'état preuve de la fenêtre (ligne `tl.to(fen, { x: v("--fen-preuve-dx") ...}, 10.05)`) par un retour au plan produit : `tl.to(fen, { x: 0, y: 0, scale: 1, duration: 0.7, ease: "power3.inOut" }, 10.05);`. La poussée de caméra de 10 s reste : la tenue vit toujours.
3. Change la phrase de la voix et des sous-titres qui disait le chiffre.
Vérifié sur la pub d'exemple en 9:16 : `lint` et `check --at-transitions` sans erreur ni avertissement, `mesure.py --fin 2` OK (temps figé 3,1 %). Les autres plans gardent leurs temps ; si tu raccourcis la pub, décale `data-start` de `fin` et les bornes des sous-titres.
- Positions : jamais en pixels dans une scène ; ajoute une variable à `formats.css` pour les trois formats.

### Démo fidèle, formation, explicative avec les mêmes briques
- **Démo fidèle (16:9, 30 à 60 s)** : `monde.html` porte tout le parcours. Une capture par écran réel ; changement de page = une deuxième `<img>` dans `.cadrage` qui passe à l'opacité 1 en 0,1 s (coupe quasi instantanée, notée dans `PLANS.md` et passée à `mesure.py --coupes`). `cadrer` sur chaque champ, `curseur` + `contour` + `clic` pour chaque vrai clic, `encart` dans la colonne de droite (`--encart-*` du 16:9).
- **Formation ou tutoriel par chapitre** : comme la démo, avec `etapes.html` présent tout le chapitre (une étape par geste) et un titre de chapitre fait sur le modèle d'`accroche.html`. Pas de `preuve`.
- **Explicative** : écrans recréés en HTML dans `monde.html` à la place de la capture (même `.fenetre`), `preuve` seulement avec un chiffre sourcé, voix de 60 à 100 s.

## 5. Changer de format
Trois choses ensemble dans `index.html` : `data-format` sur `<html>`, `data-width` / `data-height` sur `#root` ET sur chaque hôte de scène, la balise `viewport`. Puis `data-width` / `data-height` sur le `#root` de chaque fichier de `compositions/`.

| Format | data-format | Taille |
|---|---|---|
| 9:16 | `9x16` | 1080 × 1920 |
| 1:1 | `1x1` | 1080 × 1080 |
| 16:9 | `16x9` | 1920 × 1080 |

`check` ne lit que `index.html` : pour livrer plusieurs formats, fais une copie du projet par format (seuls ces attributs changent), ou change-les, rends, et reviens. Les mises en page 1:1 et 16:9 de `formats.css` sont passées par `check` et des images fixes, pas par un rendu mesuré : refais la vérification complète sur ton film.

## 6. Sous-titres
1. `npx hyperframes transcribe voix.wav --language fr -d transcription-voix --json` (un dossier par appel, sinon `transcript.json` est écrasé).
2. Colle le tableau de mots (`[{ "text", "start", "end" }, …]`) dans `TRANSCRIPT` de `compositions/sous-titres.html`. Le lint exige le tableau en clair, pas un `fetch`.
3. Corrige les mots contre le texte de la voix (le texte fait foi). Groupes : 4 mots au plus (dernier argument de `sousTitres`), coupés en fin de phrase et sur les pauses.
4. La bande (`--st-*` de `formats.css`) est dans la zone sûre et sous la fenêtre d'app. Taille : `--st-taille`.
5. Bornes (`BORNES` dans `sous-titres.html`) : aucun sous-titre avant que la fenêtre ait fini de monter (2,95 s) ni pendant l'écran de fin (à partir de 11,85 s, le `data-start` de l'hôte `fin`) : le texte de fin est déjà à l'écran et la fenêtre descend dans la bande. Si tu changes ces temps dans `monde.html` ou `index.html`, change les bornes.

## 7. Poser la voix, vérifier, montrer
Le gabarit n'a pas de piste son : rendu tel quel, le pilote sort muet. **Voie principale : la voix se pose après le rendu** avec `assembler.py`, qui règle aussi le volume aux normes des réseaux (−15 LUFS, pic sous −1 dBTP) sans perdre d'image. Ordre :
```
npx --yes hyperframes@0.10.4 lint
npx --yes hyperframes@0.10.4 check --at-transitions      # zéro erreur ; avertissements à corriger si rapides
npx --yes hyperframes@0.10.4 render -q draft -f 30 -o pilote_muet.mp4
python <skill>/scripts/assembler.py pilote_muet.mp4 pilote.mp4 --audio assets/voix.wav
python <skill>/scripts/mesure.py pilote.mp4 --fin 2        # sur le fichier AVEC le son, sinon le son n'est pas testé
python <skill>/scripts/planche.py pilote.mp4 planche.png --pas 1
```
Pour entendre la voix dans l'aperçu (`preview`, Studio), tu peux aussi l'ajouter dans `index.html`, dans `#root`, après les hôtes de scène (contrat HyperFrames : un `id`, la classe `clip`, `data-start`, `data-track-index`, `data-volume`) :
```html
<audio id="voix" class="clip" src="assets/voix.wav" data-start="0" data-track-index="6" data-volume="1"></audio>
```
Le rendu a alors le son, mais à son volume d'origine (`assembler_voix.py` le laisse vers −18 LUFS, que `mesure.py` déclare BLOQUANT) : passe quand même par `assembler.py`, qui remplace la piste par la voix réglée. Testé avec HyperFrames 0.10.4 : `lint` et `check` sans erreur avec cette balise.

`check` mesure pour toi : zones sûres (`outside_safe_zone`), texte sous 28 px (`text_below_floor`), chevauchements, contrastes, dernière ligne tenue trop peu (`line_unread`). Ne juge pas ces points à l'œil. Il ne voit pas un sous-titre ou un encart posé sur la fenêtre d'app : contrôle simple dans `ZONES-SURES.md`.

`mesure.py` répond OK, À AMÉLIORER ou BLOQUANT. À AMÉLIORER (rythme, occupation) : montre la vidéo avec sa liste « à améliorer en priorité ». BLOQUANT (saut d'image, son hors norme) : corrige d'abord.

## 8. Ce qu'il ne faut pas casser (contrat HyperFrames)
- Une timeline en pause par scène, enregistrée à la fin : `window.__timelines["<id>"] = tl`. Même id pour l'hôte, la racine de la scène et la clé.
- Tout dans `<template>` dans les fichiers de `compositions/` ; la racine de scène se stylise `#root`, en `inset: 0`.
- `fromTo` plutôt que `from` ; seulement transforms et opacité (jamais `left`, `top`, `width`, `height` animés) ; aucune propriété CSS `transform` sur un élément que GSAP anime.
- Aucun `Math.random`, `Date.now`, minuterie, `repeat: -1`, ni chargement réseau ; `shared/briques.js` chargé une fois dans `index.html`.
- Chemins relatifs sans `/` au début et sans `../`.
- Les opt-outs de `check` posés dans le gabarit sont voulus et étroits : `data-layout-allow-overflow` sur la caméra et le plateau (ils débordent par construction), `data-layout-ignore` sur la saisie (texte de l'écran, petit hors punch-in), `data-layout-allow-occlusion` sur la pastille active du rail. N'en ajoute pas pour faire taire un vrai défaut.
