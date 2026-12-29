// liquid-lens: a drop of glass that refracts, magnifies and splits the colours of the content below it.
// The real DOM text stays in place (readable, selectable, indexable); a canvas draws only the drop.
import { createStage } from '../../lib/stage.js';
import { Spring } from '../../lib/spring.js';
import { getContext, createProgram, fullscreenTriangle, createTexture, watchContextLoss, FULLSCREEN_VERTEX } from '../../lib/gl.js';
import { graphemes } from '../../lib/text.js';

const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D uScene;
uniform vec2 uView;          // canvas size, CSS px
uniform float uDpr;
uniform vec4 uDrops[4];      // xy centre (CSS px, y down), z radius
uniform int uCount;
uniform vec2 uStretch;       // direction of travel, length = amount
uniform float uMagnify, uBend, uDispersion, uDark;
out vec4 outColor;

float smin(float a, float b, float k) {
  float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
  return mix(b, a, h) - k * h * (1.0 - h);
}
float field(vec2 p) {
  vec2 d = p - uDrops[0].xy;
  float s = length(uStretch);
  if (s > 0.001) {
    vec2 u = uStretch / s;
    d = vec2(dot(d, u) / (1.0 + s), dot(d, vec2(-u.y, u.x)) * (1.0 + s * 0.6));
  }
  float f = length(d) - uDrops[0].z;
  for (int i = 1; i < uCount; i++) f = smin(f, length(p - uDrops[i].xy) - uDrops[i].z, uDrops[0].z * 0.42);
  return f;
}
vec3 scene(vec2 p) { return texture(uScene, p / uView).rgb; }

