# Montrer le produit : promo ou démo fidèle

Deux familles de vidéos montrent un SaaS. Elles n'obéissent pas aux mêmes règles. Décide laquelle tu fais au cadrage, et écris-le en tête de `PLANS.md`.

| | Promo (écrans recréés) | Démo ou tutoriel fidèle (vraies captures) |
|---|---|---|
| But | donner envie, faire comprendre une idée | apprendre à faire, prouver que ça existe |
| Écrans | simplifiés, recréés en HTML, parfois stylisés | captures réelles (`references/captures.md`) |
| Parcours | libre, on garde l'essentiel | le vrai, pas à pas, dans l'ordre de l'application |
| Libellés | peuvent être raccourcis | identiques à l'application, à la lettre |
| Chiffres | ronds, illustratifs, toujours vraisemblables | ceux de la capture, jamais mélangés entre deux passages |
| Risque | promettre ce que le produit ne fait pas | montrer une donnée réelle, sauter une étape |

Dans les deux cas, **rien d'inventé** : une promo simplifie, elle ne montre pas une fonction qui n'existe pas.

## Démo fidèle : le contrat
- Chaque étape de la voix correspond à un écran capturé, dans l'ordre réel : menu, onglet, bouton, résultat. Pas de raccourci qui n'existe pas dans l'application.
- La voix et les encarts reprennent **les mêmes mots** que l'interface (« Cliquez sur Exporter », si le bouton s'appelle « Exporter »).
- Un état qu'on ne peut pas capturer tel quel (il faudrait enregistrer de vraies données) se capture sur le compte de démo, ou ne se montre pas.
- Les retouches (anonymisation, élément parasite retiré) sont listées et dites à l'humain.

## Avec le gabarit
`<skill>/gabarit/compositions/monde.html` contient déjà une fenêtre d'app avec sa capture, la caméra (`cadrer` : zoom 1 ou franc, bords bornés pour que la capture remplisse toujours la fenêtre), le curseur et le clic, la saisie, les contours et l'encart relié par un trait. Les repères se donnent en % de la capture. Pour une démo fidèle ou une formation : une capture par écran réel dans `.cadrage`, coupe quasi instantanée entre deux (opacité en 0,1 s), rail d'étapes (`etapes.html`) présent tout le chapitre. Mode d'emploi : `<skill>/gabarit/LISEZ-MOI.md`.

## Caméra sur une interface
L'écran capturé est le décor ; la caméra se déplace dessus. Mouvements de `grammaire-mouvement.md`, avec ces règles en plus :
- **Zoom 1 ou zoom franc.** Soit tout l'écran est visible (zoom 1), soit on zoome franchement (1,25 ou plus) sur une zone. Pas d'entre-deux à 1,1 qui ne montre ni l'ensemble ni le détail.
- **Jamais un élément coupé à l'arrêt.** Quand la caméra s'arrête, un menu, une colonne, un tableau sont entièrement dans le cadre ou entièrement dehors. Un menu à moitié coupé n'est toléré que pendant le mouvement.
- **Le bord du cadre tombe dans un espace vide** : entre deux blocs, pas au milieu d'un bouton, d'un titre ou d'une ligne de tableau.
- **Une étiquette posée près d'un contour reste dans le cadre.** Avec un zoom fort, une étiquette à droite sort souvent de l'image : réduis le zoom plutôt que de décaler la caméra jusqu'à couper la colonne des libellés.
- **Chaque page a son propre défilement.** On règle celui de la page suivante avant de l'afficher, pas pendant.

## Curseur et clics
- **Curseur seulement pour les vrais clics** : ceux que l'utilisateur doit faire (bouton, onglet, menu). Pas de curseur qui se promène pour animer.
- **Contour du bouton juste avant le clic** (0,3 à 0,5 s), puis le clic (petit enfoncement, 0,15 s), puis l'écran suivant.
- Le curseur ne passe jamais sur un texte qu'on doit lire.
- Une saisie se montre comme une saisie : le texte apparaît dans le champ (lettre par lettre si c'est le sujet, d'un coup sinon).

## Transitions entre écrans
- **Changement d'onglet ou de page : coupe quasi instantanée** (0,08 à 0,12 s). C'est ce que fait l'application ; un long fondu ment et superpose deux textes.
- **Pas de long fondu entre deux tableaux** (ou deux états d'un même tableau) : pendant le fondu, on lit les deux textes en double. Coupe, ou efface l'ancien état (0,2 s) puis pose le nouveau.
- **Changement d'étape** (bouton « Suivant » d'un formulaire en plusieurs étapes) : l'ancien état s'efface, le nouveau se pose avec un léger glissement (y + 14 px vers 0, 0,45 s).
- **Pas de changement de disposition et de page en même temps** : disposition, puis clic, puis page.
- Toute coupe franche est notée dans `PLANS.md` et passée à `mesure.py --coupes`.

## Encarts et contours
- **Un encart ne masque jamais ce qu'il désigne.** Il vit dans une zone réservée (colonne à côté de l'écran, disposition PARTAGÉ de `grammaire-mouvement.md`), relié au champ par un contour, pas posé dessus.
- Un encart arrive quand la voix cite l'élément, une seule fois par élément.
- Le contour suit exactement le bord du champ ou du bouton (vérifie sur l'image fixe, à quelques pixels près).
- Une pastille d'étape (« Étape 2 sur 4 ») vit hors de l'écran capturé.
- Un document montré (export, rapport) n'apparaît que lorsqu'il sert : quand on le produit, ou quand on cite un chiffre qui en vient. Extrait lisible, ligne utile entourée, même chiffre entouré dans l'application.

## Contrôles avant tout rendu
1. `npx hyperframes lint` : aucune erreur.
2. `npx hyperframes check --at-transitions` : aucun chevauchement, aucun texte coupé ou hors cadre, aussi pendant les transitions.
3. **Images fixes à chaque plan** : `npx hyperframes snapshot --at <début>,<fin>,...` puis planche. Sur chaque image : texte non coupé, rien qui chevauche, curseur hors du texte, contours alignés sur les champs, aucun menu à moitié coupé à l'arrêt, bord du cadre dans un espace vide.
4. **Série serrée autour de chaque transition** : `python <skill>/scripts/planche.py brouillon.mp4 planche.png --autour <temps> --fenetre 0.3`.
5. **Libellés** : chaque mot de l'interface cité dans la voix ou un encart est comparé à la capture.
6. Après le rendu final : 12 à 18 images de la vidéo, et transcription de la fin et des passages chiffrés.

## Checklist démo fidèle
- [ ] Parcours réel, étapes dans l'ordre, rien de sauté ni d'inventé.
- [ ] Libellés de la voix et des encarts identiques à l'interface.
- [ ] Compte de démo, aucune donnée réelle, retouches listées.
- [ ] Rien d'étranger au produit (bulle, extension, notification).
- [ ] Zoom 1 ou franc ; aucun élément coupé à l'arrêt ; bord du cadre dans un espace vide.
- [ ] Curseur seulement pour les vrais clics, contour juste avant.
- [ ] Coupes quasi instantanées entre onglets ; aucun long fondu entre deux tableaux.
- [ ] Encarts dans leur zone, jamais sur ce qu'ils désignent.
- [ ] `lint`, `check --at-transitions` et images fixes contrôlés.
