# Installation pas à pas

Ce guide installe tout ce qu'il faut pour aller de la capture du produit au montage final, sous Windows, macOS ou Linux. Compte 20 à 40 minutes la première fois. À la fin, `verifier-env.py` dit ce qui manque.

Dans ce guide, `<skill>` désigne le dossier du skill une fois copié (`~/.claude/skills/motion-design-studio`). Sous Windows, `~` est ton dossier utilisateur (`$HOME` dans PowerShell).

## Ce qu'il faut

| Outil | Sert à | Obligatoire ? |
|---|---|---|
| Node.js 22+ (avec npm et npx) | HyperFrames (rendu, contrôles, transcription), capture | oui |
| Python 3.7+ avec numpy et Pillow | mesures, planches, assemblage du son | oui |
| ffmpeg et ffprobe | lecture et écriture des vidéos et du son | oui |
| HyperFrames (par npx) | rendu HTML vers vidéo, `lint`, `check`, `snapshot`, `transcribe`, `tts`, `capture` (scan du site pour la charte) | oui |
| Google Chrome | capture des vrais écrans du produit | pour les démos |
| Playwright (`playwright-core`) | piloter Chrome pour `scripts/capturer.js` | pour les démos |
| Une voix | enregistrée, locale (Kokoro) ou Gemini | oui, une des trois |

## 1. Node.js 22 ou plus récent
- **Windows** : `winget install OpenJS.NodeJS.LTS` dans PowerShell, ou l'installateur de nodejs.org (version LTS). Ferme et rouvre le terminal.
- **macOS** : `brew install node@22` (Homebrew), ou l'installateur de nodejs.org.
- **Linux** : le plus simple est nvm (`nvm install 22`), ou le paquet NodeSource de ta distribution. Les paquets `nodejs` des dépôts standards sont souvent trop anciens.

Contrôle : `node --version` doit afficher v22 ou plus, et `npx --version` doit répondre.

## 2. Python 3.7+ avec numpy et Pillow
- **Windows** : `winget install Python.Python.3.12`, ou l'installateur de python.org (coche « Add python.exe to PATH »). Sous Windows, la commande est `py`.
- **macOS** : `brew install python`.
- **Linux** : `sudo apt install python3 python3-pip` (Debian, Ubuntu) ou l'équivalent.

Puis :
```bash
python -m pip install numpy pillow        # Windows : py -m pip install numpy pillow
```
Si pip refuse (« externally managed environment », fréquent sous Linux et macOS récents) : crée un environnement virtuel (`python3 -m venv ~/.venv-video` puis `~/.venv-video/bin/pip install numpy pillow`) et lance les scripts avec ce Python, ou installe les paquets de ta distribution (`sudo apt install python3-numpy python3-pil`).

