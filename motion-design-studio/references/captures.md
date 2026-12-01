# Capturer le vrai produit avec Chrome

Une démo ou un tutoriel montre l'écran tel qu'il est. On ne recrée pas l'interface de mémoire : on la capture, nette, propre, sans rien de personnel. À lire avant toute vidéo qui montre le produit (type « démo fidèle », voir `demo-produit.md`).

## 1. Avant de capturer
- **Compte de démo seulement.** Un compte ou un espace de test, rempli de données fictives (« Compte démo », « Client exemple », montants ronds inventés). Jamais de vraies données de client à l'écran, même floutées : une capture circule, un flou se retire.
- **L'humain se connecte lui-même.** L'agent ne tape jamais de mot de passe et n'en écrit aucun dans un fichier. Avec le script : `--connexion` (voir plus bas).
- **Rien qui modifie le compte sans accord.** Enregistrer, valider, envoyer, importer, supprimer : demande l'accord écrit de l'humain avant chaque clic de ce genre. Préfère un nouvel onglet à l'abandon d'un formulaire en cours.
- **Le parcours d'abord.** Écris la liste des écrans dans l'ordre réel de l'application (menu, onglet, bouton, étape) avec les libellés exacts. Ce sont ces étapes que la vidéo suivra.
- **Personne d'autre sur le compte.** Une session ouverte ailleurs sur le même compte peut déconnecter le navigateur de capture.

