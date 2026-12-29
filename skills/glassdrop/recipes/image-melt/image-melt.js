// image-melt: one picture turns into another as if the surface were liquid. A wave starts where you touch,
// bends the pixels on its way and leaves the next picture behind it. The real <img> elements stay in the page
// and are what is shown at rest: the canvas only appears while something moves.
import { createStage } from '../../lib/stage.js';
import { Spring } from '../../lib/spring.js';
import { getContext, createProgram, fullscreenTriangle, createTexture, watchContextLoss, FULLSCREEN_VERTEX, NOISE_GLSL } from '../../lib/gl.js';

const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D uFrom, uTo;
uniform vec4 uCover;                  // scale of each picture so that it covers the frame (object-fit: cover)
uniform vec2 uPixels, uOrigin;        // origin of the wave, 0 to 1, y down
uniform float uFront, uAmount, uSplit, uTime;
uniform vec3 uPointer;                // x, y, strength
out vec4 outColor;
${NOISE_GLSL}
vec3 read(sampler2D picture, vec2 uv, vec2 cover, vec2 push) {
  vec2 p = (uv - 0.5) * cover + 0.5, d = push * cover;
  return vec3(texture(picture, p + d * (1.0 + uSplit)).r, texture(picture, p + d).g, texture(picture, p + d * (1.0 - uSplit)).b);
}
void main() {
  vec2 uv = vec2(gl_FragCoord.x, uPixels.y - gl_FragCoord.y) / uPixels, square = vec2(uPixels.x / uPixels.y, 1.0);
  float noise = gdFbm(uv * square * 3.0 + 1.7), far = length((uv - uOrigin) * square);
  float m = smoothstep(0.0, 0.42, uFront - far + (noise - 0.5) * 0.36);
  float heat = m * (1.0 - m) * 4.0;                                   // zero wherever a picture is at rest
  vec2 push = ((uv - uOrigin) / max(far, 0.05) * 0.5 + vec2(noise, gdFbm(uv * square * 3.0 + 9.1)) - 0.5) * heat * uAmount;
  vec2 q = (uv - uPointer.xy) * square;
  float r = length(q);
  push += q / max(r, 0.001) / square * sin(r * 34.0 - uTime * 7.0) * exp(-r * 8.0) * 0.014 * uPointer.z;
  outColor = vec4(mix(read(uFrom, uv, uCover.xy, push), read(uTo, uv, uCover.zw, -push * 0.8), m), 1.0);
}`;

const DEFAULTS = {
  pictures: 'img',      // the pictures, inside the host, in order
  amount: 0.16,         // how far pixels are pushed
  split: 0.12,          // colour split inside the wave
  stiffness: 9, damping: 5.4,
  ripple: true          // small waves around the mouse
};

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options }, pictures = [...host.querySelectorAll(o.pictures)];
  const canvas = document.createElement('canvas');
  canvas.className = 'gd-melt__canvas';
  canvas.setAttribute('aria-hidden', 'true');
  const gl = getContext(canvas, { alpha: false, antialias: false });
  let index = 0, from = 0, origin = [0.5, 0.5], pointer = [0.5, 0.5], strength = 0, hovering = false, clock = 0;
  let program, triangle, textures = new Map();
  const wave = new Spring(1, { stiffness: o.stiffness, damping: o.damping, precision: 0.002 });

  host.classList.add('gd-melt');
  if (gl) host.append(canvas);
  const show = () => pictures.forEach((p, k) => p.classList.toggle('is-current', k === index));
  show();

  function build() {
    program = createProgram(gl, FULLSCREEN_VERTEX, FRAGMENT);
    triangle = fullscreenTriangle(gl);
    textures = new Map();
  }
  if (gl) build();

  async function load(k) {
    if (textures.has(k)) return;
    const picture = pictures[k];
    picture.loading = 'eager';
    await picture.decode();
    if (stage.destroyed || textures.has(k) || gl.isContextLost()) return;
    const texture = createTexture(gl);
    texture.upload(picture, { mipmaps: true });
    textures.set(k, texture);
  }
  const cover = (k) => {
    const frame = stage.width / Math.max(stage.height, 1), own = pictures[k].naturalWidth / Math.max(pictures[k].naturalHeight, 1);
    return frame > own ? [1, own / frame] : [frame / own, 1];
  };

  function render(_, dt) {
    if (!gl || gl.isContextLost()) return false;
    const moving = wave.step(dt);
    const calm = strength + ((hovering && !stage.still ? 1 : 0) - strength) * Math.min(1, dt * 5);
    strength = calm < 0.004 ? 0 : calm;
    clock = (clock + dt) % 1000;
    const busy = moving || strength > 0;
    host.classList.toggle('is-moving', busy && textures.has(index) && textures.has(from));
    if (!busy || !textures.has(index) || !textures.has(from)) return busy;
    const aspect = stage.width / Math.max(stage.height, 1);
    const reach = Math.hypot(Math.max(origin[0], 1 - origin[0]) * aspect, Math.max(origin[1], 1 - origin[1]));
    gl.viewport(0, 0, canvas.width, canvas.height);
    textures.get(from).bind(0);
    textures.get(index).bind(1);
    program.use().int('uFrom', 0).int('uTo', 1).set('uCover', [...cover(from), ...cover(index)]).set('uPixels', [canvas.width, canvas.height])
      .set('uOrigin', origin).set('uFront', -0.2 + Math.min(1, Math.max(0, wave.value)) * (reach + 0.85)).set('uAmount', o.amount).set('uSplit', o.split)
      .set('uTime', clock).set('uPointer', [pointer[0], pointer[1], strength]);
    triangle.draw();
    return true;
  }

  const stage = createStage(host, { render, resize(w, h, dpr) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); } });

  /** show another picture; `at` is where the wave starts, [x, y] from 0 to 1 */
  async function to(next, at = [0.5, 0.5]) {
    const k = ((next % pictures.length) + pictures.length) % pictures.length;
    if (k === index) return;
    if (gl && !stage.reduced) {
      try { await Promise.all([load(index), load(k)]); } catch { /* a picture that cannot be decoded is swapped without the wave */ }
      if (stage.destroyed) return;
      if (textures.has(index) && textures.has(k)) {
        from = index;
        origin = at;
        wave.set(0, { immediate: true });
        wave.set(1);
      }
    }
    index = k;
    show();
    host.dispatchEvent(new CustomEvent('gd:picture', { detail: { index } }));
    stage.invalidate();
  }

  if (gl && o.ripple) {
    stage.on(host, 'pointermove', (e) => {
      if (e.pointerType !== 'mouse' || stage.still) return;
      const r = host.getBoundingClientRect();
      pointer = [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height];
      hovering = true;
      if (!textures.has(index)) { from = index; load(index).then(() => stage.invalidate(), () => {}); }
      if (wave.resting) from = index;
      stage.invalidate();
    }, { passive: true });
    stage.on(host, 'pointerleave', () => { hovering = false; stage.invalidate(); });
  }
  if (gl) stage.own(watchContextLoss(canvas, { onLost: () => host.classList.remove('is-moving'), onRestored: () => { build(); stage.invalidate(); } }));
  stage.own(() => {
    canvas.remove();
    host.classList.remove('gd-melt', 'is-moving');
    pictures.forEach((p) => p.classList.remove('is-current'));
    if (gl) { textures.forEach((t) => t.delete()); triangle.delete(); program.delete(); }
  });
  stage.measure();
  return { supported: Boolean(gl), get index() { return index; }, to, next: (at) => to(index + 1, at), destroy: () => stage.destroy() };
}
