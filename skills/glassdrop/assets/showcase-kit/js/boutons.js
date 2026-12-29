/* Boutons : le reflet suit le pointeur, la pilule est attirée par lui et s'écrase sous la pression, comme une matière souple.
   Télécharger ou copier : elle se referme en cercle, un anneau se trace, une coche apparaît, elle se rouvre. */
(function () {
  'use strict';
  var S = window.SITE, $ = S.$, $$ = S.$$, annonce = $('#annonce');

  /* Une seule écoute pour toute la page : les boutons recopiés dans les fiches en profitent aussi */
  var matieres = new WeakMap(), courant = null;
  function matiere(b) {
    var m = matieres.get(b);
    if (!m) {
      var mot = $('.btn-mot', b);
      m = { appui: false, x: 0, y: 0, r: S.ressort([0, 0, 1, 1], 380, 17, function (x) {
        b.style.transform = 'translate3d(' + x[0].toFixed(2) + 'px,' + x[1].toFixed(2) + 'px,0) scale(' + x[2].toFixed(4) + ',' + x[3].toFixed(4) + ')';
        if (mot) mot.style.transform = 'translate3d(' + (x[0] * 0.35).toFixed(2) + 'px,' + (x[1] * 0.35).toFixed(2) + 'px,0)';
      }, 0.002) };
      matieres.set(b, m);
    }
    return m;
  }
  function viser(b, m, dessus) {
    var e = m.appui ? 0.94 : dessus ? 1.025 : 1, tire = m.appui ? Math.min(Math.hypot(m.x, m.y) / 900, 0.06) : 0;
    m.r.vers(dessus || m.appui ? [m.x * 0.16, m.y * 0.24, e + tire, e - tire] : [0, 0, 1, 1]);
  }
  function suivre(e, b) {
    var r = b.getBoundingClientRect(), m = matiere(b);
    m.x = e.clientX - r.left - r.width / 2; m.y = e.clientY - r.top - r.height / 2;
    b.style.setProperty('--x', (e.clientX - r.left).toFixed(1) + 'px'); b.style.setProperty('--y', (e.clientY - r.top).toFixed(1) + 'px');
    return m;
  }
  function quitter() { if (courant) { var m = matiere(courant); m.appui = false; viser(courant, m, false); courant = null; } }
  if (!S.calme) {
    document.addEventListener('pointermove', function (e) {
      var b = e.target.closest ? e.target.closest('.btn') : null;
      if (courant && b !== courant && !matiere(courant).appui) quitter();
      if (courant && matiere(courant).appui) b = courant;
      if (!b || (e.pointerType !== 'mouse' && !matiere(b).appui)) return;
      courant = b; viser(b, suivre(e, b), true);
    }, { passive: true });
    document.addEventListener('pointerdown', function (e) {
      var b = e.target.closest('.btn'); if (!b) return;
      courant = b; var m = suivre(e, b); m.appui = true; viser(b, m, true);
    }, { passive: true });
    ['pointerup', 'pointercancel'].forEach(function (type) {
      document.addEventListener(type, function (e) {
        if (!courant) return;
        var m = matiere(courant); m.appui = false;
        if (e.pointerType === 'mouse' && courant.contains(e.target)) viser(courant, m, true); else quitter();
      }, { passive: true });
    });
    document.documentElement.addEventListener('pointerleave', quitter);
  }

  /* ---------- Action terminée ---------- */
  function terminer(b) {
    if (b.dataset.occupe) return;
    b.dataset.occupe = '1'; annonce.textContent = S.t(b.dataset.fait);
    var etapes = S.calme ? [['est-coche', 0], ['est-fait', 0]] : [['est-charge', 0], ['est-coche', 860], ['est-fait', 1180]];
    etapes.forEach(function (x) { window.setTimeout(function () { b.classList.add(x[0]); if (x[0] === 'est-fait') b.classList.remove('est-charge'); }, x[1]); });
    window.setTimeout(function () { b.classList.remove('est-coche', 'est-fait'); delete b.dataset.occupe; annonce.textContent = ''; }, 3400);
  }
  $$('a[data-fait]').forEach(function (b) { b.addEventListener('click', function () { terminer(b); }); });
  var copier = $('#copier'), lien = $('#courriel');
  if (!copier) return;
  if (!navigator.clipboard) copier.hidden = true;
  else copier.addEventListener('click', function () {
    navigator.clipboard.writeText(lien.textContent).then(function () { terminer(copier); }, function () { lien.focus(); });
  });
}());
