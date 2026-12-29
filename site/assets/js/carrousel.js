/* Cartes : le carrousel, puis la carte qui se déploie en fiche.
   Le défilement est celui du navigateur (doigt, pavé tactile, clavier) ; le script ajoute la profondeur, le glisser à la souris,
   les ressorts et la lecture automatique, en pause au survol. */
(function () {
  'use strict';
  var S = window.SITE, $ = S.$, $$ = S.$$, t = S.t, borne = S.borne;
  var zone = $('#carrousel'), piste = $('#piste'), cartes = $$('.carte', piste), N = cartes.length, points = $$('.point'), annonce = $('#annonce');
  var prec = $('#carPrec'), suiv = $('#carSuiv'), lecture = $('#lecture'), fiche = $('#fiche');
  var parts = cartes.map(function (c) { return { int: $('.carte-int', c), visuel: $('.carte-visuel', c), texte: $('.carte-texte', c), accroche: $('.carte-accroche', c), objet: $('.carte-objet', c), titre: $('.carte-titre', c), plus: $('.carte-plus', c) }; });
  var actif = -1, pasX = 1, ouverture = 1;   /* 0 : cartes empilées derrière celle du centre ; pc.js les écarte à l'arrivée */

  /* ---------- Position et profondeur ---------- */
  var etroit = window.matchMedia('(max-width: 36rem)');
  function mesurer() {
    pasX = N > 1 ? cartes[1].offsetLeft - cartes[0].offsetLeft : cartes[0].clientWidth || 1;
    /* un titre trop long, en français ou en anglais, se réduit pour tenir sur une ligne */
    var large = cartes[0].clientWidth * 0.9;
    parts.forEach(function (p) {
      p.int.style.removeProperty('--t');
      p.int.style.setProperty('--jambage', /[gjpqyç,;]/.test(p.titre.textContent) ? '0.2' : '0');   /* un titre avec des jambages laisse un peu de place avant la fenêtre */
      if (!etroit.matches && p.titre.offsetWidth > large) p.int.style.setProperty('--t', (10.6 * large / p.titre.offsetWidth).toFixed(3));
    });
  }
  function peindre() {
    var pos = piste.scrollLeft / pasX, n = borne(Math.round(pos), 0, N - 1);
    if (n !== actif) activer(n);
    if (S.calme) return;
    cartes.forEach(function (c, i) {
      var d = i - pos, a = Math.min(Math.abs(d), 1), p = parts[i];
      if (Math.abs(d) > 2.4) return;
      /* à l'arrivée, les cartes sortent de derrière celle du centre */
      var repli = 1 - ouverture;
      p.int.style.transform = 'translate3d(' + (-d * pasX * repli).toFixed(2) + 'px,0,0) scale(' + (1 - a * 0.07 - repli * a * 0.1).toFixed(4) + ')';
      p.visuel.style.transform = 'translate3d(' + (d * 13).toFixed(3) + '%,0,0)';
      p.texte.style.transform = 'translate3d(' + (d * -7).toFixed(3) + '%,0,0)';
      p.texte.style.opacity = p.accroche.style.opacity = (1 - a * 0.7).toFixed(3);
      c.style.zIndex = repli > 0.01 ? String(20 - Math.round(Math.abs(d) * 4)) : '';
    });
  }
  function activer(n) {
    actif = n;
    cartes.forEach(function (c, i) { c.classList.toggle('est-active', i === n); c.classList.toggle('est-proche', Math.abs(i - n) < 2); });
    points.forEach(function (p, i) { p.classList.toggle('est-actif', i === n); });
    prec.disabled = n === 0; suiv.disabled = n === N - 1;
    relancer();
  }
  var prevu = false;
  piste.addEventListener('scroll', function () { if (!prevu) { prevu = true; window.requestAnimationFrame(function () { prevu = false; peindre(); }); } }, { passive: true });

  /* ---------- Déplacement par ressort ---------- */
  var glisse = S.ressort([0], 95, 18.5, function (x) { piste.scrollLeft = x[0]; }, 0.4);
  function stopper() { glisse.arreter(); piste.classList.remove('libre'); }
  function aller(n, vitesse) {
    n = borne(n, 0, N - 1);
    piste.classList.add('libre');
    glisse.vers([n * pasX], { depuis: [piste.scrollLeft], vitesse: [vitesse || 0], fin: function () { piste.classList.remove('libre'); } });
  }
  function annoncer(n) { annonce.textContent = t('carPosition', { n: n + 1, total: N, titre: parts[n].titre.textContent }); }
  function demander(n) { n = borne(n, 0, N - 1); aller(n); annoncer(n); }
  ['wheel', 'touchstart'].forEach(function (e) { piste.addEventListener(e, stopper, { passive: true }); });
  prec.addEventListener('click', function () { demander(actif - 1); });
  suiv.addEventListener('click', function () { demander(actif + 1); });
  points.forEach(function (p, i) { p.addEventListener('click', function () { demander(i); }); });
  zone.addEventListener('keydown', function (e) {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault(); var n = borne(actif + (e.key === 'ArrowRight' ? 1 : -1), 0, N - 1); demander(n);
    if (e.target.closest('.carte')) parts[n].plus.focus({ preventScroll: true });
  });
  parts.forEach(function (p, i) { p.plus.addEventListener('focus', function () { if (i !== actif && p.plus.matches(':focus-visible')) aller(i); }); });

  /* ---------- Glisser à la souris ---------- */
  var prise = null, glissee = false;
  piste.addEventListener('pointerdown', function (e) {
    if (e.pointerType !== 'mouse' || e.button) return;
    stopper(); glissee = false; prise = { x: e.clientX, s: piste.scrollLeft, n: actif, v: 0, der: e.clientX, t: e.timeStamp };
  });
  window.addEventListener('pointermove', function (e) {
    if (!prise) return;
    var dx = e.clientX - prise.x, dt = e.timeStamp - prise.t;
    if (!glissee && Math.abs(dx) > 5) { glissee = true; piste.classList.add('libre', 'tiree'); }
    if (!glissee) return;
    if (dt > 0) { prise.v = prise.v * 0.6 + (prise.der - e.clientX) / dt * 1000 * 0.4; prise.der = e.clientX; prise.t = e.timeStamp; }
    piste.scrollLeft = prise.s - dx;
  }, { passive: true });
  function lacher(e) {
    if (!prise) return;
    var p = prise; prise = null; piste.classList.remove('tiree');
    if (!glissee) return;
    if (e.timeStamp - p.t > 80) p.v = 0;
    aller(borne(Math.round((piste.scrollLeft + p.v * 0.22) / pasX), p.n - 2, p.n + 2), p.v);
    window.setTimeout(function () { glissee = false; }, 0);
  }
  window.addEventListener('pointerup', lacher); window.addEventListener('pointercancel', lacher);
  piste.addEventListener('click', function (e) { if (glissee) { e.preventDefault(); e.stopPropagation(); } }, true);

  /* ---------- Lecture automatique : jauge dans le point actif, pause au survol, arrêt sur la dernière carte ---------- */
  var DUREE = 6500, joue = !S.calme, survol = false, visible = false, ecoule = 0, avant = 0, horloge = 0;
  function peutAvancer() { return joue && visible && !survol && !prise && !fiche.open && !document.hidden && ouverture > 0.98; }
  function relancer() { ecoule = 0; jauge(); }
  function jauge() { var i = points[actif] && points[actif].firstElementChild; if (i) i.style.setProperty('--jauge', joue ? Math.min(ecoule / DUREE, 1).toFixed(4) : 1); }
  function battre(maintenant) {
    if (peutAvancer()) ecoule += Math.min(maintenant - avant, 100);
    avant = maintenant; jauge();
    if (ecoule >= DUREE) { if (actif < N - 1) { ecoule = 0; aller(actif + 1); } else regler(false); }
    horloge = joue && visible ? window.requestAnimationFrame(battre) : 0;
  }
  function veiller() { if (joue && visible && !horloge) { avant = window.performance.now(); horloge = window.requestAnimationFrame(battre); } }
  function regler(oui) {
    joue = oui; zone.classList.toggle('en-pause', !oui); ecoule = 0; jauge(); veiller();
    lecture.dataset.i18nAria = oui ? 'carPause' : 'carLire'; lecture.setAttribute('aria-label', t(lecture.dataset.i18nAria));
  }
  lecture.addEventListener('click', function () { if (!joue && actif === N - 1) aller(0); regler(!joue); });
  piste.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse') survol = true; });
  piste.addEventListener('pointerleave', function () { survol = false; });
  zone.addEventListener('focusin', function (e) { if (e.target.matches('.carte-plus:focus-visible')) survol = true; });
  zone.addEventListener('focusout', function () { survol = false; });
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (v) { visible = v[v.length - 1].isIntersecting; veiller(); }, { threshold: 0.6 }).observe(piste);
    /* les images de toutes les cartes sont demandées un écran avant d'arriver ici : aucune ne se charge sous les yeux */
    var approche = new IntersectionObserver(function (v) { if (v[v.length - 1].isIntersecting) { approche.disconnect(); $$('img', piste).forEach(function (i) { i.loading = 'eager'; }); } }, { rootMargin: '100% 0px' });
    approche.observe(piste);
  }
  if (S.calme) { lecture.hidden = true; zone.classList.add('en-pause'); }

  /* ---------- Les cartes s'écartent quand on entre dans l'écran du PC (pc.js) ---------- */
  S.etat.deplier = function (o) { if (o !== ouverture) { ouverture = o; peindre(); } };
  /* sans la scène du PC, c'est l'arrivée de la section à l'écran qui les écarte */
  if (!S.calme && !$('#passage')) S.auDefilement(function () { var h = window.innerHeight; S.etat.deplier(S.lisse(h, h * 0.42, piste.getBoundingClientRect().top)); });

  /* ---------- L'objet de la carte active s'incline vers le pointeur ---------- */
  if (!S.calme) parts.forEach(function (p, i) {
    var penche = S.ressort([0, 0], 130, 15, function (x) {
      p.objet.style.transform = x[0] || x[1] ? 'perspective(1400px) rotateY(' + (x[0] * 5).toFixed(3) + 'deg) rotateX(' + (x[1] * -4).toFixed(3) + 'deg) translate3d(' + (x[0] * -10).toFixed(2) + 'px,0,0)' : '';
    }, 0.002);
    p.int.addEventListener('pointermove', function (e) {
      if (e.pointerType !== 'mouse' || i !== actif || glissee) return;
      var r = p.int.getBoundingClientRect(); penche.vers([(e.clientX - r.left) / r.width * 2 - 1, (e.clientY - r.top) / r.height * 2 - 1]);
    }, { passive: true });
    p.int.addEventListener('pointerleave', function () { penche.vers([0, 0]); });
  });

  /* ---------- La fiche ---------- */
  var panneau = $('#fichePanneau'), fVisuel = $('#ficheVisuel'), fTitre = $('#ficheTitre'), fNature = $('#ficheNature'), fTexte = $('#ficheTexte'), source = null, occupe = false;
  function nommer(p, oui) {   /* les mêmes noms, sur la carte puis sur la fiche : le navigateur anime le trajet entre les deux */
    var c = [p.int || panneau, p.visuel || fVisuel, p.titre || fTitre];
    ['fiche', 'fiche-visuel', 'fiche-titre'].forEach(function (nom, i) { c[i].style.viewTransitionName = oui ? nom : ''; });
  }
  function remplir(n) {
    var p = parts[n], c = cartes[n], nature = $('.carte-nature', c);
    fVisuel.className = 'fiche-visuel ' + c.className.split(' ').filter(function (x) { return x !== 'carte' && x.slice(0, 4) !== 'est-'; }).join(' ');
    var objet = p.objet.cloneNode(true); objet.style.transform = ''; fVisuel.replaceChildren(objet);
    $$('img', objet).forEach(function (i) { i.loading = 'eager'; });
    [[fTitre, p.titre], [fNature, nature]].forEach(function (x) { x[0].textContent = x[1].textContent; x[0].dataset.i18n = x[1].dataset.i18n; });
    fTexte.replaceChildren.apply(fTexte, Array.prototype.map.call($('.carte-detail', c).children, function (e) { return e.cloneNode(true); }));
  }
  function passer(p, versFiche, maj, apres) {
    if (S.calme || !document.startViewTransition) { maj(); apres(); return; }
    occupe = true; S.racine.dataset.fiche = versFiche ? 'ouvre' : 'ferme'; nommer(versFiche ? p : {}, true);
    var v = document.startViewTransition(function () { nommer(versFiche ? p : {}, false); nommer(versFiche ? {} : p, true); maj(); });
    function fin() { nommer({}, false); nommer(p, false); delete S.racine.dataset.fiche; occupe = false; apres(); }
    v.ready['catch'](function () {}); v.finished.then(fin, fin);
  }
  function ouvrir(n) {
    if (occupe || fiche.open) return;
    source = n; remplir(n); fiche.scrollTop = 0;
    var images = $$('img', fVisuel).map(function (i) { return i.decode ? i.decode()['catch'](function () {}) : null; });
    Promise.race([Promise.all(images), new Promise(function (r) { window.setTimeout(r, 250); })]).then(function () {
      if (fiche.open || occupe) return;
      passer(parts[n], true, function () { fiche.showModal(); S.racine.classList.add('fiche-ouverte'); fiche.scrollTop = 0; }, function () {});
    });
  }
  function fermer() {
    if (occupe || !fiche.open) return;
    passer(parts[source], false, function () { fiche.close(); S.racine.classList.remove('fiche-ouverte'); }, function () { fVisuel.replaceChildren(); fTexte.replaceChildren(); });
  }
  parts.forEach(function (p, i) { p.plus.addEventListener('click', function () { if (i === actif) ouvrir(i); else demander(i); }); });
  fiche.addEventListener('cancel', function (e) { e.preventDefault(); fermer(); });
  fiche.addEventListener('click', function (e) { if (e.target === fiche || e.target.closest('[data-fermer]')) fermer(); });

  /* ---------- Démarrage ---------- */
  function refaire() { var n = Math.max(actif, 0); mesurer(); stopper(); piste.scrollLeft = n * pasX; peindre(); }
  mesurer(); peindre(); window.addEventListener('resize', refaire, { passive: true });
  if (document.fonts) document.fonts.ready.then(refaire);
  S.surLangue(function () { mesurer(); jauge(); });
}());
