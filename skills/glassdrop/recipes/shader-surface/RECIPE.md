# shader-surface

Living backgrounds painted by a function: water, ink, aurora.

## Goal

Give a place a mood with real texture instead of a gradient or a heavy video.

## Result

`caustics`: the bright net on the floor of a pool. `ink`: pigment folding slowly in water. `aurora`: curtains of light above a horizon. The pointer disturbs them slightly.

## Use it for

A full-width opening, a section break, a product linked to water, light, night, perfume or sound.

Avoid it for behind small text, several at once.

## Technologies

WebGL2, one full-screen triangle, value noise and fractal noise in GLSL.

## Code

Files: `shader-surface.js`, `shader-surface.css`, `shader-surface.d.ts`. Shared modules: `lib/stage.js`, `lib/gl.js`.

```html
<section id="pool">
  <h1>Nine metres down</h1>
</section>
```

```js
import { mount } from './shader-surface.js';

const pool = mount(document.querySelector('#pool'), {
  preset: 'caustics',
  colors: ['#04131f', '#0a3a4a', '#8fe9ff']   // dark, middle, light
});
pool.setPreset('aurora');
```

## Architecture

A preset is the body of a fragment shader, exported in `PRESETS` as readable text. The recipe adds the noise functions and the uniforms `uTime`, `uResolution`, `uPointer`, `uColor0` to `uColor2`. To write your own surface, add an entry to `PRESETS` in your copy: see [shaders.md](../../references/shaders.md).

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `preset` | `"caustics"` | `caustics`, `ink` or `aurora` |
| `colors` | `null` | three colours, dark to light; each preset has its own |
| `speed` | `1` | 0 freezes it |
| `resolution` | `0.6` | part of the screen resolution; raise it for fine details |
| `pointer` | `true` | reacts to the mouse |

## Integration

The canvas goes behind the content of the host (`z-index: -1` inside an isolated stacking context). Check the contrast of the text against the brightest state, or put it beside the picture.

Copy it into a project with `python3 scripts/add_recipe.py shader-surface --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

The cost is the number of pixels: `resolution` is the lever (0.6 means 36% of the pixels). The pixel ratio is capped at 1.5. Off screen it stops.

## Limits

The strength of these pictures depends on their colours: choose them for the subject. Banding can appear on very dark, very slow gradients.

## Responsive

Patterns keep their scale relative to the height.

## Accessibility

Decorative (`aria-hidden`). Movement is slow and has no flashes.

## Reduced motion

One still frame.

## Without support

Without WebGL2 the host gets the class `gd-surface--flat`: a gradient, to be replaced by your colours.
