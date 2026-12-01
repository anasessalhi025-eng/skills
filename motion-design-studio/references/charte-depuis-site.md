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
- `charte.css` : les variables des constructeurs (`--fond`, `--surface`, `--texte`, `--texte-doux`, `--accent`, `--accent-2`, `--accent-texte`, `--sur-accent`, `--police-titres`, `--police-texte`, `--graisse-titres`, `--graisse-texte`, `--rayon`) et les `@font-face` des polices téléchargées ;
- `charte.md` : la charte lisible, chaque valeur avec sa source et son statut, les contrastes, le logo, et un bloc prêt à recopier dans `regles.md` ;
- `apercu.html` : une page de contrôle (nuancier, titre, texte doux, carte, bouton, chiffre en accent, logo) ;
- `marque/` : `logo.*`, ses variantes et les polices.

Statuts : **[M] mesuré** (lu tel quel sur le site) ; **[S] supposé, à confirmer** (déduit) ; **forcé** (option).

### Comment les couleurs sont choisies
| Rôle | Règle |
|---|---|
| Fond | fond des sections, pondéré par leur hauteur. On reprend celui du site, clair ou sombre : jamais de fond imposé |
| Surface | autre fond neutre proche du fond (sections alternées, cartes), sinon dérivé du fond |
| Texte | couleur des titres si elle atteint 7:1 sur le fond, sinon texte le plus fréquent assez lisible |
| Texte doux | gris le plus fréquent entre 4,5:1 et le contraste du texte |
| Accent | 1. variable CSS nommée brand, primary ou accent **et réellement présente sur la page** ; 2. fond des boutons ; 3. couleur de lien la plus fréquente ; 4. couleur vive la plus fréquente dans les captures |
| Accent 2 | couleur vive suivante, d'une teinte différente d'au moins 25 degrés : toujours [S] |
| Accent texte | l'accent s'il atteint 4,5:1 sur le fond, sinon la même teinte assombrie (ou éclaircie sur fond sombre) jusqu'à 4,5:1 |
| Sur accent | blanc, texte ou fond : celui qui contraste le plus sur un aplat d'accent |

Pourquoi « réellement présente » : beaucoup de sites gardent les variables d'un modèle (`--primary` bleu par défaut) qu'ils n'utilisent pas. Le script les écarte et le dit dans `charte.md`.

Options : `--accent "#2B6CB0"` force l'accent, `--fond "#F5F7FA"` force le fond. Les contrastes sont recalculés.

### Logo
La capture marque « logo » tout SVG placé dans un en-tête ou un lien d'accueil, y compris les logos des clients affichés en référence. Le script retient le SVG qui a la même `viewBox` qu'un élément de la page libellé « logo » ou au nom de la marque, puis celui qui contient le nom de la marque, puis un fichier `logo-*` à la racine, puis l'icône du site. Il ne copie pas les autres candidats. Sans signe sûr, il écrit « Logo incertain » : ouvre `marque/logo.*` et remplace-le par le bon fichier.

## 3. Relire avec l'humain
Ouvre `apercu.html` dans Chrome (ou capture-le) et montre-le avec `charte.md`. Questions à lui poser, et seulement celles-là :
- Ce logo est-il le bon, dans sa version principale ?
- Cet accent est-il ta couleur de marque ? (surtout s'il est [S] ou si le site en a plusieurs)
- Fond clair du site, ou autre fond pour les vidéos ?
- La police est-elle sous licence pour la vidéo ? (si le script l'a signalée)

Corrige par les options (`--accent`, `--fond`) ou en remplaçant le fichier dans `marque/`, puis relance le script : ne retouche pas `charte.css` à la main sans le noter dans `charte.md`.

## 4. Recopier dans `regles.md`
Copie le bloc « À recopier dans la section Charte de regles.md » de `charte.md` dans la section Charte de `<skill>/regles.md`. Ajoute les interdits visuels de la personne. Désormais, `regles.md` fait foi.

## 5. Brancher dans le projet
- Copie `charte.css` et `marque/` dans `shared/` du projet vidéo (les chemins des polices sont relatifs : `marque/polices/...`).
- Chaque composition charge `shared/charte.css` et n'utilise que ses variables : `background: var(--fond)`, `color: var(--texte)`, `font-family: var(--police-titres)`. **Aucune couleur ni police en dur hors de la charte.**
- Une seule couleur d'accent par image (`grammaire-mouvement.md`). `--accent-2` reste rare.
- Un mot ou un chiffre en accent sur le fond prend `--accent-texte` ; un texte posé sur un aplat d'accent prend `--sur-accent`.
- Contrôle : `npx hyperframes snapshot` sur un plan, puis comparaison avec `apercu.html`.

## Limites
- **Site derrière une connexion** : la capture ne voit que les pages publiques. Scanne la page d'accueil publique, ou donne les couleurs à la main (`--accent`, `--fond`).
- **Polices payantes** : elles ne sont souvent pas téléchargeables, ou le sont sous une licence limitée au site. Le script le signale et propose une police libre proche (Inter, Source Serif 4 ou JetBrains Mono selon le genre), marquée [S]. Une police téléchargée reste sous sa licence : vérifie le droit d'usage en vidéo avant de publier.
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
