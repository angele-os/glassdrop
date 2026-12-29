// Procedural geometry. Every generator returns { positions, normals, indices } (typed arrays) and needs no
// WebGL context, so it can run in a worker or in a test. Axes: x right, y up, z towards the viewer.
// Flat outlines are lists of [x, z] points, listed so that signed area in (x, z) is positive.

import { normalMatrix, transformPoint } from './math.js';

const TAU = Math.PI * 2;

export class Builder {
  constructor() { this.p = []; this.n = []; this.i = []; }
  get size() { return this.p.length / 3; }
  vertex(x, y, z, nx, ny, nz) {
    this.p.push(x, y, z);
    this.n.push(nx, ny, nz);
    return this.size - 1;
  }
  quad(a, b, c, d) { this.i.push(a, b, c, a, c, d); }
  /** merge another geometry, moved by offset and turned around y */
  add(geometry, [ox, oy, oz] = [0, 0, 0], turn = 0) {
    const base = this.size, c = Math.cos(turn), s = Math.sin(turn), { positions: P, normals: N, indices: I } = geometry;
    for (let k = 0; k < P.length; k += 3) {
      this.vertex(P[k] * c + P[k + 2] * s + ox, P[k + 1] + oy, -P[k] * s + P[k + 2] * c + oz,
        N[k] * c + N[k + 2] * s, N[k + 1], -N[k] * s + N[k + 2] * c);
    }
    for (const index of I) this.i.push(index + base);
    return this;
  }
  build() {
    return { positions: new Float32Array(this.p), normals: new Float32Array(this.n), indices: new Uint32Array(this.i) };
  }
}

export function signedArea(points) {
  let a = 0;
  for (let k = 0; k < points.length; k++) {
    const [x1, z1] = points[k], [x2, z2] = points[(k + 1) % points.length];
    a += x1 * z2 - x2 * z1;
  }
  return a / 2;
}

/** ear clipping for simple outlines without holes; returns index triples */
export function triangulate(points) {
  const left = points.map((_, k) => k), out = [];
  if (signedArea(points) < 0) left.reverse();
  const cross = (o, a, b) => (points[a][0] - points[o][0]) * (points[b][1] - points[o][1])
    - (points[a][1] - points[o][1]) * (points[b][0] - points[o][0]);
  let guard = points.length * points.length;
  while (left.length > 3 && guard-- > 0) {
    let clipped = false;
    for (let k = 0; k < left.length; k++) {
      const a = left[(k + left.length - 1) % left.length], b = left[k], c = left[(k + 1) % left.length];
      if (cross(a, b, c) <= 1e-12) continue;
      if (left.some((q) => q !== a && q !== b && q !== c && cross(a, b, q) >= 0 && cross(b, c, q) >= 0 && cross(c, a, q) >= 0)) continue;
      out.push(a, b, c);
      left.splice(k, 1);
      clipped = true;
      break;
    }
    if (!clipped) left.splice(0, 1);              // degenerate point: drop it rather than loop for ever
  }
  if (left.length === 3) out.push(...left);
  return out;
}

/** unit outward normals at each point of an outline (mitre direction and its length factor) */
function outward(points) {
  const n = points.length;
  return points.map((p, k) => {
    const a = points[(k + n - 1) % n], b = points[(k + 1) % n];
    const d1 = [p[0] - a[0], p[1] - a[1]], d2 = [b[0] - p[0], b[1] - p[1]];
    const l1 = Math.hypot(...d1) || 1, l2 = Math.hypot(...d2) || 1;
    const n1 = [d1[1] / l1, -d1[0] / l1], n2 = [d2[1] / l2, -d2[0] / l2];
    let x = n1[0] + n2[0], z = n1[1] + n2[1];
    const l = Math.hypot(x, z) || 1;
    x /= l;
    z /= l;
    return { x, z, mitre: Math.min(1 / Math.max(0.35, x * n1[0] + z * n1[1]), 2), n1, n2, sharp: n1[0] * n2[0] + n1[1] * n2[1] < 0.8 };
  });
}

