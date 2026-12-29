// Five lamps for a product page, turned on a virtual lathe. Each one can be lit: the glass glows, the room
// goes darker and the metal picks up the warm light. The same models give the still pictures and the 3D view.
import { node } from '../lib/studio.js';
import { mix } from '../lib/math.js';
import { lathe, cylinder, ring, sphere, box, merge } from '../lib/geometry.js';

const profile = (steps, f) => Array.from({ length: steps + 1 }, (_, k) => f(k / steps));
const solid = (geometry, material, props) => node({ geometry, material, ...props });

const metal = { brass: { color: '#e7bd74', metal: 1, rough: 0.24 }, dark: { color: '#2b2c30', metal: 0.4, rough: 0.42 } };
const opal = () => ({ color: '#f4eee3', rough: 0.2, emissive: [0, 0, 0] });

// every maker returns { children, glows: [[material, colour at full light]], and how to photograph it }
const MAKERS = {
  plumb() {
    const glass = opal();
    const drop = lathe(profile(60, (u) => [1.5 * Math.sin(Math.PI * u) ** 0.62 * (1 - u) ** 0.66 + 0.001, 0.4 + 2.75 * u]), { segments: 96 });
    return { height: 1.75, distance: 13.4, glows: [[glass, [3.3, 1.75, 0.72]]], floating: true, children: [solid(drop, glass),
      solid(merge([[cylinder(0.11, 0.42, { y: 2.98, bevel: 0.03 })], [cylinder(0.018, 3.6, { y: 3.4, segments: 10 })]]), metal.brass)] };
  },
  moraine() {
    const glass = opal(), stone = { color: '#8f918c', rough: 0.92 };
    return { height: 1.55, distance: 13, glows: [[glass, [3.3, 1.75, 0.72]]], children: [solid(cylinder(1.02, 0.62, { bevel: 0.1, segments: 96 }), stone),
      solid(ring(0.42, 0.52, 0.12, { y: 0.62, bevel: 0.03 }), metal.brass, { position: [0.2, 0, 0] }), solid(sphere(1.2, { segments: 96 }), glass, { position: [0.2, 1.86, 0] }),
      solid(sphere(0.3, { squash: 0.62, segments: 40 }), { color: '#3c3e3f', rough: 0.55 }, { position: [-0.72, 0.8, 0.42] })] };
  },
  crane() {
    const paint = { color: '#d4472c', rough: 0.36 }, glass = opal(), lean = 0.34, a = [-0.3 - Math.sin(lean) * 2.5, 0.2 + Math.cos(lean) * 2.5];
    const head = [a[0] + Math.cos(0.24) * 2.5, a[1] + Math.sin(0.24) * 2.5];
    const cone = lathe([[0.9, -0.62], [0.36, 0.3], [0.24, 0.42], [0, 0.44]], { segments: 72 });
    return { height: 1.7, across: 0.42, distance: 15.4, glows: [[glass, [3, 1.95, 1]]], children: [solid(cylinder(0.84, 0.2, { bevel: 0.05, segments: 80 }), paint),
      solid(cylinder(0.045, 2.5, { segments: 16 }), metal.brass, { position: [-0.3, 0.2, 0], rotation: [0, 0, lean] }),
      solid(cylinder(0.045, 2.5, { segments: 16 }), metal.brass, { position: [a[0], a[1], 0], rotation: [0, 0, 0.24 - Math.PI / 2] }),
      solid(sphere(0.12), metal.brass, { position: [a[0], a[1], 0] }),
      node({ position: [head[0], head[1] - 0.36, 0], rotation: [0, 0, 0.12], children: [solid(cone, paint, { castShadow: false }), solid(sphere(0.4, { segments: 48 }), glass, { position: [0, -0.4, 0], castShadow: false })] })] };
  },
  reed() {
    const linen = { color: '#e9dfcc', rough: 0.95, emissive: [0, 0, 0] };
    const shade = lathe([[1.02, 4.1], [0.62, 5.3], [0.6, 5.3], [1.0, 4.1]], { segments: 96 });
    return { height: 2.72, distance: 19.5, glows: [[linen, [1.7, 0.86, 0.33]]], children: [solid(cylinder(1.0, 0.16, { bevel: 0.04, segments: 96 }), { color: '#ece9e4', rough: 0.22 }),
      solid(merge([[cylinder(0.04, 5.0, { y: 0.16, segments: 16 })], [cylinder(0.12, 0.12, { y: 0.16, bevel: 0.03 })]]), metal.brass), solid(shade, linen, { castShadow: false }),
      solid(ring(1.0, 1.035, 0.05, { y: 4.08 }), metal.brass, { castShadow: false }), solid(ring(0.6, 0.635, 0.05, { y: 5.28 }), metal.brass, { castShadow: false })] };
  },
  hoop() {
    const glass = opal(), tube = lathe(profile(40, (u) => [1.5 + Math.cos(u * Math.PI * 2) * 0.17, Math.sin(u * Math.PI * 2) * 0.17]).slice(0, -1), { segments: 128, closed: true });
    return { height: 1.78, distance: 13.4, glows: [[glass, [3.3, 1.8, 0.78]]], children: [solid(tube, glass, { position: [0, 1.86, 0], rotation: [Math.PI / 2, 0, 0] }),
      solid(box(1.5, 0.24, 0.72, { radius: 0.34, bevel: 0.05 }), metal.dark), solid(merge([[cylinder(0.05, 0.2, { y: 0.2 }), [-0.32, 0, 0]], [cylinder(0.05, 0.2, { y: 0.2 }), [0.32, 0, 0]]]), metal.brass)] };
  }
};
export const LAMPS = Object.keys(MAKERS);

export function createLamp(id) {
  const lamp = MAKERS[id](), root = node({ children: lamp.children });
  const view = {
    root, exposure: 1.25, occlusion: 0.5, accent: '#ffcf8a',
    shadowArea: { centre: [0, 2.2, 0], radius: 5.2 },
    ground: lamp.floating ? null : { y: 0, color: '#1b1416', radius: 6.5, strength: 0.5 },
    sun: {}, environment: {}
  };
  const model = {
    view, parts: [], id, target: [lamp.across || 0, lamp.height, 0], distance: lamp.distance,
    /** 0 = daylight, 1 = lit in a dark room */
    setLight(k) {
      for (const [material, colour] of lamp.glows) material.emissive = colour.map((v) => v * k);
      view.sun = { direction: [mix(-0.5, 0.05, k), mix(0.72, 1, k), mix(0.6, 0.16, k)], spread: mix(0.09, 0.2, k), strength: 0.9,
        color: [mix(3.1, 2.3, k), mix(3.0, 1.25, k), mix(2.85, 0.5, k)] };
      view.environment = { sky: '#8d959c', horizon: '#dfe1e2', ground: '#8a8480', level: mix(0.8, 0.13, k),
        boxes: [{ direction: [-0.75, 0.35, 0.6], size: [0.34, 0.85], intensity: mix(3.4, 0.35, k) }, { direction: [0.92, 0.3, -0.1], size: [0.12, 0.9], intensity: mix(2.6, 0.5, k) },
          { direction: [0.1, 0.9, -0.3], size: [0.6, 0.4], intensity: mix(1.6, 0.15, k) }] };
    }
  };
  model.setLight(0);
  return model;
}
