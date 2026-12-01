# Grammaire du mouvement

À lire par le réalisateur et chaque constructeur avant d'écrire un plan. Idées reprises de motion-video-kit et claude-motion-design (MIT), réécrites en français.

## Ce qui fait « PowerPoint animé » (interdit)

- Une scène vide qui attend que la voix nomme chaque élément pour l'afficher.
- Des scènes sans lien qui se succèdent, chacune avec son titre en haut et ses cartes qui entrent en fondu.
- Un sujet petit au milieu d'un grand fond blanc.
- Tout l'écran qui démarre et s'arrête à chaque phrase.
- Une vignette ou un rappel minuscule censé faire le lien.
- Des lettres ou des codes à la place des noms.

## Les principes

1. **La scène est composée dès sa première image.** Le décor, l'acteur et le contexte sont là ; la voix vient souligner (contour, zoom, chiffre qui défile), elle ne fait pas apparaître le décor mot par mot. Seuls les éléments clés arrivent sur le mot qui les nomme.
2. **Un acteur persistant.** Un objet (le schéma, une enveloppe, un jeton, une carte) traverse le film. On ne change pas de décor : la caméra se déplace dans un même monde, ou l'objet se transforme (morph) en l'objet suivant.
3. **La caméra vit.** Un mouvement de caméra lent sur chaque tenue : une poussée qui fait zoom (3 %/s au moins) et dérive (20 px/s au moins en 1080 de large, 30 px/s en horizontal sur un écran clair), sans quoi `mesure.py` la compte figée (seuils mesurés dans `qualite.md`, « Mouvement continu sans tricher ») ; un déplacement franc entre deux idées (0,6 à 1 s, ease in-out), au plus un déplacement par plan, zoom ≤ 1,35 sauf plongée voulue.
4. **Densité par hiérarchie.** Un mouvement principal, des secondaires décalés de 40 à 120 ms, des détails tertiaires (compteur, tic, trait qui se trace). Ils se chevauchent.
5. **Vitesse qui varie.** Arrivée : expo.out ou power3.out, 0,5 à 0,8 s. Sortie : 1,5 fois plus rapide, power2.in. Pas de mouvement linéaire, pas de rebond.
6. **Transitions continues.** Coupe au pic de vitesse ; le plan entrant démarre déjà en mouvement dans la direction du sortant ; l'objet qui survit garde sa position exacte. Rien ne reste à moitié visible au moment de la coupe.
7. **Une seule couleur d'accent par image** (celle du `regles.md` du projet), un seul halo sur le héros.
8. **Tenue de lecture.** Après le dernier élément posé, 0,8 à 1,2 s sans nouvel élément avant de repartir, mais la caméra continue de pousser, aux vitesses du principe 3.
9. **Rythme de la voix.** Une vidéo explicative fait 60 à 100 s ; environ 2,5 mots par seconde ; une idée par phrase ; pas de pause longue dans la voix (on les place au montage).

## Mise en page sans chevauchement par construction

On n'espère pas que rien ne se touche : on le construit.
- Le gabarit (`<skill>/gabarit/shared/formats.css`) définit déjà ces zones pour les trois formats : zone sûre du texte, bande des sous-titres, place du rail, de l'encart, de la preuve, de la fin, et les états de la fenêtre d'app. On s'en sert avant d'en inventer.
- Deux ou trois dispositions seulement par film, définies une fois dans `shared/` : par exemple PLEIN (le sujet seul, grand) et PARTAGÉ (le sujet réduit d'un côté, une colonne d'encarts de l'autre). On passe de l'une à l'autre par une transition franche (0,6 à 0,9 s, ease in-out).
- Chaque élément a sa zone réservée : les encarts vivent dans leur colonne, empilés avec un écart fixe ; une pastille d'étape vit hors du sujet ; les sous-titres ont leur bande.
- Une carte qui reçoit des lignes au fil de la voix grandit avec elles : jamais de carte à moitié vide.
- Jamais un changement de disposition et un changement de contenu en même temps : disposition, puis contenu.
- Contrôle : `npx hyperframes check --at-transitions` (chevauchements, débordements, texte hors cadre, aussi pendant les transitions), puis planche serrée autour de chaque transition.

## Remplir le cadre sans mouvement inutile
Marque blanche ou minimaliste : on remplit par la composition (passe-partout teinté, aplats, sujet en grand, acteur persistant toujours visible), jamais par un mouvement qui ne sert qu'à faire bouger l'image. Détail : `qualite.md`, « Remplir le cadre avec une marque minimaliste ».

## Ce qui rend une explication claire

- Une métaphore par idée, qui reste à l'écran le temps de l'idée (l'enveloppe, le coffre, la frise de l'année).
- Les chiffres sortent de l'objet qui les produit (les piles font le total, le total se dépose dans le champ).
- Le vrai écran du produit arrive quand on dit où saisir : capture réelle, champ entouré, l'objet de l'explication vole jusqu'au champ. Capture : `captures.md` ; règles de caméra sur une interface : `demo-produit.md`.
- Fin sur l'idée en une ligne.
