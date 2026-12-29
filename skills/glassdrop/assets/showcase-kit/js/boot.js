/* Exécuté dans le <head>, avant le premier affichage : signale que JavaScript est actif et que les mouvements sont permis.
   Sans script, ou si le script principal ne se charge pas, la page reste complète et lisible. */
(function () {
  'use strict';
  var c = document.documentElement.classList;
  c.add('js');
  if (!window.matchMedia('(prefers-reduced-motion: reduce)').matches) c.add('anime');
  if (!document.startViewTransition) c.add('sans-passage');
  window.addEventListener('load', function () { if (!window.SITE) c.remove('js', 'anime'); });
}());
