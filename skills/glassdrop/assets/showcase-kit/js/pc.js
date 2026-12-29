/* Scène facultative : un PC portable. Au défilement, la caméra tourne autour de lui, son capot se lève devant la phrase, l'écran démarre et éclaire
   le clavier, puis on s'en approche jusqu'à entrer dedans. Ce qu'il affiche est la vraie section des cartes, réduite à sa taille.
   Deux façons de le dessiner : en vraie 3D (pc3d.js, WebGL 2), ou, si le navigateur ne sait pas faire, en images inclinées par CSS. */
(function () {
  'use strict';
  var S = window.SITE, $ = S.$, borne = S.borne, lisse = S.lisse;
  var passage = $('#passage'), ecran = $('#ecran'), machine = $('#machine'), titre = $('#machineTitre'), pc = $('#pc'), capot = $('#capot'), page = $('#page'), selection = $('#selection'), toile = $('#pc3d');
  function obscurcir(nuit) { if (nuit !== S.etat.nuit) { S.etat.nuit = nuit; S.teinter(); } }   /* la barre passe en clair sur le fond noir */
  if (S.calme) {   /* mouvement réduit : le PC est simplement ouvert */
    S.auDefilement(function () { var r = machine.getBoundingClientRect(); obscurcir(r.top < 40 && r.bottom > 40); });
    return;
  }

  passage.classList.add('pilote');
  var dehors = $('.dehors', capot), dedans = $('.dedans', capot), reflet = $('.dalle-reflet', capot);
  var halo = $('#halo'), voile = $('#pcOmbre'), ombreDehors = $('.ombre', dehors), ombreDedans = $('.ombre', dedans), tranches = S.$$('.tranche', capot);
  var FERME = -110, PROFIL = -84.7;                    /* version en images. Angles du capot : fermé, puis vu exactement par la tranche ; ouvert = 0 */
  var LEVE = 0.5, REVEIL = 0.43, ALLUME = 0.555, ENTRE = 0.6, FIN = 0.955;   /* étapes, en part du trajet */
  var L, H, Hp, D, cy, mm, w0, h0, Z, reduit, a0, vu, cible = 0, boucle = 0, avant = 0, arrive = null, pose = null, regard = [0, 0], glisse = 0, moteur = null, voulu = 0;

  function mesurer() {
    mm = parseFloat(getComputedStyle(halo).width) / 1150;
    L = ecran.clientWidth; H = machine.clientHeight; Hp = page.offsetHeight; D = passage.offsetHeight - ecran.offsetHeight;
    cy = halo.offsetTop; w0 = 344.6 * mm; h0 = 194.4 * mm;
    Z = Math.max(L / w0, H / h0) * 1.004;              /* agrandissement pour lequel la dalle couvre tout l'écran du visiteur */
    reduit = w0 / L;                                   /* taille de la section quand elle tient dans la dalle */
    a0 = Math.min(H / 2, h0 / reduit / 2 + Math.max(0, $('.titre', selection).offsetTop - 22));   /* sur un téléphone, la dalle montre d'abord le haut de la section */
    if (moteur) ajuster();
  }
  /* une phrase trop longue se réduit pour tenir dans l'écran */
  function tenir() {
    titre.style.fontSize = ''; var r = document.createRange(); r.selectNodeContents(titre);
    var l = r.getBoundingClientRect().width, max = 0.92 * ecran.clientWidth; if (l > max) titre.style.fontSize = (parseFloat(getComputedStyle(titre).fontSize) * max / l).toFixed(2) + 'px';
  }
  function allure(z) { return 0.45 * z + 0.55 * z * z * (3 - 2 * z); }

  function peindre(y) {
    var p = y / D;
    if (pose === p) return;
    pose = p;
    /* 1. la phrase passe derrière le capot, puis s'efface */
    titre.style.opacity = (1 - lisse(0.22, 0.42, p)).toFixed(3); titre.style.transform = 'translateY(' + (-0.05 * H * lisse(-0.1, 0.46, p)).toFixed(1) + 'px)';
    /* 2. l'écran démarre, puis affiche la page. Une machine s'allume à son rythme, pas à celui du doigt : ces deux passages sont des transitions */
    var allume = p > ALLUME; ecran.classList.toggle('est-ouvert', p > ALLUME - 0.02); ecran.classList.toggle('est-reveil', p > REVEIL); ecran.classList.toggle('est-allume', allume);
    if (voulu !== (p > REVEIL) + allume) { voulu = (p > REVEIL) + allume; lumiere.vers([p > REVEIL ? 1 : 0, allume ? 1 : 0]); }
    /* 3. on entre dans l'écran : la dalle et la section grandissent ensemble */
    var z = allure(borne((p - ENTRE) / (FIN - ENTRE), 0, 1)), s = Math.pow(Z, z), c = cy + (H / 2 - cy) * (s - 1) / (Z - 1), la = p >= FIN;
    if (la) selection.style.transform = page.style.clipPath = '';
    else {
      var k = reduit * Math.pow(1 / reduit, z), a = a0 + (H / 2 - a0) * z, dl = (L - w0 * s) / 2, dh = h0 * s / 2;
      selection.style.transform = 'translate(' + (L / 2 * (1 - k)).toFixed(2) + 'px,' + (c - k * a).toFixed(2) + 'px) scale(' + k.toFixed(5) + ')';
      page.style.clipPath = 'inset(' + (c - dh).toFixed(2) + 'px ' + dl.toFixed(2) + 'px ' + (Hp - c - dh).toFixed(2) + 'px ' + dl.toFixed(2) + 'px)';
    }
    if (la !== arrive) { arrive = la; ecran.classList.toggle('est-dedans', la); }
    /* 4. la machine */
    if (moteur) { if (!la) tourner(p, s, c); } else incliner(p, z, s, c);
    S.etat.deplier(lisse(0.8, 1, z));
    obscurcir(passage.getBoundingClientRect().top < 40 && !la && (!allume || c - h0 * s / 2 > 40));
  }

  /* ---------- En vraie 3D. Centre de la dalle ouverte : C ; à l'arrivée, la caméra est exactement en face, à 1,40 m, et n'a plus qu'à avancer ---------- */
  var RAD = Math.PI / 180, C = [0, 120 + Math.sin(20 * RAD) * 130.8, 18 + Math.cos(20 * RAD) * 130.8], DEBUT = [0, -4, 12];
  var teinteEcran = toile.dataset.ecran.split(' ').map(Number);   /* couleur moyenne de l'écran de démarrage : elle éclaire le clavier */
  var lueur = [0, 0], echelle = 1, durees = [], dernier = 0;
  function tourner(p, s, c) {
    var t = lisse(0, 0.53, p), r = 1 - t, large = borne(0.94 * L / (mm * 476), 1, 1.3), d = 1400 * (1 / large + (1 - 1 / large) * t) / s;
    var az = (-35 * r + regard[0] * 3.4 * r) * RAD, el = (14.5 + 5.5 * t - regard[1] * 2.2 * r) * RAD;
    var v = DEBUT.map(function (a, i) { return a + (C[i] - a) * t; }), sa = Math.sin(az), ca = Math.cos(az), ce = Math.cos(el), se = Math.sin(el), F = 1400 * mm;
    if (r) [[-192, -128], [192, -128], [192, 124]].forEach(function (q) {   /* en tournant, un coin du socle peut sortir d'un écran étroit : la caméra recule juste ce qu'il faut */
      var x = q[0] - v[0], y = q[1] - v[1]; d = Math.max(d, F * Math.abs(x * ca + y * sa) / (0.474 * L) - (y * ca - x * sa) * ce - v[2] * se);
    });
    moteur.dessiner({
      cam: [v[0] + d * ce * sa, v[1] - d * ce * ca, v[2] + d * se], cible: v,
      F: F, cx: L / 2, cy: H * 0.69 + (c - H * 0.69) * t, L: L, H: H, angle: 110 * lisse(0.03, LEVE, p),
      studio: 0.16 + 0.84 * lisse(-0.32, 0.1, p), gain: 1.1, image: lueur[0], page: lueur[1],
      ecran: teinteEcran.map(function (bleu) { return (bleu * lueur[0] * (1 - lueur[1]) + 0.72 * lueur[1]) * 1.1; })
    });
  }
  /* l'allumage : [démarrage, page affichée], chacun de 0 à 1 */
  var lumiere = S.ressort([0, 0], 60, 15, function (x) { lueur = [borne(x[0], 0, 1), borne(x[1], 0, 1)]; if (moteur && !arrive) redessiner(); }, 0.002);
  function redessiner() { pose = null; peindre(vu); }
  function ajuster() {   /* jamais plus de 5 millions de points, et moins encore si la carte graphique peine */
    var d = Math.min(window.devicePixelRatio || 1, 2, Math.sqrt(5.2e6 / (L * H))) * echelle, l = Math.round(L * d), h = Math.round(H * d);
    if (toile.width !== l || toile.height !== h) { toile.width = l; toile.height = h; }
  }
  function surveiller(t) {   /* temps réel entre deux images pendant un mouvement : trop long, on baisse la définition d'un cran */
    var e = t - dernier; dernier = t;
    if (!moteur || e > 200) { durees = []; return; }
    durees.push(e); if (durees.length < 14) return;
    durees.sort(function (a, b) { return a - b; });
    if (durees[7] > 24 && echelle > 0.5) { echelle *= 0.8; ajuster(); pose = null; }
    durees = [];
  }

  /* ---------- En images, sans carte graphique : la caméra reste de face, seul le capot tourne ---------- */
  function incliner(p, z, s, c) {
    var o = lisse(0.015, LEVE - 0.03, p), angle = FERME * (1 - o);
    capot.style.transform = 'rotateX(' + angle.toFixed(3) + 'deg)';
    ombreDehors.style.opacity = (0.42 * lisse(FERME, PROFIL, angle)).toFixed(3);
    ombreDedans.style.opacity = (0.8 * (1 - lisse(PROFIL, -14, angle))).toFixed(3);
    voile.style.opacity = (1 - lisse(-100, -34, angle)).toFixed(3);
    glisse = -46 + 92 * lisse(PROFIL, -2, angle); eclairer();
    var epais = angle < -4 ? '' : 'hidden';
    if (tranches[0].style.visibility !== epais) tranches.concat(dehors).forEach(function (e) { e.style.visibility = epais; });
    halo.style.opacity = (0.25 + 0.75 * o).toFixed(3);
    pc.style.transform = z ? 'translateY(' + (c - cy).toFixed(2) + 'px) scale(' + s.toFixed(5) + ')' : '';
  }
  function eclairer() {
    halo.style.transform = 'translate(' + (regard[0] * 7).toFixed(2) + '%,' + (regard[1] * 6).toFixed(2) + '%)';
    reflet.style.transform = 'translateX(' + (glisse - regard[0] * 16).toFixed(2) + '%)';
  }

  /* la caméra (ou la lumière, sans 3D) suit un peu le pointeur */
  var suiveur = S.ressort([0, 0], 46, 12, function (x) { regard = x; if (!moteur) eclairer(); else if (pose < 0.53 && !arrive) redessiner(); }, 0.002);
  machine.addEventListener('pointermove', function (e) { if (e.pointerType === 'mouse') suiveur.vers([e.clientX / L * 2 - 1, e.clientY / H * 2 - 1]); }, { passive: true });

  /* même léger lissage que l'accueil : la scène ne saute pas d'un cran de molette à l'autre */
  function pas(t) {
    var dt = Math.min(t - avant, 120); avant = t; surveiller(t);
    vu += (cible - vu) * (1 - Math.exp(-dt / 65));
    if (Math.abs(cible - vu) < 0.4) { vu = cible; boucle = 0; } else boucle = window.requestAnimationFrame(pas);
    peindre(vu);
  }
  function limite(y) { return borne(y, -0.6 * D, 1.02 * D); }   /* avant et après la scène, plus rien ne bouge */
  function refaire() { tenir(); mesurer(); redessiner(); }
  S.surLangue(tenir); mesurer(); vu = 0;
  S.auDefilement(function (y, direct) {
    cible = limite(-passage.getBoundingClientRect().top);
    if (direct || Math.abs(cible - vu) > 2.5 * H) { window.cancelAnimationFrame(boucle); boucle = 0; vu = cible; peindre(vu); return; }
    if (!boucle && vu !== cible) { avant = window.performance.now(); boucle = window.requestAnimationFrame(pas); }
  });
  window.addEventListener('resize', refaire, { passive: true });
  if (document.fonts) document.fonts.ready.then(refaire);

  /* ---------- La 3D se prépare en arrière-plan, avant qu'on arrive. Elle ne prend la place des images que hors de vue ---------- */
  function preparer() {
    var tracees = [document.fonts.load('500 20px Inter')].concat(toile.dataset.cartes.split(' ').map(function (u) { var i = new Image(); i.src = u; return i.decode().then(function () { return i; }); }));
    Promise.all(tracees).then(function (x) {
      var g = $('#l-creux'), o = $('#' + g.dataset.lettre), b = g.dataset.centre.split(' ');
      window.PC3D(toile, x[1], x[2], { d: o.getAttribute('d'), x: +b[0], y: +b[1] }, g.getAttribute('d'), function (m) {
        if (!m) return;
        toile.addEventListener('webglcontextlost', function () { moteur = null; passage.classList.remove('en-3d'); refaire(); });
        (function installer() {
          var r = passage.getBoundingClientRect();
          if (r.top < window.innerHeight && r.bottom > 0 && !arrive) { window.setTimeout(installer, 400); return; }
          moteur = m; passage.classList.add('en-3d'); refaire();
        }());
      });
    })['catch'](function () { /* une image manque : la version sans 3D reste en place */ });
  }
  if (window.PC3D && window.WebGL2RenderingContext && document.fonts && !(navigator.connection || {}).saveData) {
    var auRepos = window.requestIdleCallback || function (f) { window.setTimeout(f, 300); };
    if (document.readyState === 'complete') auRepos(preparer); else window.addEventListener('load', function () { auRepos(preparer); });
  }

  /* le menu, le clavier et les liens directs mènent à la fin de la scène, là où la section est à sa place */
  S.etat.arrivee = function () { return Math.ceil(passage.getBoundingClientRect().top + window.scrollY + D); };
  function rejoindre() { window.scrollTo({ top: S.etat.arrivee(), behavior: 'instant' }); }
  selection.addEventListener('focusin', function (e) { if (!arrive && e.target !== selection) rejoindre(); });
  if (window.location.hash === '#selection') window.addEventListener('load', rejoindre);
}());
