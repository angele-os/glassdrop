# morph-sheet

The card you press becomes the dialog, then goes back to its place.

## Goal

Keep people oriented: they see where the details come from and where they return.

## Result

The card grows into a sheet in half a second; closing brings it back to its slot in the page.

## Use it for

Product details, project pages, photos, settings of one item.

Avoid it for long documents (use a page), sheets opened from another sheet.

## Technologies

View Transitions inside one document, the native `<dialog>`.

## Code

Files: `morph-sheet.js`, `morph-sheet.css`, `morph-sheet.d.ts`. Shared modules: `lib/stage.js`.

```html
<article data-gd-card>
  <img src="lamp.webp" alt="Plumb">
  <button data-gd-sheet="plumb">Look closer</button>
</article>
<dialog id="plumb" aria-labelledby="t"><h2 id="t">Plumb</h2>
  <button data-gd-close>Close</button></dialog>
```

```js
import { mount } from './morph-sheet.js';

mount(document.body);
document.body.addEventListener('gd:sheet', (e) => { /* e.detail: { id, open } */ });
```

## Architecture

The card and the dialog share one `view-transition-name`, given just before the change and removed after. The dialog brings focus, Escape and an inert page; the recipe only waits for the pictures (250 ms at most) and draws the journey.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `trigger` | `"[data-gd-sheet]"` | its value is the id of the dialog |
| `card` | `"[data-gd-card]"` | what grows; falls back to the trigger |
| `close` | `"[data-gd-close]"` | inside the dialog |
| `name` | `"gd-sheet"` | transition name; change it in the CSS too |

## Integration

To fill one dialog with the content of several cards, listen to the click in the capture phase: the text is then in place before the sheet is photographed for the transition. `--gd-sheet-radius` rounds the shape during the journey.

Copy it into a project with `python3 scripts/add_recipe.py morph-sheet --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Two pictures animated by the compositor. Nothing at rest.

## Limits

During the journey the page is a picture: a video inside looks frozen for half a second.

## Responsive

On phones let the dialog fill the screen.

## Accessibility

Native modal dialog: the focus is kept inside, Escape and a click outside close it, and the focus returns to the button.

## Reduced motion

The dialog opens and closes at once.

## Without support

Browsers without View Transitions get a normal dialog.
