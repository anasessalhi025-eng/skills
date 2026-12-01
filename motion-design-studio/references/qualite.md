# Barre de qualité chiffrée

Une vidéo qui rate un seul seuil bloquant n'est pas montrée. Seuils inspirés de motion-video-kit et claude-motion-design (licence MIT, voir `../SOURCES.md`).

## Mesurés par script (`scripts/mesure.py`, bloquants)

| Mesure | Seuil | Pourquoi |
|---|---|---|
| Plus longue tenue figée | ≤ 1,5 s, sauf l'écran de fin | au-delà, on attend |
| Temps figé total | ≤ 8 % de la durée | le film doit vivre en continu |
| Occupation du cadre (grille 32 × 18) | médiane ≥ 40 % par tranche de 3 s ; jamais < 22 % plus de 1 s | les écrans vides font amateur |
| Saut d'image (hors coupes voulues passées à `--coupes`) | 0 | les « pops » font amateur |
| Son (ignoré sans piste audio ou avec `--muet`) | −16 à −14 LUFS intégrés, pic vrai ≤ −1 dBTP ; cible du mixage −15 LUFS et −1,5 dBTP | réseaux sociaux |

## Jugés par les critiques (note sur 10 par plan, bloquant sous 8)

1. **Accroche** : les 2 premières secondes donnent envie de regarder.
2. **Lisible sur téléphone** : tout se lit à 360 px de large ; texte ≥ 28 px en 1080p.
3. **Densité** : le sujet, c'est-à-dire l'explication (cartes, montants, libellés), occupe 60 à 85 % de la zone utile ; un mouvement principal, des secondaires décalés, des détails.
4. **Mouvement** : arrivée qui ralentit, sortie rapide, ni rebond ni linéaire.
5. **Continuité** : un acteur persistant ; chaque transition dit quel objet passe au plan suivant.
6. **Explication** : sans le son, une phrase par plan ; avec le son, l'image montre ce que dit la voix au moment où elle le dit.
7. **Exactitude et marque** : chiffres identiques à la source, charte et interdits de `regles.md`.
8. **Son** : chaque bruitage a sa cause à l'écran ; musique sous la voix.
9. **Mise en page** : aucun élément qui en chevauche un autre ou sort du cadre, vérifié par `npx hyperframes check --at-transitions`.

Proportion : les deux chiffres ne s'opposent pas. L'explication (cartes, montants, libellés) est le sujet : elle occupe 60 à 85 % de la zone utile. Les illustrations et décors (pictogrammes, personnages, objets métaphores) restent secondaires : 15 à 30 % du cadre au plus. Ce qui fait premium, c'est la minutie et les micro-animations au service du sens.

## Arrêt
Tous les plans à 8 ou plus et mesures OK, ou 4 tours si les gains deviennent marginaux ; on livre alors avec la liste de ce qui reste.
