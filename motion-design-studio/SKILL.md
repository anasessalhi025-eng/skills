---
name: motion-design-studio
description: "Produire une vidéo ou une pub motion design pour un produit ou un SaaS, de la capture des vrais écrans avec Chrome jusqu'au montage final (voix contrôlée, rendu HyperFrames, son, livrables), avec une équipe de sous-agents (réalisateur, critique du storyboard, constructeurs en parallèle, deux critiques indépendants) et une barre de qualité mesurée par script. À charger quand on demande une pub produit (LinkedIn Ads, Meta, YouTube, TikTok) et ses déclinaisons 9:16, 1:1 et 16:9, une vidéo explicative, une vidéo promo, une démo produit ou un tutoriel fidèle à l'application, une annonce de nouveauté, une capsule d'une série ou du motion design en général. Lit la charte et les règles dans regles.md, ou la tire du site de la marque."
---

# Studio motion design

Ce skill évite le défaut numéro un des vidéos faites par IA : le « PowerPoint animé » (écrans vides qui attendent la voix, scènes sans lien, sujet minuscule dans un grand fond). Il sépare ceux qui fabriquent de ceux qui jugent, et il mesure la vidéo avant qu'un humain la regarde.

Dans tout ce skill, `<skill>` désigne le dossier de ce skill (celui qui contient ce fichier). Passe toujours des **chemins absolus** aux sous-agents : ils ne partent pas du même dossier que toi.

