# La voix : contrôle bloc par bloc et assemblage

Une voix générée se trompe sans prévenir : mot sauté, chiffre dit autrement, consigne lue à voix haute, improvisation. On ne cale rien sur une voix qu'on n'a pas contrôlée. Une voix enregistrée par l'humain passe par le même contrôle (il arrive qu'une phrase manque).

## Écrire pour l'oreille
- Blocs de 1 à 4 phrases, séparés par une ligne vide. Une idée par phrase.
- Prononciation des noms propres (voir `regles.md`), sigles épelés si la voix les lit mal. Deux textes coexistent : le **texte écrit** (normal, celui des sous-titres et de l'écran) et le **texte dit** (celui qu'on envoie à la voix).
  - **Kokoro** (`npx hyperframes tts`) n'a aucune option de prononciation : écris la prononciation directement dans le texte envoyé à la voix, `bloc_NN.txt` (par exemple un nom anglais écrit comme il se prononce en français : « Exemplo » devient « Exemplau »). Garde à côté le texte écrit normal (`bloc_NN_ecrit.txt`) pour les sous-titres et le contrôle.
  - **`voix_gemini.py`** : garde l'écriture normale dans le texte et donne la prononciation par `--prononcer "Exemplo=Exemplau"` ; le script fait le remplacement dans le texte envoyé à la voix.
  - **Contrôle** : `ecarts-voix.py` compare la transcription au texte écrit normal ; passe-lui `--prononcer "Exemplo=Exemplau"` pour qu'il accepte la forme entendue. Cette option ne change jamais la voix : elle sert seulement à la comparaison.
  - Un nom de domaine (« exemple.com ») est déjà compté comme « exemple point com ».
- Grands montants écrits en lettres si la voix les déforme.
- Pas de longue pause avant la dernière phrase : les silences se placent au montage, pas dans la voix.

## Contrôler chaque bloc
Avec une voix Gemini, `python <skill>/scripts/voix_gemini.py voix.txt voix.wav` fait les étapes 1 à 4 tout seul (génération, transcription, comparaison par la logique de `ecarts-voix.py`, refus d'un bloc de durée anormale, 3 essais au plus) et écrit `voix_controle.md` avec les seuls blocs à écouter (étape 5). `--controle-seul` recontrôle des blocs déjà là, sans clé. Installation et clé : `INSTALLATION.md`, section 8.

1. Génère ou découpe le bloc en `bloc_NN.wav`.
2. Transcris-le en français, **un dossier par bloc** : `npx hyperframes transcribe bloc_NN.wav --language fr -d t_NN --json`. Le transcript s'appelle toujours `transcript.json` et chaque appel écrase le précédent du même dossier : sans `-d`, le contrôle du bloc 2 lirait celui du bloc 3. `-o` ne vaut que pour les sous-titres SRT ou VTT. Moteur (HyperFrames 0.10.4) : Parakeet s'il est installé, choisi d'office, et `--model` est alors ignoré ; Whisper sinon, ou avec `--engine whisper --model small --language fr`. Le JSON de sortie dit lequel a servi (`"engine"`).
3. Compare au texte : `python <skill>/scripts/ecarts-voix.py bloc_NN.txt t_NN/transcript.json [--prononcer "Marque=Écriture"]`. Il liste les mots sautés, ajoutés ou remplacés avec leur temps.
4. Un bloc en écart est régénéré seul, **3 essais au plus** ; on garde le meilleur.
5. À l'humain, on ne rapporte **que les passages qui restent douteux** (numéro de bloc, temps, ce qui a été entendu), pour qu'il n'écoute que ceux-là. Jamais « la voix est parfaite » : le contrôle est automatique et imparfait.

## Pièges connus
- **Premiers mots sautés** : la synthèse avale parfois le début d'un bloc. Le script le signale à part ; vérifie toujours la première seconde de chaque bloc.
- **Chiffres mal transcrits** : la transcription se trompe souvent sur les nombres, même quand la voix est juste. Un écart sur un nombre est marqué « à revérifier » : réécoute le passage (ou retranscris une fenêtre courte autour) avant de régénérer. Seul un écart confirmé justifie une régénération.
- **Homophones** (« dort » / « d'or ») : écart signalé, souvent sans gravité ; tranche à l'oreille.
- **Consigne de style lue à voix haute** : un bloc nettement plus long que prévu est suspect.
- **Fin** : tiens le dernier écran au moins 1,5 s après la fin de la dernière phrase.

## Assembler les prises
```bash
python <skill>/scripts/assembler_voix.py <dossier-des-blocs> -o voix.wav --silence 0.6
python <skill>/scripts/assembler_voix.py bloc_01.wav bloc_02.wav bloc_03.wav -o voix.wav --silences 0.5,0.8
```
Il prend les blocs dans l'ordre (`bloc_*.wav` du dossier, ou la liste donnée), retire les silences de début et de fin de chaque bloc en gardant 0,1 s (`--marge`, `--seuil -45` dB, `--sans-rognage` pour garder le bloc tel quel), égalise leur niveau (volume intégré mesuré par loudnorm, puis gain linéaire vers `--niveau -18` LUFS, sans compresser ; un bloc dont le pic dépasserait -1 dBTP est moins remonté, et le JSON le dit), puis les met bout à bout avec le silence voulu entre deux blocs (`--silence` partout, ou `--silences` une valeur par jointure ; `--debut` et `--fin` en tête et en queue). Il écrit `voix.wav` (mono, 48 kHz) et `voix_blocs.json` : début, fin, durée et gain de chaque bloc dans `voix.wav`, pour caler les plans.
- Le volume final de la vidéo (-16 à -14 LUFS) se règle au mixage par `assembler.py`, pas ici.
- Coupe uniquement dans les silences, jamais dans un mot : si un bloc commence ou finit par un souffle que le rognage garde, baisse `--seuil` ou recoupe ce bloc avant.
- Un écart régulier entre blocs (0,5 à 0,8 s) ; plus long seulement pour une respiration voulue.
- Pour remplacer une seule ligne d'une voix déjà calée : coupe dans les silences qui l'entourent, recalcule les temps des lignes suivantes et retranscris la ligne remplacée.
- Après l'assemblage : transcription complète (étape de calage), qui sert aussi de dernier contrôle : `npx hyperframes transcribe voix.wav --language fr -d transcription-voix --json`, puis `ecarts-voix.py voix.txt transcription-voix/transcript.json`.
