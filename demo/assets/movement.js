import { mount } from '../../skills/glassdrop/recipes/orbit-studio/orbit-studio.js';
import { mount as segments } from '../../skills/glassdrop/recipes/segmented-control/segmented-control.js';
import { prefersReducedMotion } from '../../skills/glassdrop/lib/stage.js';
import { createMovement } from '../../skills/glassdrop/scenes/watch-movement.js';

const $ = (id) => document.getElementById(id);
const note = $('note'), intro = note.textContent, open = $('open'), buttons = [...$('parts').querySelectorAll('button')];

const view = mount($('view'), {
  model: createMovement(),
  label: 'Watch movement in 3D. Arrow keys turn it, plus and minus bring it closer.',
  yaw: -0.42, pitch: 0.74, distance: 76, target: [0, 0.6, 0],
  shift: [-0.2, -0.07],                               // leave room for the text on wide screens
  open: { distance: 132, target: [0, 13.4, 0], pitch: 0.42 }
});

// the watch puts itself together once, as an introduction
if (view.supported && !prefersReducedMotion()) {
  view.explode(1, { immediate: true });
  window.setTimeout(() => view.explode(open.valueAsNumber / 100), 700);
}

buttons.forEach((b) => {
  b.setAttribute('aria-pressed', 'false');
  b.addEventListener('click', () => {
    const chosen = b.getAttribute('aria-pressed') === 'true' ? null : b.dataset.part;
    if (!view.supported) { show(chosen); return; }
    if (chosen && !['bridges', 'jewels', 'screws', 'plate'].includes(chosen) && open.valueAsNumber < 60) {   // hidden inside: open the watch first
      open.value = 100;
      view.explode(1);
    }
    view.focus(chosen);
  });
});

function show(id) {
  buttons.forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.part === id)));
  const b = buttons.find((e) => e.dataset.part === id);
  note.textContent = b ? `${b.textContent}. ${b.dataset.note}` : intro;
}
$('view').addEventListener('gd:select', (e) => show(e.detail.id));
$('view').addEventListener('gd:hover', (e) => buttons.forEach((b) => b.classList.toggle('is-hovered', b.dataset.part === e.detail.id)));

document.querySelector('.watch__controls').hidden = !view.supported;      // nothing to turn: the picture and the notes remain
open.addEventListener('input', () => view.explode(open.valueAsNumber / 100));
segments($('speed'));
$('speed').addEventListener('gd:choice', (e) => view.setSpeed(Number(e.detail.value)));
$('left').addEventListener('click', () => view.turn(-0.5));
$('right').addEventListener('click', () => view.turn(0.5));
