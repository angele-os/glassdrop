// window.start(name), window.stop(name), window.info(name): used by tests/test_browser.py
import { createLamp } from '../../skills/glassdrop/scenes/lamps.js';
import { createPavilion } from '../../skills/glassdrop/scenes/pavilion.js';
import { motion } from '../../skills/glassdrop/lib/stage.js';

const SELF = { 'text-reveal': 'p', 'press-button': 'button', 'segmented-control': 'fieldset' };
const OPTIONS = {
  'liquid-lens': () => ({ target: 'h2' }),
  'orbit-studio': () => { const m = createLamp('plumb'); return { model: m, distance: m.distance, target: m.target, idle: 0.2 }; },
  'scene-story': () => ({ model: createPavilion(), keys: [{ hour: 8, open: 0, yaw: 0.6, pitch: 0.2, distance: 36, target: [0, 1, 0] }, { hour: 22, open: 0, yaw: -0.3, pitch: 0.1, distance: 30, target: [0, 1, 2] }] }),
  'press-button': () => ({ rest: 400, action: () => new Promise((done, fail) => { setTimeout(window.failNext ? fail : done, 250); window.failNext = false; }) })
};
const running = new Map(), before = new Map();
const plain = (e) => e.outerHTML.replace(/ (?:class|style)=""/g, '').replace(/ (class|style)="([^"]*)"/g, (_, k, v) => ` ${k}="${v.trim()}"`);

window.motion = motion;
window.start = async (name, extra = {}) => {
  const section = document.querySelector(`[data-fixture="${name}"]`);
  if (!document.querySelector(`link[data-for="${name}"]`)) {
    for (const file of name === 'scene-story' ? ['scroll-stage', name] : [name]) {
      const link = document.createElement('link');
      link.rel = 'stylesheet';
      link.href = `../../skills/glassdrop/recipes/${file}/${file}.css`;
      link.dataset.for = name;
      document.head.append(link);
      await new Promise((done, fail) => { link.onload = done; link.onerror = () => fail(new Error(`no stylesheet for ${file}`)); });
    }
  }
  section.classList.add('is-on');
  if (name === 'scroll-stage' || name === 'scene-story') section.classList.add('gd-scroll');
  before.set(name, plain(section));
  const { mount } = await import(`../../skills/glassdrop/recipes/${name}/${name}.js`);
  const host = SELF[name] ? section.querySelector(SELF[name]) : section, options = { ...(OPTIONS[name] ? OPTIONS[name]() : {}), ...extra };
  running.set(name, name === 'page-transitions' ? mount(options) : mount(host, options));
  return window.info(name);
};
window.handle = (name) => running.get(name);
window.info = (name) => { const h = running.get(name); return { supported: h.supported, methods: Object.keys(h) }; };
window.stop = (name) => {
  const section = document.querySelector(`[data-fixture="${name}"]`);
  running.get(name).destroy();
  running.delete(name);
  const after = plain(section), clean = after === before.get(name);
  section.classList.remove('is-on');
  return { clean, before: before.get(name), after };
};
window.ready = true;
if (location.hash === '#report') import('./report.js');
