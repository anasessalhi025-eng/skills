#!/usr/bin/env node
'use strict';
/*
Capture les vrais écrans d'une application web avec Chrome, en suivant un parcours décrit en JSON.

Usage :
  node capturer.js <parcours.json> [--sortie captures] [--profil profil-chrome] [--connexion]
                   [--echelle 2] [--largeur 1920] [--hauteur 1080] [--canal chrome] [--chrome <exécutable>]
                   [--visible] [--delai 15000]

  --connexion   ouvre Chrome en mode visible sur l'url de départ, avec le profil --profil :
                tu te connectes une fois à la main (compte de démo), puis tu appuies sur Entrée.
                Les captures suivantes réutilisent ce profil sans mot de passe.
  --profil      dossier du profil de navigateur dédié aux captures (jamais ton profil Chrome habituel).
  --echelle     facteur de pixels (deviceScaleFactor) : 2 donne une image 3840 x 2160 pour 1920 x 1080.
  --canal       chrome (défaut, le Chrome installé), msedge, ou chromium (navigateur téléchargé par Playwright).
  --chrome      chemin d'un exécutable Chrome précis (remplace --canal).
  --visible     montre la fenêtre pendant le parcours (utile pour mettre au point).

Parcours (voir exemples/parcours.exemple.json) :
  { "url": "https://app.example.com/", "largeur": 1920, "hauteur": 1080, "echelle": 2,
    "pageDeConnexion": "input[type=password]", "masquer": ["#bandeau-cookies"], "etapes": [ ... ] }
  Actions : goto, click, fill, press, wait, hide, css, reinitialiser, scroll, capture.
  Cible d'une action : "selecteur" (CSS), "texte" (texte exact visible) ou "role" + "nom".

Avant chaque capture : feuille de capture réappliquée, focus retiré, pointeur posé hors des boutons,
polices chargées, animations finies (ou figées), barres de défilement masquées.
Écrit <sortie>/<nom>.png et <sortie>/captures.json (nom, étape, taille en pixels, url).
Besoins : Node 18+ et Playwright dans le dossier où tu lances la commande (npm install playwright-core).
Aucun mot de passe dans un parcours : le script refuse de remplir un champ mot de passe.
*/
const fs = require('fs');
const path = require('path');
const readline = require('readline');
const { createRequire } = require('module');
const { pathToFileURL } = require('url');

const ACTIONS = ['goto', 'click', 'fill', 'press', 'wait', 'hide', 'css', 'reinitialiser', 'scroll', 'capture'];

function erreur(msg) {
  console.error('ERREUR : ' + msg);
  process.exit(1);
}

function chargerPlaywright() {
  const bases = [path.join(process.cwd(), 'index.js'), __filename];
  for (const base of bases) {
    for (const nom of ['playwright', 'playwright-core']) {
      try {
        return createRequire(base)(nom);
      } catch (e) {
        if (e.code !== 'MODULE_NOT_FOUND') throw e;
      }
    }
  }
  erreur('Playwright est introuvable.\n' +
    '  Dans le dossier de ton projet vidéo (celui où tu lances cette commande) :\n' +
    '    npm install playwright-core\n' +
    '  playwright-core pilote le Chrome déjà installé et ne télécharge aucun navigateur.\n' +
    '  Voir INSTALLATION.md, section « Playwright ».');
}

function lireOptions(argv) {
  const o = { sortie: 'captures', delai: 15000 };
  const valeurs = ['--sortie', '--profil', '--echelle', '--largeur', '--hauteur', '--canal', '--chrome', '--delai'];
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--aide' || a === '--help' || a === '-h') o.aide = true;
    else if (a === '--connexion') o.connexion = true;
    else if (a === '--visible') o.visible = true;
    else if (valeurs.includes(a)) {
      if (i + 1 >= argv.length) erreur(`${a} attend une valeur`);
      o[a.slice(2)] = argv[++i];
    } else if (a.startsWith('--')) erreur(`option inconnue : ${a} (voir --aide)`);
    else if (!o.parcours) o.parcours = a;
    else erreur(`argument en trop : ${a}`);
  }
  for (const n of ['echelle', 'largeur', 'hauteur', 'delai']) {
    if (o[n] !== undefined) {
      o[n] = Number(o[n]);
      if (!(o[n] > 0)) erreur(`--${n} attend un nombre positif`);
    }
  }
  return o;
}

function aide() {
  const src = fs.readFileSync(__filename, 'utf8');
  console.log(src.split('/*')[1].split('*/')[0].trim());
}

