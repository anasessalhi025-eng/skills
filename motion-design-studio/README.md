# motion-design-studio

Un skill Claude Code qui produit des pubs et des vidéos motion design pour un produit ou un SaaS, de la capture des vrais écrans avec Chrome jusqu'au montage final, avec une petite équipe d'agents : un réalisateur, des constructeurs en parallèle et des critiques qui n'ont rien fabriqué. Avant qu'un humain voie la vidéo, un script la mesure : temps figé, écrans vides, sauts d'image, volume.

L'idée centrale : **celui qui fabrique ne se note jamais.**

## Le process, de la capture au montage
1. **Cadrer** : message unique, public, format, durée, voix, et le type de vidéo : pub de 15 à 30 s (`references/pub.md`), promo aux écrans recréés, ou démo fidèle aux vraies captures.
2. **Tirer la charte** du site de la marque si `regles.md` n'en a pas : `npx hyperframes capture` puis `scripts/charte_depuis_site.py`, validée par l'humain, branchée dans `shared/` (`references/charte-depuis-site.md`).
3. **Capturer le produit** avec Chrome sur un compte de démo : `scripts/capturer.js` suit un parcours JSON, en 2x, sans curseur, focus ni bandeaux (`references/captures.md`).
4. **Écrire la voix** pour l'oreille : 60 à 100 s (pub : 15 à 30 s, accroche en 2 s), blocs de 1 à 4 phrases, mêmes libellés que l'interface.
5. **Produire et contrôler la voix** bloc par bloc : enregistrée, locale (Kokoro) ou Gemini (`scripts/voix_gemini.py`), chaque bloc transcrit et comparé au texte (`references/voix.md`).
6. **Caler** : transcription mot à mot de la voix assemblée, temps de chaque mot.
7. **Storyboard** : tableau de plans et images fixes, refusé ou accepté par un critique neuf.
8. **Construire** en parallèle sur une bibliothèque commune qui porte la charte, selon la grammaire du mouvement et les règles de démo (`references/demo-produit.md`).
9. **Pilote de 30 s** montré à l'humain, qui valide avant le film complet.
10. **Brouillon, mesures, critiques, puis rendu final et montage** : `mesure.py` bloquant, deux critiques indépendants (au plus 4 tours), puis son en deux passes sans perte d'image, versions avec et sans voix, sous-titres (`references/rendu.md`). Pour une pub : sous-titres incrustés, déclinaisons 9:16, 1:1 et 16:9 recomposées, 2 ou 3 variantes d'accroche.

## Installation
Guide pas à pas pour Windows, macOS et Linux, avec un premier test en 10 minutes : **[INSTALLATION.md](INSTALLATION.md)**.

En bref : Node 22+, Python 3.7+ (numpy, Pillow), ffmpeg et ffprobe, HyperFrames en version figée (`npm install hyperframes@<version>` dans le projet), Google Chrome et `playwright-core` pour la capture, puis :
```bash
cp -r motion-design-studio ~/.claude/skills/
cd ~/.claude/skills/motion-design-studio && cp regles.exemple.md regles.md
python scripts/verifier-env.py            # sous Windows : py scripts/verifier-env.py
```
`regles.md` est listé dans le `.gitignore` du skill : il ne part jamais.

## Utilisation
« Fais-moi une vidéo explicative de 60 s sur … », ou « Fais une démo fidèle de 45 s du parcours d'export, à partir des captures de captures/ ».

## Les scripts
- `verifier-env.py` : tout est-il installé ? (Chrome, Playwright et clé Gemini en optionnel)
- `charte_depuis_site.py` : charte graphique (couleurs par rôle, contrastes WCAG, polices, logo) tirée d'une capture `hyperframes capture` du site ; écrit `charte.css`, `charte.md`, `apercu.html` et `marque/`.
- `capturer.js` : capture les vrais écrans avec Chrome et Playwright, d'après un parcours JSON ; pages longues recollées et raccords contrôlés.
- `voix_gemini.py` : voix par l'API Gemini, générée, transcrite et contrôlée bloc par bloc ; rapport des seuls blocs à écouter.
- `ecarts-voix.py` : compare la transcription d'un bloc de voix à son texte.
- `mesure.py` : mesures bloquantes (tenues figées, occupation, sauts d'image, volume).
- `planche.py` : planches contact pour les critiques.
- `assembler.py` : pose le son (loudnorm en deux passes) sans perdre d'image.
- `superposer.py` : continuité d'une série, épisode contre épisode.

Exemples : `exemples/parcours.exemple.json` (modèle de parcours), `exemples/page-essai.html` et `exemples/parcours-essai.json` (premier test hors ligne).

## Ce qui est partagé, ce qui reste chez toi
| Fichier | Partagé ? |
|---|---|
| `SKILL.md`, `INSTALLATION.md`, `agents/`, `references/`, `scripts/`, `exemples/` | oui : la méthode |
| `regles.exemple.md` | oui : le modèle |
| `regles.md` | non : ta charte, ton vocabulaire, tes interdits |
| captures, profil de navigateur, capture du site, charte générée, `marque/`, voix, vidéos | non : ils restent dans ton dossier de projet |
| clé Gemini | jamais dans un fichier : variable d'environnement `GEMINI_API_KEY` |

Crédits : voir `SOURCES.md`. Licence MIT.
