// A small product-photography renderer (WebGL2, no dependency): a scene is plain data (nodes, geometry,
// materials, lights), drawn with soft-box reflections, brushed and polished metals, glass, real soft
// shadows and, if asked, a reflecting pool. Use it for objects and architectural models of up to about
// 200 000 triangles; for loaded models, skinning or post-processing, use Three.js (see references/3d.md).
import { compose, multiply, perspective, lookAt, normalMatrix, invertAffine, orthographic, transformPoint,
  normalize, sub, cross, dot, add, scale as times } from './math.js';
import { createProgram, NOISE_GLSL } from './gl.js';

const FINISHES = { plain: 0, stripes: 1, perlage: 2, circular: 3, sunburst: 4, ply: 5, water: 6 };

const VERTEX = `#version 300 es
layout(location = 0) in vec3 aPosition;
layout(location = 1) in vec3 aNormal;
uniform mat4 uModel, uViewProjection, uSunMatrix, uSkyMatrix;
uniform mat3 uNormal;
uniform vec3 uTwist;                 // angle, inner radius, outer radius: winds a flat spring
out vec3 vWorld, vNormal, vLocal, vSun, vSky;
void main() {
  vec3 p = aPosition, n = aNormal;
  if (uTwist.x != 0.0) {
    float a = uTwist.x * (1.0 - clamp((length(p.xz) - uTwist.y) / (uTwist.z - uTwist.y), 0.0, 1.0));
    mat2 turn = mat2(cos(a), -sin(a), sin(a), cos(a));
    p.xz = turn * p.xz;
    n.xz = turn * n.xz;
  }
  vec4 w = uModel * vec4(p, 1.0);
  vWorld = w.xyz;
  vLocal = aPosition;
  vNormal = uNormal * n;
  vSun = (uSunMatrix * w).xyz * 0.5 + 0.5;
  vSky = (uSkyMatrix * w).xyz * 0.5 + 0.5;
  gl_Position = uViewProjection * w;
}`;

