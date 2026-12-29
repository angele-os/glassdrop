# scroll-stage

A pinned scene that follows the reader, with native scrolling.

## Goal

Tell something in steps while one picture stays on screen.

## Result

The scene fills the window; blocks of text pass over it. As each block reaches the middle, the scene has moved to the matching state.

## Use it for

Explaining a process, a before and after, a journey, a building, a product launch.

Avoid it for content that people come back to consult, more than about eight steps.

## Technologies

`position: sticky`, one scroll listener, a custom property. No library, no scroll hijacking.

## Code

Files: `scroll-stage.js`, `scroll-stage.css`, `scroll-stage.d.ts`. Shared modules: `lib/stage.js`.

```html
<section class="gd-scroll" id="story">
  <div class="gd-scroll__pin">...the scene...</div>
  <div class="gd-scroll__steps">
    <article data-gd-step><div>First, the ground.</div></article>
    <article data-gd-step><div>Then the walls.</div></article>
  </div>
</section>
```

```js
import { mount } from './scroll-stage.js';

const story = mount(document.querySelector('#story'), {
  onProgress(t, { index }) { scene.set(t); }   // 0 = first step, 1 = second, 1.5 = between
});
story.goTo(1);
```

## Architecture

The two layers share one grid cell; the first is sticky. Progress is measured from the centre of each step, so the text and the scene always agree whatever the length of the text. The picture eases towards the scroll position; the scroll itself is never touched.

## Options

| Option | Default | Meaning |
| --- | --- | --- |
| `steps` | `"[data-gd-step]"` | the blocks of text |
| `smoothing` | `9` | how fast the picture catches up; 0 = locked to the scroll |
| `onProgress` | `null` | `(progress, { index, count, reduced }) => void` |

## Integration

For simple scenes, CSS alone is enough: the host carries `--gd-progress` (0 to 1) and `data-gd-step-index`, and the current step the class `is-current`. Event `gd:step` when the step changes.

Copy it into a project with `python3 scripts/add_recipe.py scroll-stage --to <folder>`. For React, Next.js, Vue, Nuxt, Svelte and Astro, see [frameworks.md](../../references/frameworks.md). `mount()` returns a handle: call `destroy()` when the element leaves the page.

## Performance

Runs only while the picture is catching up.

## Limits

Sticky needs that no ancestor has `overflow: hidden` (use `clip`). Very long steps make the scene feel stuck.

## Responsive

Heights use `svh`, so the mobile address bar does not make it jump. On phones, place the text at the bottom and the subject at the top.

## Accessibility

The text is ordinary content in reading order. Page Down, the scroll bar, search in page and links to anchors work.

## Reduced motion

The scene changes once per step, without travelling.

## Without support

Without JavaScript the text scrolls over the first state of the scene.
