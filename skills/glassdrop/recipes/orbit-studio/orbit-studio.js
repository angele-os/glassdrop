// orbit-studio: put a 3D object on a table and let people turn it, open it up and point at its parts.
// The page keeps its own HTML controls and text; the canvas is an illustration with keyboard support.
import { createStage } from '../../lib/stage.js';
import { Spring } from '../../lib/spring.js';
import { getContext, watchContextLoss } from '../../lib/gl.js';
import { createStudio, cameraMatrix, project, pick, updateWorld } from '../../lib/studio.js';
import { clamp, mix } from '../../lib/math.js';

const DEFAULTS = {
  model: null,                    // { view, parts?, update? }: see scenes/watch-movement.js
  label: '3D view',
  yaw: -0.5, pitch: 0.72, pitchRange: [0.12, 1.45],
  distance: 60, target: [0, 0, 0], fov: 0.42, shift: [0, 0],
  open: null,                     // { distance, target, pitch } once the object is fully exploded
  idle: 0,                        // radians per second when nobody touches it
  zoom: 0.62,                     // how close the camera comes to a selected part
  hover: true                     // light up the part under the mouse
};

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options }, model = o.model;
  const canvas = document.createElement('canvas');
  canvas.className = 'gd-orbit__canvas';
  const gl = getContext(canvas, { powerPreference: 'high-performance' });
  if (!gl) return { supported: false, explode() {}, focus() {}, turn() {}, reset() {}, setSpeed() {}, destroy() {} };
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'application');
  canvas.setAttribute('aria-roledescription', '3D view');
  canvas.setAttribute('aria-label', o.label);
  host.classList.add('gd-orbit');
  host.prepend(canvas);

  const studio = createStudio(gl, { shadowSize: Math.min(window.innerWidth, window.innerHeight) < 600 ? 1024 : 2048 });
  const soft = (v, precision = 0.0005) => new Spring(v, { stiffness: 46, damping: 13, precision });
  const s = { yaw: soft(o.yaw), pitch: soft(o.pitch), zoom: soft(1), open: soft(0), focus: soft(0) };
  const parts = model.parts || [], owner = new Map();
  parts.forEach((part) => part.nodes.forEach((root) => {
    const mark = (n) => { owner.set(n, part); n.children.forEach(mark); };
    mark(root);
  }));
  const labels = new Map([...host.querySelectorAll('[data-gd-part]')].map((e) => [e.dataset.gdPart, e]));
  let speed = 1, clock = 0, drag = null, hovered = null, selected = null, spin = 0, pointer = null, camera = null;

  function place() {
    const k = clamp(s.open.value, 0, 1.2), end = { distance: o.distance, target: o.target, pitch: o.pitch, ...o.open };
    const narrow = Math.max(1, 1.25 / Math.max(stage.width / Math.max(stage.height, 1), 0.01));      // step back on tall, narrow screens
    const d = mix(o.distance, end.distance, k) * s.zoom.value * Math.min(narrow, 2.4);
    const pitch = clamp(s.pitch.value + (end.pitch - o.pitch) * k, ...o.pitchRange), yaw = s.yaw.value;
    let target = o.target.map((v, a) => mix(v, end.target[a], k));
    if (selected && selected.anchor && s.focus.value > 0.001) {
      const a = model.anchor(selected, k, true);
      target = target.map((v, axis) => mix(v, a[axis], s.focus.value * 0.9));
    }
    const eye = [target[0] + d * Math.cos(pitch) * Math.sin(yaw), target[1] + d * Math.sin(pitch), target[2] + d * Math.cos(pitch) * Math.cos(yaw)];
    camera = { eye, target, fov: o.fov, shift: stage.width / stage.height > 1.1 ? o.shift : [0, o.shift[1]] };
  }

  function placeLabels() {
    if (!labels.size) return;
    const m = cameraMatrix(camera, stage.width / stage.height);
    for (const [id, element] of labels) {
      const part = parts.find((p) => p.id === id);
      if (!part) continue;
      const at = project(m, model.anchor(part, s.open.value), stage.width, stage.height);
      element.style.transform = `translate(${at.x.toFixed(1)}px, ${at.y.toFixed(1)}px)`;
      element.classList.toggle('is-current', part === selected || part === hovered);
    }
    host.style.setProperty('--gd-open', clamp(s.open.value, 0, 1).toFixed(3));
  }

  function hover() {
    if (!pointer || drag) return;
    updateWorld(model.view.root);
    const hit = pick(model.view.root, camera, pointer[0], pointer[1], stage.width, stage.height);
    pointer = null;
    const part = hit ? owner.get(hit) || null : null;
    if (part !== hovered) {
      hovered = part;
      host.dispatchEvent(new CustomEvent('gd:hover', { detail: { id: part ? part.id : null } }));
    }
  }

  function render(time, dt) {
    if (!stage.still) clock += dt * speed;
    if (!drag && Math.abs(spin) > 0.002 && !stage.reduced) {
      spin *= Math.exp(-dt * 2.6);
      s.yaw.set(s.yaw.target + spin * dt);
    } else if (!drag && o.idle && !stage.still && !selected) s.yaw.set(s.yaw.target + o.idle * dt);
    let moving = false;
    for (const spring of Object.values(s)) {
      if (stage.reduced) spring.set(spring.target, { immediate: true });
      moving = spring.step(dt) || moving;
    }
    if (model.update) model.update(clock, s.open.value);
    place();
    hover();
    for (const part of parts) {
      const goal = part === selected ? 1 : part === hovered ? 0.6 : 0;
      part.level = part.level === undefined ? 0 : part.level + (goal - part.level) * Math.min(1, dt * 9);
      if (Math.abs(part.level - goal) > 0.01) moving = true;
      const paint = (n) => { n.glow = part.level; n.children.forEach(paint); };
      part.nodes.forEach(paint);
    }
    studio.render(model.view, camera, stage.width, stage.height, clock);
    placeLabels();
    return moving || Math.abs(spin) > 0.002 || Boolean(drag);
  }

  const stage = createStage(host, {
    render,
    continuous: Boolean(model.update) || Boolean(o.idle),
    adaptive: true,
    resize(w, h, dpr) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
  });

  const local = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  stage.on(canvas, 'pointerdown', (e) => {
    if (e.button) return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: 0, time: e.timeStamp };
    spin = 0;
    canvas.setPointerCapture(e.pointerId);
    host.classList.add('is-dragging');
    stage.invalidate();
  });
  stage.on(canvas, 'pointermove', (e) => {
    if (drag && e.pointerId === drag.id) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y, k = 5.2 / Math.max(stage.width, 320);
      drag.moved += Math.abs(dx) + Math.abs(dy);
      const elapsed = Math.max(e.timeStamp - drag.time, 1) / 1000;
      spin = mix(spin, (-dx * k) / elapsed, 0.35);
      Object.assign(drag, { x: e.clientX, y: e.clientY, time: e.timeStamp });
      s.yaw.set(s.yaw.target - dx * k);
      if (e.pointerType === 'mouse') s.pitch.set(clamp(s.pitch.target + dy * k * 0.8, ...o.pitchRange));
    } else if (o.hover && e.pointerType === 'mouse') pointer = local(e);
    stage.invalidate();
  });
  const release = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    if (e.timeStamp - drag.time > 80) spin = 0;
    spin = clamp(spin, -4, 4);
    if (e.type === 'pointerup' && drag.moved < 6) {
      const at = local(e), hit = pick(model.view.root, camera, at[0], at[1], stage.width, stage.height);
      focus(hit && owner.get(hit) ? owner.get(hit).id : null);
    }
    drag = null;
    host.classList.remove('is-dragging');
    stage.invalidate();
  };
  stage.on(canvas, 'pointerup', release);
  stage.on(canvas, 'pointercancel', release);
  stage.on(canvas, 'pointerleave', () => { pointer = [-1, -1]; stage.invalidate(); });
  stage.on(canvas, 'keydown', (e) => {
    const steps = { ArrowLeft: [-0.22, 0], ArrowRight: [0.22, 0], ArrowUp: [0, 0.14], ArrowDown: [0, -0.14] }[e.key];
    if (steps) turn(...steps);
    else if (e.key === '+' || e.key === '=') zoom(0.86);
    else if (e.key === '-') zoom(1.16);
    else if (e.key === 'Escape') focus(null);
    else if (e.key === 'Home') reset();
    else return;
    e.preventDefault();
  });
  stage.own(watchContextLoss(canvas, { onRestored: () => { studio.restore(); stage.invalidate(); } }));
  stage.own(() => { studio.dispose(); canvas.remove(); host.classList.remove('gd-orbit', 'is-dragging'); });

  function turn(yaw, pitch = 0) {
    spin = 0;
    s.yaw.set(s.yaw.target + yaw);
    s.pitch.set(clamp(s.pitch.target + pitch, ...o.pitchRange));
    stage.invalidate();
  }
  function zoom(factor) { s.zoom.set(clamp(s.zoom.target * factor, 0.45, 1.5)); stage.invalidate(); }
  /** 0 = assembled, 1 = fully exploded */
  function explode(amount, { immediate = false } = {}) { s.open.set(clamp(amount, 0, 1), { immediate }); stage.invalidate(); }
  /** select a part by id (null to clear); fires "gd:select" */
  function focus(id) {
    selected = parts.find((p) => p.id === id) || null;
    s.focus.set(selected ? 1 : 0);
    s.zoom.set(selected ? o.zoom : 1);
    host.dispatchEvent(new CustomEvent('gd:select', { detail: { id: selected ? selected.id : null } }));
    stage.invalidate();
  }
  function reset() {
    s.yaw.set(o.yaw + Math.round((s.yaw.target - o.yaw) / (Math.PI * 2)) * Math.PI * 2);
    s.pitch.set(o.pitch);
    focus(null);
  }
  stage.measure();
  return { supported: true, canvas, turn, zoom, explode, focus, reset, refresh: () => stage.invalidate(),
    setSpeed(v) { speed = v; }, destroy: () => stage.destroy() };
}