const FRAGMENT = `#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 vWorld, vNormal, vLocal, vSun, vSky;
uniform mat4 uModel;
uniform vec3 uEye;
uniform vec3 uColor, uEmissive, uAccent;
uniform float uMetal, uRough, uOpacity, uGlow, uExposure, uTime, uClipY;
uniform int uFinish, uPass;          // pass: 0 solid, 1 ground that only receives shadows, 2 pool
uniform vec3 uFinishA;
uniform vec3 uSunDirection, uSunColor;
uniform vec3 uSky, uHorizon, uGround;
uniform vec4 uBoxDirection[3], uBoxTangent[3];   // w: intensity, w: half width
uniform vec4 uBoxColor[3];                        // w: half height
uniform sampler2DShadow uSunMap, uSkyMap;
uniform sampler2D uSunDepth, uSkyDepth, uReflection;
uniform vec4 uSunShadow, uSkyShadow;  // search radius, spread, texel, strength
uniform vec2 uViewport;
uniform vec4 uGroundShade;            // rgb of the shadow, how dark it gets
uniform float uGroundRadius;
uniform vec3 uPanelCentre, uPanelNormal, uPanelColor;   // a glowing upright rectangle: window, screen, lit facade
uniform vec2 uPanelSize;
out vec4 outColor;
${NOISE_GLSL}

vec2 disc(int i, float n, float turn) {
  float r = sqrt((float(i) + 0.5) / n), a = float(i) * 2.39996323 + turn;
  return vec2(cos(a), sin(a)) * r;
}
// soft shadow whose penumbra widens with the distance between the object and its shadow
float lit(sampler2DShadow map, sampler2D depth, vec3 c, vec4 k, float turn, int taps) {
  if (any(lessThan(c, vec3(0.002))) || any(greaterThan(c, vec3(0.998)))) return 1.0;
  float near = 0.0, hits = 0.0;
  for (int i = 0; i < 12; i++) {
    float z = texture(depth, c.xy + disc(i, 12.0, turn) * k.x).r;
    if (z < c.z - 0.0015) { near += z; hits += 1.0; }
  }
  if (hits < 0.5) return 1.0;
  float radius = clamp((c.z - near / hits) * k.y, k.z * 1.4, k.x), sum = 0.0;
  for (int i = 0; i < taps; i++) sum += texture(map, vec3(c.xy + disc(i, float(taps), turn) * radius, c.z - 0.0008 - radius * 0.04));
  return sum / float(taps);
}

vec3 environment(vec3 d, float rough) {
  float blur = 0.03 + rough * 0.8;
  vec3 c = mix(uGround, uHorizon, smoothstep(-blur, blur * 0.6, d.y));
  c = mix(c, uSky, smoothstep(0.02, 0.55 + blur * 0.6, d.y));
  for (int i = 0; i < 3; i++) {
    float facing = dot(d, uBoxDirection[i].xyz);
    if (facing < 0.05 || uBoxDirection[i].w <= 0.0) continue;
    vec3 side = uBoxTangent[i].xyz, up = cross(uBoxDirection[i].xyz, side);
    vec2 uv = abs(vec2(dot(d, side), dot(d, up)) / facing), size = vec2(uBoxTangent[i].w, uBoxColor[i].w);
    vec2 m = 1.0 - smoothstep(size - blur * 0.7, size + blur, uv);
    float spread = (size.x * size.y) / ((size.x + blur * 0.6) * (size.y + blur * 0.6));
    c += uBoxColor[i].rgb * uBoxDirection[i].w * m.x * m.y * spread;
  }
  return c;
}
vec3 irradiance(vec3 n) {
  vec3 c = mix(uGround, mix(uHorizon, uSky, 0.55), 0.5 + 0.5 * n.y);
  for (int i = 0; i < 3; i++) {
    float solid = uBoxTangent[i].w * uBoxColor[i].w;
    c += uBoxColor[i].rgb * uBoxDirection[i].w * max(dot(n, uBoxDirection[i].xyz) * 0.85 + 0.15, 0.0) * solid / (0.8 + solid);
  }
  return c;
}
vec3 panel(vec3 n) {
  vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), uPanelNormal)), d = vWorld - uPanelCentre;
  float ahead = dot(d, uPanelNormal);
  if (ahead < 0.02) return vec3(0.0);
  vec3 near = uPanelCentre + side * clamp(dot(d, side), -uPanelSize.x, uPanelSize.x) + vec3(0.0, clamp(d.y, -uPanelSize.y, uPanelSize.y), 0.0);
  vec3 l = near - vWorld;
  float far = max(length(l), 0.05);
  l = normalize(l + vec3(0.0, uPanelSize.y * 0.6, 0.0));
  return uPanelColor * max(dot(n, l), 0.0) * (0.25 + 0.75 * max(dot(uPanelNormal, -l), 0.0)) / (1.0 + pow(far / uPanelSize.y, 2.0) * 0.6);
}
vec3 develop(vec3 c) {
  c *= uExposure;
  c = c * (1.0 + c / 14.0) / (1.0 + c);
  return pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
}

void main() {
  if (vWorld.y < uClipY) discard;
  // the large, plain floor shows every flaw: more samples there, and a finer turn from pixel to pixel
  int taps = uPass == 1 ? 40 : 16;
  float turn = gdHash(ivec2(gl_FragCoord.xy)) * (uPass == 1 ? 0.9 : 6.2831853);
  float sun = lit(uSunMap, uSunDepth, vSun, uSunShadow, turn, taps);
  float sky = lit(uSkyMap, uSkyDepth, vSky, uSkyShadow, turn + 1.7, taps);
  float shade = 1.0 - (1.0 - sun) * uSunShadow.w, open = 1.0 - (1.0 - sky) * uSkyShadow.w;

  if (uPass == 1) {
    float fade = 1.0 - smoothstep(uGroundRadius * 0.45, uGroundRadius, length(vWorld.xz));
    float a = (1.0 - shade * open) * fade * uGroundShade.w;
    outColor = vec4(uGroundShade.rgb * a, a);
    return;
  }

  vec3 v = normalize(uEye - vWorld), n = normalize(vNormal);
  if (dot(n, v) < 0.0) n = -n;
  vec3 color = uColor;
  float rough = uRough;
  bool flatTop = abs(normalize(vNormal).y) > 0.97;
  mat3 toWorld = mat3(uModel);
  vec3 groove = vec3(0.0);
  float brushed = 0.0;
  if (flatTop && uFinish == 1) {                      // stripes: parallel waves of brushing
    vec2 across = vec2(cos(uFinishA.z), sin(uFinishA.z));
    float s = dot(vLocal.xz, across), k = fract(s / uFinishA.x) - 0.5;
    n = normalize(n + normalize(toWorld * vec3(across.x, 0.0, across.y)) * k * uFinishA.y);
    groove = vec3(-across.y, 0.0, across.x);
    brushed = 0.35;
    rough += (gdNoise(vec2(s * 46.0, dot(vLocal.xz, vec2(-across.y, across.x)) * 1.5)) - 0.5) * 0.10;
  } else if (flatTop && uFinish == 2) {               // perlage: overlapping rounds of circular brushing
    vec2 q = vLocal.xz / uFinishA.x, cell = floor(q), r = vec2(0.0);
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
      vec2 centre = cell + vec2(i, j) + 0.5 + vec2(0.5 * mod(cell.y + float(j), 2.0), 0.0);
      vec2 o = q - centre;
      if (length(o) < uFinishA.y) r = o;
    }
    float l = max(length(r), 1e-3);
    groove = vec3(-r.y, 0.0, r.x) / l;
    n = normalize(n + normalize(toWorld * vec3(r.x, 0.0, r.y)) * 0.05);
    brushed = uFinishA.z;
    rough += (gdNoise(vec2(l * 40.0, 1.0)) - 0.5) * 0.06;
  } else if (flatTop && (uFinish == 3 || uFinish == 4)) {
    float l = max(length(vLocal.xz), 1e-3);
    vec2 u = vLocal.xz / l;
    groove = uFinish == 3 ? vec3(-u.y, 0.0, u.x) : vec3(u.x, 0.0, u.y);
    brushed = uFinishA.x;
    rough += (uFinish == 3 ? gdNoise(vec2(l * uFinishA.y, 3.0)) - 0.5 : gdNoise(vec2(atan(u.y, u.x) * uFinishA.y, 3.0)) - 0.5) * 0.16;
  } else if (uFinish == 5 && !flatTop) {              // the edge of a plywood sheet
    color *= 0.80 + 0.20 * smoothstep(0.35, 0.65, abs(fract(vLocal.y / uFinishA.x) - 0.5) * 2.0);
  } else if (uFinish == 5) {                          // and its face: long, quiet grain
    float grain = gdFbm(vec2(vLocal.x * 0.35, vLocal.z * 5.0) + 7.0);
    color *= 0.93 + 0.14 * grain;
  } else if (uFinish == 6) {
    vec2 w = vWorld.xz * uFinishA.x + uTime * 0.12;
    n = normalize(n + vec3(gdFbm(w) - gdFbm(w + vec2(0.7, 0.0)), 0.0, gdFbm(w + 4.0) - gdFbm(w + vec2(4.0, 4.7))) * uFinishA.y);
  }
  rough = clamp(rough, 0.04, 1.0);

  float nv = max(dot(n, v), 0.001);
  vec3 bent = n;
  if (brushed > 0.0) {
    vec3 g = normalize(toWorld * groove);
    bent = normalize(mix(n, cross(cross(g, v), g), brushed * 0.55));
  }
  vec3 r = reflect(-v, bent);
  vec3 f0 = mix(vec3(0.04), color, uMetal);
  vec3 f = f0 + (max(vec3(1.0 - rough), f0) - f0) * pow(1.0 - nv, 5.0);
  vec3 reflection = environment(r, rough);

  if (uPass == 2) {
    vec4 mirror = texture(uReflection, clamp(gl_FragCoord.xy / uViewport + n.xz * vec2(0.10, 0.16), 0.002, 0.998));
    float fresnel = 0.10 + 0.90 * pow(1.0 - nv, 4.0);
    vec3 water = color * (irradiance(vec3(0.0, 1.0, 0.0)) * 0.5 + uSunColor * 0.12 * shade);
    // the mirrored picture is already developed: blend it in display colours
    vec3 up = develop(environment(r, 0.05)) * (1.0 - mirror.a) + mirror.rgb;
    outColor = vec4(mix(develop(water), up, fresnel), 1.0);
    return;
  }

  vec3 l = uSunDirection, h = normalize(l + v);
  float nl = max(dot(n, l), 0.0), nh = max(dot(bent, h), 0.0), lh = max(dot(l, h), 0.0);
  float a2 = pow(rough, 4.0), dd = nh * nh * (a2 - 1.0) + 1.0;
  vec3 spark = f * (a2 / (3.14159 * dd * dd)) * 0.25 / max(lh * lh, 0.12);
  vec3 direct = uSunColor * nl * shade * ((1.0 - uMetal) * color * 0.3183 + min(spark, vec3(14.0)));
  vec3 ambient = irradiance(n) * color * (1.0 - uMetal) * 0.3183 * open;
  vec3 c = direct + ambient + reflection * f * mix(open, 1.0, 0.35) * mix(1.0, 0.72 + 0.28 * shade, uMetal);
  c += panel(n) * color * (1.0 - uMetal * 0.6) * 0.3183;
  c += uEmissive * mix(0.5, 1.0, sqrt(nv));             // glowing glass is brighter where it is seen face on
  c += uAccent * uGlow * (0.10 + 0.9 * pow(1.0 - nv, 2.0));
  float alpha = uOpacity < 1.0 ? clamp(uOpacity + max(f.r, max(f.g, f.b)) * 0.8, 0.0, 1.0) : 1.0;
  outColor = vec4(develop(c) * alpha, alpha);
}`;

