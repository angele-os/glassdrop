import { mount as carousel } from '../../skills/glassdrop/recipes/spring-carousel/spring-carousel.js';
import { mount as sheets } from '../../skills/glassdrop/recipes/morph-sheet/morph-sheet.js';
import { Spring, createTicker } from '../../skills/glassdrop/lib/spring.js';
import { prefersReducedMotion } from '../../skills/glassdrop/lib/stage.js';

const $ = (id) => document.getElementById(id), cards = [...document.querySelectorAll('.card')];
carousel($('shelf'));

// one lamp at a time: switching one on switches the others off
function light(card, on) {
  cards.forEach((c) => {
    const lit = c === card && on, button = c.querySelector('[data-switch]');
    c.classList.toggle('is-on', lit);
    button.setAttribute('aria-pressed', String(lit));
    button.textContent = lit ? 'Switch off' : 'Switch on';
  });
}
cards.forEach((c) => c.querySelector('[data-switch]').addEventListener('click', () => light(c, !c.classList.contains('is-on'))));

// ---- the sheet: a picture first, then the 3D view once its code has arrived
const view = $('sheet-view'), still = $('sheet-still'), sw = $('sheet-switch'), level = new Spring(0, { stiffness: 40, damping: 12.5 });
let current = null, model = null, orbit = null, visit = 0;
const glow = () => { if (model) model.setLight(Math.max(0, level.value)); view.style.setProperty('--glow', Math.max(0, level.value).toFixed(3)); if (orbit && orbit.refresh) orbit.refresh(); };
const ticker = createTicker((dt) => { const moving = level.step(dt); glow(); return moving; });

function show(on, immediate = prefersReducedMotion()) {
  light(current, on);
  sw.setAttribute('aria-pressed', String(on));
  sw.textContent = on ? 'Switch off' : 'Switch on';
  still.src = `assets/lamps/${current.dataset.lamp}-${on ? 'on' : 'off'}.webp`;
  level.set(on ? 1 : 0, { immediate });
  if (immediate) glow(); else ticker.wake();
}
sw.addEventListener('click', () => show(!current.classList.contains('is-on')));

// fill the sheet before morph-sheet opens it (capture phase: this runs first)
document.addEventListener('click', (e) => {
  const trigger = e.target.closest('[data-gd-sheet]');
  if (!trigger) return;
  current = trigger.closest('.card');
  const more = current.querySelector('.card__more');
  $('sheet-title').textContent = current.querySelector('h2').textContent;
  $('sheet-line').textContent = current.querySelector('.card__line').textContent;
  $('sheet-price').textContent = current.querySelector('.card__price').textContent;
  $('sheet-more').textContent = more.textContent;
  for (const key of ['size', 'made', 'light']) $(`sheet-${key}`).textContent = more.dataset[key];
  show(current.classList.contains('is-on'), true);
}, true);

sheets(document.body);
document.body.addEventListener('gd:sheet', async (e) => {
  const mine = ++visit;
  if (!e.detail.open) { if (orbit) orbit.destroy(); orbit = model = null; return; }
  const [{ mount }, { createLamp }] = await Promise.all([import('../../skills/glassdrop/recipes/orbit-studio/orbit-studio.js'), import('../../skills/glassdrop/scenes/lamps.js')]);
  await new Promise((done) => { window.setTimeout(done, prefersReducedMotion() ? 0 : 620); });      // let the card land first
  if (mine !== visit || !$('sheet').open) return;
  model = createLamp(current.dataset.lamp);
  glow();
  orbit = mount(view, { model, label: `${$('sheet-title').textContent} in 3D. Arrow keys turn it.`, yaw: -0.45, pitch: 0.13, pitchRange: [-0.1, 1.2], fov: 0.32, distance: model.distance * 1.04, target: model.target });
});
