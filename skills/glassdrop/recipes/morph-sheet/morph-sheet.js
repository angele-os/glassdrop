// morph-sheet: the card you press becomes the dialog, and goes back to its place when it closes.
// A native <dialog> does the work (focus, Escape, inert page); View Transitions only draw the journey.
import { prefersReducedMotion } from '../../lib/stage.js';

const DEFAULTS = { trigger: '[data-gd-sheet]', card: '[data-gd-card]', close: '[data-gd-close]', name: 'gd-sheet' };

/** let the pictures of an element decode before it is shown (at most 250 ms) */
function ready(element) {
  const pictures = [...element.querySelectorAll('img')].map((img) => { img.loading = 'eager'; return img.decode().catch(() => {}); });
  return Promise.race([Promise.all(pictures), new Promise((done) => { setTimeout(done, 250); })]);
}

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options }, root = document.documentElement;
  let from = null, current = null, running = null;

  function morph(before, after, change) {
    if (!document.startViewTransition || prefersReducedMotion() || !before) { change(); return null; }
    before.style.viewTransitionName = o.name;
    root.classList.add('gd-morphing');
    running = document.startViewTransition(() => {
      before.style.viewTransitionName = '';
      change();
      if (after()) after().style.viewTransitionName = o.name;
    });
    running.ready.catch(() => {});
    return running.finished.catch(() => {}).then(() => {
      for (const e of [before, after()]) if (e) e.style.viewTransitionName = '';
      root.classList.remove('gd-morphing');
      running = null;
    });
  }

  async function open(id, trigger) {
    const dialog = document.getElementById(id);
    if (!dialog || dialog.open || running) return;
    from = trigger ? trigger.closest(o.card) || trigger : null;
    current = dialog;
    await ready(dialog);
    morph(from, () => dialog, () => { dialog.showModal(); dialog.scrollTop = 0; });
    host.dispatchEvent(new CustomEvent('gd:sheet', { detail: { id, open: true } }));
  }

  function close() {
    const dialog = current;
    if (!dialog || !dialog.open || running) return;
    morph(dialog, () => from, () => dialog.close());
    current = null;
    host.dispatchEvent(new CustomEvent('gd:sheet', { detail: { id: dialog.id, open: false } }));
  }

  const onClick = (e) => {
    const trigger = e.target.closest(o.trigger);
    if (trigger && host.contains(trigger)) { open(trigger.dataset.gdSheet, trigger); return; }
    if (current && (e.target.closest(o.close) || e.target === current)) close();       // the backdrop is the dialog itself
  };
  const onCancel = (e) => { if (e.target === current) { e.preventDefault(); close(); } };
  document.addEventListener('click', onClick);
  document.addEventListener('cancel', onCancel, true);
  return {
    open, close,
    destroy() {
      document.removeEventListener('click', onClick);
      document.removeEventListener('cancel', onCancel, true);
      if (current && current.open) current.close();
      root.classList.remove('gd-morphing');
    }
  };
}