const DEPTH_FRAGMENT = `#version 300 es
precision mediump float;
void main() {}`;

const linear = (v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
const parsed = new Map();
/** '#rrggbb' (or an [r, g, b] list, already linear) to linear light */
export function light(color) {
  if (Array.isArray(color)) return color;
  if (!parsed.has(color)) parsed.set(color, [1, 3, 5].map((k) => linear(parseInt(color.slice(k, k + 2), 16) / 255)));
  return parsed.get(color);
}

/** a scene graph node; pass geometry + material for something visible, or children for a group */
export function node(props = {}) {
  return { geometry: null, material: null, position: [0, 0, 0], rotation: [0, 0, 0], scale: [1, 1, 1], children: [],
    visible: true, castShadow: true, glow: 0, twist: null, name: '', ...props, world: new Float32Array(16) };
}

export function updateWorld(root, parent = null) {
  compose(root.position, root.rotation, root.scale, root.world);
  if (parent) multiply(parent, root.world, root.world);
  for (const child of root.children) updateWorld(child, root.world);
}

export function walk(root, visit) {
  if (!root.visible) return;
  visit(root);
  for (const child of root.children) walk(child, visit);
}

export function cameraMatrix({ eye, target, fov = 0.5, near, far, shift = [0, 0] }, aspect) {
  const d = Math.hypot(...sub(eye, target));
  const p = perspective(fov, aspect, near || d * 0.05, far || d * 6);
  p[8] += shift[0];
  p[9] += shift[1];
  return multiply(p, lookAt(eye, target, [0, 1, 0]));
}

/** world position to CSS pixels; z > 1 means behind the camera */
export function project(matrix, point, width, height) {
  const [x, y, , w] = transformPoint(matrix, point);
  return { x: (x / w * 0.5 + 0.5) * width, y: (0.5 - y / w * 0.5) * height, visible: w > 0 };
}

const bounds = new WeakMap();
function sphereOf(geometry) {
  if (!bounds.has(geometry)) {
    const p = geometry.positions, lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let k = 0; k < p.length; k += 3) for (let a = 0; a < 3; a++) { lo[a] = Math.min(lo[a], p[k + a]); hi[a] = Math.max(hi[a], p[k + a]); }
    const centre = times(add(lo, hi), 0.5);
    let r = 0;
    for (let k = 0; k < p.length; k += 3) r = Math.max(r, Math.hypot(p[k] - centre[0], p[k + 1] - centre[1], p[k + 2] - centre[2]));
    bounds.set(geometry, { centre, r });
  }
  return bounds.get(geometry);
}

