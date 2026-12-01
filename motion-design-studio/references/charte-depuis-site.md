# Tirer sa charte graphique de son site

Quand `regles.md` n'a pas encore de charte, on la lit sur le site de la personne : couleurs, polices, logo, coins arrondis. Les vidéos l'appliquent ensuite toutes seules par `charte.css`. Rien n'est inventé : chaque valeur dit d'où elle vient.

## 1. Scanner le site
Depuis le dossier du projet vidéo (HyperFrames installé en version figée, voir `INSTALLATION.md`) :
```bash
npx hyperframes capture https://ton-site.example -o capture-site --skip-vision
```
- Prends la page qui porte le mieux la marque : l'accueil, en général. Une page de documentation a souvent les couleurs d'un modèle de site, pas celles de la marque.
- Compte une à deux minutes. Le dossier `capture-site/` contient les styles relevés (`extracted/`), les polices et logos téléchargés (`assets/`) et des captures d'écran (`screenshots/`).
- `--skip-vision` évite la description des images par une IA : inutile ici.

## 2. Extraire la charte
```bash
python <skill>/scripts/charte_depuis_site.py capture-site --sortie charte
```
Il écrit dans `charte/` :
- `charte.css` : les variables des constructeurs (`--fond`, `--surface`, `--texte`, `--texte-doux`, `--accent`, `--accent-2`, `--accent-texte`, `--sur-accent`, `--police-titres`, `--police-texte`, `--graisse-titres`, `--graisse-texte`, `--rayon`, et `--rayon-pilule` si les boutons du site sont en pilule) et les `@font-face` des polices téléchargées ;
- `charte.md` : la charte lisible, chaque valeur avec sa source et son statut, les contrastes, le logo, et un bloc prêt à recopier dans `regles.md` ;
- `apercu.html` : une page de contrôle (nuancier, titre, texte doux, carte, bouton, chiffre en accent, logo, et les candidats logo quand le logo est deviné) ;
- `marque/` : `logo.*`, ses variantes, les polices, et `candidats/` quand le logo est deviné.

Statuts : **[M] mesuré** (lu tel quel sur le site) ; **[S] supposé, à confirmer** (déduit) ; **forcé** (option).

### Comment les couleurs sont choisies
| Rôle | Règle |
|---|---|
| Fond | fond des sections, pondéré par leur hauteur. On reprend celui du site, clair ou sombre : jamais de fond imposé |
| Surface | autre fond neutre proche du fond (sections alternées, cartes), sinon dérivé du fond |
| Texte | couleur des titres si elle atteint 7:1 sur le fond, sinon texte le plus fréquent assez lisible |
| Texte doux | gris le plus fréquent entre 4,5:1 et le contraste du texte |
| Accent | 1. variable CSS nommée brand, puis primary, puis accent, **distincte du fond et réellement présente sur la page** (une encre sombre est acceptée) ; 2. fond des boutons principaux (CTA) ; 3. couleur des liens ; 4. couleur de texte vive fréquente [S] ; 5. couleur vive des captures [S]. Si la variable est une encre et que les boutons sont d'une couleur vive, les boutons l'emportent |
| Couleurs écartées | couleurs de service : étoiles d'avis, badges, alertes, pied de page (repérées dans le balisage de la page), valeurs des variables destructive, warning, error, success ; variables de graphiques, d'anneau de focus ou de barre latérale jamais candidates. Chaque écart est noté dans `charte.md` |
| Marque monochrome | quand l'accent retenu est une encre (noir, gris, blanc), `charte.md` le dit : « marque monochrome, accent = encre ». C'est un choix du site, pas une erreur : le relief vient des tailles et des aplats. Pour une couleur, `--accent` |
| Accent 2 | couleur vive suivante, d'une teinte différente d'au moins 25 degrés : toujours [S] |
| Accent texte | l'accent s'il atteint 4,5:1 sur le fond, sinon la même teinte assombrie (ou éclaircie sur fond sombre) jusqu'à 4,5:1 |
| Sur accent | blanc, texte ou fond : celui qui contraste le plus sur un aplat d'accent |
| Rayon | rayon des cartes et encarts (valeur la plus fréquente, sinon médiane), sinon des boutons, sinon médian relevé. Pilules ignorées (999 px ou plus, ou au moins la moitié de la hauteur) ; plafond 24 px ([S] au-delà) ; défaut 12 px [S]. `--rayon-pilule: 999px` en plus si la plupart des boutons sont en pilule |

Pourquoi « réellement présente » : beaucoup de sites gardent les variables d'un modèle (`--primary` bleu par défaut) qu'ils n'utilisent pas. Le script les écarte et le dit dans `charte.md`.

Options : `--accent "#2B6CB0"` force l'accent, `--fond "#F5F7FA"` force le fond, `--rayon 12px` force le rayon. Les contrastes sont recalculés.

