// An architect's model of a small house with a courtyard, lit by the real sun: its height and direction are
// computed from the latitude, the day of the year and the hour, so the shadows are the ones the house would cast.
// The roof and the glazing lift off to show the plan; at night the rooms light the garden and the pool.
import { node } from '../lib/studio.js';
import { compose, mix, smoothstep, clamp } from '../lib/math.js';
import { box, cylinder, extrude, limb, lathe, merge, transformed, roundedRect, smoothNormals } from '../lib/geometry.js';

const RAD = Math.PI / 180;

/** direction of the sun; north is -z, east is +x. Returns { direction, elevation } (degrees) */
export function sunAt(hour, { latitude = 43.3, day = 172, noon = 13.7 } = {}) {
  const declination = -23.44 * RAD * Math.cos(((day + 10) / 365) * 2 * Math.PI), h = (hour - noon) * 15 * RAD, f = latitude * RAD;
  const up = Math.sin(f) * Math.sin(declination) + Math.cos(f) * Math.cos(declination) * Math.cos(h);
  const east = -Math.cos(declination) * Math.sin(h);
  const north = Math.cos(f) * Math.sin(declination) - Math.sin(f) * Math.cos(declination) * Math.cos(h);
  return { direction: [east, up, -north], elevation: Math.asin(clamp(up, -1, 1)) / RAD };
}

const hex = (c) => [1, 3, 5].map((k) => parseInt(c.slice(k, k + 2), 16));
const toHex = (c) => `#${c.map((v) => Math.round(clamp(v, 0, 255)).toString(16).padStart(2, '0')).join('')}`;
export const blend = (a, b, t) => toHex(hex(a).map((v, k) => mix(v, hex(b)[k], t)));

// colours of the sky against the height of the sun
const SKY = [
  [-14, { sky: '#0a1330', horizon: '#1d2c50', ground: '#0c0f1a', level: 0.42, sun: [0, 0, 0] }],
  [-3, { sky: '#33467c', horizon: '#d99a86', ground: '#2f2c3c', level: 0.55, sun: [0, 0, 0] }],
  [3, { sky: '#7d97c4', horizon: '#f5c39a', ground: '#6f655f', level: 0.72, sun: [4.6, 2.1, 0.85] }],
  [14, { sky: '#98b5da', horizon: '#f6e3cb', ground: '#8f877e', level: 0.84, sun: [6.6, 4.7, 3.0] }],
  [35, { sky: '#a4c0e2', horizon: '#eef1f1', ground: '#9f9a92', level: 0.92, sun: [6.6, 5.9, 5.0] }],
  [70, { sky: '#a9c5e6', horizon: '#f1f4f5', ground: '#a6a199', level: 0.95, sun: [6.5, 6.1, 5.5] }]
];
export function skyAt(elevation) {
  let k = 0;
  while (k < SKY.length - 2 && elevation > SKY[k + 1][0]) k++;
  const [e1, a] = SKY[k], [e2, b] = SKY[k + 1], t = clamp((elevation - e1) / (e2 - e1), 0, 1);
  return { sky: blend(a.sky, b.sky, t), horizon: blend(a.horizon, b.horizon, t), ground: blend(a.ground, b.ground, t),
    level: mix(a.level, b.level, t), sun: a.sun.map((v, i) => mix(v, b.sun[i], t)) };
}

