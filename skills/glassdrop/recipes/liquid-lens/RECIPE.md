# liquid-lens

A drop of glass that magnifies, bends and splits the colours of the text under it.

## Goal

Make one headline or picture memorable by letting people look through something, without replacing the text by an image.

## Result

A thick drop follows the pointer. Letters swell in its middle, bend hard at its rim with a thin coloured fringe, and light gathers on the side opposite the lamp. When it moves fast it stretches and leaves small drops that catch up and merge.

## Use it for

A headline, a wordmark, a product about optics, water, cosmetics or clarity, a light or a dark page.

Avoid it for body text, more than one per page, pages where the eye has to stay on a form or on data.

## Technologies

WebGL2 (one fragment shader, signed distance fields), a 2D canvas for the copy of the text, springs.

## Code

Files: `liquid-lens.js`, `liquid-lens.css`, `liquid-lens.d.ts`. Shared modules: `lib/stage.js`, `lib/spring.js`, `lib/gl.js`, `lib/text.js`.

```html
<section id="hero">
  <h1 id="title">Clear water</h1>
</section>
```

```js
import { mount } from './liquid-lens.js';

const lens = mount(document.querySelector('#hero'), { target: '#title' });
lens.set({ magnification: 1.6 });   // change it live
lens.moveTo(320, 180);              // px inside the host
```

## Architecture

The DOM text stays in place, readable and selectable. Each letter is measured with a `Range` and drawn at the same place on a hidden canvas ("the twin"), which becomes a texture. The shader merges the main drop and its satellites with a smooth union, uses the gradient of the distance as surface normal, then samples the twin once per colour channel. The visible canvas only paints the drop and its shadow, and lets clicks through.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `target` | `the host` | element (or selector inside the host) whose text is refracted |
| `radius` | `0` | px; 0 computes it from the height of the text |
| `magnification` | `1.24` | zoom in the middle |
| `bend` | `0.62` | how hard the rim bends light |
| `dispersion` | `0.09` | colour split at the rim |
| `satellites` | `3` | small trailing drops, 0 to 3 |
| `drift` | `true` | wander when nobody points |
| `rest` | `[0.68, 0.52]` | resting place inside the target, 0 to 1 |
| `background` | `null` | colour behind the text; found automatically when it is a plain colour |

## Integration

Mark a picture or a block of plain colour with `data-gd-refract` so that the glass sees it too, and any text to ignore with `data-gd-skip`. Call `refresh()` after changing colours or fonts with CSS.

Copy it into a project with `python3 scripts/add_recipe.py liquid-lens --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Only the rectangle around the drops is shaded (scissor test). The twin is redrawn when the size, the fonts or the text change, never per frame. Nothing runs off screen.

## Limits

The glass sees text, marked pictures and plain colours: not gradients, videos or CSS filters. Letters drawn with `background-clip: text` come out in their plain colour. One WebGL context per lens.

## Responsive

The radius follows the height of the text and never exceeds 20% of the width. Works from 320 px.

## Accessibility

The canvas is `aria-hidden` and never takes focus. If the drop is needed to read something, give the host a name and `tabindex="0"`, and let the arrow keys call `moveTo()`.

## Reduced motion

One drop, no satellites, no wandering; it goes straight to the point that is touched.

## Without support

`supported` is false, nothing is added to the page and the text is simply there.
