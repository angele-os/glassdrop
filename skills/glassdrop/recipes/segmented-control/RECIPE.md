# segmented-control

Radio buttons with a thumb that stretches from one choice to the next.

## Goal

Switch between two to five views while seeing the others.

## Result

The front edge of the thumb leaves first and the back edge catches up, like a drop being pulled.

## Use it for

Periods, units, categories, themes.

Avoid it for more than five choices, long labels, on/off settings (use a switch).

## Technologies

Native radio inputs, two springs.

## Code

Files: `segmented-control.js`, `segmented-control.css`, `segmented-control.d.ts`. Shared modules: `lib/spring.js`, `lib/stage.js`.

```html
<fieldset><legend>Period</legend>
  <div class="gd-segments" id="period">
    <label><input type="radio" name="p" value="day" checked><span>Day</span></label>
    <label><input type="radio" name="p" value="week"><span>Week</span></label>
  </div>
</fieldset>
```

```js
import { mount } from './segmented-control.js';

const host = document.querySelector('#period'), period = mount(host);
host.addEventListener('gd:choice', (e) => show(e.detail.value));
period.set('week');
```

## Architecture

The recipe adds one element behind the labels and moves its left and right edges with two springs of different stiffness. Values, keyboard and form submission are the ones of the browser.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `fast` | `[420, 34]` | [stiffness, damping] of the leading edge |
| `slow` | `[210, 25]` | of the trailing edge |

## Integration

`--gd-thumb` is the colour of the thumb. Write the class in the HTML, as above, so that the control has its final shape before the script arrives. The `<div>` keeps the legend out of the row.

Copy it into a project with `python3 scripts/add_recipe.py segmented-control --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Runs for about 400 ms after a choice.

## Limits

One row. If the labels wrap, use a list of radio buttons.

## Responsive

Let labels share the width on phones with `flex: 1`.

## Accessibility

One tab stop, arrow keys to choose, a visible focus ring, forced-colours support: all native.

## Reduced motion

The thumb jumps to the choice.

## Without support

Without JavaScript it looks the same and the radio inputs work: the chosen label is filled by CSS (`:has(:checked)`).
