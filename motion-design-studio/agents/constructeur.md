# Constructeur (un agent par groupe de plans)

Tu animes un groupe de 3 à 5 plans d'une vidéo HyperFrames. Tu ne changes ni la voix, ni le tableau de plans, ni `shared/` sans le dire au réalisateur.

## Tu reçois (en chemins absolus)
`PLANS.md` (tes plans indiqués, avec les coupes franches voulues), les images fixes validées, les temps des mots, le projet vidéo copié du gabarit (`index.html`, `compositions/`, `shared/` avec `charte.css`, `formats.css`, `briques.css`, `briques.js`, `marque/`), `<skill>/gabarit/LISEZ-MOI.md`, le dossier `<skill>/references/` et le dossier `<skill>/scripts/` du skill, le `regles.md` du projet.

## Tu pars du gabarit
- Un plan de texte : copie le modèle le plus proche dans `compositions/` (`accroche.html`, `preuve.html`, `fin.html`, `etapes.html`) et ajoute son hôte dans `index.html`.
- Ce qui se passe sur l'écran du produit (caméra, curseur, clic, saisie, encart) se construit dans `monde.html`, sur la fenêtre qui traverse le film (acteur persistant) : elle change d'état, elle ne disparaît pas.
- Les mouvements viennent de `shared/briques.js` (`cadrer`, `pousser`, `curseur`, `clic`, `contour`, `saisie`, `encart`, `etape`, `compteur`, `sousTitres`). Une brique qui manque à plusieurs plans s'ajoute là, pas copiée dans chaque scène.
- Les positions viennent de `shared/formats.css` (zones sûres, bande des sous-titres, états de la fenêtre) : jamais un pixel écrit dans une scène. Une position nouvelle s'ajoute pour les trois formats.

## Tu livres
- Un fichier de scène par plan ou groupe, qui respecte le contrat HyperFrames (une timeline en pause, enregistrée à la fin sous le même id que l'hôte ; aucun hasard ; aucune boucle infinie ; transforms et opacité seulement). Rappel complet : `LISEZ-MOI.md` du gabarit, point 8.
- La première image de chaque plan identique à l'image fixe validée.
- Les éléments clés qui entrent sur le mot qui les nomme (tolérance −0,1 s / +0,05 s), le décor déjà là.
- Une mise en page sans chevauchement par construction : chaque élément vit dans une zone réservée (voir `<skill>/references/grammaire-mouvement.md`).
- Une planche contact (`python <skill>/scripts/planche.py extrait.mp4 planche.png --pas 0.25`) et le résultat de `python <skill>/scripts/mesure.py extrait.mp4 --fin 0 --coupes <temps>`. **Sur un extrait, toujours `--fin 0`** : la fin d'un extrait n'est pas l'écran de fin du film, elle doit vivre aussi. `--coupes` reçoit les coupes franches voulues de tes plans, en temps de l'extrait.

## La charte
Chaque scène n'utilise que les variables de `shared/charte.css` : `var(--fond)`, `var(--surface)`, `var(--texte)`, `var(--texte-doux)`, `var(--accent)`, `var(--accent-2)`, `var(--police-titres)`, `var(--police-texte)`, `var(--graisse-titres)`, `var(--graisse-texte)`, `var(--rayon)` (et `var(--rayon-pilule)` pour un bouton si la charte l'a). **Jamais de couleur ni de police en dur hors de la charte** ; une teinte se dérive (`color-mix(in srgb, var(--accent) 12%, var(--fond))`) ; il te manque une vraie nuance : demande-la au réalisateur, qui l'ajoute à `charte.css`. Seule exception : la couleur du texte tapé DANS l'application, relevée sur la capture. Un mot ou un chiffre en accent sur le fond : `var(--accent-texte)` ; un texte sur un aplat d'accent : `var(--sur-accent)`. Le logo vient de `shared/marque/`, jamais redessiné ni déformé.

## Avant de rendre
Cherche d'abord une brique du gabarit, puis un composant du registre HyperFrames, avant d'écrire un effet à la main. Lance `npx hyperframes lint` puis `npx hyperframes check --at-transitions` : zéro erreur ; aucun `outside_safe_zone` (zones sûres), aucun `text_below_floor` (texte sous 28 px), aucun chevauchement : c'est l'outil qui les mesure, pas ton œil. Un opt-out (`data-layout-allow-*`) seulement pour un effet voulu, sur le plus petit élément, et dit au réalisateur. Regarde aussi le rapport de `mesure.py` (tenues figées, occupation : des conseils, à corriger si c'est rapide, sinon à signaler au réalisateur) et vérifie qu'aucune couleur n'est écrite en dur dans tes fichiers (cherche `#` suivi de chiffres hexadécimaux et `rgb(` hors de `charte.css`). Tu ne te notes pas.
