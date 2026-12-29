// shader-surface: a living background painted by a fragment shader. Three presets:
//   caustics  light refracted on the floor of shallow water
//   ink       slow domain-warped pigment
//   aurora    vertical curtains of light
// Rendered below full resolution (it is soft by nature) and frozen to one frame with reduced motion.
import { createStage, within } from '../../lib/stage.js';
import { getContext, createProgram, fullscreenTriangle, watchContextLoss, FULLSCREEN_VERTEX, NOISE_GLSL } from '../../lib/gl.js';

const HEAD = `#version 300 es
precision highp float;
uniform vec2 uResolution;
uniform float uTime;
uniform vec3 uColor0, uColor1, uColor2;
uniform vec3 uPointer;                 // x, y (0..1), strength
out vec4 outColor;
${NOISE_GLSL}`;

export const PRESETS = {
  caustics: `
vec2 cells(vec2 p, float t) {
  ivec2 i = ivec2(floor(p));
  vec2 f = fract(p);
  float d1 = 8.0, d2 = 8.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
    ivec2 o = ivec2(x, y);
    vec2 h = vec2(gdHash(i + o), gdHash(i + o + ivec2(57, 113)));
    vec2 q = vec2(o) + 0.5 + 0.38 * sin(t * (0.6 + h) + 6.2831 * h) - f;
    float d = dot(q, q);
    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) d2 = d;
  }
  return sqrt(vec2(d1, d2));
}
float caustic(vec2 p, float t) {
  p += 0.42 * vec2(gdFbm(p * 0.8 + t * 0.09), gdFbm(p * 0.8 + 5.2 - t * 0.07));
  vec2 c = cells(p, t);
  return pow(1.0 - clamp(c.y - c.x, 0.0, 1.0), 10.0);
}
void main() {
  vec2 uv = gl_FragCoord.xy / uResolution.y;
  vec2 m = (uPointer.xy * uResolution - gl_FragCoord.xy) / uResolution.y;
  uv -= m * exp(-dot(m, m) * 9.0) * 0.18 * uPointer.z;
  float t = uTime;
  vec3 col = mix(uColor0, uColor1, smoothstep(0.25, 0.8, gdFbm(uv * 1.4 + t * 0.02)));
  float light = caustic(uv * 4.2, t) * 0.75 + caustic(uv * 6.9 + 3.1, t * 1.25) * 0.35;
  col += uColor2 * light * (0.55 + 0.45 * gdFbm(uv * 2.0 - t * 0.05));
  outColor = vec4(col, 1.0);
}`,
  ink: `
void main() {
  vec2 p = gl_FragCoord.xy / uResolution.y * 1.6;
  vec2 m = (uPointer.xy * uResolution - gl_FragCoord.xy) / uResolution.y;
  p += m * exp(-dot(m, m) * 6.0) * 0.35 * uPointer.z;
  float t = uTime * 0.06;
  vec2 q = vec2(gdFbm(p + t), gdFbm(p + vec2(5.2, 1.3) - t));
  vec2 r = vec2(gdFbm(p + 3.5 * q + vec2(1.7, 9.2) + t * 1.4), gdFbm(p + 3.5 * q + vec2(8.3, 2.8) - t));
  float f = gdFbm(p + 3.0 * r);
  vec3 col = mix(uColor0, uColor1, smoothstep(0.28, 0.72, f));
  col = mix(col, uColor2, smoothstep(0.45, 0.85, q.x * r.y * 1.9));
  outColor = vec4(col, 1.0);
}`,
  aurora: `
void main() {
  vec2 uv = gl_FragCoord.xy / uResolution;
  float t = uTime * 0.11;
  float x = uv.x * uResolution.x / uResolution.y + (uPointer.x - 0.5) * 0.35 * uPointer.z;
  vec3 col = uColor0;
  float star = step(0.9975, gdHash(ivec2(gl_FragCoord.xy * 0.5))) * smoothstep(0.35, 0.8, uv.y);
  col += vec3(star * (0.35 + 0.3 * sin(uTime * 2.0 + gl_FragCoord.x)));
  for (int i = 0; i < 3; i++) {
    float fi = float(i);
    float wave = gdFbm(vec2(x * 1.1 + fi * 7.1 + t * 0.6, t + fi));
    float base = 0.30 + fi * 0.14 + 0.36 * (wave - 0.5) + 0.04 * sin(x * 5.0 + t * 4.0 + fi);
    float height = uv.y - base;
    float curtain = height > 0.0 ? exp(-height * (4.2 + fi)) : exp(height * 38.0);
    float fold = x * 13.0 + 3.0 * gdFbm(vec2(x * 2.0 + fi, t * 1.6)) + fi * 3.7;
    float rays = 0.18 + 1.25 * pow(gdNoise(vec2(fold, t * 3.0 + fi)), 2.2);
    vec3 tint = mix(uColor1, uColor2, clamp(fi * 0.45 + height * 1.6, 0.0, 1.0));
    col += tint * curtain * rays * (0.75 - fi * 0.14);
  }
  outColor = vec4(col / (1.0 + col * 0.18), 1.0);
}`
};

