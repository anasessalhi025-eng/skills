# Barre de qualité chiffrée

**On livre vite une première version, puis on l'améliore.** La barre sert à dire où la vidéo gagnerait le plus, pas à la retenir. Seuils inspirés de motion-video-kit et claude-motion-design (licence MIT, voir `../SOURCES.md`).

## Ce qui bloque vraiment (et rien d'autre)
- une erreur technique : `lint` en erreur, rendu cassé, saut d'image, son hors norme sur une version avec son ;
- une donnée personnelle ou réelle à l'écran (client, contact, compte réel) ;
- un fait ou un chiffre inventé, ou affiché sans sa source ;
- un texte hors cadre ou illisible (coupé par le bord, caché, sous 28 px en 1080 de large).

Tout le reste, mesures de rythme et d'occupation comprises, est un **conseil** : la vidéo est montrée avec la liste « à améliorer en priorité ».

## Mesurés par script (`scripts/mesure.py`)

| Mesure | Seuil | Si raté | Pourquoi |
|---|---|---|---|
| Plus longue tenue figée | ≤ 1,5 s, sauf l'écran de fin | À AMÉLIORER | au-delà, on attend |
| Temps figé total | ≤ 8 % de la durée | À AMÉLIORER | le film doit vivre en continu |
| Occupation du cadre (cases de 10 px de l'image réduite) | médiane ≥ 40 % par tranche de 3 s ; jamais < 22 % plus de 1 s | À AMÉLIORER | les écrans vides font amateur |
| Saut d'image (hors coupes voulues passées à `--coupes`) | 0 | BLOQUANT | un « pop » est une erreur, pas un choix |
| Son (ignoré sans piste audio ou avec `--muet`) | −16 à −14 LUFS intégrés, pic vrai ≤ −1 dBTP ; cible du mixage −15 LUFS et −1,5 dBTP | BLOQUANT | réseaux sociaux ; `assembler.py` le règle |

Code de sortie de `mesure.py` : 0 pour OK et À AMÉLIORER, 1 seulement pour BLOQUANT.

## Jugés par les critiques (note sur 10 par plan, un repère, pas un refus)

1. **Accroche** : les 2 premières secondes donnent envie de regarder.
2. **Lisible sur téléphone** : tout se lit à 360 px de large ; texte ≥ 28 px en 1080 de large et dans la zone sûre, mesurés par `npx hyperframes check` (`text_below_floor`, `outside_safe_zone`), pas à l'œil.
3. **Densité** : le sujet, c'est-à-dire l'explication (cartes, montants, libellés), occupe 60 à 85 % de la zone utile ; un mouvement principal, des secondaires décalés, des détails.
4. **Mouvement** : arrivée qui ralentit, sortie rapide, ni rebond ni linéaire.
5. **Continuité** : un acteur persistant ; chaque transition dit quel objet passe au plan suivant.
6. **Explication** : sans le son, une phrase par plan ; avec le son, l'image montre ce que dit la voix au moment où elle le dit.
7. **Exactitude et marque** : chiffres identiques à la source, chaque chiffre affiché avec sa source, charte et interdits du `regles.md` du projet.
8. **Son** : chaque bruitage a sa cause à l'écran ; musique sous la voix.
9. **Mise en page** : aucun élément qui en chevauche un autre ou sort du cadre, vérifié par `npx hyperframes check --at-transitions`.

Proportion : les deux chiffres ne s'opposent pas. L'explication (cartes, montants, libellés) est le sujet : elle occupe 60 à 85 % de la zone utile. Les illustrations et décors (pictogrammes, personnages, objets métaphores) restent secondaires : 15 à 30 % du cadre au plus. Ce qui fait premium, c'est la minutie et les micro-animations au service du sens.

## Remplir le cadre avec une marque minimaliste

Une marque blanche, monochrome, à grandes marges donne un cadre vide : l'occupation mesurée tombe sous 40 % alors que chaque plan « respecte la charte ». La réponse est dans la composition, jamais dans du mouvement ajouté :
- **Un passe-partout teinté** : la scène est posée sur un panneau inscrit dans le cadre, teinté à partir de l'accent (`color-mix(in srgb, var(--accent) 11%, var(--fond))`), avec une trame fine de la même famille. Le fond de la marque reste autour. C'est le fond du gabarit.
- **Des aplats et des cadres pleins** : cartes, encarts et fenêtre d'app en `var(--fond)` ou `var(--surface)` sur ce panneau, avec une ombre tirée de `var(--texte)` ; le contraste vient de l'aplat, pas d'une couleur ajoutée.
- **Le sujet en grand** : la capture remplit la largeur utile ; en 9:16, punch-in franc (zoom 2 et plus) quand on lit un champ ; une accroche de 4 à 9 % de la hauteur.
- **L'acteur persistant reste à l'écran** : la fenêtre d'app recule derrière la preuve, glisse sous la fin ; elle ne disparaît pas en laissant un fond vide.
- Ce qui n'est pas une réponse : un fond plein d'une couleur absente de la charte, une texture qui clignote, un mouvement qui ne raconte rien. Si l'occupation reste basse, le plan montre trop peu : on recompose.

## Mouvement continu sans tricher

`mesure.py` signale (À AMÉLIORER) une tenue figée de plus de 1,5 s ou plus de 8 % de temps figé (hors `--fin`). Sur une pub de 15 s mesurée avec `--fin 2`, ce budget fait 1 s en tout : en pratique, aucune tenue ne reste immobile plus de 0,5 s. La réponse est la grammaire de la caméra (`grammaire-mouvement.md`, principe 3), pas un mouvement ajouté. Un curseur seul ne fait pas vivre l'image (il couvre trop peu de pixels).

**Ce que mesure le script.** La vidéo est lue à 10 images par seconde, réduite à 320 px de côté long (180 × 320 en 9:16, 320 × 180 en 16:9, 320 × 320 en 1:1). Une image est figée quand l'écart moyen avec la précédente, sur tous les pixels, est sous 0,35 (échelle 0 à 255). Ce qui compte n'est donc pas le pourcentage de zoom mais la quantité de pixels qui bougent en 0,1 s : un zoom ne déplace presque rien près de son centre, une dérive déplace toute l'image ; un écran blanc et aéré change moins qu'un écran chargé ; une carte posée sur la fenêtre cache ce qui bouge dessous. Le 9:16 et le 16:9 sont réduits 6 fois, le 1:1 3,4 fois seulement : à vitesse égale, le 1:1 bouge 1,7 fois plus pour le script. Une règle juste en 1:1 peut échouer en 9:16.

**Mesures faites** (gabarit, fenêtre au plan produit, rendu brouillon ; écart moyen par 0,1 s, figé sous 0,35) :

| Mouvement de la caméra | Écran chargé (tableau de bord), 9:16 | Écran clair et aéré (formulaire blanc), 9:16 | Écran chargé, 1:1 |
|---|---|---|---|
| Zoom 1 % par seconde | 0,21 figé | 0,10 figé | 0,36 limite |
| Zoom 2 %/s | 0,38 limite | 0,19 figé | 0,64 |
| Zoom 3 %/s | 0,55 | 0,28 figé | 0,93 |
| Zoom 4 %/s | 0,70 | 0,35 limite | 1,17 |
| Zoom 5 %/s | 0,87 | 0,44 | 1,46 |
| Dérive verticale 15 px/s | 0,68 | 0,46 | 1,25 |
| Dérive horizontale 20 px/s | non mesuré | 0,37 limite | non mesuré |
| Dérive horizontale 30 px/s | non mesuré | 0,52 | non mesuré |

**Règle** (vitesses en pixels d'un cadre de 1080 de large, à vitesse constante sur toute la tenue) :
- chaque tenue porte une poussée qui fait zoom ET dérive : zoom de 3 % par seconde au moins, et dérive de 20 px/s au moins (verticale si la mise en page le permet : sur les écrans d'app, faits de lignes horizontales, elle compte environ deux fois plus qu'une dérive horizontale) ;
- écran clair et aéré, ou 9:16 et 16:9 : dérive horizontale de 30 px/s, ou verticale de 20 px/s ; un zoom seul y demande 5 %/s, trop pour une tenue de plus de 1,5 s ;
- une carte ou un texte qui couvre la fenêtre (preuve, fin) dérive lui-même (15 à 20 px/s) : la caméra du dessous ne compte plus ;
- aucune tenue sans poussée de plus de 0,5 s ; chaque poussée repart de la position où la précédente s'est arrêtée (sinon saut d'image) ;
- contrôle : `mesure.py`. Si une tenue reste figée, on augmente d'abord la dérive, pas l'amplitude du zoom. Les effets du zoom et de la dérive s'ajoutent à peu près (supposé, non mesuré séparément) : vérifie toujours sur ton rendu.

Le gabarit fait ainsi : zoom de 2,5 à 3 %/s et dérive horizontale de 20 à 25 px/s sur chaque tenue (`compositions/monde.html`), carte de preuve qui dérive de 20 px/s. Mesuré sur la pub d'exemple en 9:16 : 3,1 % de temps figé, plus longue tenue 0,2 s. Avec une capture plus claire que la capture d'exemple, monte la dérive vers 30 px/s.

## Arrêt
Une passe de critique par défaut, puis on livre avec les 3 corrections qui rapportent le plus. Un tour de plus seulement si l'humain le demande, au plus 3 (`boucle-critique.md`). Repère : 8 sur 10 partout et mesures OK, c'est une vidéo soignée ; en dessous, c'est une vidéo qu'on peut montrer et améliorer.
