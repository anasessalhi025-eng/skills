# Pub produit en motion design (publicité payante ou organique)

À lire quand la vidéo est une pub : LinkedIn Ads, Meta (Instagram, Facebook), YouTube, TikTok, ou une pub publiée sans budget. Tout le reste du skill s'applique (charte, captures, voix contrôlée, storyboard critiqué, mesures, critiques). Ce fichier ajoute ce qui change.

Ce sont des règles de travail, pas des chiffres de performance : le seul juge, ce sont les résultats de ta campagne. Les formats acceptés et les durées maximales changent souvent : vérifie la page d'aide de la plateforme avant le rendu final.

## 1. Cadrer une pub
À écrire en tête de `PLANS.md`, en plus du type :
- **Plateforme et emplacement** : fil, stories, reels, pré-roll. Ils décident du format.
- **Une seule promesse** : le bénéfice que la personne obtient, dans ses mots à elle, pas une liste de fonctions.
- **Une seule action** : essai, démo, inscription, téléchargement. Une seule.
- **Durée** : 15 s, 30 s, au plus 45 s. Une pub plus longue devient une explicative.
- **Formats à livrer** : 9:16 (stories, reels, mobile), 1:1 ou 4:5 (fil), 16:9 (YouTube, site).

## 2. Structure
| Temps (pub de 30 s) | Rôle | À l'écran |
|---|---|---|
| 0 à 2 s | **Accroche** | le problème ou le résultat, en gros texte, déjà composé à la première image ; jamais un logo seul |
| 2 à 8 s | Le problème, vécu | une scène que la cible reconnaît |
| 8 à 22 s | Le produit qui le règle | vraies captures ou écrans recréés, un geste par plan, le libellé exact |
| 22 à 27 s | La preuve | un résultat mesuré et sourcé, ou rien : jamais un chiffre inventé |
| 27 à 30 s | L'action | une phrase, un bouton, le logo ; tenu au moins 2 s |

Pour 15 s : accroche (0 à 2 s), produit (2 à 11 s), action (11 à 15 s).

Le produit apparaît dans les 5 premières secondes. La marque (logo ou couleurs de la charte) est visible avant la fin de l'accroche.

## 3. Lisible sans le son
Beaucoup de pubs défilent son coupé. La pub doit se comprendre muette :
- sous-titres **incrustés dans l'image**, mot par mot ou par phrase, calés sur la transcription (`npx hyperframes transcribe`), dans la zone sûre ; pas seulement un fichier `.srt` ;
- chaque idée clé écrite à l'écran, pas seulement dite ;
- contrôle : regarde le pilote son coupé ; si le message ne passe pas, c'est la première amélioration à proposer.
- Mesure : `python <skill>/scripts/mesure.py pub.mp4 --muet --fin 2`.

## 4. Formats : recomposer, ne pas rogner
Chaque format est une composition HyperFrames à sa taille (1080 × 1920, 1080 × 1080 ou 1080 × 1350, 1920 × 1080), qui réutilise `shared/` et les mêmes plans. On ne rogne jamais un 16:9 pour en faire un 9:16 : le texte sort du cadre et le sujet devient minuscule.
- Le gabarit porte les trois mises en page (`shared/formats.css`) : on change `data-format` et les tailles, pas les scènes (`<skill>/gabarit/LISEZ-MOI.md`, point 5). Une copie du projet par format livré, car `check` ne lit que `index.html`.
- **Zones sûres** (détail : `<skill>/gabarit/ZONES-SURES.md`), mesurées par `npx hyperframes check` (avertissement `outside_safe_zone`) :

| Format | Texte, bouton et sous-titres dans | Sous-titres |
|---|---|---|
| 9:16 (1080 × 1920) | x 120 à 888, y 288 à 1248 ; sous y = 840, x ≤ 780 (boutons TikTok) | bande y 1096 à 1228, x 120 à 780 |
| 1:1 (1080 × 1080) | marge de 108 px (80 % du cadre) | y 860 à 964 |
| 16:9 (1920 × 1080) | x 192 à 1728, y 108 à 972 | y 872 à 964 |

- En 9:16, `check` applique TikTok, Reels et Shorts à la fois ; en 1:1 et 16:9, lance `check --safe-zone standard`. Les 670 px du bas d'un 9:16 restent occupés par l'image, sans rien à lire. Les plateformes changent leur interface : avant une campagne, pose une image du rendu sur une vraie publication.
- Texte : 28 px au moins en 1080 de large, mesuré par `check` (`text_below_floor`) ; plus grand en 9:16 (accroche 108 px, sous-titres 50 px dans le gabarit).

## 5. Variantes à tester
Livre la pub principale et 2 ou 3 **variantes d'accroche** (les 2 à 3 premières secondes changent, le reste est identique). C'est la variable la moins chère à tester. Nomme les fichiers `pub_30s_9x16_accroche-a.mp4`, et note dans la livraison ce que chaque accroche dit.

## 6. Pilote d'une pub
Même règle que `agents/realisateur.md`, étape 10 : pour une pub de 30 s ou moins, le pilote est **la pub entière** en brouillon, dans le format principal, avec sous-titres et voix. Le gabarit n'a pas de piste son : la voix se pose après le rendu (voie principale, détail dans `<skill>/gabarit/LISEZ-MOI.md`, section 7) :
```
npx hyperframes render -q draft -f 30 -o pilote_muet.mp4
python <skill>/scripts/assembler.py pilote_muet.mp4 pilote.mp4 --audio assets/voix.wav
python <skill>/scripts/mesure.py pilote.mp4 --fin 2
```
`assembler.py` règle le volume (−15 LUFS) : `mesure.py` passe toujours sur le fichier qui a le son, sinon il saute le test du son. Pas de `--end 30` : il n'y a rien après. Au-delà de 30 s, c'est une explicative : pilote des 30 premières secondes avec `--end 30` et `--fin 0`. Le pilote est **toujours montré**, avec le rapport de `mesure.py` et les conseils ; l'humain choisit d'améliorer ou de passer aux autres formats et aux variantes.

## 6 bis. Partir du gabarit
`<skill>/gabarit/` contient une pub de 15 s en 9:16 qui passe `lint`, `check` et `mesure.py` : accroche composée dès la première image, fenêtre d'app qui traverse le film, clic, saisie sous punch-in, encart relié, rail d'étapes, chiffre sourcé, fin qui continue de vivre, sous-titres dans la zone sûre. Remplace la charte, les captures, les textes et la transcription ; garde la structure.

## 7. Interdits propres à la pub
Promesse ou chiffre que le produit ne tient pas ; écran de produit inventé présenté comme réel ; logo ou marque d'un tiers sans droit ; musique sans licence d'usage publicitaire (une licence « gratuite » ne couvre pas toujours la pub) ; voix d'une personne réelle imitée ; avis client inventé.
