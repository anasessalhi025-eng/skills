# Capturer tes écrans : le prompt à copier

La voie la plus simple. Tu ouvres ton app dans Chrome, connecté à ton **compte de démo**, puis tu donnes le prompt ci-dessous à l'un de ces outils :
- **Claude Code** avec l'extension Claude in Chrome connectée ;
- **Cowork** (Claude Desktop), qui pilote Chrome et enregistre les fichiers ;
- **l'extension Claude in Chrome** seule : elle prépare chaque écran ; si elle ne peut pas enregistrer de fichier, c'est toi qui captures (voir « Capturer à la main », plus bas).

Tu n'as rien à installer de plus. Pour un parcours long à refaire souvent, le script `scripts/capturer.js` existe aussi (`references/captures.md`, point 8) : c'est l'option avancée.

## Avant
1. Un compte de démo avec des données fictives. Jamais un vrai client, jamais ton compte perso.
2. Connecte-toi toi-même. L'agent ne tape jamais de mot de passe.
3. Chrome en plein écran, zoom à 100 %, extensions inutiles désactivées, notifications coupées.
4. Écris la liste de tes écrans, dans l'ordre de la vidéo (une ligne par écran, avec l'action à montrer). Exemple :
   ```
   01 tableau-de-bord : la page d'accueil après connexion
   02 creer-projet : le formulaire « Nouveau projet », rempli avec « Projet démo »
   03 resultat : la page du projet créé
   ```

## Le prompt
Copie tout le bloc, remplace ce qui est entre crochets, colle-le.

```
Tu vas capturer les écrans de mon app pour une vidéo motion design. Je suis déjà connecté à un compte de démo dans l'onglet ouvert.

Écrans à capturer, dans l'ordre :
[colle ta liste ici]

Dossier de sortie : [chemin du dossier captures de ton projet vidéo]

Règles :
1. Sécurité : ne tape jamais de mot de passe. Ne clique sur rien qui supprime, envoie, paie, invite quelqu'un ou modifie les réglages du compte sans me demander d'abord. Remplir un formulaire de démo et l'enregistrer : demande-moi une fois avant le premier.
2. Avant chaque capture : ferme ou masque les bandeaux cookies, bulles de chat, notifications et pop-ups ; retire le focus (clic dans une zone vide) ; mets le pointeur hors de l'écran ; attends que la page soit complètement chargée (pas de squelettes gris, pas d'animation en cours, polices chargées).
3. Taille : mesure d'abord innerWidth, innerHeight et devicePixelRatio de l'onglet et dis-les-moi. Vise au moins 1920 px de large pour l'image finale. Si l'image est plus petite, dis-le plutôt que de l'agrandir.
4. Fidélité : capture l'écran tel qu'il est. Ne modifie aucun texte, aucun chiffre, aucun libellé de l'app. Une page plus haute que l'écran : capture-la en plusieurs morceaux qui se chevauchent, nommés -a, -b, -c.
5. Données : si un écran montre un nom, un email, un numéro ou toute donnée qui semble réelle, arrête-toi et signale-le moi avant de capturer.
6. Enregistre chaque capture en PNG sous le nom « NN-nom.png » de ma liste. Si tu ne peux pas enregistrer de fichier, prépare l'écran, dis-moi « prêt pour NN-nom » et attends que je capture moi-même.
7. À la fin, écris captures.md dans le dossier : pour chaque image, son nom, sa taille en pixels, l'URL, les libellés exacts visibles (boutons, titres, champs) et ce que tu as masqué. Les libellés serviront mot pour mot dans la voix et les sous-titres.
8. Termine par la liste de ce qui t'a posé problème.
```

## Capturer à la main (si l'outil ne peut pas enregistrer)
Chrome le fait tout seul, sans extension, à la bonne définition :
1. Ouvre les outils de développement : `F12` (Mac : `Cmd + Option + I`).
2. Pour doubler la définition : clique l'icône téléphone et tablette (`Ctrl + Shift + M`), choisis « Responsive », règle par exemple 1440 × 900, et mets « DPR » à 2 (menu « ⋮ » de la barre, « Add device pixel ratio » s'il n'apparaît pas).
3. `Ctrl + Shift + P` (Mac : `Cmd + Shift + P`), tape `screenshot`, puis :
   - « Capture screenshot » pour l'écran visible ;
   - « Capture full size screenshot » pour toute la page ;
   - « Capture node screenshot » pour un seul élément sélectionné.
4. Renomme le fichier téléchargé « NN-nom.png » et range-le dans `captures/`.

## Après
Donne le dossier `captures/` et `captures.md` au réalisateur du skill. Il contrôle chaque image (libellés exacts, rien de personnel, rien d'étranger au produit) avant de construire.