const PALETTES = {
  caustics: ['#04131f', '#0a3a4a', '#8fe9ff'],
  ink: ['#eef0ec', '#1c3c8c', '#0b1020'],
  aurora: ['#05070f', '#1fd3a0', '#7c5cff']
};

const DEFAULTS = { preset: 'caustics', colors: null, speed: 1, resolution: 0.6, pointer: true };

function rgb(color) {
  const c = document.createElement('canvas');
  c.width = c.height = 1;
  const x = c.getContext('2d', { willReadFrequently: true });
  x.fillStyle = color;
  x.fillRect(0, 0, 1, 1);
  return [...x.getImageData(0, 0, 1, 1).data.slice(0, 3)].map((v) => v / 255);
}

export function mount(host, options = {}) {
  const o = { ...DEFAULTS, ...options };
  const sharpness = within(o.resolution, 0.05, 2, 0.6);
  const canvas = document.createElement('canvas');
  canvas.className = 'gd-surface__canvas';
  canvas.setAttribute('aria-hidden', 'true');
  const gl = getContext(canvas, { antialias: false, alpha: false });
  host.classList.add('gd-surface');
  if (!gl) {
    host.classList.add('gd-surface--flat');
    return { supported: false, setPreset() {}, destroy() { host.classList.remove('gd-surface', 'gd-surface--flat'); } };
  }
  host.prepend(canvas);

  let preset = o.preset, colors, program, triangle, time = 14, pointer = [0.5, 0.5], strength = 0, hovering = false;
  function build() {
    program = createProgram(gl, FULLSCREEN_VERTEX, HEAD + PRESETS[preset]);
    triangle = fullscreenTriangle(gl);
    colors = (o.colors || PALETTES[preset]).map(rgb);
  }

  function render(_, dt) {
    if (gl.isContextLost()) return false;
    if (!stage.still) time += dt * o.speed;
    strength += ((hovering && !stage.reduced ? 1 : 0) - strength) * Math.min(1, dt * 4);
    gl.viewport(0, 0, canvas.width, canvas.height);
    program.use().set('uResolution', [canvas.width, canvas.height]).set('uTime', time)
      .set('uColor0', colors[0]).set('uColor1', colors[1]).set('uColor2', colors[2])
      .set('uPointer', [pointer[0], pointer[1], strength]);
    triangle.draw();
    return Math.abs(strength - (hovering ? 1 : 0)) > 0.01 && !stage.reduced;
  }

  const stage = createStage(host, {
    render,
    continuous: true,
    maxDpr: 1.5,
    resize(w, h, dpr) {
      canvas.width = Math.max(1, Math.round(w * dpr * sharpness));
      canvas.height = Math.max(1, Math.round(h * dpr * sharpness));
    }
  });
  build();
  stage.own(watchContextLoss(canvas, { onRestored: () => { build(); stage.invalidate(); } }));
  if (o.pointer) {
    stage.on(host, 'pointermove', (e) => {
      const r = canvas.getBoundingClientRect();
      pointer = [(e.clientX - r.left) / r.width, 1 - (e.clientY - r.top) / r.height];
      hovering = true;
      stage.invalidate();
    }, { passive: true });
    stage.on(host, 'pointerleave', () => { hovering = false; stage.invalidate(); });
  }
  stage.own(() => { canvas.remove(); host.classList.remove('gd-surface'); triangle.delete(); program.delete(); });
  stage.measure();

  return {
    supported: true,
    setPreset(name, palette = o.colors) {
      if (!PRESETS[name]) return;
      preset = name;
      o.colors = palette;
      program.delete();
      triangle.delete();
      build();
      stage.invalidate();
    },
    destroy: () => stage.destroy()
  };
}
