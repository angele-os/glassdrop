// text-reveal: two ways to bring a sentence in without hiding it from anyone.
//   light: letters are lit word after word as the reader scrolls through the sentence
//   rise:  words rise from behind a mask once, when the sentence enters the screen
// Without JavaScript, or with reduced motion, the text is simply there.
import { createStage } from '../../lib/stage.js';
import { splitText } from '../../lib/text.js';

const DEFAULTS = {
  mode: 'light',
  start: 0.86,     // light: reveal begins when the top of the text reaches this fraction of the viewport
  end: 0.38,       // light: and ends when its bottom reaches this one
  stagger: 55      // rise: ms between words
};

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const lit = getComputedStyle(host).color;
  const parts = splitText(host, { letters: false });
  const words = parts.words;
  const stage = createStage(host, { render: o.mode === 'light' ? paint : undefined, reducedChange: apply, rootMargin: '0px' });
  host.style.setProperty('--gd-lit', lit);
  let total = 0;
  const spans = words.map((w) => {
    const start = total, size = w.textContent.length;
    total += size + 1;
    return { start, size };
  });

  if (o.mode === 'rise') {
    words.forEach((word, i) => {
      const inner = document.createElement('span');
      inner.className = 'gd-rise';
      inner.textContent = word.textContent;
      inner.style.transitionDelay = `${i * o.stagger}ms`;
      word.replaceChildren(inner);
    });
  }

  let shown = false;
  const io = o.mode === 'rise' ? new IntersectionObserver((entries) => {
    if (entries.some((e) => e.isIntersecting)) { shown = true; host.classList.add('is-in'); io.disconnect(); }
  }, { threshold: 0.3 }) : null;

  function apply() {
    host.classList.toggle(`gd-reveal--${o.mode}`, !stage.reduced);
    if (stage.reduced && o.mode === 'rise') host.classList.add('is-in');
    stage.invalidate();
  }

  function paint() {
    if (stage.reduced) return false;
    const r = host.getBoundingClientRect(), vh = window.innerHeight;
    const travel = vh * (o.start - o.end) + r.height;
    const p = Math.max(0, Math.min(1, (vh * o.start - r.top) / travel));
    const front = p * total;
    words.forEach((word, i) => {
      const f = Math.max(0, Math.min(1, (front - spans[i].start) / (spans[i].size || 1)));
      word.style.setProperty('--f', `${(f * 100).toFixed(1)}%`);
    });
    return false;
  }

  apply();
  if (io && !shown) io.observe(host);
  if (o.mode === 'light') {
    stage.on(window, 'scroll', () => stage.invalidate(), { passive: true });
    stage.on(window, 'resize', () => stage.invalidate(), { passive: true });
  }
  stage.own(() => {
    if (io) io.disconnect();
    host.classList.remove(`gd-reveal--${o.mode}`, 'is-in');
    host.style.removeProperty('--gd-lit');
    parts.restore();
  });
  stage.measure();
  stage.invalidate();
  return { destroy: () => stage.destroy() };
}
