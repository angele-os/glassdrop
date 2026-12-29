// GLASSDROP core: the lifecycle every animated recipe shares.
// Size and pixel ratio, visibility (off-screen or hidden tab draws nothing), prefers-reduced-motion,
// one page-wide pause switch and a clean teardown.
// Importing this file is safe during server rendering: nothing touches window until createStage() runs.

const subscribers = new Set();
let paused = false;
const MOST_PIXELS = 3840 * 2160;          // a canvas is never asked to be larger than a 4K screen, whatever the page or its options say
const notify = () => subscribers.forEach((fn) => fn(paused));

/** Page-wide switch for autonomous motion (give users a "Pause motion" button: WCAG 2.2.2). */
export const motion = Object.freeze({
  get paused() { return paused; },
  pause() { if (!paused) { paused = true; notify(); } },
  resume() { if (paused) { paused = false; notify(); } },
  toggle() { if (paused) motion.resume(); else motion.pause(); },
  subscribe(fn) { subscribers.add(fn); return () => subscribers.delete(fn); }
});

/**
 * Add a class; returns a function that takes it away again.
 * A class already written in the HTML (so that the page looks right before the script, or without it) is left alone.
 */
export function addClass(element, name) {
  if (element.classList.contains(name)) return () => {};
  element.classList.add(name);
  return () => element.classList.remove(name);
}

/** An option that sets an amount of work, kept between two limits: a wrong or hostile number cannot freeze the page. */
export function within(value, least, most, otherwise = least) {
  const number = Number(value);
  return Number.isFinite(number) ? Math.min(most, Math.max(least, number)) : otherwise;
}

export function prefersReducedMotion() {
  return typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

/**
 * @param {HTMLElement} host element whose size and visibility drive the animation
 * @param {object} [options]
 * @param {(time:number, dt:number) => boolean} [options.render] draw one frame; return true to get another one
 * @param {(width:number, height:number, dpr:number) => void} [options.resize] size changed (CSS pixels)
 * @param {(reduced:boolean) => void} [options.reducedChange] the reduced-motion setting changed
 * @param {boolean} [options.continuous] keep drawing while visible and motion is allowed
 * @param {number} [options.maxDpr] cap on devicePixelRatio
 * @param {boolean} [options.adaptive] lower the resolution on devices that cannot keep up (and put it back if that does not help)
 */
export function createStage(host, options = {}) {
  const { render, resize, reducedChange, continuous = false, maxDpr = 2, adaptive = false, rootMargin = '80px' } = options;
  const query = window.matchMedia('(prefers-reduced-motion: reduce)');
  const cleanups = [];
  let frame = 0, last = 0, onScreen = true, destroyed = false, wantContinuous = continuous;
  let quality = 1, average = 16, samples = 0, trial = null, adapting = adaptive;

  const stage = {
    host,
    width: 0,
    height: 0,
    dpr: 1,
    /** the visitor asked for reduced motion */
    get reduced() { return query.matches; },
    /** no autonomous motion: reduced motion or page paused (direct manipulation may still move things) */
    get still() { return query.matches || paused; },
    /** true after destroy(): test it when something asynchronous comes back late */
    get destroyed() { return destroyed; },
    get active() { return !destroyed && onScreen && !document.hidden; },
    /** request one frame */
    invalidate() { if (!frame && stage.active) frame = window.requestAnimationFrame(tick); },
    setContinuous(value) { wantContinuous = value; if (value) stage.invalidate(); },
    on(target, type, listener, opts) {
      target.addEventListener(type, listener, opts);
      cleanups.push(() => target.removeEventListener(type, listener, opts));
    },
    /** register something to undo on destroy() */
    own(cleanup) { cleanups.push(cleanup); },
    measure() {
      const width = host.clientWidth, height = host.clientHeight;
      const dpr = Math.min(window.devicePixelRatio || 1, maxDpr, Math.sqrt(MOST_PIXELS / Math.max(1, width * height))) * quality;
      if (width === stage.width && height === stage.height && dpr === stage.dpr) return;
      stage.width = width;
      stage.height = height;
      stage.dpr = dpr;
      if (resize) resize(width, height, dpr);
      stage.invalidate();
    },
    destroy() {
      if (destroyed) return;
      destroyed = true;
      if (frame) window.cancelAnimationFrame(frame);
      frame = 0;
      while (cleanups.length) cleanups.pop()();
    }
  };

  // every 40 frames: slower than ~42 fps means fewer pixels; if that changes nothing (battery saver, slow CPU), undo it
  function adapt(ms) {
    average += (ms - average) * 0.1;
    if (++samples < 40) return;
    samples = 0;
    if (trial && average > trial.average * 0.88) { quality = trial.quality; adapting = false; }
    else if (average > 24 && quality > 0.5) { trial = { average, quality }; quality = Math.max(0.5, quality * 0.75); }
    else return;
    stage.measure();
  }

  function tick(time) {
    frame = 0;
    if (!stage.active) { last = 0; return; }
    if (last && adapting) adapt(time - last);
    const dt = last ? Math.min((time - last) / 1000, 1 / 20) : 1 / 60;
    last = time;
    const more = render ? render(time / 1000, dt) : false;
    if (more || (wantContinuous && !stage.still)) stage.invalidate();
    else last = 0;
  }

  const sizes = new ResizeObserver(() => stage.measure());
  sizes.observe(host);
  stage.own(() => sizes.disconnect());

  const views = new IntersectionObserver((entries) => {
    onScreen = entries[entries.length - 1].isIntersecting;
    if (onScreen) stage.invalidate();
  }, { rootMargin });
  views.observe(host);
  stage.own(() => views.disconnect());

  stage.on(document, 'visibilitychange', () => { last = 0; stage.invalidate(); });
  stage.on(query, 'change', () => { if (reducedChange) reducedChange(query.matches); stage.invalidate(); });
  stage.own(motion.subscribe(() => stage.invalidate()));
  return stage;
}
