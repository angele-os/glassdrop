// spring-carousel: a row that scrolls natively (touch, trackpad, keyboard, scroll-snap) and gains weight with
// a mouse: it can be thrown, and buttons move it with a spring that keeps its speed if you click again.
import { addClass, createStage } from '../../lib/stage.js';
import { Spring } from '../../lib/spring.js';

const DEFAULTS = {
  track: '[data-gd-track]', prev: '[data-gd-prev]', next: '[data-gd-next]',
  stiffness: 95, damping: 18.5,
  slideLabel: '{n} of {total}'      // name of slides that are not list items; {n} and {total} are replaced
};

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const track = host.querySelector(o.track), slides = [...track.children];
  const prev = host.querySelector(o.prev), next = host.querySelector(o.next);
  const x = new Spring(0, { stiffness: o.stiffness, damping: o.damping, precision: 0.3 });
  let driving = false, drag = null, index = -1, moved = false;

  const undo = [addClass(host, 'gd-carousel'), addClass(host, 'is-live'), addClass(track, 'gd-carousel__track')];
  // remember what the page said before, to give it back on destroy()
  const given = [...slides, prev, next].filter(Boolean).map((e) => [e, ['role', 'aria-roledescription', 'aria-label', 'aria-disabled'].map((a) => [a, e.getAttribute(a)])]);
  slides.forEach((s, k) => {
    if (s.tagName === 'LI') return;                  // a real list already says "2 of 5"
    s.setAttribute('role', 'group');
    s.setAttribute('aria-roledescription', 'slide');
    if (!s.hasAttribute('aria-label')) s.setAttribute('aria-label', o.slideLabel.replace('{n}', k + 1).replace('{total}', slides.length));
  });

  const place = (k) => slides[k].offsetLeft + slides[k].offsetWidth / 2 - track.clientWidth / 2;
  const limit = (v) => Math.max(0, Math.min(track.scrollWidth - track.clientWidth, v));
  const nearest = (scroll) => slides.reduce((best, _, k) => (Math.abs(limit(place(k)) - scroll) < Math.abs(limit(place(best)) - scroll) ? k : best), 0);

  function render(_, dt) {
    let moving = false;
    if (driving && !drag) {
      moving = x.step(dt);
      track.scrollLeft = x.value;
      if (!moving) { driving = false; track.classList.remove('is-driven'); }
    }
    const centre = track.scrollLeft + track.clientWidth / 2;
    slides.forEach((s) => {
      const d = Math.max(-1.6, Math.min(1.6, (s.offsetLeft + s.offsetWidth / 2 - centre) / (s.offsetWidth || 1)));
      s.style.setProperty('--gd-d', stage.reduced ? '0' : d.toFixed(4));
      s.style.setProperty('--gd-a', stage.reduced ? '0' : Math.min(1, Math.abs(d)).toFixed(4));
    });
    const now = nearest(driving ? limit(x.target) : track.scrollLeft);
    if (now !== index) {
      index = now;
      slides.forEach((s, k) => s.classList.toggle('is-current', k === index));
      if (prev) prev.setAttribute('aria-disabled', String(index === 0));
      if (next) next.setAttribute('aria-disabled', String(index === slides.length - 1));
      host.dispatchEvent(new CustomEvent('gd:slide', { detail: { index } }));
    }
    return moving;
  }
  const stage = createStage(track, { render, resize() { stage.invalidate(); } });

  function goTo(k, velocity = 0) {
    const target = limit(place(Math.max(0, Math.min(slides.length - 1, k))));
    if (stage.reduced) { track.scrollTo({ left: target, behavior: 'auto' }); return; }
    if (!driving) { x.set(track.scrollLeft, { immediate: true }); x.velocity = velocity; }
    driving = true;
    track.classList.add('is-driven');       // scroll-snap would fight the spring
    x.set(target);
    stage.invalidate();
  }

  stage.on(track, 'scroll', () => stage.invalidate(), { passive: true });
  if (prev) stage.on(prev, 'click', () => goTo(index - 1));
  if (next) stage.on(next, 'click', () => goTo(index + 1));
  // touch and trackpads keep the native scroll; only the mouse is handled here
  stage.on(track, 'pointerdown', (e) => {
    if (e.pointerType !== 'mouse') { driving = false; track.classList.remove('is-driven'); return; }
    if (e.button) return;
    drag = { x: e.clientX, scroll: track.scrollLeft, time: e.timeStamp, speed: 0, id: e.pointerId };
    moved = false;
  });
  stage.on(window, 'pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const dx = e.clientX - drag.x;
    if (!moved && Math.abs(dx) < 5) return;
    if (!moved) { moved = true; driving = true; track.classList.add('is-driven', 'is-dragged'); track.setPointerCapture(e.pointerId); }
    const at = drag.scroll - dx, elapsed = Math.max(1, e.timeStamp - drag.time) / 1000;
    drag.speed = drag.speed * 0.6 + ((at - x.value) / elapsed) * 0.4;
    drag.time = e.timeStamp;
    x.set(at, { immediate: true });
    track.scrollLeft = at;
  });
  const release = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const speed = e.timeStamp - drag.time > 90 ? 0 : drag.speed;
    drag = null;
    if (!moved) return;
    track.classList.remove('is-dragged');
    driving = false;
    goTo(nearest(limit(track.scrollLeft + speed * 0.22)), speed);
  };
  stage.on(window, 'pointerup', release);
  stage.on(window, 'pointercancel', release);
  stage.on(track, 'click', (e) => { if (moved) { e.preventDefault(); e.stopPropagation(); moved = false; } }, true);
  stage.on(track, 'dragstart', (e) => e.preventDefault());
  stage.own(() => {
    undo.forEach((f) => f());
    track.classList.remove('is-driven', 'is-dragged');
    given.forEach(([e, list]) => list.forEach(([a, v]) => (v === null ? e.removeAttribute(a) : e.setAttribute(a, v))));
    slides.forEach((s) => { s.classList.remove('is-current'); s.style.removeProperty('--gd-d'); s.style.removeProperty('--gd-a'); });
  });
  stage.measure();
  return { get index() { return index; }, goTo, next: () => goTo(index + 1), prev: () => goTo(index - 1), destroy: () => stage.destroy() };
}
