import { test } from 'node:test';
import assert from 'node:assert/strict';
import { track } from '../../skills/glassdrop/recipes/scene-story/scene-story.js';
import { createMovement, mesh, TRAIN, BEATS_PER_SECOND } from '../../skills/glassdrop/scenes/watch-movement.js';
import { sunAt, skyAt, blend, createPavilion } from '../../skills/glassdrop/scenes/pavilion.js';
import { createLamp, LAMPS } from '../../skills/glassdrop/scenes/lamps.js';

const near = (a, b, e = 1e-3) => assert.ok(Math.abs(a - b) < e, `${a} is not close to ${b}`);
const TAU = Math.PI * 2;

test('scene-story: numbers, lists and objects are interpolated, and rest on their keys', () => {
  const keys = [{ a: 0, b: [0, 10], c: { d: 1 } }, { a: 10, b: [10, 20], c: { d: 3 } }, { a: 20, b: [0, 0], c: { d: 5 } }];
  assert.deepEqual(track(keys, 0), keys[0]);
  assert.deepEqual(track(keys, 1), keys[1]);
  assert.deepEqual(track(keys, 9), keys[2]);
  assert.deepEqual(track(keys, -1), keys[0]);
  near(track(keys, 0.5).a, 5);
  assert.deepEqual(track(keys, 0.5).b, [5, 15]);
});

test('watch: the train has the ratios of a real one, and the teeth mesh at every instant', () => {
  const m = createMovement(), a = m.update(0), b = m.update(60), turns = (id) => Math.abs(b[id] - a[id]) / TAU;
  near(turns('fourth'), 1);
  near(turns('centre'), 1 / 60, 1e-4);
  near(turns('escape'), 10);
  near(turns('barrel') * 60 * 8, 1);
  assert.equal(BEATS_PER_SECOND * 3600, 18000);
  assert.equal(TRAIN.fourth[0] / TRAIN.fourth[1], 10);
  // turning one gear by one tooth turns its neighbour by exactly one tooth
  const [p, q] = [[0, 0], [5, 1]], first = mesh(0, 12, p, 30, q), next = mesh(TAU / 12, 12, p, 30, q);
  near(first - next, TAU / 30, 1e-9);
});

test('house: the sun is where it should be', () => {
  const noon = sunAt(13.7), morning = sunAt(8), evening = sunAt(19), winter = sunAt(13.7, { day: 355 });
  near(noon.elevation, 90 - 43.3 + 23.44, 0.1);
  near(winter.elevation, 90 - 43.3 - 23.44, 0.2);
  assert.ok(noon.direction[2] > 0, 'south at noon');
  assert.ok(morning.direction[0] > 0 && evening.direction[0] < 0, 'east, then west');
  assert.ok(sunAt(2).elevation < 0);
  assert.equal(blend('#000000', '#ffffff', 0.5), '#808080');
  assert.ok(skyAt(-30).sun.every((v) => v === 0));
  const camera = createPavilion().update({ hour: 12, open: 0, yaw: 0, pitch: 0.2, distance: 30, target: [0, 0, 0] }, 0.5);
  assert.ok(camera.distance > 30, 'steps back on a narrow screen');
});

test('lamps: five models, darker room when lit', () => {
  assert.equal(LAMPS.length, 5);
  for (const id of LAMPS) {
    const lamp = createLamp(id), day = lamp.view.environment.level;
    lamp.setLight(1);
    assert.ok(lamp.view.environment.level < day / 3, id);
  }
});