void main() {
  vec2 p = vec2(gl_FragCoord.x, uView.y * uDpr - gl_FragCoord.y) / uDpr;
  float R = uDrops[0].z;
  float d = field(p);
  float cast_ = field(p - vec2(R * 0.10, R * 0.20));
  float shade = mix(0.17, 0.45, uDark) * (1.0 - smoothstep(-R * 0.45, R * 0.45, cast_));
  vec4 under = vec4(vec3(0.02, 0.05, 0.08) * shade, shade);
  float aa = 0.8 / uDpr;
  float inside = 1.0 - smoothstep(-aa, aa, d);
  if (inside <= 0.0) { outColor = under; return; }

  float e = 0.75;
  vec2 g = vec2(field(p + vec2(e, 0.0)) - field(p - vec2(e, 0.0)), field(p + vec2(0.0, e)) - field(p - vec2(0.0, e)));
  g /= max(length(g), 1e-4);
  float t = clamp(-d / R, 0.0, 1.0);          // 0 at the edge, 1 in the middle
  float rim = 1.0 - t;
  vec3 n = normalize(vec3(g * rim, sqrt(max(1.0 - rim * rim, 0.0)) + 0.04));
  // magnified in the middle, bent hard at the edge (the outside world is squeezed into the rim)
  vec2 off = g * R * (uBend * pow(rim, 5.0) - (1.0 - 1.0 / uMagnify) * (1.0 - t));
  float k = uDispersion * rim * rim * rim;
  vec3 col = vec3(scene(p + off * (1.0 - k)).r, scene(p + off).g, scene(p + off * (1.0 + k)).b);

  col *= 1.0 - mix(0.34, 0.12, uDark) * pow(rim, 6.0);      // light lost by total internal reflection
  vec3 key = normalize(vec3(-0.5, -0.7, 0.55));
  float spec = pow(max(dot(reflect(-key, n), vec3(0.0, 0.0, 1.0)), 0.0), 55.0);
  float glint = pow(max(dot(reflect(-normalize(vec3(0.62, 0.52, 0.58)), n), vec3(0.0, 0.0, 1.0)), 0.0), 220.0);
  // the drop focuses light on the side opposite the lamp
  float gather = pow(max(dot(g, normalize(vec2(0.55, 0.75))), 0.0), 3.0)
    * smoothstep(0.02, 0.09, t) * (1.0 - smoothstep(0.09, 0.45, t));
  col += spec * 0.9 + glint * 0.55 + gather * mix(0.55, 0.3, uDark);
  // on dark pages the glass has to catch light to be seen: a cool rim reflection and a soft window
  col += uDark * (vec3(0.34, 0.46, 0.62) * pow(rim, 3.0) * 0.42 + vec3(0.05, 0.07, 0.10) * (1.0 - n.z));
  vec3 r = reflect(vec3(0.0, 0.0, -1.0), n);
  float pane = smoothstep(0.12, 0.3, -r.x) * (1.0 - smoothstep(0.62, 0.8, -r.x))
    * smoothstep(0.18, 0.34, -r.y) * (1.0 - smoothstep(0.7, 0.86, -r.y));
  col += pane * mix(0.10, 0.22, uDark);
  float edge = 1.0 - smoothstep(0.0, 1.5, abs(d + 0.8));
  col = mix(col, mix(vec3(0.04, 0.09, 0.14), vec3(0.78, 0.88, 1.0), uDark), edge * mix(0.2, 0.34, uDark));
  outColor = vec4(clamp(col, 0.0, 1.0), 1.0) * inside + under * (1.0 - inside);
}`;

const DEFAULTS = {
  target: null,        // element (or selector inside host) whose text is refracted; default: host
  radius: 0,           // px; 0 = from the height of the target
  magnification: 1.24,
  bend: 0.62,          // how hard the edge bends light
  dispersion: 0.09,    // colour split at the edge
  satellites: 3,       // small drops that trail and merge (0 to 3)
  drift: true,         // wander when nobody is pointing
  rest: [0.68, 0.52],  // position in the target (0..1) at rest and with reduced motion
  background: null     // colour behind the text; default: nearest opaque background
};

function opaqueBackground(element) {
  for (let node = element; node; node = node.parentElement) {
    const color = getComputedStyle(node).backgroundColor;
    if (color && color !== 'transparent' && !/rgba\([^)]*,\s*0\)$/.test(color)) return color;
  }
  return '#ffffff';
}

function luminance(color) {
  const c = document.createElement('canvas');
  c.width = c.height = 1;
  const x = c.getContext('2d', { willReadFrequently: true });
  x.fillStyle = color;
  x.fillRect(0, 0, 1, 1);
  const [r, g, b] = x.getImageData(0, 0, 1, 1).data;
  return (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255;
}

const cased = (g, transform) => (transform === 'uppercase' ? g.toLocaleUpperCase()
  : transform === 'lowercase' ? g.toLocaleLowerCase() : g);

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const target = (typeof o.target === 'string' ? host.querySelector(o.target) : o.target) || host;
  const canvas = document.createElement('canvas');
  canvas.className = 'gd-lens__canvas';
  canvas.setAttribute('aria-hidden', 'true');
  const gl = getContext(canvas, { antialias: false });
  if (!gl) return { supported: false, destroy() {} };

  host.classList.add('gd-lens');
  host.append(canvas);
  const twin = document.createElement('canvas');        // a flat picture of the text, fed to the shader
  let program, triangle, texture;
  const build = () => {
    program = createProgram(gl, FULLSCREEN_VERTEX, FRAGMENT);
    triangle = fullscreenTriangle(gl);
    texture = createTexture(gl);
  };
  build();

  const x = new Spring(0, { stiffness: 60, damping: 13, precision: 0.05 });
  const y = new Spring(0, { stiffness: 60, damping: 13, precision: 0.05 });
  const trail = [[0.30, 38, 10], [0.19, 24, 8], [0.12, 14, 6]].slice(0, Math.max(0, Math.min(3, o.satellites)))
    .map(([ratio, k, c]) => ({ ratio, x: new Spring(0, { stiffness: k, damping: c, precision: 0.05 }),
      y: new Spring(0, { stiffness: k, damping: c, precision: 0.05 }) }));

  let box = { left: 0, top: 0, width: 1, height: 1 }, radius = 80, dark = 0;
  let pointer = null, lastInput = -1e9, placed = false, dirty = true, steered = false;

  const restPoint = () => [box.left + box.width * o.rest[0], box.top + box.height * o.rest[1]];

  function measureTarget() {
    const h = host.getBoundingClientRect(), t = target.getBoundingClientRect();
    box = { left: t.left - h.left, top: t.top - h.top, width: t.width, height: t.height };
    radius = Math.min(Math.abs(Number(o.radius)) || 0, stage.width / 2, stage.height / 2);      // a wrong number must not ask for a drop larger than the page
    radius = radius || Math.round(Math.max(44, Math.min(box.height * 0.42, stage.width * 0.2, 170)));
  }

  function paintTwin() {
    const { width: w, height: h, dpr } = stage;
    if (!w || !h) return;
    twin.width = Math.round(w * dpr);
    twin.height = Math.round(h * dpr);
    const ctx = twin.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const background = o.background || opaqueBackground(host);
    dark = luminance(background) < 0.35 ? 1 : 0;
    ctx.fillStyle = background;
    ctx.fillRect(0, 0, w, h);
    const origin = host.getBoundingClientRect();
    // besides the text, the glass sees elements marked data-gd-refract: pictures, and blocks of plain colour
    for (const e of host.querySelectorAll('[data-gd-refract]')) {
      const r = e.getBoundingClientRect(), x0 = r.left - origin.left, y0 = r.top - origin.top;
      if (e.tagName === 'IMG' || e.tagName === 'CANVAS') {
        if (e.tagName === 'CANVAS' || (e.complete && e.naturalWidth)) ctx.drawImage(e, x0, y0, r.width, r.height);
        continue;
      }
      const s = getComputedStyle(e);
      ctx.beginPath();
      ctx.roundRect(x0, y0, r.width, r.height, parseFloat(s.borderTopLeftRadius) || 0);
      ctx.fillStyle = s.backgroundColor;
      ctx.fill();
    }
    const walker = document.createTreeWalker(target, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      const element = node.parentElement;
      if (element.closest('.gd-sr, [data-gd-skip]')) continue;
      const style = getComputedStyle(element);
      if (style.visibility === 'hidden') continue;
      ctx.font = `${style.fontStyle} ${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
      ctx.fillStyle = style.color;
      ctx.textBaseline = 'alphabetic';
      const m = ctx.measureText('Hg');
      const ascent = m.fontBoundingBoxAscent, descent = m.fontBoundingBoxDescent;
      let at = 0;
      for (const g of graphemes(node.textContent)) {
        const start = at;
        at += g.length;
        if (!g.trim()) continue;
        range.setStart(node, start);
        range.setEnd(node, at);
        const r = range.getClientRects()[0];
        if (!r || !r.width) continue;
        ctx.fillText(cased(g, style.textTransform), r.left - origin.left,
          r.top - origin.top + (r.height - ascent - descent) / 2 + ascent);
      }
    }
    texture.upload(twin);
  }

  function aim(px, py) {
    // near the text, and never cut in half by the edge of the host
    const m = radius * 0.35, e = radius * 1.04, within = (v, a, b) => Math.max(Math.min(a, b), Math.min(Math.max(a, b), v));
    x.set(within(px, Math.max(box.left - m, e), Math.min(box.left + box.width + m, stage.width - e)));
    y.set(within(py, Math.max(box.top - m, e), Math.min(box.top + box.height + m, stage.height - e)));
  }

  function draw() {
    const { width: w, height: h, dpr } = stage;
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.disable(gl.SCISSOR_TEST);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    const s = Math.min(Math.hypot(x.velocity, y.velocity) / 3200, 0.32);
    const len = Math.hypot(x.velocity, y.velocity) || 1;
    const drops = new Float32Array(16);
    drops.set([x.value, y.value, radius, 0]);
    let count = 1;
    if (!stage.reduced) for (const t of trail) drops.set([t.x.value, t.y.value, radius * t.ratio, 0], count++ * 4);
    // only shade the area the drops and their shadows touch
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let i = 0; i < count; i++) {
      const r = drops[i * 4 + 2] * 1.75 * (1 + s);
      x0 = Math.min(x0, drops[i * 4] - r); x1 = Math.max(x1, drops[i * 4] + r);
      y0 = Math.min(y0, drops[i * 4 + 1] - r); y1 = Math.max(y1, drops[i * 4 + 1] + r);
    }
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(Math.floor(x0 * dpr), Math.floor((h - y1) * dpr), Math.ceil((x1 - x0) * dpr), Math.ceil((y1 - y0) * dpr));
    texture.bind(0);
    program.use().int('uScene', 0).set('uView', [w, h]).set('uDpr', dpr).array('uDrops', 4, drops)
      .int('uCount', count).set('uStretch', stage.reduced ? [0, 0] : [x.velocity / len * s, y.velocity / len * s])
      .set('uMagnify', o.magnification).set('uBend', o.bend).set('uDispersion', o.dispersion).set('uDark', dark);
    triangle.draw();
  }

  function render(time, dt) {
    if (gl.isContextLost()) return false;
    if (dirty) {
      dirty = false;
      const before = `${box.left},${box.top},${box.width},${box.height}`;
      measureTarget();
      paintTwin();
      if (!steered && `${box.left},${box.top},${box.width},${box.height}` !== before) placed = false;   // late layout shift
    }
    if (!placed) {
      placed = true;
      lastInput = time - 2;                // rest first, start wandering shortly after
      const [px, py] = restPoint();
      x.set(px, { immediate: true });
      y.set(py, { immediate: true });
      trail.forEach((t) => { t.x.set(px, { immediate: true }); t.y.set(py, { immediate: true }); });
    }
    const wandering = o.drift && !stage.still && time - lastInput > 3.5;
    if (wandering) {
      aim(box.left + box.width * (0.5 + 0.4 * Math.sin(time * 0.33)), box.top + box.height * (0.52 + 0.24 * Math.sin(time * 0.57 + 1)));
    }
    if (pointer) { steered = true; lastInput = time; aim(pointer[0], pointer[1]); pointer = null; }
    if (stage.reduced) { x.set(x.target, { immediate: true }); y.set(y.target, { immediate: true }); }
    let moving = x.step(dt);
    moving = y.step(dt) || moving;
    trail.forEach((t, i) => {
      const orbit = i === 1 && !stage.still ? radius * 1.05 : 0;
      t.x.set(x.value + Math.cos(time * 0.9) * orbit);
      t.y.set(y.value + Math.sin(time * 0.9) * orbit * 0.6);
      moving = t.x.step(dt) || moving;
      moving = t.y.step(dt) || moving;
    });
    draw();
    return moving || wandering || (o.drift && !stage.still);
  }

  const stage = createStage(host, {
    render,
    resize(w, h, dpr) {
      canvas.width = Math.round(w * dpr);
      canvas.height = Math.round(h * dpr);
      dirty = true;
      placed = false;
    }
  });

  const repaint = () => {
    if (stage.destroyed) return;
    dirty = true;
    stage.invalidate();
  };
  const aimFromEvent = (event) => {
    if (!placed) return;                               // nothing has been measured yet
    const h = host.getBoundingClientRect();
    const px = event.clientX - h.left, py = event.clientY - h.top, near = radius * 1.4;
    // far from the text the drop is left alone, instead of being held against an edge
    if (px < box.left - near || px > box.left + box.width + near || py < box.top - near || py > box.top + box.height + near) return;
    pointer = [px, py];
    stage.invalidate();
  };
  stage.on(host, 'pointermove', aimFromEvent, { passive: true });
  stage.on(host, 'pointerdown', aimFromEvent, { passive: true });
  stage.on(document.fonts, 'loadingdone', repaint);
  document.fonts.ready.then(repaint);
  const changes = new MutationObserver(repaint);
  changes.observe(target, { childList: true, characterData: true, subtree: true });
  stage.own(() => changes.disconnect());
  stage.own(watchContextLoss(canvas, { onRestored: () => { build(); repaint(); } }));
  stage.own(() => {
    canvas.remove();
    host.classList.remove('gd-lens');
    texture.delete();
    triangle.delete();
    program.delete();
  });
  stage.measure();

  return {
    supported: true,
    /** move the drop to a point of the host, in CSS px */
    moveTo(px, py) { steered = true; lastInput = performance.now() / 1000; aim(px, py); stage.invalidate(); },
    /** change options while it runs: magnification, bend, dispersion, radius... */
    set(next) { Object.assign(o, next); repaint(); },
    /** call after changing colours or fonts by CSS */
    refresh: repaint,
    destroy() { stage.destroy(); }
  };
}
