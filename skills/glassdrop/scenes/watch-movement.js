// A hand-wound watch movement, about 30 mm across, built from its real arithmetic: every wheel has a tooth
// count, centre distances follow from the pitch circles, teeth mesh at every instant and the balance beats
// 18 000 times an hour. No model file: about 60 000 triangles generated in a few milliseconds.
// An original layout, not a copy of an existing calibre.
import { node, updateWorld } from '../lib/studio.js';
import { compose, smoothstep } from '../lib/math.js';
import { lathe, cylinder, ring, extrude, band, box, limb, gearOutline, gearWheel, spiral, merge, transformed } from '../lib/geometry.js';

const TAU = Math.PI * 2;
/** positions of the arbors on the plate, [x, z] in mm */
const AT = { barrel: [-5.2, -5.0], centre: [0, 0], third: [4.7, -1.8], fourth: [4.4, 2.44], escape: [1.9, 5.37], pallet: [-0.307, 6.433], balance: [-4.3, 6.6] };
/** wheel teeth, pinion leaves of the next arbor */
export const TRAIN = { barrel: [80, 10], centre: [64, 8], third: [60, 8], fourth: [70, 7] };
export const BEATS_PER_SECOND = 5;

const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const module = (from, to) => (2 * distance(AT[from], AT[to])) / (TRAIN[from][0] + TRAIN[from][1]);

/** angle of a gear that meshes with another one whose angle is known (tooth 0 of each gear is at its angle) */
export function mesh(known, teethKnown, at, teeth, atOther) {
  const d = Math.atan2(atOther[1] - at[1], atOther[0] - at[0]);
  return d + Math.PI - Math.PI / teeth + ((d - known) * teethKnown) / teeth;
}

const M = {
  plate: { color: '#dcd8cf', metal: 1, rough: 0.42, finish: 'perlage', params: [0.86, 0.74, 0.3] },
  pillar: { color: '#dcdcda', metal: 1, rough: 0.4 },
  bridge: { color: '#d9d9d8', metal: 1, rough: 0.25, finish: 'stripes', params: [1.3, 0.62, 0.5] },
  gold: { color: '#f0bf6a', metal: 1, rough: 0.27, finish: 'circular', params: [0.9, 26, 0] },
  polishedGold: { color: '#f3c477', metal: 1, rough: 0.16 },
  steel: { color: '#c3c7cd', metal: 1, rough: 0.16 },
  snailed: { color: '#ced2d6', metal: 1, rough: 0.24, finish: 'sunburst', params: [0.9, 40, 0] },
  blued: { color: '#1f45ad', metal: 1, rough: 0.17 },
  ruby: { color: '#a30b30', metal: 0, rough: 0.05, emissive: [0.085, 0.001, 0.010] },
  drum: { color: '#eebd6c', metal: 1, rough: 0.28, finish: 'sunburst', params: [0.7, 22, 0] }
};

const halfDisc = (r, gap, side) => {
  const a = Math.asin(gap / r), out = [];
  for (let k = 0; k <= 18; k++) { const t = a + (k / 18) * (Math.PI - 2 * a); out.push([Math.cos(t) * r, Math.sin(t) * r * side]); }
  return out;
};
const screwGeometry = (r) => merge([[cylinder(r, 0.16, { segments: 28 })],
  [extrude(halfDisc(r * 0.98, r * 0.17, 1), { height: 0.2, bevel: 0.05, y: 0.16 })],
  [extrude(halfDisc(r * 0.98, r * 0.17, -1), { height: 0.2, bevel: 0.05, y: 0.16 })]]);
const jewelGeometry = (r) => lathe([[0.13, 0], [r, 0], [r, 0.1], [r * 0.9, 0.17], [r * 0.5, 0.12], [0.2, 0.02], [0.13, 0.02]], { segments: 32 });

