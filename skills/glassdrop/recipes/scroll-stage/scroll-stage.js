// scroll-stage: a pinned scene that follows the reader. The scroll stays native (no hijacking, no fake
// scrollbar); only the picture is smoothed. Steps are ordinary blocks of text that pass over the scene, so
// the story reads the same without JavaScript, and progress is measured from them: 0 = first step centred,
// 1 = second step centred, 1.5 = half-way between the second and the third...
import { createStage } from '../../lib/stage.js';

const DEFAULTS = {
  steps: '[data-gd-step]',
  smoothing: 9,             // how fast the picture catches up with the scroll; 0 = locked to it
  onProgress: null          // (progress, { index, count, reduced }) => void
};

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const steps = [...host.querySelectorAll(o.steps)];
  let centres = [], shown = null, current = -1;

  function measure() {
    centres = steps.map((s) => { const r = s.getBoundingClientRect(); return r.top + r.height / 2 + window.scrollY; });
  }

  function reading() {
    const at = window.scrollY + window.innerHeight / 2, last = centres.length - 1;
    if (last < 0 || at <= centres[0]) return 0;
    if (at >= centres[last]) return last;
    let k = 0;
    while (at > centres[k + 1]) k++;
    return k + (at - centres[k]) / (centres[k + 1] - centres[k] || 1);
  }

  function render(_, dt) {
    const goal = reading();
    // reduced motion: no travelling, the picture changes from one step to the next
    if (stage.reduced) shown = Math.round(goal);
    else if (shown === null || !o.smoothing) shown = goal;
    else shown += (goal - shown) * (1 - Math.exp(-dt * o.smoothing));
    if (Math.abs(goal - shown) < 0.0008) shown = stage.reduced ? shown : goal;
    const index = Math.round(goal);
    if (index !== current) {
      current = index;
      steps.forEach((s, k) => s.classList.toggle('is-current', k === index));
      host.dataset.gdStepIndex = String(index);
      host.dispatchEvent(new CustomEvent('gd:step', { detail: { index } }));
    }
    host.style.setProperty('--gd-progress', (shown / Math.max(steps.length - 1, 1)).toFixed(4));
    if (o.onProgress) o.onProgress(shown, { index, count: steps.length, reduced: stage.reduced });
    return !stage.reduced && shown !== goal;
  }

  const stage = createStage(host, { render, resize: measure, reducedChange: () => stage.invalidate() });
  stage.on(window, 'scroll', () => stage.invalidate(), { passive: true });
  stage.on(window, 'resize', () => { measure(); stage.invalidate(); }, { passive: true });
  document.fonts.ready.then(() => { measure(); stage.invalidate(); });
  stage.own(() => {
    host.style.removeProperty('--gd-progress');
    delete host.dataset.gdStepIndex;
    steps.forEach((s) => s.classList.remove('is-current'));
  });
  stage.measure();
  return {
    get progress() { return shown || 0; },
    /** bring a step to the centre of the screen */
    goTo(index) {
      measure();
      const top = centres[Math.max(0, Math.min(centres.length - 1, index))] - window.innerHeight / 2;
      window.scrollTo({ top, behavior: stage.reduced ? 'auto' : 'smooth' });
    },
    destroy: () => stage.destroy()
  };
}