/** nearest node with geometry under a point of the canvas (CSS px), or null */
export function pick(root, camera, x, y, width, height) {
  const { eye, target, fov = 0.5, shift = [0, 0] } = camera;
  const f = normalize(sub(target, eye)), right = normalize(cross(f, [0, 1, 0])), up = cross(right, f), t = Math.tan(fov / 2);
  const sx = ((x / width) * 2 - 1 + shift[0]) * t * (width / height), sy = (1 - (y / height) * 2 + shift[1]) * t;
  const ray = normalize(add(f, add(times(right, sx), times(up, sy))));
  let best = null, nearest = Infinity;
  walk(root, (item) => {
    if (!item.geometry || item.pickable === false) return;
    const inverse = invertAffine(item.world), o = transformPoint(inverse, eye).slice(0, 3);
    const d = sub(transformPoint(inverse, add(eye, ray)).slice(0, 3), o), s = sphereOf(item.geometry), dd = dot(d, d);
    const oc = sub(o, s.centre), b = dot(oc, d), disc = b * b - dd * (dot(oc, oc) - s.r * s.r);
    if (disc < 0) return;
    const { positions: P, indices: I } = item.geometry;
    for (let k = 0; k < I.length; k += 3) {
      const a = I[k] * 3, bb = I[k + 1] * 3, c = I[k + 2] * 3;
      const e1 = [P[bb] - P[a], P[bb + 1] - P[a + 1], P[bb + 2] - P[a + 2]], e2 = [P[c] - P[a], P[c + 1] - P[a + 1], P[c + 2] - P[a + 2]];
      const q = cross(d, e2), det = dot(e1, q);
      if (Math.abs(det) < 1e-12) continue;
      const s1 = [o[0] - P[a], o[1] - P[a + 1], o[2] - P[a + 2]], u = dot(s1, q) / det;
      if (u < 0 || u > 1) continue;
      const w = cross(s1, e1), v = dot(d, w) / det;
      if (v < 0 || u + v > 1) continue;
      const hit = dot(e2, w) / det;
      if (hit > 0 && hit < nearest) { nearest = hit; best = item; }
    }
  });
  return best;
}