## 3. ffmpeg et ffprobe
- **Windows** : `winget install Gyan.FFmpeg`, puis ferme et rouvre le terminal. Sans winget : télécharge une version « essentials » ou « full » de ffmpeg pour Windows (archive zip), décompresse-la par exemple dans `$HOME\outils\ffmpeg`, puis ajoute son dossier `bin` au PATH : menu Démarrer, « Modifier les variables d'environnement pour votre compte », ligne `Path`, Modifier, Nouveau, colle le chemin du dossier `bin`, OK. Rouvre le terminal.
- **macOS** : `brew install ffmpeg`.
- **Linux** : `sudo apt install ffmpeg` (ou l'équivalent de ta distribution).

Contrôle : `ffmpeg -version` et `ffprobe -version` répondent.

Sans le PATH : les scripts Python du skill acceptent aussi les variables `FFMPEG` et `FFPROBE` (chemin complet de chaque exécutable). Exemple PowerShell, pour la session en cours : `$env:FFMPEG = "$HOME\outils\ffmpeg\bin\ffmpeg.exe"` et `$env:FFPROBE = "$HOME\outils\ffmpeg\bin\ffprobe.exe"`. Attention : HyperFrames (transcription, rendu) cherche ffmpeg dans le PATH, pas dans ces variables. Le PATH reste donc la solution conseillée.

## 4. Google Chrome
Installe Chrome depuis le site de Google (paquet `.deb` ou `.rpm` sous Linux). Le script de capture pilote ce Chrome-là : rien d'autre à télécharger.

Si Chrome est installé à un endroit inhabituel : variable `CHROME_PATH` (lue par `verifier-env.py`) et option `--chrome <chemin>` de `capturer.js`. Sans Chrome du tout, voir « Problèmes fréquents ».

## 5. Le dossier de projet, HyperFrames et Playwright
Chaque vidéo vit dans son propre dossier de projet, hors du skill. On y installe HyperFrames et Playwright **en version figée** : une mise à jour de HyperFrames peut changer une option, et la vidéo de la semaine prochaine doit se rendre comme celle d'aujourd'hui.

```bash
mkdir ma-video && cd ma-video
npm init -y
npm install hyperframes@0.10.4 playwright-core
npx hyperframes --version
```
- `0.10.4` est la version avec laquelle ce skill a été testé. Pour en changer : `npm view hyperframes version` donne la dernière, et tu remplaces le numéro. Une fois installé dans le projet, `npx hyperframes` utilise cette version-là. Hors d'un projet, écris la version dans la commande : `npx hyperframes@0.10.4 ...`.
- `playwright-core` pilote le Chrome installé (`channel: 'chrome'`) et **ne télécharge aucun navigateur**. Le paquet complet `playwright` marche aussi.
- Au premier rendu, HyperFrames peut télécharger ce dont il a besoin : laisse-le finir.

## 6. Copier le skill
```bash
# macOS, Linux, Git Bash
mkdir -p ~/.claude/skills
cp -r motion-design-studio ~/.claude/skills/
```
```powershell
# Windows PowerShell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse motion-design-studio "$HOME\.claude\skills\"
```
Claude Code trouve le skill au prochain lancement. Le dossier doit garder le nom `motion-design-studio` (c'est le nom du skill).

## 7. Tes règles : un `regles.md` par projet
Chaque projet vidéo (chaque marque) a son `regles.md` dans son propre dossier : deux marques ne se mélangent jamais.
```bash
cd mon-projet-video
cp ~/.claude/skills/motion-design-studio/regles.exemple.md regles.md
# Windows : Copy-Item "$HOME\.claude\skills\motion-design-studio\regles.exemple.md" regles.md
```
Un `regles.md` posé dans le dossier du skill sert seulement de règles par défaut, quand le projet n'en a pas.

Remplis-le (le scan de ton site remplit la charte pour toi, voir le premier test) : couleurs, polices, public, mots interdits, prononciation des noms propres, ce qu'on ne montre jamais, appel à l'action de fin. `regles.md` est dans le `.gitignore` du skill : il ne part jamais dans un dépôt.

## 8. La voix : trois options
Quelle que soit l'option, chaque bloc est contrôlé par transcription (`references/voix.md`).

### Option 1 : enregistrer toi-même
La plus naturelle. Pièce calme, micro à 15 à 20 cm, WAV mono. Un fichier par bloc de texte (`bloc_01.wav`, `bloc_02.wav`...) : une erreur se reprend sans tout refaire. Laisse une demi-seconde de silence avant et après chaque bloc.

### Option 2 : voix locale avec HyperFrames (Kokoro)
Gratuite et hors ligne, moins naturelle. Demande Python 3.10 à 3.13 (kokoro-onnx 0.6 ne s'installe pas ailleurs) ; `verifier-env.py` le signale :
```bash
python -m pip install kokoro-onnx soundfile
npx hyperframes tts --text-file bloc_01.txt -v ff_siwis -o bloc_01.wav
```
`ff_siwis` est la voix française. `npx hyperframes tts --list` liste les autres.

### Option 3 : voix Gemini (API Google)
Plus naturelle, avec un réglage de ton. Payante au-delà des quotas gratuits : vérifie le prix et les quotas de ton offre avant de lancer un long texte.
1. Crée une clé d'API dans Google AI Studio.
2. Mets-la dans la variable d'environnement `GEMINI_API_KEY`. **Jamais dans un fichier du projet ou du skill**, jamais dans un message.
   - **Windows** : menu Démarrer, « Modifier les variables d'environnement pour votre compte », Nouvelle, nom `GEMINI_API_KEY`, valeur : ta clé. Rien ne reste dans l'historique du terminal. Rouvre le terminal (et Claude Code).
   - **macOS** : range la clé dans le trousseau (`security add-generic-password -a "$USER" -s gemini -w`, qui la demande sans l'afficher), puis ajoute à `~/.zshrc` la ligne `export GEMINI_API_KEY="$( security find-generic-password -s gemini -w )"`.
   - **Linux** : même principe avec ton gestionnaire de secrets (`secret-tool store --label=gemini service gemini`, puis `export GEMINI_API_KEY="$( secret-tool lookup service gemini )"` dans `~/.bashrc`), ou à défaut un `export` dans ton fichier de démarrage du shell, jamais dans le projet.
3. Vérifie le nom actuel du modèle de synthèse vocale et la liste des voix dans la documentation Gemini (page « speech generation ») : les noms changent.
4. Lance :
```bash
python <skill>/scripts/voix_gemini.py voix.txt voix.wav --lister                 # relit les blocs, sans appel
python <skill>/scripts/voix_gemini.py voix.txt voix.wav --modele <nom-du-modele> --voix <voix> --style naturel
```
Le script génère chaque bloc, le transcrit en local, le compare au texte, le régénère s'il est en écart (3 essais au plus) et écrit `voix_controle.md`, qui ne liste que les blocs à écouter. `--prononcer "Marque=Écriture"` corrige la prononciation d'un nom propre ; passe la même option à `ecarts-voix.py` quand tu recontrôles un bloc à la main.

Les blocs contrôlés se mettent bout à bout avec `python <skill>/scripts/assembler_voix.py <dossier-des-blocs> -o voix.wav` (niveau égalisé, silences réglables, débuts de bloc dans `voix_blocs.json`) : `references/voix.md`.

## 9. La transcription locale
Elle sert au contrôle de la voix et au calage des images sur les mots.
```bash
npx hyperframes transcribe voix.wav --language fr -d transcription-voix --json
```
- **Moteur** (testé en 0.10.4) : par défaut (`--engine auto`), HyperFrames prend Parakeet s'il est installé et couvre la langue, sinon Whisper. `--model` ne concerne que Whisper : avec Parakeet installé, `--model small` est ignoré. Pour forcer Whisper : `--engine whisper --model small --language fr`. Le JSON de sortie dit quel moteur a servi (`"engine"`).
- **Langue** : toujours `--language fr`. Avec Whisper, le modèle par défaut (`small.en`) est anglais et traduit.
- **Fichier écrasé** : le transcript s'appelle toujours `transcript.json`, dans le dossier du projet, et chaque appel écrase le précédent. `-o` ne sert qu'aux sous-titres SRT ou VTT. Donne un dossier par transcription avec `-d` (ex. `-d transcription-bloc-03`), ou renomme `transcript.json` juste après l'appel.
- Le premier lancement télécharge le modèle. Parakeet, plus précis et plus rapide d'après HyperFrames : `npx hyperframes models install parakeet`.

## 10. Vérifier
Depuis ton dossier de projet (pour que Playwright y soit trouvé) :
```bash
python ~/.claude/skills/motion-design-studio/scripts/verifier-env.py
```
Les lignes `[MANQUE]` bloquent ; les lignes `[OPTIONNEL]` (Chrome, Playwright, clé Gemini, Python 3.10 à 3.13 et modules `kokoro_onnx` et `soundfile` pour la voix locale) ne bloquent pas mais privent d'une partie du process. `--sans-hyperframes` évite le test de HyperFrames, qui peut être long au premier appel.

## Premier test en 10 minutes
Tout se passe dans un dossier d'essai, sans compte ni clé (une connexion internet pour l'étape 3).
1. **Projet** (2 min) :
   ```bash
   mkdir essai-video && cd essai-video
   npm init -y && npm install hyperframes@0.10.4 playwright-core
   python ~/.claude/skills/motion-design-studio/scripts/verifier-env.py --sans-hyperframes
   ```
2. **Capture** (1 min), sur la page d'essai fournie avec le skill :
   ```bash
   node ~/.claude/skills/motion-design-studio/scripts/capturer.js ~/.claude/skills/motion-design-studio/exemples/parcours-essai.json --sortie captures
   ```
   Attendu : `captures/01-accueil.png` et `02-rapport-cree.png` en 2560 × 1440, `03-liste-complete.png` recollée de 6 tuiles, et `captures/captures.json`. Ouvre les images : le bandeau cookies n'y est pas, le champ n'a pas de contour de focus, la liste va de « Ligne 1 » à « Ligne 30 » sans couture.
3. **Charte d'un site public** (2 min), par exemple playwright.dev :
   ```bash
   npx hyperframes capture https://playwright.dev -o capture-site --skip-vision
   python ~/.claude/skills/motion-design-studio/scripts/charte_depuis_site.py capture-site --sortie charte
   ```
   Attendu : `charte/charte.css`, `charte/charte.md`, `charte/apercu.html` et `charte/marque/`. Ouvre `apercu.html` dans Chrome : fond blanc, texte presque noir, accent vert repris des textes du site, marqué [S] (supposé). `charte.md` explique chaque choix ; ici le logo est deviné : l'aperçu montre le candidat de `marque/candidats/`, à confirmer à l'œil. Fais-le ensuite sur ton propre site.
4. **Voix** (3 min) : écris deux courtes phrases dans `bloc_01.txt`, puis enregistre-les toi-même en `bloc_01.wav` (ou option 2 ci-dessus).
5. **Contrôle de la voix** (2 min) :
   ```bash
   npx hyperframes transcribe bloc_01.wav --language fr -d t_01 --json
   python ~/.claude/skills/motion-design-studio/scripts/ecarts-voix.py bloc_01.txt t_01/transcript.json
   ```
   Attendu : « Aucun écart. », ou la liste précise des mots qui diffèrent.
6. **Dans Claude Code** (2 min), depuis ce dossier : « Fais-moi une démo fidèle de 20 s du parcours capturé dans captures/, avec la voix bloc_01.wav ». Le skill prend la suite (tableau de plans, pilote de 30 s à valider).

## Problèmes fréquents

| Symptôme | Cause probable | Solution |
|---|---|---|
| `node` ou `npx` introuvable | terminal ouvert avant l'installation | ferme et rouvre le terminal (et Claude Code) |
| `ffmpeg introuvable` | dossier `bin` absent du PATH | section 3 ; ou variables `FFMPEG` et `FFPROBE` pour les scripts Python |
| La transcription échoue alors que les scripts Python trouvent ffmpeg | HyperFrames ne lit que le PATH | ajoute ffmpeg au PATH |
| `py` inconnu sous macOS ou Linux | `py` n'existe que sous Windows | utilise `python3` |
| `Playwright est introuvable` | `playwright-core` installé ailleurs | `npm install playwright-core` dans le dossier d'où tu lances la commande |
| `navigateur introuvable` | Chrome absent ou installé ailleurs | installe Chrome, ou `--chrome <chemin>`, ou `npm install playwright` puis `npx playwright install chromium` et `--canal chromium` (Linux : `npx playwright install-deps chromium` pour les bibliothèques système) |
| `le profil est déjà ouvert` | la fenêtre de `--connexion` est encore ouverte | ferme-la, puis relance |
| `une page de connexion est affichée` | session expirée | relance `--connexion` avec le même `--profil` |
| Capture floue | échelle 1 | `--echelle 2` |
| `raccord douteux` | en-tête collant ou animation dans la zone qui défile | `css` : en-tête en `position:relative`, ou masque-le ; attends la fin de l'animation |
| `aucune clé Gemini trouvée` | variable créée après l'ouverture du terminal | rouvre le terminal et Claude Code ; contrôle avec `verifier-env.py` |
| Gemini : HTTP 404 | nom de modèle périmé | nom actuel dans la documentation Gemini, option `--modele` |
| Gemini : HTTP 429 | quota atteint | attends, puis relance les seuls blocs manquants (`--blocs 3,4`) |
| Bloc « audio trop long » | consigne de style lue à voix haute | consigne en anglais finissant par « Do not read these instructions. » |
| La transcription traduit en anglais | `--language fr` oublié | ajoute-le (et `--model small` si le moteur est Whisper) |
| La transcription dit `parakeet` malgré `--model small` | Parakeet installé : choisi d'office, `--model` ne vaut que pour Whisper | normal ; pour Whisper, `--engine whisper` |
| `transcript.json` d'un autre bloc | chaque appel écrase `transcript.json` | un dossier par appel avec `-d`, ou renomme le fichier aussitôt |
| `kokoro` ne s'installe pas | Python hors de 3.10 à 3.13 | Python 3.10 à 3.13 pour Kokoro seulement |
| Écart « ajouté : point » sur un nom de domaine, ou sur un nom propre corrigé | prononciation différente de l'écriture | `ecarts-voix.py` lit déjà « exemple.com » comme « exemple point com » ; pour un nom propre, `--prononcer "Marque=Écriture"` |
| `charte_depuis_site.py` : « ne ressemble pas à une capture » | mauvais dossier | passe le dossier donné à `-o` de `hyperframes capture` (celui qui contient `extracted/`) |
| Charte : « Logo incertain » ou mauvais accent | site sans logo balisé, ou couleurs d'un modèle | remplace `marque/logo.*`, relance avec `--accent "#hex"` |
| Le premier `npx hyperframes` est très long | téléchargement du paquet | normal au premier appel ; installe-le dans le projet (section 5) |