export function createMovement() {
  const groups = {}, root = node({ name: 'movement' });
  /** a group that travels up by `lift` mm when the movement is taken apart */
  const group = (id, at, lift, children) => {
    groups[id] = node({ name: id, position: [at[0], 0, at[1]], children });
    groups[id].lift = lift;
    root.children.push(groups[id]);
    return groups[id];
  };
  const solid = (geometry, material, position = [0, 0, 0], rotation = [0, 0, 0]) => node({ geometry, material, position, rotation });
  const arbor = (from, to, r = 0.15) => cylinder(r, to - from, { y: from, bevel: 0.05, segments: 20 });
  const pinion = (leaves, m, y, h) => band(gearOutline(leaves, m, { addendum: 0.9, dedendum: 1.2 }), 0.06, { height: h, y });

  // ---- base
  const disc = Array.from({ length: 120 }, (_, k) => [Math.cos((k / 120) * TAU) * 15, Math.sin((k / 120) * TAU) * 15]);
  const feet = { barrel: [[-12.9, -1.6], [1.7, -12.2]], train: [[12.4, -4.6], [-10.9, 1.9]], escape: [[12.4, 3.5], [2.7, 12.2]], cock: [[-10.6, 9.2]], pallet: [[0.75, 10.2]] };
  const pillars = Object.entries(feet).flatMap(([name, list]) => list.map((p) => [cylinder(name === 'pallet' ? 0.7 : 1.2, name === 'cock' ? 4.6 : name === 'pallet' ? 2.1 : 3, { segments: 28 }), [p[0], 0, p[1]]]));
  const turnX = compose([0, 0, 0], [0, 0, -Math.PI / 2]);
  const crown = transformed(merge([[band(gearOutline(30, 0.165, { addendum: 0.7, dedendum: 0.7 }), 0.4, { height: 2.1 })],
    [cylinder(2.15, 0.35, { y: 2.05, bevel: 0.16 })], [cylinder(0.42, 3.4, { y: -3.2, segments: 20 })]]), turnX);
  group('plate', [0, 0], 0, [solid(extrude(disc, { height: 1.2, bevel: 0.22, y: -1.2 }), M.plate), solid(merge(pillars), M.pillar),
    solid(crown, M.polishedGold, [16.9, -0.5, -0.4])]);

  // ---- going train, from the mainspring to the escape wheel
  const m0 = module('barrel', 'centre'), m1 = module('centre', 'third'), m2 = module('third', 'fourth'), m3 = module('fourth', 'escape');
  group('barrel', AT.barrel, 4.5, [solid(merge([[band(gearOutline(80, m0), 5.2, { height: 0.42, y: 0.5 })],
    [cylinder(5.75, 1.3, { y: 0.8, bevel: 0.14, segments: 96 })]]), M.drum), solid(arbor(0.1, 3.1, 0.8), M.steel)]);
  group('fourth', AT.fourth, 6, [solid(gearWheel({ teeth: 70, module: m3, height: 0.2, spokes: 5, rim: 0.1 }), M.gold, [0, 0.7, 0]),
    solid(merge([[arbor(0.1, 4.0)], [pinion(8, m2, 1.3, 0.62)]]), M.steel)]);
  group('third', AT.third, 9, [solid(gearWheel({ teeth: 60, module: m2, height: 0.2, spokes: 5, rim: 0.1 }), M.gold, [0, 1.5, 0]),
    solid(merge([[arbor(0.1, 4.0)], [pinion(8, m1, 2.15, 0.62)]]), M.steel)]);
  group('centre', AT.centre, 12, [solid(gearWheel({ teeth: 64, module: m1, height: 0.24, spokes: 5, rim: 0.1 }), M.gold, [0, 2.35, 0]),
    solid(merge([[arbor(0.1, 4.0, 0.2)], [pinion(10, m0, 0.4, 0.75)]]), M.steel)]);

  const club = [];
  for (let k = 0; k < 15; k++) for (const [r, a] of [[1.48, -9.5], [1.5, -5], [1.78, -2.6], [2.02, -0.6], [2.12, 1.4], [2.06, 3.4], [1.9, 2.6], [1.68, 3.6], [1.48, 7]]) {
    const t = ((k * 24 + a) * Math.PI) / 180;
    club.push([Math.cos(t) * r, Math.sin(t) * r]);
  }
  group('escape', AT.escape, 9.5, [solid(merge([[band(club, 1.26, { height: 0.18, y: 1.5 })], [cylinder(0.42, 0.18, { y: 1.5 })],
    ...[0, 1, 2, 3].map((k) => [box(1.05, 0.15, 0.17, { y: 1.52 }), [Math.cos(k * TAU / 4) * 0.8, 0, Math.sin(k * TAU / 4) * 0.8], -k * TAU / 4])]), M.steel),
    solid(merge([[arbor(0.1, 4.0, 0.12)], [pinion(7, m3, 0.55, 0.6)]]), M.steel)]);

  // ---- lever: an anchor with two ruby pallets, and a fork that nudges the balance
  const unit = (a, b) => { const l = distance(a, b); return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };
  const e = unit(AT.pallet, AT.escape), n = [-e[1], e[0]], l = unit(AT.pallet, AT.balance), q = [-l[1], l[0]];
  const on = (u, v, a = e, b = n) => [a[0] * u + b[0] * v, a[1] * u + b[1] * v];
  const reach = [[...on(0.52, 1.16), 0.17], [...on(-0.02, 0.62), 0.17], [0, 0, 0.33], [...on(-0.02, -0.62), 0.17], [...on(0.52, -1.16), 0.17]];
  const stones = [1, -1].map((side) => [box(0.62, 0.3, 0.2, { y: 1.44 }), [on(0.72, side * 1.1)[0], 0, on(0.72, side * 1.1)[1]], -Math.atan2(e[1], e[0]) + side * 0.2]);
  group('pallet', AT.pallet, 7, [solid(merge([[extrude(limb(reach), { height: 0.24, bevel: 0.05, y: 1.46 })],
    [extrude(limb([[0, 0, 0.2], [...on(1.7, 0, l, q), 0.13], [...on(3.0, 0, l, q), 0.16]]), { height: 0.24, bevel: 0.05, y: 1.46 })],
    ...[1, -1].map((side) => [extrude(limb([[...on(2.95, 0, l, q), 0.12], [...on(3.42, side * 0.26, l, q), 0.09]]), { height: 0.24, bevel: 0.04, y: 1.46 })]),
    [arbor(0.1, 2.9, 0.12)]]), M.steel), solid(merge(stones), M.ruby)]);

  // ---- balance and hairspring
  const spokes = [0, 1, 2].map((k) => [box(3.6, 0.22, 0.42, { y: 3.42, bevel: 0.05 }), [Math.cos(k * TAU / 3) * 1.8, 0, Math.sin(k * TAU / 3) * 1.8], -k * TAU / 3]);
  const weight = transformed(cylinder(0.27, 0.52, { bevel: 0.07, segments: 18 }), turnX);
  const weights = Array.from({ length: 14 }, (_, k) => { const a = ((k + 0.5) / 14) * TAU; return [weight, [Math.cos(a) * 3.95, 3.53, Math.sin(a) * 3.95], -a]; });
  group('balance', AT.balance, 13.5, [solid(merge([[ring(3.42, 4.0, 0.42, { bevel: 0.08, segments: 96, y: 3.32 })], [cylinder(0.72, 0.3, { y: 3.38, bevel: 0.05 })], ...spokes, ...weights]), M.polishedGold),
    solid(merge([[arbor(0.4, 5.6, 0.13)], [cylinder(0.78, 0.2, { y: 2.5, bevel: 0.04 })]]), M.steel), solid(cylinder(0.13, 1.1, { y: 1.45 }), M.ruby, [0.58, 0, 0])]);
  const coil = solid(spiral({ inner: 0.42, outer: 2.35, turns: 10, width: 0.05, height: 0.2 }), M.blued, [0, 4.0, 0], [0, -Math.atan2(2.6, -6.3), 0]);
  group('hairspring', AT.balance, 16, [coil]);

  // ---- bridges, jewels, screws
  const plank = (points, y, height, bevel = 0.2) => extrude(limb(points), { height, bevel, y });
  group('palletBridge', [0, 0], 11, [solid(plank([[...AT.pallet, 0.72], [0.35, 8.4, 0.62], [...feet.pallet[0], 0.95]], 2.12, 0.42, 0.1), M.bridge)]);
  group('bridges', [0, 0], 19, [
    solid(plank([[...feet.barrel[0], 1.55], [...AT.barrel, 2.75], [...feet.barrel[1], 1.55]], 3, 0.85), M.bridge),
    solid(plank([[...feet.train[0], 1.55], [...AT.third, 1.25], [...AT.centre, 1.7], [-6.0, 1.75, 1.1], [...feet.train[1], 1.5]], 3, 0.85), M.bridge),
    solid(plank([[...feet.escape[0], 1.5], [...AT.fourth, 1.2], [...AT.escape, 1.15], [1.6, 8.9, 1.05], [...feet.escape[1], 1.5]], 3, 0.85), M.bridge)]);
  group('cock', [0, 0], 20, [solid(plank([[...feet.cock[0], 1.75], [-7.4, 8.1, 1.3], [...AT.balance, 1.3]], 4.6, 0.8), M.bridge)]);
  const settings = [['third', 0.62], ['centre', 0.86], ['fourth', 0.6], ['escape', 0.58], ['balance', 0.66]];
  const height = (name) => (name === 'balance' ? 5.4 : 3.85);
  group('jewels', [0, 0], 23, [
    solid(merge(settings.map(([name, r]) => [ring(r, r + 0.2, 0.14, { bevel: 0.04 }), [AT[name][0], height(name), AT[name][1]]])), M.polishedGold),
    solid(merge([...settings.map(([name, r]) => [jewelGeometry(r), [AT[name][0], height(name), AT[name][1]]]), [jewelGeometry(0.4), [AT.pallet[0], 2.54, AT.pallet[1]]]]), M.ruby)]);
  const spots = [...feet.barrel, ...feet.train, ...feet.escape].map((p, k) => [p, 3.85, 0.86, k]).concat([[feet.cock[0], 5.4, 0.95, 7], [feet.pallet[0], 2.54, 0.5, 9]]);
  group('screws', [0, 0], 27, [solid(merge(spots.map(([p, y, r, k]) => [screwGeometry(r), [p[0], y, p[1]], k * 2.4])), M.blued)]);
  group('ratchet', AT.barrel, 23.5, [solid(band(gearOutline(46, 0.094), 0.6, { height: 0.34, y: 3.9 }), M.snailed),
    solid(merge([[cylinder(0.92, 0.12, { y: 4.22 })], [screwGeometry(0.9), [0, 4.34, 0], 0.7]]), M.blued)]);

  const model = {
    view: {
      root,
      accent: '#ffd9a0',
      exposure: 1.18,
      occlusion: 0.62,
      shadowArea: { centre: [0, 0, 0], radius: 22 },
      sun: { direction: [-0.45, 0.8, 0.42], color: [4.2, 4.0, 3.7], spread: 0.06, strength: 0.85 },
      ground: { y: -5.2, color: '#23303a', radius: 40 },
      environment: { sky: '#59636c', horizon: '#cdd2d7', ground: '#8b8d8f', level: 0.8,
        boxes: [{ direction: [-0.55, 0.62, 0.45], size: [0.7, 0.26], intensity: 5.6 },
          { direction: [0.8, 0.5, -0.15], size: [0.14, 0.9], intensity: 4.4, color: '#eef5ff' },
          { direction: [0.1, 0.55, -0.82], size: [0.9, 0.2], intensity: 4.6, color: '#fff6e8' }] }
    },
    // anchor: where a label points; centre: what the camera looks at
    parts: [
      { id: 'barrel', nodes: [groups.barrel, groups.ratchet], anchor: [-11.6, 0.7, -5], centre: [AT.barrel[0], 1.4, AT.barrel[1]] },
      { id: 'centre', nodes: [groups.centre], anchor: [4.6, 2.5, 0], centre: [0, 2.4, 0] },
      { id: 'third', nodes: [groups.third], anchor: [8.5, 1.6, AT.third[1]], centre: [AT.third[0], 1.6, AT.third[1]] },
      { id: 'fourth', nodes: [groups.fourth], anchor: [8.0, 0.8, AT.fourth[1]], centre: [AT.fourth[0], 0.8, AT.fourth[1]] },
      { id: 'escape', nodes: [groups.escape], anchor: [4.0, 1.6, AT.escape[1]], centre: [AT.escape[0], 1.6, AT.escape[1]] },
      { id: 'pallet', nodes: [groups.pallet], anchor: [1.2, 1.6, AT.pallet[1]], centre: [-1.6, 1.6, AT.pallet[1]] },
      { id: 'balance', nodes: [groups.balance, groups.hairspring], anchor: [-8.4, 3.5, AT.balance[1]], centre: [AT.balance[0], 4, AT.balance[1]] },
      { id: 'bridges', nodes: [groups.bridges, groups.cock, groups.palletBridge], anchor: [13.7, 3.4, 3.5], centre: [0, 3.4, 0] },
      { id: 'jewels', nodes: [groups.jewels], anchor: [5.5, 4, -1.8], centre: [0, 4, 1.5] },
      { id: 'screws', nodes: [groups.screws], anchor: [13.4, 4, -4.6], centre: [0, 4, 0] },
      { id: 'plate', nodes: [groups.plate], anchor: [13.6, 0, 6.4], centre: [0, 0, 0] }
    ],
    anchor(part, open, centred = false) {
      const [x, y, z] = centred ? part.centre : part.anchor;
      return [x, y + part.nodes[0].lift * smoothstep(0, 1, open), z];
    },
    /** time in seconds, open from 0 (assembled) to 1 */
    update(time, open = 0) {
      const beat = time * BEATS_PER_SECOND, count = Math.floor(beat), f = beat - count;
      const step = count + smoothstep(0.44, 0.56, f);                      // the wheel only moves as the balance passes the middle
      const lock = Math.atan2(AT.pallet[1] - AT.escape[1], AT.pallet[0] - AT.escape[0]) + Math.PI / 6 - 0.05;
      const escape = lock + (step * TAU) / 30, balance = 4.1 * Math.cos(Math.PI * beat);
      const fourth = mesh(escape, 7, AT.escape, 70, AT.fourth), third = mesh(fourth, 8, AT.fourth, 60, AT.third);
      const centre = mesh(third, 8, AT.third, 64, AT.centre), barrel = mesh(centre, 10, AT.centre, 80, AT.barrel);
      const turn = { escape, fourth, third, centre, barrel, ratchet: 0.2, balance };
      for (const [id, angle] of Object.entries(turn)) groups[id].rotation[1] = -angle;
      const side = count % 2 ? 1 : -1;
      groups.pallet.rotation[1] = 0.12 * side * (1 - 2 * smoothstep(0.44, 0.56, f));
      coil.twist = [balance, 0.42, 2.35];
      const k = smoothstep(0, 1, Math.min(1, Math.max(0, open)));
      for (const g of Object.values(groups)) g.position[1] = g.lift * k;
      model.view.shadowArea.centre[1] = 12 * k;                             // keep the shadow map tight around the object
      model.view.shadowArea.radius = 22 + 10 * k;
      return { centre, third, fourth, escape, barrel };
    }
  };
  model.update(0, 0);
  updateWorld(root);
  return model;
}

