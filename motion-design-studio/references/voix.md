# La voix : contrôle bloc par bloc et assemblage

Une voix générée se trompe sans prévenir : mot sauté, chiffre dit autrement, consigne lue à voix haute, improvisation. On ne cale rien sur une voix qu'on n'a pas contrôlée. Une voix enregistrée par l'humain passe par le même contrôle (il arrive qu'une phrase manque).

## Écrire pour l'oreille
- Blocs de 1 à 4 phrases, séparés par une ligne vide. Une idée par phrase.
- Noms propres écrits comme ils se prononcent (voir `regles.md`), sigles épelés si la voix les lit mal.
- Grands montants écrits en lettres si la voix les déforme.
- Pas de longue pause avant la dernière phrase : les silences se placent au montage, pas dans la voix.

## Contrôler chaque bloc
Avec une voix Gemini, `python <skill>/scripts/voix_gemini.py voix.txt voix.wav` fait les étapes 1 à 4 tout seul (génération, transcription, comparaison par la logique de `ecarts-voix.py`, refus d'un bloc de durée anormale, 3 essais au plus) et écrit `voix_controle.md` avec les seuls blocs à écouter (étape 5). `--controle-seul` recontrôle des blocs déjà là, sans clé. Installation et clé : `INSTALLATION.md`, section 8.

1. Génère ou découpe le bloc en `bloc_NN.wav`.
2. Transcris-le en français : `npx hyperframes transcribe bloc_NN.wav --model small --language fr --json` (le transcript est écrit dans le dossier du projet ; le JSON de sortie donne son chemin).
3. Compare au texte : `python <skill>/scripts/ecarts-voix.py bloc_NN.txt transcript.json`. Il liste les mots sautés, ajoutés ou remplacés avec leur temps.
4. Un bloc en écart est régénéré seul, **3 essais au plus** ; on garde le meilleur.
5. À l'humain, on ne rapporte **que les passages qui restent douteux** (numéro de bloc, temps, ce qui a été entendu), pour qu'il n'écoute que ceux-là. Jamais « la voix est parfaite » : le contrôle est automatique et imparfait.

## Pièges connus
- **Premiers mots sautés** : la synthèse avale parfois le début d'un bloc. Le script le signale à part ; vérifie toujours la première seconde de chaque bloc.
- **Chiffres mal transcrits** : la transcription se trompe souvent sur les nombres, même quand la voix est juste. Un écart sur un nombre est marqué « à revérifier » : réécoute le passage (ou retranscris une fenêtre courte autour) avant de régénérer. Seul un écart confirmé justifie une régénération.
- **Homophones** (« dort » / « d'or ») : écart signalé, souvent sans gravité ; tranche à l'oreille.
- **Consigne de style lue à voix haute** : un bloc nettement plus long que prévu est suspect.
- **Fin** : tiens le dernier écran au moins 1,5 s après la fin de la dernière phrase.

## Assembler les prises
- Égalise le niveau des blocs (même niveau moyen sur les passages parlés) avant de les mettre bout à bout.
- Coupe uniquement dans les silences, jamais dans un mot ; garde un court silence avant (environ 0,1 s) et après chaque bloc.
- Un écart régulier entre blocs (0,5 à 0,8 s) ; les respirations parasites en fin de bloc sont retirées.
- Pour remplacer une seule ligne d'une voix déjà calée : coupe dans les silences qui l'entourent, recalcule les temps des lignes suivantes et retranscris la ligne remplacée.
- Après l'assemblage : transcription complète (étape de calage), qui sert aussi de dernier contrôle.