### Logo
La capture nomme `logo-*` tout SVG placé dans un en-tête ou un lien d'accueil : on y trouve aussi des icônes d'interface (chevron d'un menu) et les logos des clients affichés en référence. Le script :
1. écarte les icônes : classes lucide, icon, chevron, arrow..., petits carrés de 24 px masqués (`aria-hidden`) ou en trait, viewBox des jeux d'icônes (24 × 24, 20 × 20, 16 × 16), tracé unique très court ;
2. relit `extracted/page.html` et cherche l'image ou le SVG placé dans le lien vers l'accueil (`/`, l'adresse du site ou `/fr`), puis dans l'en-tête ou la navigation ; il le retrouve parmi les fichiers téléchargés par ses dimensions ou son tracé ;
3. favorise un texte alternatif ou un `aria-label` au nom du site, un fichier `logo-*` à la racine des assets, un format en longueur.

Statut : **[M]** seulement si le logo est dans le lien d'accueil ou l'en-tête **et** porte le nom du site ; sinon **[S]**, jamais [M] pour un logo deviné. Dans ce cas, `marque/candidats/` est toujours rempli (jusqu'à 4 fichiers) : les meilleurs candidats classés, puis le fichier retenu, les fichiers `logo-*` écartés comme icônes (un logo carré y tombe parfois) et les icônes du site ; ils sont listés dans `charte.md` et montrés dans `apercu.html`. S'il n'y en a aucun, `charte.md` le dit (« aucun candidat trouvé ») et tu déposes le logo toi-même : fais choisir l'humain, copie le bon fichier en `marque/logo.*`. Un logo en `currentColor` (sans couleur écrite) prend la couleur du texte dans `apercu.html` ; dans la vidéo, insère-le dans la page avec `color: var(--texte)`, sinon il sort noir.

## 3. Relire avec l'humain
Ouvre `apercu.html` dans Chrome (ou capture-le) et montre-le avec `charte.md`. Questions à lui poser, et seulement celles-là :
- Ce logo est-il le bon, dans sa version principale ?
- Cet accent est-il ta couleur de marque ? (surtout s'il est [S] ou si le site en a plusieurs)
- Fond clair du site, ou autre fond pour les vidéos ?
- La police est-elle sous licence pour la vidéo ? (si le script l'a signalée)

Corrige par les options (`--accent`, `--fond`) ou en remplaçant le fichier dans `marque/`, puis relance le script : ne retouche pas `charte.css` à la main sans le noter dans `charte.md`.

## 4. Recopier dans `regles.md`
`regles.md` vit **dans le dossier du projet vidéo** (à côté de `capture-site/` et `charte/`) : c'est lui qui fait foi. `<skill>/regles.md` ne sert que de règles par défaut pour tous les projets, quand le projet n'en a pas. Si le projet n'a pas encore le sien, copie `<skill>/regles.exemple.md` (ou `<skill>/regles.md` s'il existe) en `regles.md` dans le projet. Copie ensuite le bloc « À recopier dans la section Charte de regles.md » de `charte.md` dans sa section Charte et ajoute les interdits visuels de la personne.

## 5. Brancher dans le projet
- Copie `charte.css` et `marque/` dans `shared/` du projet vidéo (les chemins des polices sont relatifs : `marque/polices/...`).
- Chaque composition charge `shared/charte.css` et n'utilise que ses variables : `background: var(--fond)`, `color: var(--texte)`, `font-family: var(--police-titres)`. **Aucune couleur ni police en dur hors de la charte.**
- Une seule couleur d'accent par image (`grammaire-mouvement.md`). `--accent-2` reste rare.
- Un mot ou un chiffre en accent sur le fond prend `--accent-texte` ; un texte posé sur un aplat d'accent prend `--sur-accent`.
- Contrôle : `npx hyperframes snapshot` sur un plan, puis comparaison avec `apercu.html`.

## Limites
- **Site derrière une connexion** : la capture ne voit que les pages publiques. Scanne la page d'accueil publique, ou donne les couleurs à la main (`--accent`, `--fond`).
- **Polices payantes** : elles ne sont souvent pas téléchargeables, ou le sont sous une licence limitée au site. Le script le signale et propose une police libre proche (Inter, Source Serif 4 ou JetBrains Mono selon le genre), marquée [S]. Une police téléchargée reste sous sa licence : vérifie le droit d'usage en vidéo avant de publier.
- **Polices découpées en sous-ensembles** : beaucoup de sites servent une police en plusieurs fichiers (latin, cyrillique, grec, vietnamien), chacun déclaré avec un `unicode-range`. La capture n'enregistre pas toujours le fichier latin. Le script reprend le `unicode-range` de chaque fichier (lu dans `page.html`) et vérifie qu'un fichier couvre le latin de base (A à Z). S'il manque, il télécharge le sous-ensemble latin déclaré par le site (`--sans-reseau` pour l'interdire). À défaut, il n'écrit aucun `@font-face` pour cette police et l'alerte en tête de `charte.md` : [S], police à fournir, ou police HyperFrames équivalente. Attention : HyperFrames 0.10.4 connaît Inter, Montserrat, Roboto... par leur nom dans l'aperçu et les snapshots, mais un rendu testé sans fichier est sorti en police système. Pour être sûr, fournis le fichier latin avec son `@font-face`, et contrôle la police sur une image du rendu (`ffmpeg -ss 13 -i pilote.mp4 -frames:v 1 image.png`), pas seulement sur un snapshot. Sans cette précaution, la vidéo passe en police système sans aucune erreur.
- **Polices système** (system-ui, Segoe UI, Roboto, Helvetica...) : rien à télécharger ; le rendu dépend de la machine. Pour un rendu identique partout, charge une police libre proche dans `shared/`.
- **Couleurs portées par des images** (photos, illustrations, dégradés en image) : non lues comme couleurs du site. Seule la fréquence dans les captures les approche, en [S].
- **Dégradés et transparences** : ignorés ; seules les couleurs pleines comptent.
- **Thème sombre automatique** : la capture voit le thème du navigateur de capture. Si ton site a deux thèmes, choisis celui de tes vidéos avec `--fond`.

## Ce qu'on ne prend jamais
- Le contenu du site : textes, titres, chiffres, témoignages. Le script ne les recopie pas ; ne les reprends pas dans la vidéo.
- Les images de contenu : photos, captures de produit du site, illustrations.
- Les logos et images de clients ou de partenaires affichés sur le site.
- Une police dont la licence ne couvre pas la vidéo.

Le dossier `capture-site/`, `charte/` et `marque/` restent dans le projet vidéo, jamais dans le skill ni dans un dépôt public.