/** revolve a profile of [radius, y] around the y axis; corners sharper than ~35 degrees stay crisp */
export function lathe(profile, { segments = 64, closed = false } = {}) {
  const b = new Builder(), count = profile.length, spans = closed ? count : count - 1, flat = [];
  for (let k = 0; k < spans; k++) {
    const [r1, y1] = profile[k], [r2, y2] = profile[(k + 1) % count];
    const l = Math.hypot(r2 - r1, y2 - y1) || 1;
    flat.push([(y2 - y1) / l, -(r2 - r1) / l]);
  }
  const blend = (a, c) => {
    if (!a || !c || a[0] * c[0] + a[1] * c[1] < 0.82) return null;
    const l = Math.hypot(a[0] + c[0], a[1] + c[1]) || 1;
    return [(a[0] + c[0]) / l, (a[1] + c[1]) / l];
  };
  for (let k = 0; k < spans; k++) {
    const before = closed ? flat[(k + spans - 1) % spans] : flat[k - 1], after = closed ? flat[(k + 1) % spans] : flat[k + 1];
    const start = blend(before, flat[k]) || flat[k], end = blend(flat[k], after) || flat[k];
    const [r1, y1] = profile[k], [r2, y2] = profile[(k + 1) % count], base = b.size;
    for (let s = 0; s <= segments; s++) {
      const c = Math.cos((s / segments) * TAU), z = Math.sin((s / segments) * TAU);
      b.vertex(r1 * c, y1, r1 * z, start[0] * c, start[1], start[0] * z);
      b.vertex(r2 * c, y2, r2 * z, end[0] * c, end[1], end[0] * z);
    }
    for (let s = 0; s < segments; s++) b.quad(base + s * 2, base + s * 2 + 1, base + s * 2 + 3, base + s * 2 + 2);
  }
  return b.build();
}

export function cylinder(radius, height, { bevel = 0, segments = 48, y = 0 } = {}) {
  const e = Math.min(bevel, radius, height / 2);
  return lathe(e > 0
    ? [[0, y], [radius - e, y], [radius, y + e], [radius, y + height - e], [radius - e, y + height], [0, y + height]]
    : [[0, y], [radius, y], [radius, y + height], [0, y + height]], { segments });
}

export function ring(inner, outer, height, { bevel = 0, segments = 64, y = 0 } = {}) {
  const e = Math.min(bevel, (outer - inner) / 2, height / 2), t = y + height;
  return lathe(e > 0
    ? [[inner + e, y], [outer - e, y], [outer, y + e], [outer, t - e], [outer - e, t], [inner + e, t], [inner, t - e], [inner, y + e]]
    : [[inner, y], [outer, y], [outer, t], [inner, t]], { segments, closed: true });
}

export function sphere(radius, { segments = 40, squash = 1 } = {}) {
  const half = Math.ceil(segments / 2);
  return lathe(Array.from({ length: half + 1 }, (_, k) => {
    const a = -Math.PI / 2 + (k / half) * Math.PI;
    return [Math.max(0, Math.cos(a)) * radius, Math.sin(a) * radius * squash];
  }), { segments });
}