export function createPavilion() {
  const M = {
    base: { color: '#d8bd95', rough: 0.75, finish: 'ply', params: [0.16, 0, 0] },
    card: { color: '#f1eee8', rough: 0.9 }, soft: { color: '#e6e1d8', rough: 0.95 },
    wall: { color: '#f6f3ee', rough: 0.88 }, floor: { color: '#dcc09a', rough: 0.7, finish: 'ply', params: [0.1, 0, 0], emissive: [0, 0, 0] },
    lining: { color: '#f3e7d6', rough: 0.9, emissive: [0, 0, 0] }, furniture: { color: '#fbf9f5', rough: 0.9, emissive: [0, 0, 0] },
    steel: { color: '#3b3d40', metal: 0.6, rough: 0.4 }, glass: { color: '#d9ecef', rough: 0.03, opacity: 0.1 },
    tree: { color: '#a9b48f', rough: 1 }, trunk: { color: '#8d7a66', rough: 0.9 }, water: { color: '#1d4a55', rough: 0.05, finish: 'water', params: [1.6, 0.05, 0] },
    figure: { color: '#4b4f55', rough: 0.9 }
  };
  const solid = (geometry, material, extra) => node({ geometry, material, ...extra });
  const at = (w, h, d, x, y, z, turn = 0) => [box(w, h, d, { y: 0 }), [x, y, z], turn];

  // ---- ground
  const base = [solid(box(27, 0.9, 18.5, { y: -0.95, radius: 0.25 }), M.base), solid(box(26.6, 0.06, 18.1, { y: -0.06, radius: 0.2 }), M.card),
    solid(merge([at(17, 0.3, 8.8, -1, 0, -1.6), at(6, 0.15, 1.6, -5.2, 0, 3.6)]), M.soft)];
  const stones = merge([0, 1, 2, 3, 4].map((k) => at(1.3, 0.07, 0.62, 5.4 + Math.sin(k * 1.9) * 0.22, 0, 3.6 + k * 1.02, 0.05 * Math.sin(k * 3))));
  base.push(solid(stones, M.soft));

  // ---- walls: a long back wall, a blade that slips out from under the roof, rooms around a courtyard
  const y = 0.3, high = 2.8;
  const walls = [at(14.6, high, 0.24, -1, y, -5.2), at(0.24, high + 0.75, 9.4, -4.4, y, -2.6), at(0.24, high, 7.2, 6.3, y, -1.7),
    at(0.24, high, 3.4, -8.3, y, -3.5)];
  const lining = [at(0.16, high, 3.3, 0.4, y, -3.5), at(2.6, high, 0.16, 1.7, y, -1.9), at(0.16, high, 3.3, 3.0, y, -3.5),
    at(14.2, high - 0.05, 0.05, -1, y, -5.05), at(0.05, high - 0.05, 7.6, 6.13, y, -1.4), at(0.05, high - 0.05, 6.2, -4.24, y, -2.0)];
  const floor = merge([at(7.3, 0.05, 6.5, -0.7, y, -1.85), at(3.7, 0.05, 6.5, -6.4, y, -1.85), at(3.1, 0.05, 3.2, 4.6, y, -3.5)]);
  const furniture = merge([
    at(1.9, 0.42, 2.1, -6.6, y, -3.7), at(1.9, 0.62, 0.12, -6.6, y, -4.75), at(0.5, 0.4, 0.5, -5.2, y, -4.4),       // bedroom
    at(2.4, 0.4, 0.9, -2.6, y, -3.9), at(0.9, 0.4, 1.5, -3.6, y, -2.9), at(1.1, 0.28, 0.7, -2.2, y, -2.6),          // sofa
    at(2.3, 0.72, 0.95, 1.6, y, 0.1), ...[-0.75, 0, 0.75].flatMap((k) => [at(0.4, 0.44, 0.4, 1.6 + k, y, -0.75), at(0.4, 0.44, 0.4, 1.6 + k, y, 0.95)]), // table
    at(2.2, 0.9, 0.6, 1.7, y, -2.35), at(1.6, 0.55, 0.75, 1.7, y, -4.6)]);                                           // kitchen, bath

  // ---- glazing along the garden, and around the courtyard
  const mullions = [], panes = [];
  for (let k = 0; k <= 9; k++) mullions.push(at(0.06, high, 0.12, -8.2 + k * 1.6, y, 1.35));
  mullions.push(at(14.5, 0.07, 0.12, -1, y + high - 0.07, 1.35), at(14.5, 0.05, 0.12, -1, y, 1.35));
  for (let k = 0; k < 9; k++) panes.push(at(1.5, high - 0.12, 0.03, -7.4 + k * 1.6, y + 0.05, 1.35));
  for (let k = 0; k < 2; k++) panes.push(at(0.03, high - 0.12, 1.5, 3.1, y + 0.05, -1.05 + k * 1.55));
  mullions.push(at(0.08, high, 0.08, 3.1, y, -1.85), at(0.08, high, 0.08, 3.1, y, 1.3));
  const columns = [-8.2, -5, -1.8, 1.4, 4.6].map((x) => [cylinder(0.06, high, { segments: 14 }), [x, y, 2.35]]);

  // ---- roof: four slabs around the opening above the courtyard
  const top = y + high, x1 = 3.35, x2 = 6.0, z1 = -1.75, z2 = 1.15;
  const slab = (a, b, c, d) => at(b - a, 0.26, d - c, (a + b) / 2, top, (c + d) / 2);
  const roof = [slab(-9.4, x1, -5.75, 2.9), slab(x2, 7.1, -5.75, 2.9), slab(x1, x2, -5.75, z1), slab(x1, x2, z2, 2.9)];
  const ceiling = merge([at(11.5, 0.03, 6.3, -2.5, top - 0.035, -1.85), at(2.5, 0.03, 3.2, 4.7, top - 0.035, -3.5)]);

  // ---- trees, cut in foam, and three people for the scale
  const foliage = (r, seed) => {
    const g = lathe(Array.from({ length: 23 }, (_, k) => { const a = -Math.PI / 2 + (k / 22) * Math.PI; return [Math.max(0, Math.cos(a)) * r, Math.sin(a) * r * 0.86]; }), { segments: 36 });
    for (let k = 0; k < g.positions.length; k += 3) {
      const [px, py, pz] = [0, 1, 2].map((i) => g.positions[k + i] / r);
      const bump = 1 + 0.1 * Math.sin(px * 5 + seed) * Math.cos(pz * 5.5 + seed * 2) + 0.07 * Math.sin(py * 9 + px * 6 + seed) + 0.04 * Math.sin(pz * 14 + seed * 3);
      for (let i = 0; i < 3; i++) g.positions[k + i] *= bump;
    }
    return smoothNormals(g);
  };
  const spots = [[4.7, 0.3, -0.3, 3.55, 1.25], [-11.2, 0, -4.4, 2.7, 1.6], [-12, 0, 0.4, 2.2, 1.15], [10.6, 0, -5.2, 3.1, 1.75], [10.9, 0, 5.4, 2.3, 1.3], [8.6, 0, -7.2, 2.4, 1.2]];
  const trees = merge(spots.map(([x, h, z, t, r], k) => [foliage(r, k * 1.7 + 1), [x, h + t + r * 0.55, z], k]));
  const trunks = merge(spots.map(([x, h, z, t]) => [lathe([[0.1, 0], [0.065, t], [0, t]], { segments: 10 }), [x, h, z]]));
  const upright = compose([0, 0, 0], [-Math.PI / 2, 0, 0]);
  const person = transformed(merge([[extrude(limb([[-0.02, 0, 0.09], [0.02, 0.8, 0.15], [0, 1.34, 0.19]]), { height: 0.05 })],
    [extrude(Array.from({ length: 16 }, (_, k) => [Math.cos(k / 16 * 6.2832) * 0.11, 1.64 + Math.sin(k / 16 * 6.2832) * 0.12]), { height: 0.05 })]]), upright);
  const figures = merge([[person, [-0.6, 0.3, 2.1], 0.4], [person, [-1.3, 0.3, 1.9], -0.5], [person, [6.2, 0, 5.6], 0.9]]);

  const groups = {
    roof: node({ children: [solid(merge(roof), M.wall), solid(ceiling, M.lining, { castShadow: false })] }),
    glazing: node({ children: [solid(merge([...mullions, ...columns]), M.steel), solid(merge(panes), M.glass)] })
  };
  const root = node({ children: [node({ children: base }), solid(merge(walls), M.wall), solid(merge(lining), M.lining), solid(floor, M.floor), solid(furniture, M.furniture),
    groups.glazing, groups.roof, solid(trees, M.tree), solid(trunks, M.trunk), solid(figures, M.figure),
    solid(merge([at(9.7, 0.05, 0.16, -6.2, 0, 4.72), at(9.7, 0.05, 0.16, -6.2, 0, 8.02), at(0.16, 0.05, 3.4, -11.0, 0, 6.37), at(0.16, 0.05, 3.4, -1.4, 0, 6.37)]), M.soft)] });
  const pool = node({ geometry: extrude(roundedRect(9.5, 3.2), { height: 0.02 }), material: M.water, position: [-6.2, 0.005, 6.37] });

  const view = {
    root, exposure: 1.2, occlusion: 0.5,
    pool: { y: 0.03, node: pool },
    shadowArea: { centre: [-0.5, 1.5, -0.5], radius: 16.5 },
    ground: { y: -0.96, color: '#20242b', radius: 34, strength: 0.42 },
    sun: { direction: [0, 1, 0], color: [1, 1, 1], spread: 0.012, strength: 1 },
    environment: {}, panel: { centre: [-1, 1.7, 1.45], normal: [0, 0, 1], size: [7, 1.35], color: [0, 0, 0] }
  };
  pool.castShadow = false;

  return {
    view,
    animated: true,
    /** state: { hour, open, yaw, pitch, distance, target } */
    update(state, aspect = 1.6) {
      const { direction, elevation } = sunAt(state.hour), sky = skyAt(elevation), night = 1 - smoothstep(-6, 4, elevation);
      const moon = elevation < -1;
      view.sun.direction = moon ? [-0.5, 0.62, 0.35] : [direction[0], Math.max(direction[1], 0.035), direction[2]];
      view.sun.color = moon ? [0.32, 0.42, 0.66].map((v) => v * night) : sky.sun;
      view.sun.spread = moon ? 0.05 : 0.012;
      view.environment = { sky: sky.sky, horizon: sky.horizon, ground: sky.ground, level: sky.level };
      view.exposure = 1.18 + 0.5 * (1 - smoothstep(2, 32, elevation)) - 0.1 * night;     // a camera opens up when the light goes
      const lamp = night * (1 - 0.35 * state.open), warm = (k) => [1.5 * k, 0.76 * k, 0.29 * k];
      M.lining.emissive = warm(0.46 * lamp);
      M.floor.emissive = warm(0.17 * lamp);
      M.furniture.emissive = warm(0.3 * lamp);
      view.panel.color = warm(5.2 * lamp);
      groups.roof.position[1] = 6.2 * smoothstep(0.1, 1, state.open);
      groups.glazing.position[1] = 2.5 * smoothstep(0, 0.8, state.open);
      const narrow = clamp(1.45 / aspect, 1, 2.3);
      return { yaw: state.yaw, pitch: state.pitch, distance: state.distance * narrow, target: state.target, fov: 0.5, shift: aspect > 1.1 ? [state.shift || 0, 0] : [0, -(state.rise || 0)], sky, elevation, night };
    }
  };
}
