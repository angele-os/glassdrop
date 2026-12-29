// scene-story: a 3D scene directed by the scroll. Each step of text has a key (camera, light, how far the
// object is taken apart); between two steps everything is interpolated, with a short rest on each key.
import { createStage } from '../../lib/stage.js';
import { getContext, watchContextLoss } from '../../lib/gl.js';
import { createStudio } from '../../lib/studio.js';
import { mount as scrollStage } from '../scroll-stage/scroll-stage.js';

const ease = (t) => 0.35 * t + 0.65 * t * t * (3 - 2 * t);

/** interpolate a list of keys (numbers, lists of numbers, or objects of both) at position t */
export function track(keys, t) {
  const k = Math.min(Math.floor(Math.max(0, t)), keys.length - 1), a = keys[k], b = keys[Math.min(k + 1, keys.length - 1)], u = ease(Math.min(1, Math.max(0, t - k)));
  const blend = (x, y) => {
    if (typeof x === 'number') return x + (y - x) * u;
    if (Array.isArray(x)) return x.map((v, i) => blend(v, y[i]));
    return Object.fromEntries(Object.keys(x).map((name) => [name, blend(x[name], y[name])]));
  };
  return blend(a, b);
}

const DEFAULTS = {
  model: null,          // { view, update(state) => camera | { yaw, pitch, distance, target, fov } }
  keys: [],             // one state per step
  pin: '[data-gd-pin]', // where the canvas goes
  smoothing: 7,
  onState: null         // (state, progress) => void: sync the page (colours, a clock, a diagram)
};

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options }, pin = host.querySelector(o.pin) || host;
  const canvas = document.createElement('canvas');
  canvas.className = 'gd-story__canvas';
  canvas.setAttribute('aria-hidden', 'true');
  const gl = getContext(canvas, { powerPreference: 'high-performance' });
  if (gl) pin.prepend(canvas);
  const studio = gl ? createStudio(gl, { shadowSize: Math.min(window.innerWidth, window.innerHeight) < 600 ? 1024 : 2048 }) : null;
  let state = track(o.keys, 0);

  const stage = createStage(pin, {
    adaptive: true,
    continuous: Boolean(o.model.animated),
    resize(w, h, dpr) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); },
    render(time) {
      if (!studio) return false;
      const c = o.model.update(state, stage.width / Math.max(stage.height, 1), stage.still ? 0 : time);
      const eye = c.eye || [c.target[0] + c.distance * Math.cos(c.pitch) * Math.sin(c.yaw), c.target[1] + c.distance * Math.sin(c.pitch),
        c.target[2] + c.distance * Math.cos(c.pitch) * Math.cos(c.yaw)];
      studio.render(o.model.view, { fov: 0.5, ...c, eye }, stage.width, stage.height, stage.still ? 0 : time);
      return false;
    }
  });
  const scroll = scrollStage(host, {
    smoothing: o.smoothing,
    onProgress(progress) {
      state = track(o.keys, progress);
      if (o.onState) o.onState(state, progress);
      stage.invalidate();
    }
  });
  if (gl) stage.own(watchContextLoss(canvas, { onRestored: () => { studio.restore(); stage.invalidate(); } }));
  stage.own(() => { if (studio) studio.dispose(); canvas.remove(); scroll.destroy(); });
  stage.measure();
  return { supported: Boolean(gl), goTo: scroll.goTo, get state() { return state; }, destroy: () => stage.destroy() };
}
