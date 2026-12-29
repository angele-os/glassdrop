/* ==========================================================================
   Kit vitrine de GLASSDROP : socle commun (aucune bibliothèque, aucune requête réseau)
   Sécurité : aucun HTML n'est construit à partir d'un texte. Tout passe par textContent, ce que la
   politique « Trusted Types » de la page impose de toute façon.
   SOMMAIRE : 1. Outils et ressorts  2. Langues  3. Phrase du moment  4. Barre et menu  5. Sauts dans la page
              6. Apparitions  7. Rideau du contact  8. Adresse et mentions
   ========================================================================== */
(function () {
  'use strict';
  var racine = document.documentElement, I18N = window.I18N, etat = { sombre: false, nuit: false, deplier: function () {} };
  var calme = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- 1. Outils et ressorts ---------- */
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }
  function el(nom, classe, texte) { var e = document.createElement(nom); if (classe) e.className = classe; if (texte !== undefined) e.textContent = texte; return e; }
  function borne(x, a, b) { return Math.min(b, Math.max(a, x)); }
  function lisse(a, b, x) { x = borne((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }

  /* Toutes les réactions au défilement passent ici : une seule par image affichée */
  var suivis = [], prevu = false;
  function suivre(direct) { prevu = false; suivis.forEach(function (f) { f(window.scrollY, direct === true); }); }
  function defiler() { if (!prevu) { prevu = true; window.requestAnimationFrame(suivre); } }
  function auDefilement(f) { suivis.push(f); f(window.scrollY, true); }
  window.addEventListener('scroll', defiler, { passive: true });

  /* Ressort amorti sur plusieurs valeurs à la fois. raideur : vitesse de rappel ; amorti : freinage. */
  function ressort(depart, raideur, amorti, rendre, seuil) {
    var x = depart.slice(), v = x.map(function () { return 0; }), cible = depart.slice(), k = x.map(function () { return raideur; });
    var boucle = 0, avant = 0, fin = null, eps = seuil || 0.05;
    function pas(t) {
      /* calcul en petits pas : même durée et même mouvement sur un écran à 120 Hz et sur une machine lente */
      var ecoule = borne((t - avant) / 1000, 0.001, 0.1), etapes = Math.ceil(ecoule / 0.011), dt = ecoule / etapes, repos = true, n, i;
      avant = t;
      for (n = 0; n < etapes; n++) for (i = 0; i < x.length; i++) { v[i] += ((cible[i] - x[i]) * k[i] - v[i] * amorti) * dt; x[i] += v[i] * dt; }
      for (i = 0; i < x.length; i++) if (Math.abs(cible[i] - x[i]) > eps || Math.abs(v[i]) > eps * 20) repos = false;
      if (repos) x = cible.slice();
      rendre(x, v);
      boucle = repos ? 0 : window.requestAnimationFrame(pas);
      if (repos && fin) { var f = fin; fin = null; f(); }
    }
    return {
      vers: function (c, options) {
        var o = options || {}; cible = c.slice(); fin = o.fin || null;
        if (o.raideurs) k = o.raideurs;
        if (o.depuis) x = o.depuis.slice();
        if (o.vitesse) v = o.vitesse.slice();
        if (calme || o.direct) { window.cancelAnimationFrame(boucle); boucle = 0; x = c.slice(); v = v.map(function () { return 0; }); rendre(x, v); if (fin) { var f = fin; fin = null; f(); } return; }
        if (!boucle) { avant = window.performance.now(); boucle = window.requestAnimationFrame(pas); }
      },
      arreter: function () { window.cancelAnimationFrame(boucle); boucle = 0; fin = null; v = v.map(function () { return 0; }); }
    };
  }

  /* ---------- 2. Langues ---------- */
  var LANGUES = Object.keys(I18N), langue = LANGUES[0], auditeurs = [];
  try { if (LANGUES.indexOf(localStorage.getItem('lang')) > 0) langue = localStorage.getItem('lang'); } catch (e) { /* stockage refusé : première langue */ }
  function t(cle, valeurs) {
    return (I18N[langue][cle] || '').replace(/\{(\w+)\}/g, function (m, nom) { return valeurs && valeurs[nom] !== undefined ? valeurs[nom] : m; });
  }
  function traduire(nouvelle) {
    langue = nouvelle; racine.lang = nouvelle; racine.dataset.rang = LANGUES.indexOf(nouvelle);
    document.title = t('pageTitre');
    $('meta[name="description"]').setAttribute('content', t('pageDescription'));
    $$('[data-i18n]').forEach(function (e) { e.textContent = t(e.dataset.i18n); });
    $$('[data-i18n-aria]').forEach(function (e) { e.setAttribute('aria-label', t(e.dataset.i18nAria)); });
    $$('[data-i18n-alt]').forEach(function (e) { e.setAttribute('alt', t(e.dataset.i18nAlt)); });
    $$('.langues button').forEach(function (b) { b.setAttribute('aria-pressed', b.dataset.lang === nouvelle ? 'true' : 'false'); });
    auditeurs.forEach(function (f) { f(); });
  }
  $$('.langues button').forEach(function (b) {
    b.addEventListener('click', function () {
      if (b.dataset.lang === langue) return;
      try { localStorage.setItem('lang', b.dataset.lang); } catch (e) { /* rien à mémoriser */ }
      if (calme || !document.startViewTransition) { traduire(b.dataset.lang); return; }
      document.startViewTransition(function () { traduire(b.dataset.lang); }).ready['catch'](function () {});
    });
  });

  /* Découpe un titre en mots, pour qu'ils arrivent l'un après l'autre. Les espaces restent du vrai texte. */
  function enMots(e, rang) {
    var n = rang || 0;
    Array.prototype.slice.call(e.childNodes).forEach(function (noeud) {
      if (noeud.nodeType === 1) { if (!noeud.classList.contains('mot-t')) n = enMots(noeud, n); return; }
      if (noeud.nodeType !== 3 || !noeud.data.trim()) return;
      var f = document.createDocumentFragment();
      noeud.data.split(/( +)/).forEach(function (m) {
        if (!m) return;
        if (/^ +$/.test(m)) { f.appendChild(document.createTextNode(' ')); return; }
        var s = el('span', 'mot-t', m); s.style.setProperty('--retard', n * 45 + 'ms'); n += 1; f.appendChild(s);
      });
      noeud.parentNode.replaceChild(f, noeud);
    });
    return n;
  }

  /* ---------- 3. Phrase du moment : un nombre peut y tourner. Fixe (data-nombre) ou en jours restants (data-echeance), et la phrase change une fois la date passée ---------- */
  function rouleau(nombre) {   /* chaque chiffre est une roue qui tourne jusqu'à sa valeur */
    var boite = el('span', 'rouleau');
    boite.appendChild(el('span', 'sr', nombre));
    nombre.split('').forEach(function (c, i) {
      var roue = el('span', 'roue'), bande = el('b');
      roue.setAttribute('aria-hidden', 'true');
      for (var k = 0; k < 10; k++) bande.appendChild(el('i', '', String(k)));
      bande.dataset.valeur = c; bande.style.transform = 'translateY(' + -1.02 * ((+c + 6 + i) % 10) + 'em)';
      bande.style.transitionDelay = 180 + i * 140 + 'ms';
      roue.appendChild(bande); boite.appendChild(roue);
    });
    return boite;
  }
  function tourner() {
    $$('.rouleau b').forEach(function (b) {
      var sonde = el('span', '', b.dataset.valeur); sonde.style.cssText = 'position:absolute;visibility:hidden';
      b.parentNode.parentNode.appendChild(sonde); b.parentNode.style.width = sonde.getBoundingClientRect().width / parseFloat(getComputedStyle(sonde).fontSize) + 'em'; sonde.remove();
      b.style.transform = 'translateY(' + -1.02 * +b.dataset.valeur + 'em)';
    });
  }
  auditeurs.push(function () {
    var h = $('#t-moment'); if (!h) return;
    var d = new Date(), e = h.dataset.echeance, reste = e ? Math.round((Date.UTC(+e.slice(0, 4), +e.slice(5, 7) - 1, +e.slice(8, 10)) - Date.UTC(d.getFullYear(), d.getMonth(), d.getDate())) / 864e5) : +h.dataset.nombre;
    var phrase = t(e && reste < 1 ? 'phraseApres' : e && reste === 1 && I18N[langue].phraseDemain ? 'phraseDemain' : 'phrase').split('{n}');
    h.replaceChildren(document.createTextNode(phrase[0]));
    if (phrase.length > 1) {   /* le nombre et le mot qui le suit restent sur la même ligne */
      var suite = /^(\u00a0\S*)?([\s\S]*)$/.exec(phrase[1]), groupe = el('span', 'mot-t');
      groupe.style.setProperty('--retard', '90ms');
      groupe.append(rouleau(String(reste)), suite[1] || '');
      h.append(groupe, suite[2]);
    }
    enMots(h);
    if (h.classList.contains('vu') || calme) tourner();
  });

  /* ---------- 4. Barre et menu ---------- */
  /* texte clair ou foncé, selon ce qui se trouve sous la barre ; les scènes de l'accueil et du PC l'appellent aussi, car elles bougent encore un peu après le défilement */
  var teinte = '#FFFFFF', fonds = racine.dataset.fonds.split(' ');   /* couleurs du haut du verre et de la fin de page */
  function teinter() {
    var r = $('#feuille').getBoundingClientRect(), fin = r.bottom < 40, verre = fin || (etat.sombre && r.top > 40), nuit = etat.nuit && r.top <= 40;
    $('#barre').classList.toggle('est-sombre', verre || nuit);
    /* la barre du navigateur, sur téléphone, prend la couleur de la scène ; le fond de la page aussi, tout en bas, pour le rebond de fin de défilement */
    var c = fin ? fonds[1] : verre ? fonds[0] : nuit ? '#08080A' : '#FFFFFF';
    if (c !== teinte) { teinte = c; $('meta[name="theme-color"]').setAttribute('content', c); racine.style.backgroundColor = fin ? '#0B0B0C' : ''; }
  }
  (function () {
    var barre = $('#barre'), liens = $('#liens'), burger = $('#burger'), feuille = $('#feuille');
    var sections = $$('main section'), courante = null;
    /* loupe de verre : elle porte une copie teintée des mots. Le bord qui mène va plus vite que celui qui suit, elle s'étire comme une goutte */
    var loupe = el('li', 'loupe'), copie = el('div', 'loupe-mots'), g = 0; loupe.setAttribute('aria-hidden', 'true'); loupe.appendChild(copie); liens.appendChild(loupe);
    var bords = ressort([0, 0, 100], 300, 27, function (x) {   /* bord gauche, bord droit, grossissement en % */
      var large = Math.max(0, x[1] - x[0]), z = x[2] / 100;
      loupe.style.width = large.toFixed(2) + 'px'; loupe.style.transform = 'translateX(' + x[0].toFixed(2) + 'px) scale(' + (1 + (z - 1) * 0.6).toFixed(4) + ')';
      copie.style.transformOrigin = (x[0] + large / 2).toFixed(2) + 'px 50%'; copie.style.transform = 'translateX(' + (-x[0]).toFixed(2) + 'px) scale(' + z.toFixed(4) + ')';
    });
    function poser(a, survolee, direct) {
      var visible = loupe.classList.contains('est-visible');
      loupe.classList.toggle('est-visible', !!a);
      if (!a || !a.offsetWidth) return;
      var x = a.parentNode.offsetLeft;
      bords.vers([x, x + a.offsetWidth, survolee ? 117 : 100], { direct: direct || !visible, raideurs: x > g ? [190, 430, 260] : [430, 190, 260] });
      g = x;
    }
    auDefilement(function () {
      var repere = window.innerHeight * 0.45, active = sections[0], r = feuille.getBoundingClientRect();
      barre.classList.toggle('est-decollee', window.scrollY > 24);
      teinter();
      sections.forEach(function (s) { if (s.id !== 'contact' && s.getBoundingClientRect().top <= repere) active = s; });
      if (r.bottom < repere) active = $('#contact');
      var a = $('a[href="#' + active.id + '"]', liens);
      if (a === courante) return;
      if (courante) courante.removeAttribute('aria-current');
      if (a) a.setAttribute('aria-current', 'true');
      courante = a; poser(a);
    });
    window.addEventListener('resize', function () { defiler(); poser(courante, false, true); }, { passive: true });
    $$('a', liens).forEach(function (a) { a.addEventListener('pointerenter', function (e) { poser(a, e.pointerType === 'mouse'); }); });
    liens.addEventListener('pointerleave', function () { poser(courante); });
    auditeurs.push(function () {
      copie.replaceChildren.apply(copie, $$('a', liens).map(function (a) { return el('span', '', a.textContent); }));
      poser(courante, false, true);
    });
    if (document.fonts) document.fonts.ready.then(function () { poser(courante, false, true); });

    function ouvert() { return racine.classList.contains('menu-ouvert'); }
    function ouvrir(oui, rendreFocus) {
      racine.classList.toggle('menu-ouvert', oui);
      burger.setAttribute('aria-expanded', oui ? 'true' : 'false');
      burger.dataset.i18nAria = oui ? 'navToggleCloseAria' : 'navToggleAria';
      burger.setAttribute('aria-label', t(burger.dataset.i18nAria));
      if (rendreFocus) burger.focus();
    }
    burger.addEventListener('click', function () { ouvrir(!ouvert()); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && ouvert()) ouvrir(false, true); });
    document.addEventListener('pointerdown', function (e) { if (ouvert() && !barre.contains(e.target)) ouvrir(false); });
    window.addEventListener('saut', function () { if (ouvert()) ouvrir(false); });
    window.matchMedia('(min-width: 52.01rem)').addEventListener('change', function () { ouvrir(false); });
  }());

  /* ---------- 5. Sauts dans la page : au lieu de faire défiler tout le site, la page passe d'un cran à l'autre ---------- */
  function hauteur(cible) {
    var max = racine.scrollHeight - window.innerHeight;
    if (cible.id === 'main' || cible.id === 'accueil') return 0;
    if (cible.id === 'contact') return max;
    if (cible.id === 'selection' && etat.arrivee) return Math.min(etat.arrivee(), max);   /* au bout de la scène du PC, s'il y en a une */
    return borne(cible.getBoundingClientRect().top + window.scrollY + parseFloat(getComputedStyle(cible).paddingTop) - (cible.id === 'selection' ? 88 : Math.max(110, window.innerHeight * 0.16)), 0, max);
  }
  function aller(cible) {
    var y = hauteur(cible), ecart = y - window.scrollY;
    window.dispatchEvent(new Event('saut'));
    function poser() { window.scrollTo({ top: y, behavior: 'instant' }); suivre(true); }
    if (calme) poser();
    else if (!document.startViewTransition || Math.abs(ecart) < window.innerHeight * 0.7) window.scrollTo({ top: y, behavior: 'smooth' });
    else {
      racine.dataset.saut = ecart > 0 ? 'bas' : 'haut';
      var v = document.startViewTransition(poser);
      v.ready['catch'](function () {});
      v.finished.then(function () { delete racine.dataset.saut; }, function () { delete racine.dataset.saut; });
    }
    cible.setAttribute('tabindex', '-1'); cible.focus({ preventScroll: true });
  }
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href^="#"]'), cible = a && document.getElementById(a.getAttribute('href').slice(1));
    if (!cible || e.ctrlKey || e.metaKey || e.shiftKey) return;
    e.preventDefault(); aller(cible);
    if (a.hash !== window.location.hash) window.history.pushState(null, '', a.hash === '#main' ? window.location.pathname : a.hash);
  });
  window.addEventListener('popstate', function () { var c = document.getElementById(window.location.hash.slice(1) || 'accueil'); if (c && !c.closest('.piste')) aller(c); });
  if (window.location.hash === '#contact') window.addEventListener('load', function () { window.scrollTo({ top: racine.scrollHeight, behavior: 'instant' }); });

  /* ---------- 6. Apparitions : une seule fois, à l'arrivée ---------- */
  auditeurs.push(function () { $$('.titre, .machine-titre, .contact-titre').forEach(function (e) { enMots(e); }); });
  function montrer(e) { e.classList.add('vu'); if (e.id === 't-moment') tourner(); }
  if (calme || !('IntersectionObserver' in window)) $$('.titre, .machine-titre, .moment-phrase, .moment-texte, .colonne, .etapes li').forEach(function (e) { e.classList.add('vu'); });
  else {
    $$('.colonne').forEach(function (e, i) { e.style.setProperty('--retard', i * 90 + 'ms'); });
    var guet = new IntersectionObserver(function (vues) {
      vues.forEach(function (v) { if (v.isIntersecting) { montrer(v.target); guet.unobserve(v.target); } });
    }, { rootMargin: '0px 0px -10% 0px' });
    $$('.titre, .machine-titre, .moment-phrase, .moment-texte, .colonne, .etapes li').forEach(function (e) { guet.observe(e); });
  }

  /* ---------- 7. Contact : la feuille blanche se soulève et le découvre ---------- */
  (function () {
    var feuille = $('#feuille'), contact = $('#contact'), fond = $('#contactInt'), titre = $('#t-contact');
    function mesurer() { racine.classList.toggle('rideau', !calme && contact.offsetHeight <= window.innerHeight + 1); }
    mesurer(); window.addEventListener('resize', mesurer, { passive: true });
    auDefilement(function () {
      var p = borne(1 - feuille.getBoundingClientRect().bottom / window.innerHeight, 0, 1);
      if (p > 0.42 || calme) titre.classList.add('vu');
      if (!racine.classList.contains('rideau')) { fond.style.transform = ''; return; }
      fond.style.transform = p < 1 ? 'translateY(' + ((1 - p) * 9).toFixed(2) + 'vh) scale(' + (0.93 + 0.07 * p).toFixed(4) + ')' : '';
    });
  }());

  /* ---------- 8. Adresse recomposée, mentions légales ---------- */
  (function () {
    var lien = $('#courriel'), mentions = $('#mentions');
    if (lien) { var adresse = lien.dataset.u + String.fromCharCode(64) + lien.dataset.d; lien.textContent = adresse; lien.href = 'mailto:' + adresse; var copie = $('#courrielMentions'); if (copie) copie.textContent = adresse; }
    if (!mentions) return;
    $('#mentionsOuvrir').addEventListener('click', function () { mentions.showModal(); });
    mentions.addEventListener('click', function (e) { if (e.target === mentions || e.target.closest('[data-fermer]')) mentions.close(); });
  }());

  window.SITE = Object.freeze({ $: $, $$: $$, el: el, t: t, borne: borne, lisse: lisse, ressort: ressort, auDefilement: auDefilement, etat: etat, teinter: teinter, calme: calme, racine: racine,
    surLangue: function (f) { auditeurs.push(f); f(); } });
  if (langue !== LANGUES[0]) traduire(langue); else auditeurs.forEach(function (f) { f(); });
}());
