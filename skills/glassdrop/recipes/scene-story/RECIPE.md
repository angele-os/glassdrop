# scene-story

A 3D scene directed by blocks of text.

## Goal

Make a place or an object understandable by moving the camera, the light and the time for the reader.

## Result

The camera travels from one point of view to the next as the reader scrolls. The sun turns, the roof lifts off, the lamps come on.

## Use it for

Architecture, industry, travel, science, how something is built.

Avoid it for a simple before and after (two pictures do it better).

## Technologies

`scroll-stage` for the scroll, `lib/studio.js` for the picture.

## Code

Files: `scene-story.js`, `scene-story.css`, `scene-story.d.ts`. Shared modules: `lib/stage.js`, `lib/gl.js`, `lib/studio.js`, `lib/math.js`, `recipes/scroll-stage/scroll-stage.js`.

```html
<section class="gd-scroll" id="story">
  <div class="gd-scroll__pin" data-gd-pin><img src="still.webp" alt="..."></div>
  <div class="gd-scroll__steps">
    <article data-gd-step>...</article>
  </div>
</section>
```

```js
import { mount } from './scene-story.js';

import { createPavilion } from '../../scenes/pavilion.js';
mount(document.querySelector('#story'), {
  model: createPavilion(),
  keys: [                                // one per step, same fields everywhere
    { hour: 7, open: 0, yaw: 0.9, pitch: 0.2, distance: 38, target: [0, 1, 0] },
    { hour: 22, open: 0, yaw: -0.2, pitch: 0.1, distance: 30, target: [0, 1, 2] }
  ],
  onState({ hour }) { clock.textContent = Math.floor(hour) + ':00'; }
});
```

## Architecture

`track(keys, t)` interpolates numbers, lists and nested objects between two keys, with a short rest on each. The model receives the state and returns the camera, so it decides what a state means. `track` is exported and tested.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `model` | `required` | `{ view, update(state, aspect, time) => camera, animated? }` |
| `keys` | `[]` | one state per step |
| `pin` | `"[data-gd-pin]"` | where the canvas goes |
| `smoothing` | `7` | see scroll-stage |
| `onState` | `null` | `(state, progress) => void`, to keep the page in step: colours, a clock, a diagram |

## Integration

Load `scroll-stage.css` as well. Give angles without jumps (from -0.2 to 0.3, not to 6.5): the interpolation takes the direct way.

Copy it into a project with `python3 scripts/add_recipe.py scene-story --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Drawn only while the state changes, or continuously if the model says `animated`. The resolution adapts to slow devices.

## Limits

Same as `orbit-studio`. The reader is a passenger here: if they should look around freely, use `orbit-studio`.

## Responsive

The model receives the aspect ratio. Step back and move the subject up on narrow screens, as `scenes/pavilion.js` does.

## Accessibility

The canvas is `aria-hidden`: everything it shows has to be said by the steps.

## Reduced motion

One still picture per step.

## Without support

`supported` is false and the still picture stays behind the text.