/** give an outline thickness, with a chamfer that catches the light along its top edge */
export function extrude(outline, { height = 1, bevel = 0, y = 0, bottom = true } = {}) {
  const points = signedArea(outline) < 0 ? [...outline].reverse() : outline;
  const b = new Builder(), n = points.length, dirs = outward(points), e = Math.min(bevel, height * 0.9);
  const inset = points.map((p, k) => [p[0] - dirs[k].x * dirs[k].mitre * e, p[1] - dirs[k].z * dirs[k].mitre * e]);
  const top = y + height, wall = top - e;
  const strip = (from, y1, to, y2, up) => {
    const len = Math.hypot(1, up);
    for (let k = 0; k < n; k++) {
      const m = (k + 1) % n, p = from[k], q = from[m], P = to[k], Q = to[m];
      const a = dirs[k].sharp ? { x: dirs[k].n2[0], z: dirs[k].n2[1] } : dirs[k];
      const c = dirs[m].sharp ? { x: dirs[m].n1[0], z: dirs[m].n1[1] } : dirs[m];
      const v = b.size;
      b.vertex(p[0], y1, p[1], a.x / len, up / len, a.z / len);
      b.vertex(q[0], y1, q[1], c.x / len, up / len, c.z / len);
      b.vertex(Q[0], y2, Q[1], c.x / len, up / len, c.z / len);
      b.vertex(P[0], y2, P[1], a.x / len, up / len, a.z / len);
      b.quad(v, v + 1, v + 2, v + 3);
    }
  };
  strip(points, y, points, wall, 0);
  if (e > 0) strip(points, wall, inset, top, 1);
  const cap = (pts, h, up) => {
    const v = b.size;
    for (const p of pts) b.vertex(p[0], h, p[1], 0, up, 0);
    for (const t of triangulate(pts)) b.i.push(v + t);
  };
  cap(e > 0 ? inset : points, top, 1);
  if (bottom) cap(points, y, -1);
  return b.build();
}

export function roundedRect(width, depth, radius = 0, steps = 6) {
  const r = Math.min(radius, width / 2, depth / 2), w = width / 2 - r, d = depth / 2 - r;
  if (r <= 0) return [[-width / 2, -depth / 2], [width / 2, -depth / 2], [width / 2, depth / 2], [-width / 2, depth / 2]];
  const out = [];
  [[w, d, 0], [-w, d, 1], [-w, -d, 2], [w, -d, 3]].forEach(([cx, cz, quarter]) => {
    for (let k = 0; k <= steps; k++) {
      const a = (quarter + k / steps) * Math.PI / 2;
      out.push([cx + Math.cos(a) * r, cz + Math.sin(a) * r]);
    }
  });
  return out;
}

export const box = (width, height, depth, { radius = 0, bevel = 0, y = 0 } = {}) =>
  extrude(roundedRect(width, depth, radius), { height, bevel, y });

/** smooth open curve through [x, z] control points (Catmull-Rom) */
export function spline(points, perSpan = 14) {
  const at = (k) => points[Math.max(0, Math.min(points.length - 1, k))], out = [];
  for (let k = 0; k < points.length - 1; k++) {
    const [a, b, c, d] = [at(k - 1), at(k), at(k + 1), at(k + 2)];
    for (let s = 0; s < perSpan; s++) {
      const t = s / perSpan;
      out.push(b.map((_, m) => 0.5 * ((2 * b[m]) + (c[m] - a[m]) * t + (2 * a[m] - 5 * b[m] + 4 * c[m] - d[m]) * t * t
        + (3 * b[m] - a[m] - 3 * c[m] + d[m]) * t * t * t)));
    }
  }
  out.push([...at(points.length - 1)]);
  return out;
}

