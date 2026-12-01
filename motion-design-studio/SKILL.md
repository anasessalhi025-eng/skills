---
name: motion-design-studio
description: "Produire une vidéo ou une pub motion design pour un produit ou un SaaS (pub de 15 à 30 s, démo fidèle, formation ou tutoriel, explicative), de la capture des vrais écrans avec Chrome jusqu'au montage final (voix contrôlée, rendu HyperFrames, son, livrables), avec une équipe de sous-agents (réalisateur, critique du storyboard, constructeurs en parallèle, deux critiques indépendants) et une barre de qualité mesurée par script. À charger quand on demande une pub produit (LinkedIn Ads, Meta, YouTube, TikTok) et ses déclinaisons 9:16, 1:1 et 16:9, une vidéo explicative, une vidéo promo, une démo produit ou un tutoriel fidèle à l'application, une annonce de nouveauté, une capsule d'une série ou du motion design en général. Part d'un gabarit HyperFrames prêt à copier (gabarit/). Lit la charte et les règles dans regles.md, ou la tire du site de la marque."
---

# Studio motion design

Ce skill évite le défaut numéro un des vidéos faites par IA : le « PowerPoint animé » (écrans vides qui attendent la voix, scènes sans lien, sujet minuscule dans un grand fond). Il sépare ceux qui fabriquent de ceux qui jugent, et il mesure la vidéo pour dire où l'améliorer.

