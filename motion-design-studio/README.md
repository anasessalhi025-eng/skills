# motion-design-studio

Un skill Claude Code qui produit des pubs et des vidéos motion design pour un produit ou un SaaS, de la capture des vrais écrans avec Chrome jusqu'au montage final, avec une petite équipe d'agents : un réalisateur, des constructeurs en parallèle et des critiques qui n'ont rien fabriqué. Un script mesure la vidéo (temps figé, écrans vides, sauts d'image, volume) et dit où l'améliorer.

La philosophie : **une première vidéo vite, puis des améliorations proposées.** Ne bloquent que les erreurs techniques, une donnée personnelle ou réelle à l'écran, un fait ou un chiffre inventé, un texte hors cadre ou illisible ; tout le reste est un conseil livré avec la vidéo.

L'idée centrale : **celui qui fabrique ne se note jamais.**

Quatre types de vidéo : **pub** (15 à 30 s, en 9:16, 1:1 et 16:9), **démo fidèle** de l'application, **formation ou tutoriel**, **explicative**. Tu fournis l'adresse de ton site (pour la charte), un compte de démo (pour les captures), ta voix ou seulement le texte. Chaque vidéo part d'un gabarit HyperFrames prêt à copier (`gabarit/`, mode d'emploi dans `gabarit/LISEZ-MOI.md`) qui passe déjà les contrôles.

## Le process, de la capture au montage
1. **Cadrer** : message unique, public, format, durée, voix, et le type de vidéo : pub de 15 à 30 s (`references/pub.md`), explicative aux écrans recréés, démo fidèle ou formation aux vraies captures. Puis copier `gabarit/` dans le dossier du projet.
2. **Tirer la charte** du site de la marque si le `regles.md` du projet n'en a pas : `npx hyperframes capture` puis `scripts/charte_depuis_site.py`, validée par l'humain (logo choisi parmi `marque/candidats/` s'il est deviné), branchée dans `shared/` du projet (`references/charte-depuis-site.md`).
3. **Capturer le produit** avec Chrome sur un compte de démo. Voie simple : le prompt de `references/prompt-captures.md`, à copier dans Claude in Chrome ou Cowork, ou la capture à la main avec les outils de Chrome. Option avancée : `scripts/capturer.js` suit un parcours JSON, en 2x, sans curseur, focus ni bandeaux (`references/captures.md`).
4. **Écrire la voix** pour l'oreille : 60 à 100 s (pub : 15 à 30 s, accroche en 2 s), blocs de 1 à 4 phrases, mêmes libellés que l'interface.
5. **Produire et contrôler la voix** bloc par bloc : enregistrée, locale (Kokoro) ou Gemini (`scripts/voix_gemini.py`), chaque bloc transcrit et comparé au texte, puis assemblé (`scripts/assembler_voix.py`, `references/voix.md`).
6. **Caler** : transcription mot à mot de la voix assemblée, temps de chaque mot.
7. **Storyboard** : tableau de plans et images fixes, relu par un critique neuf qui conseille (il ne bloque qu'un plan vide ou illisible).
8. **Construire** en parallèle à partir des briques du gabarit (accroche, fenêtre d'app, caméra, curseur et saisie, encart, rail d'étapes, chiffre sourcé, fin, sous-titres), selon la grammaire du mouvement et les règles de démo (`references/demo-produit.md`). `npx hyperframes lint` et `check` : zéro erreur.
9. **Pilote** toujours montré à l'humain, avec les mesures et les conseils ; il choisit d'améliorer ou de passer au film complet (pub de 30 s ou moins : la pub entière ; sinon les 30 premières secondes).
10. **Brouillon, mesures, critiques, puis rendu final et montage** : `mesure.py` (OK, à améliorer ou bloquant), une passe de deux critiques indépendants qui donnent les 3 corrections les plus rentables (tours de plus à la demande, au plus 3), puis son en deux passes sans perte d'image, versions avec et sans voix, sous-titres (`references/rendu.md`). Pour une pub : sous-titres incrustés, déclinaisons 9:16, 1:1 et 16:9 recomposées, 2 ou 3 variantes d'accroche.

## Installation
Guide pas à pas pour Windows, macOS et Linux, avec un premier test en 10 minutes : **[INSTALLATION.md](INSTALLATION.md)**.

En bref : Node 22+, Python 3.7+ (numpy, Pillow), ffmpeg et ffprobe, HyperFrames en version figée (`npm install hyperframes@0.10.4` dans le projet), Google Chrome et `playwright-core` pour la capture, puis :
```bash
cp -r motion-design-studio ~/.claude/skills/
python ~/.claude/skills/motion-design-studio/scripts/verifier-env.py     # sous Windows : py ...
```
Tes règles (charte, ton, vocabulaire, interdits) vont dans un `regles.md`, copié de `regles.exemple.md`. Celui du dossier du projet vidéo fait foi ; à défaut celui du dossier du skill ; à défaut le skill prend `regles.exemple.md` et le signale. `regles.md` est listé dans le `.gitignore` du skill : il ne part jamais.

## Utilisation
« Fais-moi une vidéo explicative de 60 s sur … », ou « Fais une démo fidèle de 45 s du parcours d'export, à partir des captures de captures/ ».

## Les scripts
- `verifier-env.py` : tout est-il installé ? (Chrome, Playwright et clé Gemini en optionnel)
- `charte_depuis_site.py` : charte graphique (couleurs par rôle, contrastes WCAG, polices, logo) tirée d'une capture `hyperframes capture` du site ; écrit `charte.css`, `charte.md`, `apercu.html` et `marque/`.
- `capturer.js` : capture les vrais écrans avec Chrome et Playwright, d'après un parcours JSON ; pages longues recollées et raccords contrôlés.
- `voix_gemini.py` : voix par l'API Gemini, générée, transcrite et contrôlée bloc par bloc ; rapport des seuls blocs à écouter.
- `ecarts-voix.py` : compare la transcription d'un bloc de voix à son texte.
- `assembler_voix.py` : assemble les blocs de voix, égalise leur volume, écrit `voix_blocs.json`.
- `mesure.py` : mesures (tenues figées, occupation : conseils ; sauts d'image, volume : bloquants) et liste « à améliorer en priorité ».
- `planche.py` : planches contact pour les critiques.
- `assembler.py` : pose le son (loudnorm en deux passes) sans perdre d'image.
- `superposer.py` : continuité d'une série, épisode contre épisode.

Gabarit : `gabarit/` (projet HyperFrames à copier, briques, charte d'exemple, zones sûres par format, pub d'exemple de 15 s). Exemples : `exemples/parcours.exemple.json` (modèle de parcours), `exemples/page-essai.html` et `exemples/parcours-essai.json` (premier test hors ligne).

## Ce qui est partagé, ce qui reste chez toi
| Fichier | Partagé ? |
|---|---|
| `SKILL.md`, `INSTALLATION.md`, `agents/`, `references/`, `scripts/`, `exemples/`, `gabarit/` (capture, logo et chiffres fictifs) | oui : la méthode |
| `regles.exemple.md` | oui : le modèle |
| `regles.md` | non : ta charte, ton vocabulaire, tes interdits |
| captures, profil de navigateur, capture du site, charte générée, `marque/`, voix, vidéos | non : ils restent dans ton dossier de projet |
| clé Gemini | jamais dans un fichier : variable d'environnement `GEMINI_API_KEY` |

Crédits : voir `SOURCES.md`. Licence MIT.