/** outline of a limb that follows points of [x, z, radius], with round ends */
export function limb(points, perSpan = 14) {
  const line = spline(points, perSpan), left = [], right = [];
  const dir = (k) => {
    const a = line[Math.max(0, k - 1)], b = line[Math.min(line.length - 1, k + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    return [(b[0] - a[0]) / l, (b[1] - a[1]) / l];
  };
  line.forEach(([x, z, r], k) => {
    const [dx, dz] = dir(k);
    right.push([x + dz * r, z - dx * r]);
    left.push([x - dz * r, z + dx * r]);
  });
  const cap = (k, from) => {
    const [x, z, r] = line[k];
    return Array.from({ length: 11 }, (_, s) => { const a = from + ((s + 1) / 12) * Math.PI; return [x + Math.cos(a) * r, z + Math.sin(a) * r]; });
  };
  const [ex, ez] = dir(line.length - 1), [sx, sz] = dir(0);
  return [...right, ...cap(line.length - 1, Math.atan2(-ex, ez)), ...left.reverse(), ...cap(0, Math.atan2(sx, -sz))];
}

/** outline of a gear: teeth of a given module (pitch diameter = teeth * module), rounded like watch gears */
export function gearOutline(teeth, module, { addendum = 1.05, dedendum = 1.35 } = {}) {
  const R = (teeth * module) / 2, tip = R + addendum * module, root = R - dedendum * module, step = TAU / teeth, out = [];
  // [radius, position inside one tooth pitch, 0 = middle of the tooth]
  const tooth = [[root, -0.36], [root + 0.35 * module, -0.29], [R, -0.245], [R + 0.6 * module, -0.17], [tip - 0.08 * module, -0.08], [tip, 0],
    [tip - 0.08 * module, 0.08], [R + 0.6 * module, 0.17], [R, 0.245], [root + 0.35 * module, 0.29], [root, 0.36]];
  for (let t = 0; t < teeth; t++) for (const [r, u] of tooth) {
    const a = (t + u) * step;
    out.push([Math.cos(a) * r, Math.sin(a) * r]);
  }
  return out;
}

/** flat band between an outline and an inner circle, no triangulation needed */
export function band(outline, inner, { height = 0.3, y = 0 } = {}) {
  const b = new Builder(), n = outline.length, dirs = outward(outline), top = y + height;
  const circle = outline.map(([x, z]) => { const l = Math.hypot(x, z) || 1; return [x / l, z / l]; });
  for (const [h, up] of [[top, 1], [y, -1]]) {
    const v = b.size;
    for (let k = 0; k < n; k++) {
      b.vertex(outline[k][0], h, outline[k][1], 0, up, 0);
      b.vertex(circle[k][0] * inner, h, circle[k][1] * inner, 0, up, 0);
    }
    for (let k = 0; k < n; k++) { const m = (k + 1) % n; b.quad(v + k * 2, v + k * 2 + 1, v + m * 2 + 1, v + m * 2); }
  }
  for (let k = 0; k < n; k++) {
    const m = (k + 1) % n, p = outline[k], q = outline[m];
    const a = dirs[k].sharp ? dirs[k].n2 : [dirs[k].x, dirs[k].z], c = dirs[m].sharp ? dirs[m].n1 : [dirs[m].x, dirs[m].z];
    let v = b.size;
    b.vertex(p[0], y, p[1], a[0], 0, a[1]); b.vertex(q[0], y, q[1], c[0], 0, c[1]);
    b.vertex(q[0], top, q[1], c[0], 0, c[1]); b.vertex(p[0], top, p[1], a[0], 0, a[1]);
    b.quad(v, v + 1, v + 2, v + 3);
    const [cx, cz] = circle[k], [dx, dz] = circle[m];
    v = b.size;
    b.vertex(cx * inner, y, cz * inner, -cx, 0, -cz); b.vertex(dx * inner, y, dz * inner, -dx, 0, -dz);
    b.vertex(dx * inner, top, dz * inner, -dx, 0, -dz); b.vertex(cx * inner, top, cz * inner, -cx, 0, -cz);
    b.quad(v, v + 1, v + 2, v + 3);
  }
  return b.build();
}

/** a spoked gear wheel, one mesh */
export function gearWheel({ teeth, module, height = 0.3, rim = 0.13, spokes = 4, hub = 0.22, spoke = 0.1 }) {
  const R = (teeth * module) / 2, inner = R * (1 - rim) - module, b = new Builder();
  b.add(band(gearOutline(teeth, module), inner, { height }));
  b.add(cylinder(R * hub, height, { bevel: height * 0.12, segments: 40 }));
  for (let s = 0; s < spokes; s++) {
    const a = (s / spokes) * TAU, c = Math.cos(a), z = Math.sin(a), w1 = R * spoke * 0.75, w2 = R * spoke * 1.25;
    const from = R * hub * 0.9, to = inner * 1.012;
    b.add(extrude([[from, -w1], [to * 0.82, -w1 * 0.8], [to, -w2], [to, w2], [to * 0.82, w1 * 0.8], [from, w1]]
      .map(([x, y]) => [x * c - y * z, x * z + y * c]), { height: height * 0.92, y: height * 0.04 }));
  }
  return b.build();
}

/** flat spring: a rectangular ribbon wound on an Archimedean spiral */
export function spiral({ inner, outer, turns, width = 0.05, height = 0.2, perTurn = 56 }) {
  const b = new Builder(), n = Math.round(turns * perTurn);
  const at = (k) => { const u = k / n, a = u * turns * TAU, r = inner + (outer - inner) * u; return [Math.cos(a), Math.sin(a), r]; };
  for (const [side, y1, y2, up] of [[1, 0, height, 0], [-1, 0, height, 0], [0, height, height, 1]]) {
    const v = b.size;
    for (let k = 0; k <= n; k++) {
      const [c, s, r] = at(k);
      if (up) {
        b.vertex(c * (r - width / 2), height, s * (r - width / 2), 0, 1, 0);
        b.vertex(c * (r + width / 2), height, s * (r + width / 2), 0, 1, 0);
      } else {
        const q = r + (side * width) / 2;
        b.vertex(c * q, y1, s * q, c * side, 0, s * side);
        b.vertex(c * q, y2, s * q, c * side, 0, s * side);
      }
    }
    for (let k = 0; k < n; k++) b.quad(v + k * 2, v + k * 2 + 1, v + k * 2 + 3, v + k * 2 + 2);
  }
  return b.build();
}

/** merge several [geometry, offset, turn] into one */
export function merge(list) {
  const b = new Builder();
  for (const item of list) {
    const [geometry, offset, turn] = Array.isArray(item) ? item : [item];
    b.add(geometry, offset, turn);
  }
  return b.build();
}

/** bake a matrix into a geometry (see compose() in math.js) */
export function transformed({ positions, normals, indices }, matrix) {
  const P = new Float32Array(positions.length), N = new Float32Array(normals.length), n = normalMatrix(matrix);
  for (let k = 0; k < P.length; k += 3) {
    P.set(transformPoint(matrix, [positions[k], positions[k + 1], positions[k + 2]]).slice(0, 3), k);
    const [x, y, z] = [normals[k], normals[k + 1], normals[k + 2]];
    const q = [n[0] * x + n[3] * y + n[6] * z, n[1] * x + n[4] * y + n[7] * z, n[2] * x + n[5] * y + n[8] * z], l = Math.hypot(...q) || 1;
    N.set(q.map((v) => v / l), k);
  }
  return { positions: P, normals: N, indices };
}

/** recompute normals after moving vertices; vertices at the same place share one normal */
export function smoothNormals({ positions: P, indices: I }) {
  const sums = new Map(), keys = [];
  for (let k = 0; k < P.length; k += 3) {
    const key = `${P[k].toFixed(4)},${P[k + 1].toFixed(4)},${P[k + 2].toFixed(4)}`;
    if (!sums.has(key)) sums.set(key, [0, 0, 0]);
    keys.push(key);
  }
  for (let k = 0; k < I.length; k += 3) {
    const [a, b, c] = [I[k] * 3, I[k + 1] * 3, I[k + 2] * 3];
    const u = [P[b] - P[a], P[b + 1] - P[a + 1], P[b + 2] - P[a + 2]], v = [P[c] - P[a], P[c + 1] - P[a + 1], P[c + 2] - P[a + 2]];
    const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]];
    for (const index of [I[k], I[k + 1], I[k + 2]]) { const s = sums.get(keys[index]); s[0] += n[0]; s[1] += n[1]; s[2] += n[2]; }
  }
  const normals = new Float32Array(P.length);
  keys.forEach((key, k) => {
    const s = sums.get(key), l = Math.hypot(...s) || 1, side = Math.sign(s[0] * P[k * 3] + s[1] * P[k * 3 + 1] + s[2] * P[k * 3 + 2]) || 1;
    normals.set(s.map((v) => (v / l) * side), k * 3);      // closed shapes around the origin: outwards
  });
  return { positions: P, normals, indices: I };
}
