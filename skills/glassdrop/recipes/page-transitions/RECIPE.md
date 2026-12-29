# page-transitions

The thumbnail you click opens into the next page.

## Goal

Make a multi-page site feel like one place, without turning it into an application.

## Result

The picture of the link grows into the opening of the next page, and returns to its place with the Back button.

## Use it for

Portfolios, shops, magazines, documentation built as real pages.

Avoid it for single-page applications (use `document.startViewTransition` in the router).

## Technologies

View Transitions between documents, the Navigation API for the direction.

## Code

Files: `page-transitions.js`, `page-transitions.css`, `page-transitions.d.ts`. It needs no shared module.

```html
<!-- on both pages, in <head> -->
<link rel="stylesheet" href="page-transitions.css">
<script type="module" blocking="render" src="transitions.js"></script>
<!-- list page -->
<a href="lamp.html" data-gd-share><img data-gd-share-target src="..." alt="..."></a>
<!-- detail page -->
<main data-gd-hero>...</main>
```

```js
// transitions.js
import { mount } from './page-transitions.js';

mount();
```

## Architecture

Both pages opt in with one CSS rule. When leaving and when arriving, the recipe finds the link that leads to the other page (or the opening of the page) and names it for the time of the transition. The links stay ordinary links.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `link` | `"a[data-gd-share]"` | links that take part |
| `hero` | `"[data-gd-hero]"` | opening of a page |
| `name` | `"gd-hero"` | transition name; change it in the CSS too |

## Integration

Same origin only. `blocking="render"` avoids a flash on arrival; the script is a few hundred bytes. In Astro, prefer its own client router; in Next, Nuxt and SvelteKit, use the one of the framework.

Copy it into a project with `python3 scripts/add_recipe.py page-transitions --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

The browser animates two pictures. Very large openings cost memory: name the picture, not the whole page.

## Limits

Support is not universal: Chrome, Edge and Safari today. The transition is skipped if the next page takes too long to come.

## Responsive

Nothing to do: the browser measures both ends.

## Accessibility

Navigation, history and focus are untouched.

## Reduced motion

The transition lasts an instant.

## Without support

Other browsers change page normally.
