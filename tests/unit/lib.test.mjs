import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { Spring } from '../../skills/glassdrop/lib/spring.js';
import { within } from '../../skills/glassdrop/lib/stage.js';
import * as M from '../../skills/glassdrop/lib/math.js';
import * as G from '../../skills/glassdrop/lib/geometry.js';
import { light } from '../../skills/glassdrop/lib/studio.js';

const near = (a, b, e = 1e-4) => assert.ok(Math.abs(a - b) < e, `${a} is not close to ${b}`);
const root = new URL('../../skills/glassdrop/', import.meta.url);

test('every module can be imported without a browser (server rendering)', async () => {
  assert.equal(typeof globalThis.window, 'undefined');
  const list = [...readdirSync(new URL('recipes/', root)).map((n) => `recipes/${n}/${n}.js`),
    ...['lib', 'scenes'].flatMap((d) => readdirSync(new URL(`${d}/`, root)).filter((f) => f.endsWith('.js')).map((f) => `${d}/${f}`))];
  assert.ok(list.length >= 22);
  for (const file of list) {
    const module = await import(new URL(file, root));
    if (file.startsWith('recipes/')) assert.equal(typeof module.mount, 'function', `${file} exports mount()`);
  }
});

test('an option stays between its limits, whatever it is', () => {
  assert.deepEqual([5, 1e12, -4, NaN, Infinity, 'many', '7', null, undefined].map((v) => within(v, 1, 10, 3)), [5, 10, 1, 3, 3, 3, 7, 1, 3]);
});

test('a spring arrives, stops, and gives the same result at any frame rate', () => {
  const run = (fps) => { const s = new Spring(0, { stiffness: 170, damping: 20 }); s.set(1); for (let k = 0; k < fps * 0.4; k++) s.step(1 / fps); return s.value; };
  near(run(60), run(240), 0.02);
  const s = new Spring(0).set(5);
  let steps = 0;
  while (s.step(1 / 60) && steps < 2000) steps++;
  assert.equal(s.value, 5);
  assert.ok(s.resting && steps < 200);
  s.set(0, { velocity: 40 });
  s.step(1 / 60);
  assert.ok(s.value > 5, 'the speed is kept when the target changes');
  s.step(10);
  assert.ok(Number.isFinite(s.value), 'a very long frame does not explode');
});

test('matrices: a transform and its inverse cancel out', () => {
  const m = M.compose([1, 2, 3], [0.3, 0.5, 0.7], [2, 1, 0.5]);
  const p = M.transformPoint(M.multiply(m, M.invertAffine(m)), [4, 5, 6]);
  [4, 5, 6, 1].forEach((v, k) => near(p[k], v));
  near(M.length(M.normalize([3, 4, 12])), 1);
  assert.equal(M.clamp(5, 0, 1), 1);
  assert.equal(M.smoothstep(0, 1, 0.5), 0.5);
});

test('geometry: finite positions, unit normals, valid indices', () => {
  const shapes = { cylinder: G.cylinder(1, 2, { bevel: 0.1 }), ring: G.ring(1, 2, 0.4, { bevel: 0.05 }), sphere: G.sphere(1), box: G.box(3, 1, 2, { radius: 0.3, bevel: 0.05 }),
    gear: G.gearWheel({ teeth: 64, module: 0.14 }), spiral: G.spiral({ inner: 0.5, outer: 2, turns: 6 }), limb: G.extrude(G.limb([[0, 0, 1], [4, 1, 0.6], [8, 0, 1]]), { height: 0.5, bevel: 0.1 }) };
  for (const [name, { positions, normals, indices }] of Object.entries(shapes)) {
    assert.ok(indices.length > 0 && indices.length % 3 === 0, name);
    assert.ok(positions.every(Number.isFinite), `${name}: positions`);
    assert.ok(indices.every((k) => k < positions.length / 3), `${name}: indices`);
    for (let k = 0; k < normals.length; k += 3) near(Math.hypot(normals[k], normals[k + 1], normals[k + 2]), 1, 1e-3);
  }
});

test('geometry: triangles cover exactly the outline', () => {
  const outline = G.limb([[-10, 1, 1.4], [0, 0, 1.6], [5, -2, 1.3], [11, -4, 1.5]]), t = G.triangulate(outline);
  let area = 0;
  for (let k = 0; k < t.length; k += 3) {
    const [p, q, r] = [outline[t[k]], outline[t[k + 1]], outline[t[k + 2]]];
    area += Math.abs((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])) / 2;
  }
  assert.equal(t.length / 3, outline.length - 2);
  near(area, Math.abs(G.signedArea(outline)), 1e-3);
});

test('colours are converted to linear light', () => {
  assert.deepEqual(light('#000000'), [0, 0, 0]);
  light('#ffffff').forEach((v) => near(v, 1));
  near(light('#808080')[0], 0.2158, 1e-3);
});
