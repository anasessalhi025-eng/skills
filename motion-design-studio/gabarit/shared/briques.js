/* Briques de mouvement réutilisables. Chargé une fois par index.html, avant les scènes.
   Chaque fonction AJOUTE des tweens à la timeline en pause de la scène (tl) : aucune lecture, aucun hasard,
   aucune minuterie, aucune boucle infinie. Seulement des transforms et l'opacité (contrat HyperFrames).
   Les positions viennent des variables de shared/formats.css, lues une fois à la construction. */
(function () {
  var racine = document.documentElement;

  /* Valeur numérique d'une variable CSS de formats.css (px ou nombre). */
  function v(nom) {
    return parseFloat(getComputedStyle(racine).getPropertyValue(nom)) || 0;
  }
  /* Accepte un sélecteur ou un élément. */
  function el(x) { return typeof x === "string" ? document.querySelector(x) : x; }
  function format() { return racine.getAttribute("data-format") || "9x16"; }

  /* Brique 1. Accroche : le texte est entier et lisible dès la première image (c'est la vignette).
     Les mots d'accent (classe .accent) y sont à la couleur du texte, puis passent à l'accent, mot par mot :
     le texte ne bouge pas, seule la couleur arrive. Les deux couleurs sont lues dans la charte. */
  function accroche(tl, mots, t) {
    var liste = document.querySelectorAll(mots);
    if (!liste.length) return;
    var parent = liste[0].parentElement;
    var c0 = getComputedStyle(parent).color, c1 = getComputedStyle(liste[0]).color;
    tl.fromTo(liste, { color: c0 }, { color: c1, duration: 0.3, ease: "power2.out", stagger: 0.12 }, t);
  }

  /* Brique 3. Caméra sur une capture. cadrage : l'élément .cadrage (transform-origin 0 0).
     s : zoom (1, ou 1,25 et plus : jamais d'entre-deux) ; px, py : point visé en fraction de la capture (0 à 1) ;
     qx, qy : où ce point doit tomber dans la fenêtre (fraction, 0,5 = centre). Les bords sont bornés :
     la capture remplit toujours la fenêtre.
     garder : [x0, y0, x1, y1] en fraction de la capture (optionnel) = rectangle qui doit rester ENTIER à l'image,
     avec une marge de 3 % de la fenêtre (ex. le champ visé et le libellé qu'il porte). Le cadrage se décale pour
     le contenir ; s'il ne tient pas au zoom demandé, le zoom baisse jusqu'à ce qu'il tienne (et tombe à 1 s'il
     faudrait passer sous 1,25). Un texte coupé au bord de la fenêtre se règle en l'incluant dans garder,
     ou en visant plus loin de lui. */
  function cadrer(tl, cadrage, o, t, duree, ease) {
    var L = v("--fen-l"), H = L * 0.625; /* capture en 16:10 ; change 0.625 si tes captures ont un autre rapport */
    var s = o.s || 1, m = 0.03;
    var u0 = o.px - o.qx / s, v0 = o.py - o.qy / s; /* coin haut gauche visible, en fraction de la capture */
    if (o.garder && s > 1) {
      var g = o.garder;
      var sMax = Math.min(1 / (g[2] - g[0] + 2 * m / s), 1 / (g[3] - g[1] + 2 * m / s));
      if (s > sMax) s = sMax >= 1.25 ? sMax : 1;
      if (s > 1) {
        var vu = 1 / s, mu = m / s;
        u0 = Math.min(g[0] - mu, Math.max(g[2] + mu - vu, o.px - o.qx / s));
        v0 = Math.min(g[1] - mu, Math.max(g[3] + mu - vu, o.py - o.qy / s));
      }
    }
    var x = Math.min(0, Math.max(L - s * L, -u0 * s * L));
    var y = Math.min(0, Math.max(H - s * H, -v0 * s * H));
    if (s === 1) { x = 0; y = 0; }
    tl.to(cadrage, { scale: s, x: x, y: y, duration: duree || 0.8, ease: ease || "power2.inOut" }, t);
  }

  /* Position dans le cadre (px) d'un point de la capture (px, py en fraction), la fenêtre étant dans l'état
     etat de formats.css (--fen-<etat>-dx, -dy, -s ; "produit" = position de base). Sert à accrocher le trait
     d'un encart au bon endroit quand la fenêtre a changé d'état. */
  function pointFenetre(px, py, etat) {
    var L = v("--fen-l"), Hf = 44 + L * 0.625, x0 = v("--fen-x"), y0 = v("--fen-y");
    var dx = 0, dy = 0, s = 1;
    if (etat && etat !== "produit") { dx = v("--fen-" + etat + "-dx"); dy = v("--fen-" + etat + "-dy"); s = v("--fen-" + etat + "-s") || 1; }
    var cx = x0 + L / 2, cy = y0 + Hf / 2;
    var x = x0 + px * L, y = y0 + 44 + py * L * 0.625;
    return { x: cx + dx + s * (x - cx), y: cy + dy + s * (y - cy) };
  }

  /* Poussée lente sur une tenue, à vitesse constante : zoom de à a, et dérive horizontale de x0 à x1 px
     (optionnelle). Pour que scripts/mesure.py la compte comme du mouvement (references/qualite.md, « Tenues ») :
     dérive de 20 px/s au moins (en pixels du cadre), ou, sans dérive, zoom de 3 % par seconde au moins sur un
     écran chargé et 5 % sur un écran clair et aéré. La dérive est la plus efficace : elle déplace toute
     l'image, alors qu'un zoom ne déplace presque rien près de son centre. Chaque tenue repart d'où la
     précédente s'est arrêtée (x0 = x1 de la tenue d'avant), sinon l'image saute. Amplitude dans ce gabarit :
     zoom 6 % au plus, dérive 40 px au plus (marges de formats.css). */
  function pousser(tl, el, t, duree, de, a, x0, x1) {
    var depart = { scale: de }, arrivee = { scale: a, duration: duree, ease: "none", immediateRender: false };
    if (x0 != null && x1 != null) { depart.x = x0; arrivee.x = x1; }
    tl.fromTo(el, depart, arrivee, t);
  }

  /* Brique 4. Curseur simulé. piste : calque plein (inset 0) qui contient le curseur dans son coin haut gauche ;
     xPercent / yPercent de la piste = position du curseur en % de la capture.
     points : [{ t, x, y, duree }] en % ; le premier pose le curseur sans mouvement. */
  function curseur(tl, piste, points) {
    points.forEach(function (p, i) {
      if (i === 0) tl.set(piste, { xPercent: p.x, yPercent: p.y }, p.t);
      else tl.to(piste, { xPercent: p.x, yPercent: p.y, duration: p.duree || 0.7, ease: "power3.inOut" }, p.t);
    });
  }
  /* Clic : petit enfoncement de 0,15 s, pas d'onde ni d'anneau. */
  function clic(tl, fleche, t) {
    tl.to(fleche, { scale: 0.8, duration: 0.07, ease: "power2.in" }, t);
    tl.to(fleche, { scale: 1, duration: 0.14, ease: "power2.out" }, t + 0.07);
  }
  /* Contour posé juste avant le clic (0,3 à 0,5 s avant). */
  function contour(tl, el, t, duree) {
    tl.fromTo(el, { opacity: 0, scale: 1.08 }, { opacity: 1, scale: 1, duration: 0.3, ease: "power3.out" }, t);
    if (duree) tl.to(el, { opacity: 0, duration: 0.2, ease: "power2.in" }, t + duree);
  }

  /* Saisie de texte : le texte de l'élément est découpé en lettres, qui apparaissent une à une. */
  function saisie(tl, el, t, parSeconde) {
    var texte = el.textContent;
    el.textContent = "";
    for (var i = 0; i < texte.length; i++) {
      var s = document.createElement("span");
      s.textContent = texte[i];
      el.appendChild(s);
    }
    var lettres = el.querySelectorAll("span");
    for (var j = 0; j < lettres.length; j++) tl.set(lettres[j], { opacity: 1 }, t + j / (parSeconde || 14));
    return t + lettres.length / (parSeconde || 14);
  }

  /* Brique 5. Encart relié par un trait. a : point désigné (x, y en px du cadre, voir pointFenetre) ;
     b : point d'attache de l'encart (optionnel : sans b, il est pris sur le bord de l'encart tourné vers a).
     Le trait part du point désigné et pousse vers l'encart ; l'encart ne couvre jamais ce qu'il désigne,
     et il est posé hors de la fenêtre (formats.css, --encart-* et --fen-encart-*). */
  function encart(tl, els, a, b, t) {
    if (!b) {
      var boite = el(els.boite), bx = boite.offsetLeft, by = boite.offsetTop, bl = boite.offsetWidth, bh = boite.offsetHeight;
      var cx = Math.min(bx + bl - 40, Math.max(bx + 40, a.x));
      if (a.y > by + bh) b = { x: cx, y: by + bh };              /* encart au-dessus du point : attache en bas */
      else if (a.y < by) b = { x: cx, y: by };                    /* encart en dessous : attache en haut */
      else b = { x: a.x < bx ? bx : bx + bl, y: by + bh / 2 };   /* encart à côté : attache sur le flanc */
    }
    var dx = b.x - a.x, dy = b.y - a.y, long = Math.sqrt(dx * dx + dy * dy);
    var angle = Math.atan2(-dx, dy) * 180 / Math.PI; /* un trait vertical tourné de cet angle va de a vers b */
    el(els.trait).style.height = long + "px";
    tl.set(els.point, { x: a.x - 11, y: a.y - 11 }, 0);
    tl.set(els.trait, { x: a.x - 2, y: a.y, rotation: angle, transformOrigin: "50% 0%" }, 0);
    tl.fromTo(els.point, { scale: 0 }, { scale: 1, duration: 0.25, ease: "power3.out" }, t);
    tl.fromTo(els.trait, { scaleY: 0 }, { scaleY: 1, duration: 0.35, ease: "power3.inOut" }, t + 0.1);
    tl.fromTo(els.boite, { opacity: 0, y: 24 }, { opacity: 1, y: 0, duration: 0.55, ease: "expo.out" }, t + 0.3);
  }
  function encartSortie(tl, els, t) {
    tl.to([els.boite, els.trait, els.point], { opacity: 0, duration: 0.25, ease: "power2.in" }, t);
    tl.set([els.boite, els.trait, els.point], { visibility: "hidden" }, t + 0.25);
  }

  /* Brique 6. Rail d'étapes : toutes les étapes sont posées ; l'étape active s'allume (pastille d'accent) sur le mot qui la nomme. */
  function etape(tl, etapeEl, t) {
    var pastille = el(etapeEl).querySelector(".num-actif");
    var eteinte = el(etapeEl).querySelector(".num:not(.num-actif)");
    tl.to(eteinte, { opacity: 0, duration: 0.2, ease: "power2.out" }, t);
    tl.fromTo(pastille, { opacity: 0, scale: 0.6 }, { opacity: 1, scale: 1, duration: 0.35, ease: "expo.out" }, t);
  }

  /* Brique 7. Compteur. N'affiche qu'un chiffre SOURCÉ : la source s'écrit dans la scène, visible. */
  function compteur(tl, el, de, a, t, duree, decimales, suffixe) {
    var o = { n: de };
    function ecrire() {
      var txt = o.n.toFixed(decimales || 0).replace(".", ",");
      el.textContent = txt + (suffixe || "");
    }
    ecrire();
    tl.to(o, { n: a, duration: duree || 1.2, ease: "power2.out", onUpdate: ecrire }, t);
  }

  /* Brique 9. Sous-titres calés sur une transcription HyperFrames ([{ text, start, end }], un mot par entrée).
     Groupes de 3 à 5 mots, coupés en fin de phrase ou sur une pause de 0,15 s ; un groupe visible à la fois.
     bornes : { de, a } en secondes du film (optionnel). Hors de cet intervalle, aucun sous-titre : avant que la
     fenêtre ait fini de monter à sa place, et dès l'écran de fin (son texte est déjà à l'écran). Un groupe à
     cheval est raccourci ; un groupe qui tiendrait moins de 0,3 s est retiré. */
  function sousTitres(tl, bande, mots, maxMots, bornes) {
    var de = bornes && bornes.de != null ? bornes.de : -1e9, a = bornes && bornes.a != null ? bornes.a : 1e9;
    var groupes = [], g = [];
    mots.forEach(function (m, i) {
      g.push(m);
      var suivant = mots[i + 1];
      var fin = /[.!?,;:]$/.test(m.text) || g.length >= (maxMots || 4) || !suivant || suivant.start - m.end >= 0.15;
      if (fin) { groupes.push(g); g = []; }
    });
    var finPrecedent = 0;
    groupes.forEach(function (grp, i) {
      var debut = Math.max(grp[0].start - 0.05, finPrecedent, de), finMots = grp[grp.length - 1].end;
      var suivant = groupes[i + 1];
      var fin = Math.min(a, suivant ? Math.min(suivant[0].start, finMots + 0.6) : finMots + 0.4);
      if (fin - debut < 0.3) return;
      var div = document.createElement("div");
      div.className = "caption-group";
      var span = document.createElement("span");
      span.className = "fond-st";
      span.textContent = grp.map(function (m) { return m.text; }).join(" ");
      div.appendChild(span);
      bande.appendChild(div);
      tl.fromTo(div, { opacity: 0, y: 10 }, { opacity: 1, y: 0, duration: 0.16, ease: "power3.out" }, debut);
      finPrecedent = fin;
      tl.to(div, { opacity: 0, duration: 0.1, ease: "power2.in" }, fin - 0.1);
      tl.set(div, { opacity: 0, visibility: "hidden" }, fin);
    });
  }

  window.Briques = { v: v, format: format, accroche: accroche, cadrer: cadrer, pointFenetre: pointFenetre, pousser: pousser, curseur: curseur,
    clic: clic, contour: contour, saisie: saisie, encart: encart, encartSortie: encartSortie, etape: etape,
    compteur: compteur, sousTitres: sousTitres };
})();