## 2. Résolution : viser 2 fois la taille de la vidéo
Une capture à l'échelle 1 devient floue dès qu'on zoome dessus en vidéo.
- **Viewport fixe** : la taille de la fenêtre utile en pixels CSS, la même pour tout le parcours (1920 × 1080 pour un film 16:9, ou la taille d'écran que tu veux montrer, par exemple 1440 × 900).
- **Facteur de pixels 2** (`deviceScaleFactor`, option `--echelle 2`) : une capture 1920 × 1080 sort en 3840 × 2160. C'est la méthode à préférer : la mise en page reste exactement celle de l'écran réel.
- **Zoom CSS** (`html{zoom:1.25}`, action `css`) : seulement quand tu dois agrandir l'interface dans un viewport fixe. Il change la mise en page (colonnes, retours à la ligne) : vérifie que l'écran ressemble encore à l'original. Après un zoom, certaines bibliothèques de graphiques ne se recalculent qu'au redimensionnement : `window.dispatchEvent(new Event('resize'))`.
- **Vérifie la taille réelle** de chaque image (le script l'écrit dans `captures.json` et prévient si elle diffère de largeur × échelle). L'écran d'un portable a souvent un facteur 1,25 ou 1,5 : une capture faite à la main n'a donc pas la taille que tu crois.

## 3. Propreté de l'image
Avant chaque capture (le script le fait tout seul) :
- curseur hors champ, et aucun élément survolé (un bouton survolé change de couleur) ;
- focus retiré (`document.activeElement.blur()`), sinon un champ ou un lien garde un contour ou un fond gris ; curseur de texte masqué ;
- polices chargées (`document.fonts.ready`) et animations finies : une capture prise pendant une transition montre un état intermédiaire ;
- barres de défilement masquées.

À masquer par sélecteur (champ `masquer` du parcours, ou action `hide`) : bandeau cookies, bulle de discussion, notifications (« session bientôt expirée »), bandeau de version d'essai, icônes d'extensions du navigateur, outils d'inspection. Rien de ce qui n'appartient pas au produit ne doit rester. Le profil dédié aux captures n'a pas d'extensions : c'est une raison de plus de ne pas capturer avec ton Chrome de tous les jours.

## 4. Page longue
- **La page défile entière** (le document défile) : capture `"pageEntiere": true`.
- **Une zone défile à l'intérieur de l'application** (cas fréquent : menu fixe à gauche, contenu qui défile dans `main`) : capture `"conteneur": "<sélecteur de la zone>"`. Le script défile la zone par pas de 80 % de sa hauteur, capture chaque tuile, les recolle et **contrôle chaque raccord** (écart moyen des zones communes, de 0 à 255). Au-dessus de 2, il prévient : souvent un en-tête collant répété à chaque tuile, ou une animation pendant le défilement.
- **En-tête collant** : passe-le en `position:relative` (action `css`) pour l'image longue, ou masque-le, puis capture-le à part dans un écran normal.
- Limite : une image recollée ne dépasse pas 32 000 px de haut. Au-delà, capture en plusieurs parties ou baisse l'échelle.
- Recollage à la main (tuiles faites avec une autre méthode) : décalage de chaque tuile = défilement × échelle, contrôlé par la zone commune entre deux tuiles (écart moyen sous 2), et chaque tuile collée à partir du milieu de la zone commune (ni coin arrondi, ni ombre de bord).

## 5. Nommer et ranger
- Un fichier par étape du parcours, numéroté dans l'ordre : `01-tableau-de-bord.png`, `02-liste-des-rapports.png`, `03-formulaire-rempli.png`. Une variante prend une lettre : `03b-carte-formulaire.png`.
- Le nom dit ce qu'on voit, avec les mots de l'interface.
- Les captures restent dans le dossier du projet vidéo (`captures/`), jamais dans le dossier du skill, et ne partent pas dans un dépôt public.
- `captures.json` garde pour chaque image : nom, étape, type, taille en pixels, échelle, url.

## 6. Contrôler chaque capture
Ouvre chaque image (ou une planche) et vérifie :
- **les libellés** : exactement ceux de l'application, à la lettre (majuscules, accents, ponctuation) ; la voix et les encarts reprendront ces mots ;
- **rien d'inventé** : pas de bouton, champ ou chiffre qui n'existe pas dans cet état de l'écran ; un chiffre cité vient d'une seule capture, jamais mélangé entre deux passages ;
- **rien de personnel** : nom d'utilisateur, adresse, identifiant, numéro d'entreprise, autres dossiers dans une liste, photo de profil ;
- **rien d'étranger** : bulle, extension, notification, curseur ;
- **la netteté** : taille attendue, pas d'état intermédiaire d'animation, pas de contenu à moitié chargé (squelettes gris, compteurs à zéro).

## 7. Anonymiser ce qui reste
Si une donnée réelle ne peut pas être évitée à la source :
1. Garde l'original dans un dossier `originaux/` du projet, jamais publié.
2. Remplace le texte par un texte fictif de même longueur, dans la même police, la même taille et la même couleur, sur le fond d'origine (ou change la valeur dans la page avant la capture, action `css` ou outil de développement).
3. Évite le flou et la pixellisation sur un texte : ils attirent l'œil et se devinent parfois.
4. Dis à l'humain ce qui a été retouché, capture par capture.

## 8. Deux façons de capturer

La voie la plus simple, sans rien installer : le prompt à copier dans Claude in Chrome ou Cowork, et la capture à la main avec les outils de Chrome, dans `references/prompt-captures.md`. Les deux voies ci-dessous servent quand on veut aller plus loin.

### Le script fourni (option avancée : parcours long ou à refaire souvent)
`<skill>/scripts/capturer.js` pilote le Chrome installé avec Playwright. Installation : `INSTALLATION.md`.
```bash
# Une fois : se connecter à la main au compte de démo, dans un profil dédié
node <skill>/scripts/capturer.js parcours.json --profil profil-captures --connexion
# Puis, autant de fois que nécessaire : le parcours complet, sans mot de passe
node <skill>/scripts/capturer.js parcours.json --profil profil-captures --echelle 2 --sortie captures
```
Le parcours est un fichier JSON (modèle : `<skill>/exemples/parcours.exemple.json`) :

| Action | Champs | Fait |
|---|---|---|
| `goto` | `url` (absolue ou relative à la page) | ouvre une page, vérifie qu'on n'est pas renvoyé sur la connexion |
| `click` | `selecteur`, ou `texte` (exact), ou `role` + `nom` | clique |
| `fill` | cible + `valeur` | remplit un champ (refuse un champ mot de passe) |
| `press` | `touche` (`Escape`, `Enter`...) | appuie sur une touche |
| `wait` | `ms`, `selecteur` ou `texte` | attend un délai ou un élément visible |
| `hide` | `selecteurs` (liste), `retirer` (vrai : `display:none`) | masque jusqu'à la fin du parcours |
| `css` | `regles` | ajoute du CSS (zoom, en-tête collant) jusqu'à la fin du parcours |
| `reinitialiser` | | retire ce qu'ont ajouté `hide` et `css` |
| `scroll` | `vers` (élément), ou `y` (+ `selecteur` d'une zone) | fait défiler |
| `capture` | `nom`, et au choix `pageEntiere`, `element` ou `conteneur` | capture l'écran, la page, un élément ou une zone en tuiles |

Champs généraux : `url`, `largeur`, `hauteur`, `echelle`, `masquer`, `css`, `pageDeConnexion` (sélecteur qui signale la page de connexion ; `null` pour ne pas vérifier), `pointeurRepos` (`[x, y]` où poser le pointeur avant chaque capture), `pause` (ms après la préparation, 300 par défaut), `barresDeDefilement` (vrai pour les garder).

En cas d'échec, le script nomme l'étape, garde l'état de la page dans `_erreur-etape-NN.png` et s'arrête. Code de sortie : 0 si tout va bien, 2 s'il y a des avertissements à regarder (taille, raccord), 1 en cas d'erreur.

### L'extension Claude in Chrome (dans ta propre session)
Pratique pour un écran isolé ou pour explorer le parcours avant d'écrire le JSON. L'agent pilote un onglet de ton Chrome, où tu es déjà connecté.
- L'agent mesure d'abord la taille réelle de l'onglet (`innerWidth`, `innerHeight`, `devicePixelRatio`) : une capture d'onglet est souvent en pixels CSS, donc plus petite que l'écran.
- Pour monter en définition : zoom CSS injecté et assemblage de tuiles (même contrôle des raccords qu'au point 4).
- Il injecte la même feuille de capture (masquages, focus, barres de défilement), retire le focus et pose le pointeur hors champ avant chaque capture.
- Ton profil a des extensions et des notifications : vérifie chaque image (point 6).
- Il ne clique pas sur ce qui modifie le compte sans ton accord, et ne tape jamais de mot de passe.

## 9. Pièges
- **Session expirée** : le script s'arrête dès qu'il voit la page de connexion. Relance `--connexion`, puis le parcours.
- **Capture qui expire** (délai dépassé, page figée après un changement de CSS) : attendre 3 s et recommencer ; le script réessaie deux fois.
- **Animation en cours** : capture d'un état intermédiaire (carte à moitié transparente, compteur qui défile). Attends un élément de l'état final (`wait` + `texte`), puis capture.
- **Contenu chargé en différé** : squelettes gris, graphiques vides. Attends un texte de l'état chargé plutôt qu'un délai fixe.
- **Un clic qui ne fait rien** : la cible est masquée par un bandeau (cookies, bulle). Masque le bandeau d'abord.
- **Deux éléments pour un même sélecteur** : le script refuse de deviner. Rends le sélecteur plus précis ou passe par `texte` ou `role` + `nom`.
- **Profil déjà ouvert** : un profil ne s'ouvre que dans un Chrome à la fois. Ferme la fenêtre de connexion avant de lancer le parcours.
- **Fenêtres de confirmation masquées** : une règle `hide` trop large (une classe de modale) masque aussi les confirmations dont tu as besoin. Masque au plus juste, ou `reinitialiser` avant le clic.
- **Écran du portable** : une capture faite à la main sur un écran à 125 % n'a pas la taille attendue. Mesure toujours.
