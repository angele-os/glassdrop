# spring-carousel

A native scroller that gains weight under the mouse.

## Goal

Let people compare a few items side by side without fighting the interface.

## Result

Cards slide with some inertia, neighbours step back a little, and a click during the movement carries the speed along instead of starting again.

## Use it for

Products, projects, testimonials, photos: three to fifteen items of the same kind.

Avoid it for a hero that rotates by itself, content that has to be compared all at once (use a grid).

## Technologies

`overflow` and scroll-snap, springs for the mouse and the buttons.

## Code

Files: `spring-carousel.js`, `spring-carousel.css`, `spring-carousel.d.ts`. Shared modules: `lib/stage.js`, `lib/spring.js`.

```html
<section id="shelf" class="gd-carousel" role="region" aria-roledescription="carousel" aria-label="Lamps">
  <ul class="gd-carousel__track" data-gd-track role="list">
    <li><article>...</article></li>
  </ul>
  <button data-gd-prev aria-label="Previous">...</button>
  <button data-gd-next aria-label="Next">...</button>
</section>
```

```js
import { mount } from './spring-carousel.js';

const shelf = mount(document.querySelector('#shelf'));
shelf.goTo(2);
```

## Architecture

The track is a real scroller, so touch, trackpad, keyboard and screen readers work without any code. Only the mouse drag and the buttons drive `scrollLeft` with a spring; scroll-snap is suspended meanwhile. Each slide receives its distance to the centre in CSS.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `track` | `"[data-gd-track]"` | the scroller; its children are the slides |
| `prev` | `"[data-gd-prev]"` | optional button |
| `next` | `"[data-gd-next]"` | optional button |
| `stiffness` | `95` | spring |
| `damping` | `18.5` | spring |
| `slideLabel` | `"{n} of {total}"` | name of each slide when slides are not `<li>`: a real list already announces positions |

## Integration

Write the two classes in the HTML, as above: the row has its final shape before the script arrives. CSS variables: `--gd-slide` (width), `--gd-gap`, and on each slide `--gd-d` (signed distance to the centre) and `--gd-a` (0 to 1) to style neighbours. The slide needs one child: that child is scaled. Event `gd:slide`.

Copy it into a project with `python3 scripts/add_recipe.py spring-carousel --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Runs during a movement only.

## Limits

No endless loop, on purpose: people lose track of where the list starts.

## Responsive

Set `--gd-slide` with `min()`, for example `min(23rem, 78vw)`, so that the next card always shows a little.

## Accessibility

A real list announces its length and positions; other elements become named groups. End buttons are `aria-disabled`, not removed, so the focus stays in place. There is no autoplay.

## Reduced motion

Buttons jump to the next slide; neighbours are not scaled.

## Without support

Without JavaScript the classes in the HTML are enough: a horizontal list that scrolls and snaps. The two buttons stay hidden, since they would do nothing.