**Principe : livrer vite une première version, puis l'améliorer.** L'humain a toujours une vidéo à regarder tôt, avec les mesures et les conseils à côté. Ne bloquent que : erreur technique (`lint` en erreur, rendu cassé, saut d'image, son hors norme), donnée personnelle ou réelle à l'écran, fait ou chiffre inventé, texte hors cadre ou illisible. Tout le reste est un conseil.

**Ce que fait le skill.** Quatre types de vidéo pour un SaaS ou un site : **pub** (15 à 30 s, réseaux sociaux, déclinée en 9:16, 1:1 et 16:9), **démo fidèle** de l'application (vraies captures, vrai parcours), **formation ou tutoriel** (pas à pas par chapitres), **explicative** (une idée, écrans recréés, 60 à 100 s).

**Ce que l'humain fournit.** L'adresse de son site (pour tirer la charte : couleurs, polices, logo) ; un compte de démo avec des données fictives (pour capturer les écrans, il s'y connecte lui-même) ; la voix (enregistrée par lui) ou seulement le texte (voix générée) ; le message, le public et le format. Rien d'autre n'est exigé.

**Point de départ.** Chaque vidéo part du gabarit `<skill>/gabarit/` copié dans le projet : charte branchée, formats et zones sûres, briques de scène (accroche, fenêtre d'app, caméra, curseur et saisie, encart, rail d'étapes, chiffre sourcé, fin, sous-titres, acteur persistant) et une pub d'exemple qui passe déjà les contrôles. Mode d'emploi : `<skill>/gabarit/LISEZ-MOI.md`.

Dans tout ce skill, `<skill>` désigne le dossier de ce skill (celui qui contient ce fichier). Passe toujours des **chemins absolus** aux sous-agents : ils ne partent pas du même dossier que toi.

## 0. Avant tout
1. Vérifie l'environnement : `python <skill>/scripts/verifier-env.py` (sous Windows : `py`), lancé depuis le dossier du projet vidéo. Besoins : Node 22+, Python 3.7+ avec numpy et Pillow, ffmpeg et ffprobe, HyperFrames 0.10.4 installé dans le projet (`npm install hyperframes@0.10.4`, après quoi `npx hyperframes` prend cette version locale ; sans installation, écris `npx --yes hyperframes@0.10.4`) ; pour une démo, Chrome et Playwright. S'il manque quelque chose, dis-le, renvoie vers `<skill>/INSTALLATION.md` et arrête-toi.
2. Lis `regles.md` (charte, ton, vocabulaire, ce qu'il ne faut jamais montrer) : celui du dossier du projet vidéo fait foi ; à défaut `<skill>/regles.md` ; à défaut `<skill>/regles.exemple.md`, et signale-le en une ligne. Si sa section Charte est vide, passe par l'étape « Charte » (1 bis) avant tout plan.
3. Lis `<skill>/references/qualite.md` et `<skill>/references/grammaire-mouvement.md`.
4. Crée le projet vidéo en copiant `<skill>/gabarit/` (pas `npx hyperframes init`, qui donne une page vide), puis `npm install` dans ce dossier : il installe HyperFrames 0.10.4, figé dans le `package.json` du gabarit. **Dans tout le skill, `npx hyperframes ...` suppose cette installation** : il prend alors la version du projet. Hors d'un projet installé, écris `npx --yes hyperframes@0.10.4 ...` (un `npx hyperframes` nu peut prendre une autre version en cache). Vérifie que le projet passe tel quel : `npx hyperframes lint` puis `npx hyperframes check`.

## 1. Cadrer (une seule série de questions)
Objet et message unique, public, usage (réseau social, site, newsletter), format (16:9, 1:1, 9:16), durée (explicative : 60 à 100 s ; pub : 15 à 30 s, 45 s au plus), voix (enregistrée par l'humain, locale, ou Gemini), série ou épisode isolé. Ne pose que les questions bloquantes, puis avance.

**Type de vidéo**, à écrire en tête de `PLANS.md` (règles de chacun : `<skill>/references/demo-produit.md`) :
- **pub** : 15 à 30 s, accroche en 2 s, lisible sans le son, une seule action, déclinée par format et par accroche ; règles dans `<skill>/references/pub.md` ;
- **explicative ou promo** : écrans recréés et simplifiés, métaphores, rien d'inventé sur le produit ;
- **démo fidèle** : vraies captures, parcours réel pas à pas, mêmes libellés, mêmes étapes que l'application ;
- **formation ou tutoriel** : une démo fidèle découpée en chapitres, avec le rail d'étapes du gabarit présent tout le chapitre.

## 1 bis. Charte (si regles.md n'en a pas)
Propose de scanner le site de la marque : `npx hyperframes capture https://site -o capture-site --skip-vision`, puis `python <skill>/scripts/charte_depuis_site.py capture-site --sortie charte`. Il écrit `charte.css` (variables des constructeurs), `charte.md` (chaque valeur avec sa source, [M] mesuré ou [S] supposé, contrastes WCAG), `apercu.html` et `marque/` (logo, polices). Montre `apercu.html` et `charte.md` à l'humain, fais-lui confirmer logo, accent et fond (si le logo est [S], fais-le choisir parmi `marque/candidats/`), recopie le bloc dans la section Charte du `regles.md` du projet, puis copie `charte.css` et `marque/` dans `shared/` du projet (ils remplacent ceux du gabarit). Méthode et limites : `<skill>/references/charte-depuis-site.md`. On ne prend jamais le contenu du site (textes, images, logos de clients).

## 1 ter. Capturer le produit (dès que le vrai écran apparaît)
Compte de démo et données fictives seulement ; l'humain se connecte lui-même, tu ne tapes jamais de mot de passe ; aucun clic qui modifie le compte sans son accord écrit.

**Voie simple (à proposer d'abord)** : `<skill>/references/prompt-captures.md`, un prompt à copier dans Claude in Chrome ou Cowork, ou la capture à la main avec les outils de Chrome. Rien à installer.

**Option avancée** (parcours long à refaire souvent) : le script Playwright, méthode dans `<skill>/references/captures.md`.
```
node <skill>/scripts/capturer.js parcours.json --profil profil-captures --connexion   # une fois, l'humain se connecte
node <skill>/scripts/capturer.js parcours.json --profil profil-captures --echelle 2 --sortie captures
```
Le parcours est un JSON (modèle : `<skill>/exemples/parcours.exemple.json`). Le script masque curseur, focus et bandeaux, attend polices et animations, recolle les pages longues en contrôlant chaque raccord, et écrit `captures.json` (taille réelle de chaque image). Ensuite, quelle que soit la voie, contrôle chaque capture : libellés exacts, rien d'inventé, rien de personnel, rien d'étranger au produit.

## 2. Les rôles
Consignes dans `agents/`. **Celui qui construit ne se note jamais.**

| Rôle | Fichier | Fait |
|---|---|---|
| Réalisateur | `agents/realisateur.md` | parle à l'humain, écrit et contrôle la voix, le tableau de plans et les images fixes, assemble, rend |
| Critique du storyboard | `agents/critique-storyboard.md` | agent neuf, ne voit que la planche : conseille ; bloque seulement un plan vide ou illisible |
| Constructeurs | `agents/constructeur.md` | un agent par groupe de 3 à 5 plans, en parallèle, à partir des briques du gabarit et de `shared/` |
| Critique mouvement | `agents/critique-mouvement.md` | agent neuf, note chaque plan sur 10, donne les 3 corrections les plus rentables |
| Critique design et explication | `agents/critique-design.md` | agent neuf, note chaque plan sur 10, donne les 3 corrections les plus rentables |

## 3. Le déroulé (détail dans `agents/realisateur.md`)
Copie du gabarit → charte (`charte.css` dans `shared/`) → captures du produit (démo fidèle) → voix contrôlée bloc par bloc (`<skill>/references/voix.md`, voix Gemini : `<skill>/scripts/voix_gemini.py`) → tableau de plans et images fixes → critique du storyboard → constructeurs → **pilote toujours montré à l'humain**, avec mesures et conseils, qui choisit d'améliorer ou de passer au film complet (pub de 30 s ou moins : la pub entière en brouillon ; film plus long : ses 30 premières secondes) → brouillon basse définition, mesures, une passe de critique → rendu final et livrables (`<skill>/references/rendu.md`).

## 4. Mesurer, puis montrer avec les conseils
Avant tout rendu : `npx hyperframes lint` et `npx hyperframes check --at-transitions`, zéro erreur. `check` mesure lui-même les zones sûres, les textes sous 28 px, les chevauchements et les contrastes : on ne les juge pas à l'œil. Il ne voit pas un sous-titre posé sur la fenêtre d'app : regarde les images aux transitions (`<skill>/gabarit/ZONES-SURES.md`). Puis sur le rendu :
```
python <skill>/scripts/mesure.py video.mp4 --fin 3 --coupes 12.3,40.1
python <skill>/scripts/planche.py video.mp4 planche.png --pas 0.25
```
`--fin` : secondes d'écran de fin exclues (mets `--fin 0` sur un extrait). `--coupes` : temps des coupes franches voulues, qui ne comptent pas comme des sauts d'image ; toute coupe franche doit figurer dans `PLANS.md` et être passée ici. `--muet` : version sans son. Verdict : OK, À AMÉLIORER (rythme, occupation : la vidéo se montre avec la liste « à améliorer en priorité ») ou BLOQUANT (saut d'image, son hors norme : on corrige d'abord).

## 5. Critique
Par défaut, UNE passe : les deux critiques notent chaque plan et donnent les 3 corrections qui rapportent le plus. On livre la vidéo avec cette liste et on propose un tour de plus, jamais imposé (au plus 3 si l'humain les demande ; à chaque tour, un critique neuf vérifie les points et cherche les régressions). Journal et règles : `<skill>/references/boucle-critique.md`. On dit honnêtement ce qui reste imparfait.

## 6. Interdits
Scène vide qui attend la voix ; donnée réelle de client à l'écran ; libellé ou étape inventés dans une démo fidèle ; scènes isolées qui se succèdent ; sujet petit dans un grand fond ; éléments qui se chevauchent ; lettres ou codes (A, B, C) à la place des noms ; mouvement ajouté juste pour passer une mesure.

Installation pas à pas : `INSTALLATION.md`. Sources et crédits : `SOURCES.md`.
