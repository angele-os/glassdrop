# press-button

A button with weight that tells the truth about what it started.

## Goal

Answer three questions without a message: was it pressed, is it working, did it work?

## Result

It leans slightly towards the mouse and sinks when pressed. During the action a ring turns, then becomes a tick or a cross while the label changes and the width follows.

## Use it for

Saving, sending, adding to a basket, any action that takes more than 100 ms.

Avoid it for navigation links, rows of small buttons in a dense table without `action`.

## Technologies

Springs, an inline SVG, CSS transitions.

## Code

Files: `press-button.js`, `press-button.css`, `press-button.d.ts`. Shared modules: `lib/spring.js`, `lib/stage.js`.

```html
<button type="button" data-busy="Sending" data-done="Sent" data-failed="Not sent">
  <span data-gd-label>Send</span>
</button>
```

```js
import { mount } from './press-button.js';

mount(button, { action: () => fetch('/api/message', { method: 'POST', body }).then((r) => {
  if (!r.ok) throw new Error(r.status);      // reject = "failed"
}) });
```

## Architecture

`action` returns a promise: pending is busy, resolved is done, rejected is failed. The states are data attributes, so all the styling is CSS. A hidden status region reads the new label out loud.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `action` | `null` | `async (event) => void`; without it, only the physical feel is added |
| `pull` | `0.16` | how far it leans, as a part of the distance |
| `rest` | `1800` | ms before the normal label comes back (twice as long after a failure) |

## Integration

Style `[data-state="busy|done|failed"]`. Give the reason of a failure near the button: the button only says that it failed.

Copy it into a project with `python3 scripts/add_recipe.py press-button --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Runs only while it moves.

## Limits

The transform of the button belongs to the recipe: put your own on a parent.

## Responsive

The width is animated between two labels: leave room for the longest one.

## Accessibility

While busy it is `aria-disabled` and ignores clicks, but keeps the focus. States differ by icon and word, not by colour alone.

## Reduced motion

No leaning and no width change; the ring turns slowly.

## Without support

Without JavaScript it is a normal button: keep a working `<form>` behind it.