const PLAIN = { color: '#cccccc', metal: 0, rough: 0.6, opacity: 1, emissive: [0, 0, 0], finish: 'plain', params: [1, 0, 0] };

export function createStudio(gl, { shadowSize = 2048 } = {}) {
  let main, depth, buffers, sunMap, skyMap, mirror, samplers;
  const quad = { positions: new Float32Array([-1, 0, -1, 1, 0, -1, 1, 0, 1, -1, 0, 1]), normals: new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]), indices: new Uint32Array([0, 1, 2, 0, 2, 3]) };

  function shadowTarget(size) {
    const texture = gl.createTexture(), frame = gl.createFramebuffer();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, size, size);
    gl.bindFramebuffer(gl.FRAMEBUFFER, frame);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, texture, 0);
    gl.drawBuffers([gl.NONE]);
    gl.readBuffer(gl.NONE);
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    return { texture, frame, size };
  }

  function build() {
    main = createProgram(gl, VERTEX, FRAGMENT);
    depth = createProgram(gl, VERTEX, DEPTH_FRAGMENT);
    buffers = new WeakMap();
    sunMap = shadowTarget(shadowSize);
    skyMap = shadowTarget(shadowSize / 2);
    mirror = null;
    const compare = gl.createSampler(), raw = gl.createSampler();
    for (const [s, filter, mode] of [[compare, gl.LINEAR, gl.COMPARE_REF_TO_TEXTURE], [raw, gl.NEAREST, gl.NONE]]) {
      gl.samplerParameteri(s, gl.TEXTURE_MIN_FILTER, filter);
      gl.samplerParameteri(s, gl.TEXTURE_MAG_FILTER, filter);
      gl.samplerParameteri(s, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.samplerParameteri(s, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      gl.samplerParameteri(s, gl.TEXTURE_COMPARE_MODE, mode);
    }
    samplers = { compare, raw };
  }

  function draw(geometry) {
    let b = buffers.get(geometry);
    if (!b) {
      b = { vao: gl.createVertexArray(), parts: [gl.createBuffer(), gl.createBuffer(), gl.createBuffer()], count: geometry.indices.length };
      gl.bindVertexArray(b.vao);
      [geometry.positions, geometry.normals].forEach((data, at) => {
        gl.bindBuffer(gl.ARRAY_BUFFER, b.parts[at]);
        gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
        gl.enableVertexAttribArray(at);
        gl.vertexAttribPointer(at, 3, gl.FLOAT, false, 0, 0);
      });
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, b.parts[2]);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, geometry.indices, gl.STATIC_DRAW);
      buffers.set(geometry, b);
    }
    gl.bindVertexArray(b.vao);
    gl.drawElements(gl.TRIANGLES, b.count, gl.UNSIGNED_INT, 0);
  }

  function mirrorTarget(w, h) {
    if (mirror && mirror.w === w && mirror.h === h) return mirror;
    if (mirror) { gl.deleteTexture(mirror.texture); gl.deleteRenderbuffer(mirror.depth); gl.deleteFramebuffer(mirror.frame); }
    mirror = { w, h, texture: gl.createTexture(), depth: gl.createRenderbuffer(), frame: gl.createFramebuffer() };
    gl.bindTexture(gl.TEXTURE_2D, mirror.texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
    for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE],
      [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
    gl.bindRenderbuffer(gl.RENDERBUFFER, mirror.depth);
    gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
    gl.bindFramebuffer(gl.FRAMEBUFFER, mirror.frame);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, mirror.texture, 0);
    gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, mirror.depth);
    return mirror;
  }

  function lightMatrix(direction, area) {
    const { centre = [0, 0, 0], radius = 10 } = area;
    const eye = add(centre, times(direction, radius * 2)), up = Math.abs(direction[1]) > 0.98 ? [0, 0, 1] : [0, 1, 0];
    return multiply(orthographic(radius, radius, radius * 0.5, radius * 3.5), lookAt(eye, centre, up));
  }

  function shadowPass(target, matrix, casters) {
    gl.bindFramebuffer(gl.FRAMEBUFFER, target.frame);
    gl.viewport(0, 0, target.size, target.size);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    depth.use().set('uViewProjection', matrix);
    for (const item of casters) {
      depth.set('uModel', item.world).set('uTwist', item.twist || [0, 0, 0]);
      draw(item.geometry);
    }
  }

  function setMaterial(item, accent) {
    const m = { ...PLAIN, ...item.material };
    main.set('uModel', item.world).set('uNormal', normalMatrix(item.world)).set('uTwist', item.twist || [0, 0, 0])
      .set('uColor', light(m.color)).set('uMetal', m.metal).set('uRough', m.rough).set('uOpacity', m.opacity)
      .set('uEmissive', light(m.emissive)).set('uGlow', item.glow || 0).set('uAccent', light(accent || '#7fd0ff'))
      .int('uFinish', FINISHES[m.finish] || 0).set('uFinishA', m.params);
  }

  function passMain(scene, view, eye, items, glass, clipY) {
    main.use().set('uViewProjection', view).set('uEye', eye).set('uClipY', clipY).int('uPass', 0);
    gl.disable(gl.BLEND);
    for (const item of items) { setMaterial(item, scene.accent); draw(item.geometry); }
    if (!glass.length) return;
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.depthMask(false);
    const far = (item) => -Math.hypot(...sub(transformPoint(item.world, sphereOf(item.geometry).centre).slice(0, 3), eye));
    for (const item of [...glass].sort((a, b) => far(a) - far(b))) { setMaterial(item, scene.accent); draw(item.geometry); }
    gl.depthMask(true);
  }

  build();
  return {
    /** draw one frame of a scene; the canvas stays transparent where nothing is drawn */
    render(scene, camera, width, height, time = 0) {
      if (gl.isContextLost()) return;
      updateWorld(scene.root);
      const items = [], glass = [], casters = [];
      walk(scene.root, (item) => {
        if (!item.geometry) return;
        const clear = item.material && item.material.opacity < 1;
        if (item.pool) return;
        (clear ? glass : items).push(item);
        if (item.castShadow && !clear) casters.push(item);
      });
      const sun = { direction: [0.4, 0.8, 0.45], color: [3, 2.9, 2.7], spread: 0.05, strength: 1, ...scene.sun };
      const direction = normalize(sun.direction), area = scene.shadowArea || {}, radius = area.radius || 10;
      const sunMatrix = lightMatrix(direction, area), skyMatrix = lightMatrix([0, 1, 0.0001], area);

      gl.enable(gl.DEPTH_TEST);
      gl.disable(gl.BLEND);
      gl.disable(gl.CULL_FACE);
      gl.enable(gl.POLYGON_OFFSET_FILL);
      gl.polygonOffset(1.6, 3);
      shadowPass(sunMap, sunMatrix, casters);
      shadowPass(skyMap, skyMatrix, casters);
      gl.disable(gl.POLYGON_OFFSET_FILL);

      const env = { sky: '#cfd8e0', horizon: '#f3f4f5', ground: '#8d8f92', level: 1, boxes: [], ...scene.environment };
      const boxes = [0, 1, 2].map((k) => ({ direction: [0, 1, 0], size: [0.3, 0.3], color: '#ffffff', intensity: 0, ...env.boxes[k] }));
      const dirs = new Float32Array(12), tans = new Float32Array(12), cols = new Float32Array(12);
      boxes.forEach((b, k) => {
        const d = normalize(b.direction), t = normalize(cross(Math.abs(d[1]) > 0.95 ? [0, 0, 1] : [0, 1, 0], d));
        dirs.set([...d, b.intensity], k * 4);
        tans.set([...t, b.size[0]], k * 4);
        cols.set([...light(b.color), b.size[1]], k * 4);
      });
      const level = (c) => times(light(c), env.level), panel = { centre: [0, -1e4, 0], normal: [0, 0, 1], size: [1, 1], color: [0, 0, 0], ...scene.panel };
      main.use().set('uSunMatrix', sunMatrix).set('uSkyMatrix', skyMatrix).set('uSunDirection', direction).set('uSunColor', sun.color)
        .set('uSky', level(env.sky)).set('uHorizon', level(env.horizon)).set('uGround', level(env.ground))
        .array('uBoxDirection', 4, dirs).array('uBoxTangent', 4, tans).array('uBoxColor', 4, cols)
        .set('uPanelCentre', panel.centre).set('uPanelNormal', panel.normal).set('uPanelSize', panel.size).set('uPanelColor', light(panel.color))
        .set('uExposure', scene.exposure || 1).set('uTime', time)
        .set('uSunShadow', [0.016 + sun.spread * 0.16, sun.spread * 3.5, 1 / sunMap.size, sun.strength])
        .set('uSkyShadow', [0.05, 0.9, 1 / skyMap.size, scene.occlusion ?? 0.6])
        .int('uSunMap', 0).int('uSunDepth', 1).int('uSkyMap', 2).int('uSkyDepth', 3).int('uReflection', 4);
      [[sunMap, samplers.compare], [sunMap, samplers.raw], [skyMap, samplers.compare], [skyMap, samplers.raw]].forEach(([map, sampler], unit) => {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, map.texture);
        gl.bindSampler(unit, sampler);
      });
      gl.activeTexture(gl.TEXTURE4);
      gl.bindTexture(gl.TEXTURE_2D, null);
      gl.clearColor(0, 0, 0, 0);
      const view = cameraMatrix(camera, width / height), W = gl.drawingBufferWidth, H = gl.drawingBufferHeight;

      if (scene.pool) {                                 // what the water sees: the scene upside down
        const y = scene.pool.y, m = mirrorTarget(Math.ceil(W * 0.6), Math.ceil(H * 0.6));
        gl.activeTexture(gl.TEXTURE4);                  // never sample the picture that is being drawn
        gl.bindTexture(gl.TEXTURE_2D, null);
        gl.bindFramebuffer(gl.FRAMEBUFFER, m.frame);
        gl.viewport(0, 0, m.w, m.h);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        const flip = new Float32Array([1, 0, 0, 0, 0, -1, 0, 0, 0, 0, 1, 0, 0, 2 * y, 0, 1]);
        passMain(scene, multiply(view, flip), [camera.eye[0], 2 * y - camera.eye[1], camera.eye[2]], items, glass, y + 0.002);
        gl.activeTexture(gl.TEXTURE4);
        gl.bindTexture(gl.TEXTURE_2D, m.texture);
      }

      gl.bindFramebuffer(gl.FRAMEBUFFER, null);
      gl.viewport(0, 0, W, H);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (scene.ground) {                               // a floor that only shows shadows, over the page background
        const g = { y: 0, color: '#1c2024', radius: radius * 1.6, strength: 0.9, ...scene.ground };
        main.use().set('uViewProjection', view).set('uEye', camera.eye).set('uClipY', -1e6).int('uPass', 1).set('uTwist', [0, 0, 0])
          .set('uModel', compose([0, g.y, 0], [0, 0, 0], [g.radius, 1, g.radius])).set('uGroundShade', [...light(g.color), g.strength]).set('uGroundRadius', g.radius);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        gl.depthMask(false);
        draw(quad);
        gl.depthMask(true);
      }
      if (scene.pool) {
        main.use().set('uViewProjection', view).set('uEye', camera.eye).set('uClipY', -1e6).int('uPass', 2).set('uViewport', [W, H]);
        gl.disable(gl.BLEND);
        updateWorld(scene.pool.node);
        setMaterial(scene.pool.node, scene.accent);
        draw(scene.pool.node.geometry);
      }
      passMain(scene, view, camera.eye, items, glass, -1e6);
      gl.bindVertexArray(null);
      for (let unit = 0; unit < 4; unit++) gl.bindSampler(unit, null);
    },
    /** after a lost WebGL context came back */
    restore: build,
    dispose() {
      [main, depth].forEach((p) => p.delete());
      [sunMap, skyMap].forEach((m) => { gl.deleteTexture(m.texture); gl.deleteFramebuffer(m.frame); });
      if (mirror) { gl.deleteTexture(mirror.texture); gl.deleteRenderbuffer(mirror.depth); gl.deleteFramebuffer(mirror.frame); }
      const extension = gl.getExtension('WEBGL_lose_context');
      if (extension) extension.loseContext();           // hand the memory back at once
    }
  };
}
