/* Accueil. Au défilement, on s'approche du nom jusqu'à traverser la goutte de verre du « o » : elle remplit l'écran,
   la phrase de présentation en sort et s'éclaire mot à mot, puis la feuille blanche passe par-dessus. */
(function () {
  'use strict';
  var S = window.SITE, $ = S.$, borne = S.borne, lisse = S.lisse;
  var section = $('#accueil'), scene = $('#scene'), bas = $('#sceneBas'), lentille = $('#lentille'), phrase = $('#manifeste'), mots = [], total = 0;

  /* la phrase est découpée en mots à chaque changement de langue */
  S.surLangue(function () {
    if (S.calme) return;
    var texte = phrase.textContent; phrase.replaceChildren(); mots = []; total = 0;
    texte.split(' ').forEach(function (m, i) { if (i) phrase.append(' '); var s = S.el('span', '', m); s.style.setProperty('--c', (100 / m.length).toFixed(3) + '%'); mots.push({ e: s, debut: total, long: m.length, f: '' }); total += m.length + 1; phrase.append(s); });
    if (vu !== undefined) peindre(vu);
  });
  if (S.calme) return;

  var FRONT = 8;                        /* largeur du front de lumière, en lettres */
  var COUVRE = 0.84;                    /* part du trajet où la goutte couvre tout l'écran */
  var nom, eclat, L, H, dZoom, dMots, dx, dy, K, vu, cible = 0, boucle = 0, avant = 0;
  function allure(p) { return 0.55 * p + 0.45 * p * p * (3 - 2 * p); }   /* départ et arrivée en douceur, vitesse constante entre les deux */
  function mesurer() {
    nom = S.$$('.nom').filter(function (n) { return n.getClientRects().length; })[0];
    S.$$('.nom').forEach(function (n) { n.style.transform = ''; });
    eclat = $('.eclat', nom);
    L = scene.clientWidth; H = scene.clientHeight;
    var r = nom.getBoundingClientRect(), s = scene.getBoundingClientRect(), u = r.width / nom.viewBox.baseVal.width, d = nom.dataset;
    var ox = d.cx * u, oy = d.cy * u;
    nom.style.transformOrigin = ox + 'px ' + oy + 'px';
    dx = L / 2 - (r.left - s.left + ox); dy = H / 2 - (r.top - s.top + oy);
    K = Math.pow(Math.hypot(L / 2 / (d.rx * u), H / 2 / (d.ry * u)) * 1.04, 1 / allure(COUVRE));
    var total = section.offsetHeight - 2 * H, part = 95 / 180;
    dZoom = total * part; dMots = total * (1 - part);
  }
  function peindre(y) {
    var p = borne(y / dZoom, 0, 1), q = lisse(0, 0.6, p), i;
    nom.style.transform = p ? 'translate(' + dx * q + 'px,' + dy * q + 'px) scale(' + Math.pow(K, allure(p)) + ')' : '';
    /* le métier et les boutons s'effacent dès les premiers instants */
    var b = lisse(0, 0.17, p);
    bas.style.opacity = 1 - b; bas.style.transform = b ? 'translateY(' + b * 46 + 'px) scale(' + (1 - b * 0.05) + ')' : ''; bas.style.pointerEvents = b > 0.6 ? 'none' : '';
    /* l'intérieur du verre prend le relais, puis la phrase grandit depuis le fond de la goutte */
    var f = lisse(COUVRE - 0.005, 0.97, p);
    lentille.style.opacity = f; nom.style.visibility = f === 1 ? 'hidden' : '';
    var a = lisse(0.8, 1, p), s = borne((y - dZoom - dMots) / H, 0, 1);
    phrase.style.opacity = a * (1 - lisse(0.1, 0.75, s));
    phrase.style.transform = 'translateY(' + -s * H * 0.16 + 'px) scale(' + ((0.72 + 0.28 * a) * (1 - 0.06 * s)) + ')';
    /* une lumière traverse la phrase lettre après lettre ; --f : place de son front dans le mot, en lettres */
    var front = borne((y - dZoom * 0.95) / (dMots * 0.92), 0, 1) * (total + FRONT);
    for (i = 0; i < mots.length; i++) {
      var m = mots[i], v = borne(front - m.debut, 0, m.long + FRONT).toFixed(2);
      if (v !== m.f) { m.f = v; m.e.style.setProperty('--f', v); }
    }
    var sombre = p > COUVRE - 0.03;
    if (sombre !== S.etat.sombre) { S.etat.sombre = sombre; S.teinter(); }
  }
  /* léger lissage : la traversée reste fluide même avec une molette à crans */
  function pas(t) {
    var dt = Math.min(t - avant, 120); avant = t;
    vu += (cible - vu) * (1 - Math.exp(-dt / 65));
    if (Math.abs(cible - vu) < 0.4) { vu = cible; boucle = 0; } else boucle = window.requestAnimationFrame(pas);
    peindre(vu);
  }
  function refaire() { mesurer(); peindre(vu); }
  mesurer(); vu = window.scrollY;
  S.auDefilement(function (y, direct) {
    cible = y;
    if (y > section.offsetHeight + H && vu > section.offsetHeight) { vu = y; return; }   /* loin de l'accueil : rien à dessiner */
    if (direct) { window.cancelAnimationFrame(boucle); boucle = 0; vu = y; peindre(y); return; }
    if (!boucle) { avant = window.performance.now(); boucle = window.requestAnimationFrame(pas); }
  });
  window.addEventListener('resize', refaire, { passive: true });
  if (document.fonts) document.fonts.ready.then(refaire);
  /* au clavier, atteindre un bouton effacé ramène en haut de page */
  bas.addEventListener('focusin', function () { if (window.scrollY > dZoom * 0.1) window.scrollTo({ top: 0, behavior: 'smooth' }); });

  /* le reflet de la goutte suit le pointeur */
  var lumiere = S.ressort([0, 0], 90, 13, function (x) { if (eclat) eclat.style.transform = 'translate(' + x[0].toFixed(1) + 'px,' + x[1].toFixed(1) + 'px)'; });
  scene.addEventListener('pointermove', function (e) { if (e.pointerType === 'mouse' && vu < H * 0.3) lumiere.vers([(e.clientX / L - 0.5) * 84, (e.clientY / H - 0.5) * 60]); }, { passive: true });
}());
