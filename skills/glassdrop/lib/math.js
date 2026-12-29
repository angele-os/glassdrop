// The little linear algebra the 3D recipes need. Matrices are column-major Float32Array(16), as WebGL expects.
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const scale = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const length = (a) => Math.hypot(a[0], a[1], a[2]);
export const normalize = (a) => { const l = length(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

export function identity(out = new Float32Array(16)) {
  out.fill(0); out[0] = out[5] = out[10] = out[15] = 1; return out;
}

/** out = a * b (b applied first) */
export function multiply(a, b, out = new Float32Array(16)) {
  const r = new Float32Array(16);
  for (let c = 0; c < 4; c++) for (let row = 0; row < 4; row++) {
    r[c * 4 + row] = a[row] * b[c * 4] + a[4 + row] * b[c * 4 + 1] + a[8 + row] * b[c * 4 + 2] + a[12 + row] * b[c * 4 + 3];
  }
  out.set(r);
  return out;
}

export function perspective(fovY, aspect, near, far, out = new Float32Array(16)) {
  const f = 1 / Math.tan(fovY / 2);
  out.fill(0);
  out[0] = f / aspect; out[5] = f; out[10] = (far + near) / (near - far); out[11] = -1;
  out[14] = 2 * far * near / (near - far);
  return out;
}

export function lookAt(eye, target, up, out = new Float32Array(16)) {
  const z = normalize(sub(eye, target)), x = normalize(cross(up, z)), y = cross(z, x);
  out.set([x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1]);
  return out;
}

/** translation * rotationZ * rotationY * rotationX * scale */
export function compose(position, rotation = [0, 0, 0], size = [1, 1, 1], out = new Float32Array(16)) {
  const [rx, ry, rz] = rotation, [sx, sy, sz] = size;
  const cx = Math.cos(rx), sinx = Math.sin(rx), cy = Math.cos(ry), siny = Math.sin(ry), cz = Math.cos(rz), sinz = Math.sin(rz);
  out[0] = cz * cy * sx; out[1] = sinz * cy * sx; out[2] = -siny * sx; out[3] = 0;
  out[4] = (cz * siny * sinx - sinz * cx) * sy; out[5] = (sinz * siny * sinx + cz * cx) * sy; out[6] = cy * sinx * sy; out[7] = 0;
  out[8] = (cz * siny * cx + sinz * sinx) * sz; out[9] = (sinz * siny * cx - cz * sinx) * sz; out[10] = cy * cx * sz; out[11] = 0;
  out[12] = position[0]; out[13] = position[1]; out[14] = position[2]; out[15] = 1;
  return out;
}

export function transformPoint(m, p) {
  const [x, y, z] = p;
  return [m[0] * x + m[4] * y + m[8] * z + m[12], m[1] * x + m[5] * y + m[9] * z + m[13],
    m[2] * x + m[6] * y + m[10] * z + m[14], m[3] * x + m[7] * y + m[11] * z + m[15]];
}

/** inverse transpose of the upper 3x3, for normals (handles non-uniform scale) */
export function normalMatrix(m, out = new Float32Array(9)) {
  const a = m[0], b = m[1], c = m[2], d = m[4], e = m[5], f = m[6], g = m[8], h = m[9], i = m[10];
  const A = e * i - f * h, B = f * g - d * i, C = d * h - e * g;
  const det = a * A + b * B + c * C || 1;
  out.set([A / det, B / det, C / det,
    (c * h - b * i) / det, (a * i - c * g) / det, (b * g - a * h) / det,
    (b * f - c * e) / det, (c * d - a * f) / det, (a * e - b * d) / det]);
  return out;
}

/** inverse of a rotation + scale + translation matrix (no projection) */
export function invertAffine(m, out = new Float32Array(16)) {
  const n = normalMatrix(m);                    // inverse transpose of the 3x3 part
  const r = [n[0], n[3], n[6], n[1], n[4], n[7], n[2], n[5], n[8]];
  out.set([r[0], r[1], r[2], 0, r[3], r[4], r[5], 0, r[6], r[7], r[8], 0,
    -(r[0] * m[12] + r[3] * m[13] + r[6] * m[14]),
    -(r[1] * m[12] + r[4] * m[13] + r[7] * m[14]),
    -(r[2] * m[12] + r[5] * m[13] + r[8] * m[14]), 1]);
  return out;
}

export function orthographic(halfWidth, halfHeight, near, far, out = new Float32Array(16)) {
  out.fill(0);
  out[0] = 1 / halfWidth; out[5] = 1 / halfHeight; out[10] = -2 / (far - near);
  out[14] = -(far + near) / (far - near); out[15] = 1;
  return out;
}

export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const mix = (a, b, t) => a + (b - a) * t;
export const smoothstep = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
