# Critique : une passe, puis des tours à la demande

Par défaut, les critiques font **une seule passe** : une note par plan et les 3 corrections qui rapportent le plus. On livre la vidéo avec cette liste. L'humain choisit de faire un tour de plus : il est proposé, jamais imposé, et on en fait au plus 3 s'il les demande.

Le réalisateur tient un fichier `CRITIQUES.md` dans le projet. Chaque critique neuf le reçoit en entier.

## La passe
1. Mesures (`scripts/mesure.py`). Seul un BLOQUANT (saut d'image, son hors norme sur une version avec son) se corrige avant de continuer ; « À AMÉLIORER » va dans la liste.
2. Les deux critiques notent chaque plan, en parallèle, sans se voir. Chacun rend ses 3 corrections les plus rentables.
3. Le réalisateur fusionne en **une liste unique classée** : d'abord ce qui bloque (donnée personnelle ou réelle, fait ou chiffre inventé, texte hors cadre ou illisible, erreur technique), puis le plus gros gain pour le moins d'effort. Il corrige tout de suite ce qui bloque, et ce qui se règle en quelques minutes.
4. Il montre la vidéo avec la liste et propose : « Je fais un tour de plus sur les points 1 à 3 ? »

## Un tour de plus (si l'humain le demande, au plus 3)
1. Le réalisateur corrige les points choisis, en commençant par le plus gros écart.
2. Un critique **neuf** vérifie chaque point : CORRIGÉ / PARTIEL / TOUJOURS LÀ.
3. Il cherche les régressions : ce qui était bon au tour précédent et ne l'est plus (une correction en casse souvent une autre).
4. Nouvelle liste des 3 corrections les plus rentables, nouvelle proposition. On s'arrête quand l'humain le dit, ou après 3 tours.

## Format du journal
```
## Passe 1
Mesures : À AMÉLIORER (temps figé 11 %, tenue max 1,2 s, occupation min 46 %, 0 saut, -15,1 LUFS)
| Plan | Note mouvement | Note design | Défaut principal |
|---|---|---|---|
| 4 | 7 | 6 | carte coupée au bord droit |
| 6 | 6 | 8 | le chiffre arrive 0,4 s après le mot |
Les 3 corrections qui rapportent le plus :
1. Plan 6 : caler le chiffre sur le mot (gros gain, 5 min).
2. Plan 4 : recadrer la carte dans la zone réservée (gain moyen, 5 min).
3. Plans 7 et 8 : changer la mise en page du plan 8 (gain moyen, 20 min).
Bloquant : aucun.

## Tour 2 (demandé par l'humain)
| Point | Plan | Statut | Détail |
|---|---|---|---|
| Chiffre en retard | 6 | PARTIEL | encore 0,2 s de retard |
Régressions : plan 5, l'étiquette chevauche désormais le compteur.
```

## Défauts ratés par les critiques
Quand l'humain trouve un défaut qu'aucun critique n'a vu, ajoute-le dans une section `## Défauts ratés par les critiques` du journal, avec le plan et le temps. Cette section est **réinjectée dans les consignes des critiques** au tour suivant (et aux vidéos suivantes si le défaut est général) : ils la vérifient en premier. C'est ainsi que la barre monte d'une vidéo à l'autre.
