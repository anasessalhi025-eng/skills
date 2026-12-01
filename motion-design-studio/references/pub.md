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
- contrôle : regarde le pilote son coupé ; si le message ne passe pas, le plan est refait.
- Mesure : `python <skill>/scripts/mesure.py pub.mp4 --muet --fin 2`.

## 4. Formats : recomposer, ne pas rogner
Chaque format est une composition HyperFrames à sa taille (1080 × 1920, 1080 × 1080 ou 1080 × 1350, 1920 × 1080), qui réutilise `shared/` et les mêmes plans. On ne rogne jamais un 16:9 pour en faire un 9:16 : le texte sort du cadre et le sujet devient minuscule.
- En 9:16, garde texte et bouton hors des marges haute et basse, où la plateforme pose son interface (nom du compte, légende, boutons) ; vérifie sur une capture d'écran du rendu posée sur une vraie pub de la plateforme.
- Texte : 28 px au moins en 1080 de large ; vise plus grand en 9:16.

## 5. Variantes à tester
Livre la pub principale et 2 ou 3 **variantes d'accroche** (les 2 à 3 premières secondes changent, le reste est identique). C'est la variable la moins chère à tester. Nomme les fichiers `pub_30s_9x16_accroche-a.mp4`, et note dans la livraison ce que chaque accroche dit.

## 6. Pilote d'une pub
Pour une pub de 30 s ou moins, le pilote est la pub entière en brouillon, dans le format principal, avec sous-titres : `npx hyperframes render -q draft -f 30 -o pilote.mp4`, puis `mesure.py --fin 2`. L'humain valide avant les autres formats et les variantes.

## 7. Interdits propres à la pub
Promesse ou chiffre que le produit ne tient pas ; écran de produit inventé présenté comme réel ; logo ou marque d'un tiers sans droit ; musique sans licence d'usage publicitaire (une licence « gratuite » ne couvre pas toujours la pub) ; voix d'une personne réelle imitée ; avis client inventé.
