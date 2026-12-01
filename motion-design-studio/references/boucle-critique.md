# Boucle de critique : journal des tours

Le réalisateur tient un fichier `CRITIQUES.md` dans le projet. Chaque critique neuf le reçoit en entier.

## Déroulé d'un tour
1. Mesures (`scripts/mesure.py`) : si une mesure bloquante rate, on corrige avant de solliciter les critiques.
2. Les deux critiques notent chaque plan, en parallèle, sans se voir.
3. Le réalisateur fusionne les défauts et **corrige d'abord le plus gros écart** (le plan le plus bas, ou le défaut qui touche le plus de plans). Pas de retouches cosmétiques tant qu'un gros défaut reste.
4. Au tour suivant, un critique **neuf** vérifie chaque point : CORRIGÉ / PARTIEL / TOUJOURS LÀ.
5. **Avant son verdict**, il cherche les régressions : ce qui était bon au tour précédent et ne l'est plus (une correction en casse souvent une autre).
6. Au plus 4 tours. Ensuite on livre avec la liste de ce qui reste.

## Format du journal
```
## Tour 2
Mesures : OK (tenue max 1,2 s, occupation min 46 %, 0 saut, -15,1 LUFS)
| Point (tour 1) | Plan | Statut | Détail |
|---|---|---|---|
| Carte coupée au bord droit | 4 | CORRIGÉ | |
| Chiffre qui arrive 0,4 s après le mot | 6 | PARTIEL | encore 0,2 s de retard |
| Deux plans de suite en grille | 7-8 | TOUJOURS LÀ | |
Régressions : plan 5, l'étiquette chevauche désormais le compteur.
Nouveaux défauts : ...
Verdict mouvement : REFUS (plan 8 à 6/10) ; verdict design : ACCORD.
```

## Défauts ratés par les critiques
Quand l'humain trouve un défaut qu'aucun critique n'a vu, ajoute-le dans une section `## Défauts ratés par les critiques` du journal, avec le plan et le temps. Cette section est **réinjectée dans les consignes des critiques au tour suivant** (et aux vidéos suivantes si le défaut est général) : ils la vérifient en premier. C'est ainsi que la barre monte d'une vidéo à l'autre.
