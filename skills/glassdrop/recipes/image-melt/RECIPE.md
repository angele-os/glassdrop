# image-melt

One picture turns into another as if the surface were liquid.

## Goal

Compare two states of the same view, or move through a few pictures with a gesture.

## Result

A wave starts where the reader touches, bends the pixels and splits their colours on its way, and leaves the next picture behind it. The mouse draws small ripples at rest.

## Use it for

Before and after, day and night, seasons, colours of a product, a small gallery.

Avoid it for pictures that must be compared in detail side by side, more than about six pictures.

## Technologies

WebGL2, texture coordinates displaced by a noise, a spring.

## Code

Files: `image-melt.js`, `image-melt.css`, `image-melt.d.ts`. Shared modules: `lib/stage.js`, `lib/spring.js`, `lib/gl.js`.

```html
<div id="view">
  <img src="day.webp" alt="The house by day">
  <img src="night.webp" alt="The same house at night">
</div>
<button id="turn">See it at night</button>
```

```js
import { mount } from './image-melt.js';

const view = mount(document.querySelector('#view'));
turn.addEventListener('click', () => view.next());
view.to(0, [0.2, 0.8]);     // where the wave starts, 0 to 1
```

## Architecture

The pictures stay in the page and are what is shown at rest, at full quality; the canvas appears only while something moves. The wave is a front that grows from a point, roughened by a noise. The displacement is `m * (1 - m)`: zero where a picture is at rest, so nothing jumps at the end. Both pictures are cropped in the shader like `object-fit: cover`.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `pictures` | `"img"` | selector, in order |
| `amount` | `0.16` | how far pixels are pushed |
| `split` | `0.12` | colour split inside the wave |
| `stiffness` | `9` | speed of the wave |
| `damping` | `5.4` |  |
| `ripple` | `true` | small waves around the mouse |

## Integration

Give the host a size or an `aspect-ratio`. Pass the position of the click to `next()` so that the wave starts under the finger. Event `gd:picture` with `detail.index`.

Copy it into a project with `python3 scripts/add_recipe.py image-melt --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Textures are uploaded on the first use, with mipmaps. Nothing runs at rest. Keep pictures under 2,000 px.

## Limits

Pictures from another origin need CORS headers, or they cannot become textures: they are then swapped without the wave.

## Responsive

Pictures are cropped to the frame: choose a composition that accepts it.

## Accessibility

Real `<img>` with their own `alt`. Hidden pictures stay in the reading order, so write texts that make sense one after the other. Offer a button: clicking on a picture is not discoverable.

## Reduced motion

The picture changes at once, without wave or ripples.

## Without support

`supported` is false and the picture changes at once.
