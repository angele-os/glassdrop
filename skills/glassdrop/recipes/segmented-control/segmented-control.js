// segmented-control: native radio buttons with a thumb that stretches from one choice to the next.
// The leading edge leaves first and the trailing edge catches up, like a drop being pulled.
import { createTicker, Spring } from '../../lib/spring.js';
import { addClass, prefersReducedMotion } from '../../lib/stage.js';

const DEFAULTS = { fast: [420, 34], slow: [210, 25] };      // [stiffness, damping] of the leading and trailing edges

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const inputs = [...host.querySelectorAll('input[type="radio"]')], thumb = document.createElement('span');
  thumb.className = 'gd-segments__thumb';
  thumb.setAttribute('aria-hidden', 'true');
  const undo = [addClass(host, 'gd-segments'), addClass(host, 'is-live')];
  host.prepend(thumb);
  const left = new Spring(0, { precision: 0.05 }), right = new Spring(0, { precision: 0.05 });

  function paint() {
    thumb.style.transform = `translateX(${left.value.toFixed(2)}px)`;
    thumb.style.width = `${Math.max(0, right.value - left.value).toFixed(2)}px`;
  }
  const ticker = createTicker((dt) => { let moving = left.step(dt); moving = right.step(dt) || moving; paint(); return moving; });

  function move(immediate) {
    const input = inputs.find((i) => i.checked);
    if (!input) return;
    const label = input.closest('label') || host.querySelector(`label[for="${CSS.escape(input.id)}"]`);
    const a = label.offsetLeft, b = a + label.offsetWidth, forward = a > left.target;
    [[left, !forward], [right, forward]].forEach(([s, leads]) => { [s.stiffness, s.damping] = leads ? o.fast : o.slow; });
    const now = immediate || prefersReducedMotion();
    left.set(a, { immediate: now });
    right.set(b, { immediate: now });
    if (now) paint(); else ticker.wake();
  }
  const change = () => { move(false); host.dispatchEvent(new CustomEvent('gd:choice', { detail: { value: inputs.find((i) => i.checked).value } })); };
  host.addEventListener('change', change);
  const sizes = new ResizeObserver(() => move(true));
  sizes.observe(host);
  move(true);
  return {
    get value() { const i = inputs.find((e) => e.checked); return i ? i.value : null; },
    set(value) { const i = inputs.find((e) => e.value === value); if (i && !i.checked) { i.checked = true; change(); } },
    destroy() { ticker.stop(); sizes.disconnect(); host.removeEventListener('change', change); thumb.remove(); undo.forEach((f) => f()); }
  };
}
