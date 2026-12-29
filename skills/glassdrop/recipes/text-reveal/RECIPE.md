# text-reveal

A sentence lit word by word while reading, or words that rise into place.

## Goal

Slow the reader down on the one sentence that matters.

## Result

In `light` mode, words go from faint to full colour as they reach the middle of the screen, letter after letter. In `rise` mode, words slide up from behind a mask, once.

## Use it for

`light`: a manifesto, a mission, the one idea of a page. `rise`: a title that arrives.

Avoid it for every heading of a page. Used everywhere, it only delays reading.

## Technologies

CSS gradients clipped to text, CSS transitions, IntersectionObserver.

## Code

Files: `text-reveal.js`, `text-reveal.css`, `text-reveal.d.ts`. Shared modules: `lib/stage.js`, `lib/text.js`.

```html
<h2 id="title">Turn the words up</h2>
<p id="idea">Type is the cheapest special effect on the web.</p>
```

```js
import { mount } from './text-reveal.js';

mount(document.querySelector('#idea'), { mode: 'light' });
mount(document.querySelector('#title'), { mode: 'rise', stagger: 55 });
```

## Architecture

The text is split into words. `light` maps the position of the block in the window to a number of letters read, and each word receives its share as a CSS custom property. `rise` only toggles a class and lets CSS do the rest.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `mode` | `"light"` | `light` follows the scroll, `rise` plays once |
| `start` | `0.86` | light: begins when the top of the text reaches this part of the window |
| `end` | `0.38` | light: ends when its bottom reaches this part |
| `stagger` | `55` | rise: ms between two words |

## Integration

The colour is read from the element, so set it in CSS as usual. Inline tags are kept.

Copy it into a project with `python3 scripts/add_recipe.py text-reveal --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

One custom property per word while scrolling, nothing otherwise.

## Limits

`light` replaces the text colour by a gradient: do not combine it with another `background-clip: text`.

## Responsive

Works with any line breaks, since words are never fixed in place.

## Accessibility

Unread words stay visible (24% of the colour is mixed in). Do not lower it: people scan ahead. Forced-colours mode gets plain text.

## Reduced motion

The sentence is shown at once, fully coloured.

## Without support

Without JavaScript the text is there, in its normal colour.
