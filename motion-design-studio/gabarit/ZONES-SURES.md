# Zones sûres par format

Les plateformes posent leur interface sur la vidéo (nom du compte, légende, boutons, barre de recherche). Tout ce qui doit se lire (texte, bouton, sous-titres) reste dans la zone sûre ; dehors, seulement de l'image ou de la texture (capture, fond, décor). Les valeurs ci-dessous sont celles de `shared/formats.css`.

Chiffres relevés dans HyperFrames 0.10.4 (ce que `npx hyperframes check` vérifie, avertissement `outside_safe_zone`). Les plateformes changent leur interface : revérifie sur une vraie publication avant une campagne.

## 9:16 (1080 × 1920) : Reels, TikTok, Shorts, Stories

`check` applique par défaut les trois zones à la fois. Leur intersection :

| Bord | Limite du texte | D'où vient la limite |
|---|---|---|
| Haut | y ≥ 288 px | Shorts (barre de recherche, 15 % du haut) |
| Bas | y ≤ 1248 px | Reels et Shorts (légende, nom du compte : 35 % du bas) |
| Gauche | x ≥ 120 px | TikTok |
| Droite, au-dessus de y = 840 | x ≤ 888 px | Shorts |
| Droite, sous y = 840 | x ≤ 780 px | TikTok (colonne des boutons j'aime, commentaire, partage) |

Conséquences dans le gabarit :
- texte et bouton dans le rectangle x 120 à 888, y 288 à 1248, et à gauche de x = 780 sous y = 840 ;
- sous-titres dans la bande y 1096 à 1228, x 120 à 780 (variables `--st-*`) ; ils ne débordent pas, même pendant leur entrée ;
- fenêtre d'app au plan produit y 410 à 1054 (1081 avec la poussée de caméra de 6 %) : toujours au-dessus de la bande ; au plan encart, la fenêtre descend et rétrécit (y 598 à 1062) et l'encart se pose sous le rail (y 400 à 570 environ) ;
- les 670 px du bas (y > 1248) restent visuellement occupés (panneau, fenêtre d'app), mais sans rien à lire : c'est là que la plateforme écrit.

Un seul réseau visé : `npx hyperframes check --safe-zone reels` (ou `tiktok`, `shorts`) au lieu des trois.

## 1:1 (1080 × 1080) : fil LinkedIn, Instagram, Facebook

Pas d'interface posée sur l'image dans le fil : marge de sécurité de titre (80 % du cadre), soit 108 px de chaque côté. Sous-titres y 860 à 964, fenêtre au plan produit y 214 à 796 (820 poussée comprise). Contrôle : `npx hyperframes check --safe-zone standard`.

## 16:9 (1920 × 1080) : YouTube, site, LinkedIn en paysage

Marge de titre de 10 % : x 192 à 1728, y 108 à 972. Sous-titres y 872 à 964 (80 à 120 px du bas), fenêtre au plan produit y 210 à 817 (843 poussée comprise), encart dans la colonne de droite (x 1250 à 1728). Contrôle : `npx hyperframes check --safe-zone standard`.

## Sous-titres et encarts sur la fenêtre d'app : ce que `check` ne voit pas

`check` vérifie que chaque texte est dans la zone sûre et ne touche pas un autre texte. Il ne voit pas un sous-titre ou un encart posé sur la fenêtre d'app, ni un trait qui barre un titre de la capture : la fenêtre et la capture sont de l'image, pas du texte. Le gabarit l'évite par construction :
- la bande des sous-titres est sous la fenêtre au plan produit, poussée de caméra comprise (marges calculées dans `shared/formats.css`, pour les trois formats) ;
- pas de sous-titre pendant la montée de la fenêtre ni pendant l'écran de fin (bornes dans `compositions/sous-titres.html`) ;
- l'encart se pose hors de la fenêtre (état « encart » de la fenêtre, `--fen-encart-*`).

Dès que tu changes une position, une capture, une durée ou un état de la fenêtre, refais ce contrôle simple : des images fixes aux temps des transitions, que tu regardes toi-même.
```
npx --yes hyperframes@0.10.4 snapshot --at 3,8.8,9.6,11,12,13,14 --no-end -o controle-zones
```
Remplace les temps par ceux de tes transitions (fin de la montée de la fenêtre, entrée de l'encart, preuve, entrée de la fin, dernière seconde). Sur chaque image : aucun sous-titre ni encart sur la fenêtre, aucun trait qui barre un texte de la capture, aucun texte coupé. Recommence pour chaque format livré.

## Taille des textes

28 px au moins en 1080 de large, mesurés par `check` (avertissement `text_below_floor`, sur le côté court du cadre). En 9:16 on vise plus grand : accroche 108 px, titres 64 px, texte 42 px, petit texte 32 px, sous-titres 50 px.
