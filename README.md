# Skills pour ton équipe d'agents IA

Des skills prêts à copier pour Claude Code, publiés au fil de la série LinkedIn **Agents IA** : un nouveau dossier à chaque épisode.
Chaque skill partage une méthode. Tes propres règles restent chez toi, dans des fichiers personnels que git ignore.

## Les skills

| Épisode | Dossier | Ce que ça fait |
|---|---|---|
| 1 | [`motion-design-studio`](motion-design-studio) | Ta pub produit en motion design, de ton site aux déclinaisons prêtes à diffuser (9:16, 1:1, 16:9, variantes d'accroche) : charte tirée de ton site, captures de ton app dans Chrome, voix contrôlée mot à mot, 5 rôles d'agents (réalisateur, constructeurs, critiques), mesures avant que tu regardes. Guide d'installation pas à pas dans le dossier |

Les prochains arrivent épisode après épisode.

## Installer un skill

1. Copie le dossier du skill dans `~/.claude/skills/` (ou `.claude/skills/` dans ton projet).
2. Copie chaque fichier `*.exemple.md` sans le `.exemple` (par exemple `regles.exemple.md` devient `regles.md`), puis remplace les exemples par les tiens.
3. Suis le README du skill : il dit ce qu'il faut installer et comment faire un premier test.
4. Dans Claude Code, tape `/` suivi du nom du skill, ou décris simplement la tâche : le skill se charge seul.

Tes fichiers personnels (`regles.md` et les autres copies des modèles) ne doivent jamais être publiés dans un dépôt public : ajoute-les à son `.gitignore`.

## Agent ou skill ?

- Un **skill**, c'est une méthode écrite que Claude Code charge : qui fait quoi, dans quel ordre, avec quels scripts.
- Un **agent**, c'est un rôle qui travaille : un réalisateur, un constructeur, un critique. Un skill peut faire travailler plusieurs agents.

## Crédits

- [echris6/motion-video-kit](https://github.com/echris6/motion-video-kit) et [howseen-ai/claude-motion-design](https://github.com/howseen-ai/claude-motion-design) (MIT), et [HyperFrames](https://github.com/heygen-com/hyperframes) (Apache-2.0) pour le rendu, dans `motion-design-studio`. Détail dans son `SOURCES.md`.

## Licence

MIT. Copie, adapte, partage. Un lien vers ce dépôt fait toujours plaisir.