function lireParcours(chemin) {
  let p;
  try {
    p = JSON.parse(fs.readFileSync(chemin, 'utf8'));
  } catch (e) {
    erreur(`parcours illisible (${chemin}) : ${e.message}`);
  }
  if (!p.url) erreur('le parcours doit donner une "url" de départ');
  // Une url sans protocole est un fichier local, relatif au parcours (utile pour tester sur une page HTML).
  if (!/^[a-z][a-z0-9+.-]+:/i.test(p.url)) p.url = pathToFileURL(path.resolve(path.dirname(chemin), p.url)).href;
  if (!Array.isArray(p.etapes)) erreur('le parcours doit avoir une liste "etapes"');
  const noms = new Set();
  p.etapes.forEach((e, i) => {
    const n = `étape ${i + 1}`;
    if (!ACTIONS.includes(e.action)) erreur(`${n} : action « ${e.action} » inconnue (connues : ${ACTIONS.join(', ')})`);
    const cible = e.selecteur || e.texte || e.role;
    if (['click', 'fill'].includes(e.action) && !cible) erreur(`${n} : ${e.action} demande "selecteur", "texte" ou "role"`);
    if (e.action === 'fill' && typeof e.valeur !== 'string') erreur(`${n} : fill demande "valeur" (texte)`);
    if (e.action === 'press' && !e.touche) erreur(`${n} : press demande "touche" (exemple : "Escape")`);
    if (e.action === 'goto' && !e.url) erreur(`${n} : goto demande "url"`);
    if (e.action === 'hide' && !Array.isArray(e.selecteurs)) erreur(`${n} : hide demande "selecteurs" (liste)`);
    if (e.action === 'css' && typeof e.regles !== 'string') erreur(`${n} : css demande "regles" (texte CSS)`);
    if (e.action === 'wait' && !(e.ms || e.selecteur || e.texte)) erreur(`${n} : wait demande "ms", "selecteur" ou "texte"`);
    if (e.action === 'capture') {
      if (!e.nom || /[\\/:*?"<>|]/.test(e.nom)) erreur(`${n} : capture demande un "nom" de fichier simple (exemple : "03-formulaire")`);
      const nom = e.nom.replace(/\.png$/i, '');
      if (noms.has(nom)) erreur(`${n} : le nom « ${nom} » est déjà utilisé dans ce parcours`);
      noms.add(nom);
      const modes = [e.pageEntiere, e.element, e.conteneur].filter(Boolean).length;
      if (modes > 1) erreur(`${n} : choisis un seul mode parmi "pageEntiere", "element" et "conteneur"`);
    }
  });
  return p;
}

function taillePng(buf) {
  return { largeur: buf.readUInt32BE(16), hauteur: buf.readUInt32BE(20) };
}

function cible(page, e, cle) {
  const sel = cle ? e[cle] : (e.selecteur || null);
  if (sel) return page.locator(sel);
  if (!cle && e.texte) return page.getByText(e.texte, { exact: true });
  if (!cle && e.role) return page.getByRole(e.role, e.nom ? { name: e.nom, exact: true } : {});
  return null;
}

const attendre = (ms) => new Promise((r) => setTimeout(r, ms));

async function main() {
  const o = lireOptions(process.argv.slice(2));
  if (o.aide || !o.parcours) {
    aide();
    process.exit(o.aide ? 0 : 1);
  }
  const p = lireParcours(o.parcours);
  const largeur = o.largeur || p.largeur || 1920;
  const hauteur = o.hauteur || p.hauteur || 1080;
  const echelle = o.echelle || p.echelle || 1;
  const repos = p.pointeurRepos || [largeur - 1, hauteur - 1];
  if (o.connexion && !o.profil) erreur('--connexion demande --profil <dossier> : c\'est là que la session est gardée');

  const { chromium } = chargerPlaywright();
  const lancement = { headless: !(o.visible || o.connexion) };
  if (o.chrome) lancement.executablePath = o.chrome;
  else if ((o.canal || 'chrome') !== 'chromium') lancement.channel = o.canal || 'chrome';
  const contexteOpts = { viewport: { width: largeur, height: hauteur }, deviceScaleFactor: echelle };

  let navigateur = null;
  let contexte;
  try {
    if (o.profil) {
      contexte = await chromium.launchPersistentContext(path.resolve(o.profil), { ...lancement, ...contexteOpts });
    } else {
      navigateur = await chromium.launch(lancement);
      contexte = await navigateur.newContext(contexteOpts);
    }
  } catch (e) {
    const m = String(e.message || e);
    if (/is not found|Executable doesn't exist|distribution/i.test(m)) {
      erreur('navigateur introuvable. Installe Google Chrome, ou donne son chemin avec --chrome, ' +
        'ou utilise --canal chromium après « npx playwright install chromium ».\n  Détail : ' + m.split('\n')[0]);
    }
    if (/ProcessSingleton|profile.*in use|user data directory is already in use/i.test(m)) {
      erreur('le profil est déjà ouvert par un autre Chrome. Ferme cette fenêtre, ou choisis un autre --profil.');
    }
    erreur('lancement du navigateur impossible : ' + m.split('\n')[0]);
  }
  const page = contexte.pages()[0] || await contexte.newPage();
  page.setDefaultTimeout(o.delai);

  // Mode connexion : l'humain se connecte lui-même, le script ne voit jamais le mot de passe.
  if (o.connexion) {
    await page.goto(p.url);
    console.log('Connecte-toi dans la fenêtre Chrome qui vient de s\'ouvrir (compte de démo, jamais un compte client).');
    const rl = readline.createInterface({ input: process.stdin, output: process.stdout });
    await Promise.race([
      new Promise((r) => rl.question('Quand la page d\'accueil de l\'application est affichée, appuie sur Entrée ici. ', r)),
      new Promise((r) => contexte.on('close', r)),
    ]);
    rl.close();
    await contexte.close().catch(() => {});
    console.log(`Session gardée dans ${path.resolve(o.profil)}. Lance maintenant le parcours sans --connexion.`);
    return;
  }

  const sortie = path.resolve(o.sortie);
  fs.mkdirSync(sortie, { recursive: true });
  const fichierIndex = path.join(sortie, 'captures.json');
  let index = [];
  if (fs.existsSync(fichierIndex)) {
    try { index = JSON.parse(fs.readFileSync(fichierIndex, 'utf8')); } catch (e) { index = []; }
  }

  // Feuille de capture : rien d'étranger au produit, ni curseur de texte, ni contour de focus.
  const base = [
    '*,*::before,*::after{caret-color:transparent!important}',
    ':focus,:focus-visible{outline:none!important}',
  ];
  if (!p.barresDeDefilement) base.push('*{scrollbar-width:none!important}', '::-webkit-scrollbar{display:none!important}');
  const masquage = (sels, retirer) => sels.map((s) => `${s}{${retirer ? 'display:none' : 'visibility:hidden'}!important}`);
  const fixe = base.concat(masquage(p.masquer || [], false), p.css ? [p.css] : []);
  let ajouts = [];

  async function appliquerCss() {
    const css = fixe.concat(ajouts).join('\n');
    await page.evaluate((texte) => {
      let s = document.getElementById('__feuille_capture');
      if (!s) {
        s = document.createElement('style');
        s.id = '__feuille_capture';
        (document.head || document.documentElement).appendChild(s);
      }
      if (s.textContent !== texte) s.textContent = texte;
    }, css).catch(() => {});
  }

  async function verifierSession() {
    const sel = p.pageDeConnexion === undefined ? 'input[type=password]' : p.pageDeConnexion;
    if (!sel) return;
    const visible = await page.locator(sel).first().isVisible().catch(() => false);
    if (visible) {
      erreur(`une page de connexion est affichée (${page.url()}) : la session a expiré ou n'existe pas.\n` +
        `  Relance : node capturer.js ${o.parcours} --profil ${o.profil || '<dossier>'} --connexion`);
    }
  }

  async function preparer() {
    await page.waitForLoadState('networkidle', { timeout: 5000 }).catch(() => {});
    await appliquerCss();
    await page.evaluate(() => document.fonts.ready.then(() => true)).catch(() => {});
    await page.evaluate(() => { if (document.activeElement && document.activeElement.blur) document.activeElement.blur(); });
    await page.mouse.move(repos[0], repos[1]);
    // Attendre la fin des animations finies (les animations infinies sont figées par la capture).
    const fin = Date.now() + 3000;
    while (Date.now() < fin) {
      const enCours = await page.evaluate(() => document.getAnimations().filter((a) => {
        const t = a.effect && a.effect.getComputedTiming ? a.effect.getComputedTiming() : {};
        return a.playState === 'running' && t.iterations !== Infinity;
      }).length).catch(() => 0);
      if (!enCours) break;
      await attendre(100);
    }
    await attendre(p.pause || 300);
  }

  async function photo(fn) {
    for (let essai = 1; ; essai++) {
      try {
        return await fn();
      } catch (e) {
        if (essai >= 3) throw e;
        console.log(`  capture refusée (${String(e.message).split('\n')[0]}), nouvel essai dans 3 s`);
        await attendre(3000);
        await appliquerCss();
      }
    }
  }

  async function captureTuiles(e) {
    const loc = page.locator(e.conteneur);
    const info = await loc.evaluate((el) => {
      let z = 1;   // zoom CSS cumulé (html{zoom:...} par exemple)
      for (let n = el; n; n = n.parentElement) z *= parseFloat(getComputedStyle(n).zoom) || 1;
      return { sh: el.scrollHeight, ch: el.clientHeight, ratio: window.devicePixelRatio * z };
    });
    if (info.sh <= info.ch) return { buf: await photo(() => loc.screenshot({ animations: 'disabled' })), tuiles: 1 };
    const pas = Math.max(50, Math.floor(info.ch * (e.recouvrement === undefined ? 0.8 : 1 - e.recouvrement)));
    const positions = [];
    for (let y = 0; y < info.sh - info.ch; y += pas) positions.push(y);
    positions.push(info.sh - info.ch);
    const tuiles = [];
    for (const y of positions) {
      const reel = await loc.evaluate((el, v) => { el.scrollTop = v; return el.scrollTop; }, y);
      await preparer();
      const buf = await photo(() => loc.screenshot({ animations: 'disabled' }));
      tuiles.push({ y: reel, data: buf.toString('base64') });
    }
    await loc.evaluate((el) => { el.scrollTop = 0; });
    // Recollage dans une page vierge. Décalage attendu = défilement x pixels par unité CSS, affiné par
    // corrélation sur +/- 12 px (la boîte de l'élément est arrondie au pixel). Chaque tuile n'est collée qu'à
    // partir du milieu de la zone commune (ni coins arrondis, ni ombre du bord). Écart moyen du raccord : 0-255.
    const atelier = await contexte.newPage();
    try {
      const r = await atelier.evaluate(async ({ tuiles, ratio }) => {
        const imgs = await Promise.all(tuiles.map((t) => new Promise((ok, ko) => {
          const i = new Image();
          i.onload = () => ok(i);
          i.onerror = ko;
          i.src = 'data:image/png;base64,' + t.data;
        })));
        const w = imgs[0].naturalWidth;
        const h = imgs[0].naturalHeight;
        const lire = (img) => {
          const t = document.createElement('canvas');
          t.width = w;
          t.height = h;
          const x = t.getContext('2d');
          x.drawImage(img, 0, 0);
          return x.getImageData(0, 0, w, h).data;
        };
        const ecart = (A, B, d, pasL, pasC) => {   // A en haut, B décalé de d lignes plus bas
          let somme = 0;
          let n = 0;
          for (let l = d; l < h; l += pasL) {
            for (let col = 0; col < w; col += pasC) {
              const a = (l * w + col) * 4;
              const b = ((l - d) * w + col) * 4;
              somme += Math.abs(A[a] - B[b]) + Math.abs(A[a + 1] - B[b + 1]) + Math.abs(A[a + 2] - B[b + 2]);
              n += 3;
            }
          }
          return n ? somme / n : 255;
        };
        const px = imgs.map(lire);
        const dec = [0];
        const ecarts = [];
        for (let i = 1; i < imgs.length; i++) {
          const prevu = Math.round((tuiles[i].y - tuiles[i - 1].y) * ratio);
          let meilleur = prevu;
          let mini = Infinity;
          for (let d = Math.max(1, prevu - 12); d <= Math.min(h - 8, prevu + 12); d++) {
            const v = ecart(px[i - 1], px[i], d, 3, 4) + Math.abs(d - prevu) * 0.01;
            if (v < mini) { mini = v; meilleur = d; }
          }
          dec.push(dec[i - 1] + meilleur);
          ecarts.push(ecart(px[i - 1], px[i], meilleur, 1, 2));
        }
        const total = dec[dec.length - 1] + h;
        if (total > 32000) return { trop: total };
        const c = document.createElement('canvas');
        c.width = w;
        c.height = total;
        const g = c.getContext('2d');
        imgs.forEach((img, i) => {
          const coupe = i ? Math.floor((dec[i - 1] + h - dec[i]) / 2) : 0;
          g.drawImage(img, 0, coupe, w, h - coupe, 0, dec[i] + coupe, w, h - coupe);
        });
        return { data: c.toDataURL('image/png').split(',')[1], ecarts };
      }, { tuiles, ratio: info.ratio });
      if (r.trop) throw new Error(`image recollée trop haute (${r.trop} px) : réduis --echelle ou capture en plusieurs parties`);
      return { buf: Buffer.from(r.data, 'base64'), tuiles: tuiles.length, ecarts: r.ecarts };
    } finally {
      await atelier.close();
    }
  }

  let avertissements = 0;
  console.log(`Parcours ${path.basename(o.parcours)} : ${p.etapes.length} étapes, ${largeur} x ${hauteur}, échelle ${echelle}.`);
  await page.goto(p.url);
  await appliquerCss();
  await verifierSession();

  for (let i = 0; i < p.etapes.length; i++) {
    const e = p.etapes[i];
    const n = i + 1;
    try {
      switch (e.action) {
        case 'goto':
          await page.goto(new URL(e.url, page.url() || p.url).href);
          await appliquerCss();
          await verifierSession();
          break;
        case 'click':
          await cible(page, e).click();
          break;
        case 'fill': {
          const loc = cible(page, e);
          if ((await loc.getAttribute('type')) === 'password') {
            erreur(`étape ${n} : champ mot de passe. Aucun mot de passe dans un parcours : connecte-toi avec --connexion.`);
          }
          await loc.fill(e.valeur);
          break;
        }
        case 'press':
          await page.keyboard.press(e.touche);
          break;
        case 'wait':
          if (e.selecteur) await page.locator(e.selecteur).first().waitFor({ state: 'visible' });
          else if (e.texte) await page.getByText(e.texte, { exact: true }).first().waitFor({ state: 'visible' });
          if (e.ms) await attendre(e.ms);
          break;
        case 'hide':
          ajouts = ajouts.concat(masquage(e.selecteurs, e.retirer));
          break;
        case 'css':
          ajouts.push(e.regles);
          break;
        case 'reinitialiser':
          ajouts = [];
          break;
        case 'scroll':
          if (e.vers) await page.locator(e.vers).first().scrollIntoViewIfNeeded();
          else if (e.selecteur) await page.locator(e.selecteur).first().evaluate((el, y) => { el.scrollTop = y; }, e.y || 0);
          else await page.evaluate((y) => window.scrollTo(0, y), e.y || 0);
          break;
        case 'capture': {
          const nom = e.nom.replace(/\.png$/i, '');
          await preparer();
          let res;
          let type = 'ecran';
          if (e.conteneur) {
            type = 'tuiles';
            res = await captureTuiles(e);
          } else if (e.element) {
            type = 'element';
            const loc = page.locator(e.element);
            res = { buf: await photo(() => loc.screenshot({ animations: 'disabled' })) };
          } else {
            if (e.pageEntiere) type = 'page';
            res = { buf: await photo(() => page.screenshot({ fullPage: !!e.pageEntiere, animations: 'disabled' })) };
          }
          const fichier = path.join(sortie, nom + '.png');
          fs.writeFileSync(fichier, res.buf);
          const t = taillePng(res.buf);
          const ligne = { nom, fichier: nom + '.png', etape: n, type, largeur: t.largeur, hauteur: t.hauteur, echelle, url: page.url() };
          let note = '';
          if (type === 'ecran' && (t.largeur !== Math.round(largeur * echelle) || t.hauteur !== Math.round(hauteur * echelle))) {
            note = ` ATTENTION : ${Math.round(largeur * echelle)} x ${Math.round(hauteur * echelle)} attendu`;
            avertissements++;
          }
          if (res.tuiles) {
            ligne.tuiles = res.tuiles;
            ligne.ecartRaccordMax = Number(Math.max(0, ...(res.ecarts || [0])).toFixed(2));
            if (ligne.ecartRaccordMax > 2) {
              note += ` ATTENTION : raccord douteux (écart ${ligne.ecartRaccordMax} > 2 : élément collant ou animation ?)`;
              avertissements++;
            }
          }
          index = index.filter((x) => x.nom !== nom).concat([ligne]);
          console.log(`  [${n}] ${nom}.png ${t.largeur} x ${t.hauteur}` + (res.tuiles ? ` (${res.tuiles} tuiles)` : '') + note);
          break;
        }
        default:
          break;
      }
    } catch (err) {
      const f = path.join(sortie, `_erreur-etape-${String(n).padStart(2, '0')}.png`);
      await page.screenshot({ path: f }).catch(() => {});
      erreur(`étape ${n} (${e.action}) : ${String(err.message || err).split('\n')[0]}\n  État de la page : ${f}`);
    }
  }

  fs.writeFileSync(fichierIndex, JSON.stringify(index, null, 2) + '\n');
  await contexte.close();
  if (navigateur) await navigateur.close();
  console.log(`Terminé : ${index.length} capture(s) listée(s) dans ${fichierIndex}` +
    (avertissements ? `, ${avertissements} avertissement(s) à regarder.` : '.'));
  process.exit(avertissements ? 2 : 0);
}

main().catch((e) => erreur(String(e && e.stack || e)));
