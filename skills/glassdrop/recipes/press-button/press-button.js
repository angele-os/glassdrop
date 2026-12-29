// press-button: a button with weight. It leans towards the mouse, sinks when pressed, and tells the truth
// about what it started: busy (ring), done (tick) or failed, with the label changed for everyone.
import { createTicker, Spring } from '../../lib/spring.js';
import { prefersReducedMotion } from '../../lib/stage.js';

const NS = 'http://www.w3.org/2000/svg';
const DEFAULTS = {
  action: null,             // async (event) => void; resolve = done, reject = failed
  pull: 0.16,               // how far it leans towards the mouse, as a part of the distance
  rest: 1800                // ms before the normal label comes back
};

function icon() {
  const svg = document.createElementNS(NS, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', 'gd-press__icon');
  svg.setAttribute('aria-hidden', 'true');
  for (const [name, d] of [['ring', 'M12 3a9 9 0 1 1 0 18a9 9 0 0 1 0-18'], ['tick', 'M7.5 12.4l3.1 3.1l6-6.6'], ['cross', 'M8.5 8.5l7 7M15.5 8.5l-7 7']]) {
    const path = document.createElementNS(NS, 'path');
    path.setAttribute('d', d);
    path.setAttribute('pathLength', '1');
    path.setAttribute('class', `gd-press__${name}`);
    svg.append(path);
  }
  return svg;
}

export function mount(button, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const label = button.querySelector('[data-gd-label]') || button, words = { idle: label.textContent, busy: button.dataset.busy, done: button.dataset.done, failed: button.dataset.failed };
  const status = document.createElement('span'), picture = icon();
  status.className = 'gd-sr';
  status.setAttribute('role', 'status');
  button.after(status);
  button.classList.add('gd-press');
  if (o.action) button.prepend(picture);

  const x = new Spring(0, { stiffness: 210, damping: 15, precision: 0.02 }), y = new Spring(0, { stiffness: 210, damping: 15, precision: 0.02 });
  const press = new Spring(1, { stiffness: 420, damping: 18, precision: 0.0005 });
  const ticker = createTicker((dt) => {
    let moving = x.step(dt);
    moving = y.step(dt) || moving;
    moving = press.step(dt) || moving;
    button.style.transform = x.value || y.value || press.value !== 1 ? `translate(${x.value.toFixed(2)}px, ${y.value.toFixed(2)}px) scale(${press.value.toFixed(4)})` : '';
    return moving;
  });
  let state = 'idle', timer = 0, frame = 0;

  function setState(next) {
    window.clearTimeout(timer);
    window.cancelAnimationFrame(frame);
    const from = button.offsetWidth;
    state = next;
    button.dataset.state = next;
    button.toggleAttribute('aria-busy', next === 'busy');
    if (next === 'busy') button.setAttribute('aria-disabled', 'true'); else button.removeAttribute('aria-disabled');
    label.textContent = words[next] || words.idle;
    status.textContent = next === 'idle' ? '' : words[next] || '';
    button.style.width = '';
    const to = button.offsetWidth;
    if (from !== to && !prefersReducedMotion()) {       // the width follows the new label
      button.style.width = `${from}px`;
      frame = window.requestAnimationFrame(() => { frame = window.requestAnimationFrame(() => { button.style.width = `${to}px`; }); });
      timer = window.setTimeout(() => { button.style.width = ''; }, 420);
    }
    if (next === 'done' || next === 'failed') timer = window.setTimeout(() => setState('idle'), next === 'done' ? o.rest : o.rest * 2);
  }

  async function run(event) {
    if (!o.action || state === 'busy') { if (event) event.preventDefault(); return; }
    setState('busy');
    try { await o.action(event); setState('done'); } catch { setState('failed'); }
  }

  const events = {
    pointermove(e) {
      if (e.pointerType !== 'mouse' || prefersReducedMotion()) return;
      const r = button.getBoundingClientRect();
      x.set((e.clientX - (r.left + r.width / 2 - x.value)) * o.pull);
      y.set((e.clientY - (r.top + r.height / 2 - y.value)) * o.pull * 1.4);
      ticker.wake();
    },
    pointerleave() { x.set(0); y.set(0); press.set(1); ticker.wake(); },
    pointerdown() { if (!prefersReducedMotion()) { press.set(0.95); ticker.wake(); } },
    pointerup() { press.set(1); ticker.wake(); },
    click: run
  };
  for (const [type, listener] of Object.entries(events)) button.addEventListener(type, listener);
  return {
    get state() { return state; },
    run, setState,
    destroy() {
      ticker.stop();
      window.clearTimeout(timer);
      window.cancelAnimationFrame(frame);
      for (const [type, listener] of Object.entries(events)) button.removeEventListener(type, listener);
      status.remove();
      picture.remove();
      label.textContent = words.idle;
      button.classList.remove('gd-press');
      button.removeAttribute('aria-busy');
      button.removeAttribute('aria-disabled');
      delete button.dataset.state;
      button.style.transform = button.style.width = '';
    }
  };
}