## 0. Avant tout
1. Vérifie l'environnement : `python <skill>/scripts/verifier-env.py` (sous Windows : `py`), lancé depuis le dossier du projet vidéo. Besoins : Node 22+, Python 3.7+ avec numpy et Pillow, ffmpeg et ffprobe, HyperFrames (`npx hyperframes`, version figée dans le projet) ; pour une démo, Chrome et Playwright. S'il manque quelque chose, dis-le, renvoie vers `<skill>/INSTALLATION.md` et arrête-toi.
2. Lis `<skill>/regles.md` (charte, ton, vocabulaire, ce qu'il ne faut jamais montrer). S'il n'existe pas, utilise `regles.exemple.md` et signale-le en une ligne. Si sa section Charte est vide, passe par l'étape « Charte » (1 bis) avant tout plan.
3. Lis `<skill>/references/qualite.md` et `<skill>/references/grammaire-mouvement.md`.

## 1. Cadrer (une seule série de questions)
Objet et message unique, public, usage (réseau social, site, newsletter), format (16:9, 1:1, 9:16), durée (explicative : 60 à 100 s ; pub : 15 à 30 s, 45 s au plus), voix (enregistrée par l'humain, locale, ou Gemini), série ou épisode isolé. Ne pose que les questions bloquantes, puis avance.

**Type de vidéo**, à écrire en tête de `PLANS.md` (règles de chacun : `<skill>/references/demo-produit.md`) :
- **pub** : 15 à 30 s, accroche en 2 s, lisible sans le son, une seule action, déclinée par format et par accroche ; règles dans `<skill>/references/pub.md` ;
- **promo ou explicative** : écrans recréés et simplifiés, métaphores, rien d'inventé sur le produit ;
- **démo fidèle ou tutoriel** : vraies captures, parcours réel pas à pas, mêmes libellés, mêmes étapes que l'application.

## 1 bis. Charte (si regles.md n'en a pas)
Propose de scanner le site de la marque : `npx hyperframes capture https://site -o capture-site --skip-vision`, puis `python <skill>/scripts/charte_depuis_site.py capture-site --sortie charte`. Il écrit `charte.css` (variables des constructeurs), `charte.md` (chaque valeur avec sa source, [M] mesuré ou [S] supposé, contrastes WCAG), `apercu.html` et `marque/` (logo, polices). Montre `apercu.html` et `charte.md` à l'humain, fais-lui confirmer logo, accent et fond, recopie le bloc dans la section Charte de `regles.md`, puis copie `charte.css` et `marque/` dans `shared/`. Méthode et limites : `<skill>/references/charte-depuis-site.md`. On ne prend jamais le contenu du site (textes, images, logos de clients).

## 1 ter. Capturer le produit (dès que le vrai écran apparaît)
Méthode complète : `<skill>/references/captures.md`. Compte de démo et données fictives seulement ; l'humain se connecte lui-même, tu ne tapes jamais de mot de passe ; aucun clic qui modifie le compte sans son accord écrit.
```
node <skill>/scripts/capturer.js parcours.json --profil profil-captures --connexion   # une fois, l'humain se connecte
node <skill>/scripts/capturer.js parcours.json --profil profil-captures --echelle 2 --sortie captures
```
Le parcours est un JSON (modèle : `<skill>/exemples/parcours.exemple.json`). Le script masque curseur, focus et bandeaux, attend polices et animations, recolle les pages longues en contrôlant chaque raccord, et écrit `captures.json` (taille réelle de chaque image). Autre voie : l'extension Claude in Chrome dans la session de l'humain. Ensuite, contrôle chaque capture : libellés exacts, rien d'inventé, rien de personnel, rien d'étranger au produit.

## 2. Les rôles
Consignes dans `agents/`. **Celui qui construit ne se note jamais.**

| Rôle | Fichier | Fait |
|---|---|---|
| Réalisateur | `agents/realisateur.md` | parle à l'humain, écrit et contrôle la voix, le tableau de plans et les images fixes, assemble, rend |
| Critique du storyboard | `agents/critique-storyboard.md` | agent neuf, ne voit que la planche : refuse les plans vides ou sans lien |
| Constructeurs | `agents/constructeur.md` | un agent par groupe de 3 à 5 plans, en parallèle, sur une bibliothèque commune `shared/` |
| Critique mouvement | `agents/critique-mouvement.md` | agent neuf, note chaque plan sur 10 |
| Critique design et explication | `agents/critique-design.md` | agent neuf, note chaque plan sur 10 |

## 3. Le déroulé (détail dans `agents/realisateur.md`)
Charte (`charte.css` dans `shared/`) → captures du produit (démo fidèle) → voix contrôlée bloc par bloc (`<skill>/references/voix.md`, voix Gemini : `<skill>/scripts/voix_gemini.py`) → tableau de plans et images fixes → critique du storyboard → constructeurs → **pilote de 30 s montré à l'humain, qui valide avant le film complet** → brouillon basse définition, mesures, critiques → rendu final et livrables (`<skill>/references/rendu.md`).

## 4. Mesurer avant de montrer
```
python <skill>/scripts/mesure.py video.mp4 --fin 3 --coupes 12.3,40.1
python <skill>/scripts/planche.py video.mp4 planche.png --pas 0.25
```
`--fin` : secondes d'écran de fin exclues (mets `--fin 0` sur un extrait). `--coupes` : temps des coupes franches voulues, qui ne comptent pas comme des sauts d'image ; toute coupe franche doit figurer dans `PLANS.md` et être passée ici. `--muet` : version sans son. Une vidéo qui rate une mesure bloquante n'est jamais montrée.

## 5. Boucle de critique
Les deux critiques notent chaque plan ; on corrige d'abord le plus gros écart ; un critique neuf vérifie chaque point et cherche les régressions. Au plus 4 tours. Journal et règles : `<skill>/references/boucle-critique.md`. Ensuite on livre, en disant honnêtement ce qui reste imparfait.

## 6. Interdits
Scène vide qui attend la voix ; donnée réelle de client à l'écran ; libellé ou étape inventés dans une démo fidèle ; scènes isolées qui se succèdent ; sujet petit dans un grand fond ; éléments qui se chevauchent ; lettres ou codes (A, B, C) à la place des noms ; mouvement ajouté juste pour passer une mesure.

Installation pas à pas : `INSTALLATION.md`. Sources et crédits : `SOURCES.md`.
