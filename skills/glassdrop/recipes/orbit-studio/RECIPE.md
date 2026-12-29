# orbit-studio

A 3D object to turn, open and explain part by part.

## Goal

Answer "what is inside?" and "what does it look like from behind?" better than photographs can.

## Result

A product photograph that you can rotate: soft shadows, studio reflections, brushed and polished metals. A slider takes it apart, parts light up under the mouse, and choosing one brings the camera closer while labels follow.

## Use it for

Mechanics, electronics, furniture, packaging, instruments, anything with an inside.

Avoid it for decoration. If turning it teaches nothing, use a still picture.

## Technologies

WebGL2, `lib/studio.js` (renderer) and `lib/geometry.js` (shapes from numbers). No library, no model file.

## Code

Files: `orbit-studio.js`, `orbit-studio.css`, `orbit-studio.d.ts`. Shared modules: `lib/stage.js`, `lib/spring.js`, `lib/gl.js`, `lib/studio.js`, `lib/math.js`.

```html
<div id="view">
  <img src="still.webp" alt="The movement seen from above">
  <span data-gd-part="balance"><i>Balance</i></span>
</div>
```

```js
import { mount } from './orbit-studio.js';

import { createMovement } from '../../scenes/watch-movement.js';
const view = mount(document.querySelector('#view'), {
  model: createMovement(), label: 'Watch movement in 3D',
  distance: 76, open: { distance: 132, target: [0, 13, 0] }
});
view.explode(1);          // 0 = closed
view.focus('escape');     // a part, or null
```

## Architecture

A model is plain data: `view` (a tree of nodes with geometry, material, position, light and environment), `parts` (which nodes, where the label points) and `update(time, open)`. The renderer draws two shadow maps, then solids, then glass. Picking tests triangles on the processor, so it needs no extra pass. See `scenes/` for three complete models and [3d.md](../../references/3d.md) to build yours.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `model` | `required` | `{ view, parts, anchor(), update() }` |
| `label` | `"3D view"` | name announced to screen readers |
| `yaw` | `-0.5` | radians |
| `pitch` | `0.72` | radians |
| `pitchRange` | `[0.12, 1.45]` | keeps the camera above the table |
| `distance` | `60` | in the units of the model |
| `target` | `[0, 0, 0]` | what the camera looks at |
| `fov` | `0.42` | radians; small = long lens, less distortion |
| `shift` | `[0, 0]` | moves the object aside to leave room for text, wide screens only |
| `open` | `null` | `{ distance, target, pitch }` once taken apart |
| `idle` | `0` | radians per second when nobody touches it |
| `zoom` | `0.62` | distance factor when a part is selected |
| `hover` | `true` | lights up parts under the mouse |

## Integration

Events: `gd:select` and `gd:hover` with `detail.id`. Connect them to a list of buttons: that list is the accessible version of the picture. Load the recipe with a dynamic `import()` when the view opens on demand.

Copy it into a project with `python3 scripts/add_recipe.py orbit-studio --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Draws only when something moves; a model with `update()` runs continuously while visible. On slow devices the resolution goes down first. Comfortable up to about 200,000 triangles.

## Limits

No textures, no imported files, no skeletons. For a glTF model or post-processing use Three.js. One WebGL context per view: destroy it when it closes.

## Responsive

The camera steps back on tall, narrow screens. `touch-action: pan-y` lets a finger scroll the page vertically and turn the object horizontally.

## Accessibility

The canvas has the focus and answers to the arrow keys, `+`, `-`, `Escape` and `Home`. Always give the same information in HTML next to it.

## Reduced motion

No inertia, no idle rotation; the parts move at once and the mechanism stops.

## Without support

`supported` is false and the methods do nothing: put a still picture in the host. It is hidden by your CSS once the class `gd-orbit` is present.
