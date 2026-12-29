# Frameworks and integration

Contents: 1. Detect, then follow · 2. What a recipe expects · 3. Plain pages · 4. React · 5. Next.js · 6. Vue and Nuxt · 7. Svelte and SvelteKit · 8. Astro · 9. TypeScript, bundlers, Tailwind · 10. Dependencies

## 1. Detect, then follow

```bash
python3 scripts/detect_stack.py path/to/project
```

It reads the project (nothing is changed) and reports the framework, the language, the package manager, the styling method, animation libraries already present, and the adapter to use.

Then follow what exists: its folders, names, styling, components. **Do not migrate a project to use a recipe**, and do not add a library that the project does not have because an example uses it. A recipe works in every stack listed here without any dependency.

If the project already has Three.js, GSAP or Motion and uses them well, keep them for new work: two animation systems on one element fight each other.

```bash
python3 scripts/add_recipe.py orbit-studio liquid-lens --to path/to/project/src --adapter react
```

copies the recipes and the shared modules they need into `src/glassdrop/`, with the licence. Files changed by hand are never overwritten without `--force`.

## 2. What a recipe expects

- `mount(host, options)` runs in the browser, after the element exists. Importing the module is safe on a server.
- It returns a handle. `destroy()` puts the element back as it was: call it when the element leaves.
- Recipes that split or move children (`text-reveal`) own the inside of their host meanwhile: the framework must not re-render it. Change the `key` to replace the content.
- Styles: import the `.css` file once.

## 3. Plain pages

```html
<link rel="stylesheet" href="glassdrop/recipes/shader-surface/shader-surface.css">
<script type="module" src="main.js"></script>
```

Modules need a server, even locally: `python3 -m http.server`.

## 4. React

```jsx
import { useRecipe } from './glassdrop/adapters/react.js';
import { mount as surface } from './glassdrop/recipes/shader-surface/shader-surface.js';
import './glassdrop/recipes/shader-surface/shader-surface.css';

export function Stage({ preset, children }) {
  const [host, water] = useRecipe(surface, { preset }, [preset]);   // remounted when preset changes
  return (
    <div ref={host} className="stage">
      {children}
      <button data-gd-ui onClick={() => water.current?.setPreset('ink')}>Ink</button>
    </div>
  );
}
```

`useRecipe(mount, options, deps)` mounts in an effect and destroys in its cleanup, so it survives Strict Mode, which mounts twice in development. To change something without remounting, call the handle.

## 5. Next.js

- `adapters/react.js` starts with `'use client'`. The component that calls the hook must be a client component too; its parents can stay on the server.
- Heavy scenes: `const Scene = dynamic(() => import('./Scene'), { ssr: false, loading: () => <Still /> })`, from a client component.
- Keep a still picture as the server-rendered content of the host.
- With a nonce-based security policy nothing changes: recipes add no inline script and no `style` attribute in the HTML.
- Between pages, use the View Transitions support of the framework instead of `page-transitions`.

## 6. Vue and Nuxt

```vue
<script setup>
import { useRecipe } from './glassdrop/adapters/vue.js';
import { mount as lens } from './glassdrop/recipes/liquid-lens/liquid-lens.js';
import './glassdrop/recipes/liquid-lens/liquid-lens.css';
const { host, handle } = useRecipe(lens, () => ({ target: 'h1', rest: [0.5, 0.5] }));
</script>

<template><section ref="host"><h1>Clear water</h1></section></template>
```

Options are given as a function; pass a third argument, a list of refs, to remount when they change. In Nuxt the composable only runs in the browser. Wrap in `<ClientOnly>` if the still picture must be replaced rather than covered.

## 7. Svelte and SvelteKit

```svelte
<script>
  import { recipe } from './glassdrop/adapters/svelte.js';
  import { mount as melt } from './glassdrop/recipes/image-melt/image-melt.js';
  import './glassdrop/recipes/image-melt/image-melt.css';
  let pictures;
</script>

<div class="pictures" {@attach recipe(melt, {}, (handle) => (pictures = handle))}>...</div>
<button onclick={() => pictures.next()}>Next picture</button>
```

`recipe()` returns an attachment (Svelte 5.29 and later). For older versions, the same file exports `recipeAction` for `use:`.

## 8. Astro

```astro
---
import '../glassdrop/recipes/scroll-stage/scroll-stage.css';
---
<section id="tour">...</section>
<script>
  import { mount } from '../glassdrop/recipes/scroll-stage/scroll-stage.js';
  let tour;
  document.addEventListener('astro:page-load', () => { const e = document.querySelector('#tour'); if (e) tour = mount(e); });
  document.addEventListener('astro:before-swap', () => tour?.destroy());
</script>
```

Without the client router, call `mount()` directly. No island is needed.

## 9. TypeScript, bundlers, Tailwind

- Every recipe has a `.d.ts` next to it. Nothing to configure with `moduleResolution: "bundler"`.
- The files are standard ES modules and CSS: Vite, webpack, Turbopack, Rollup, esbuild and Parcel take them as they are. Shaders are strings inside the modules.
- Browsers: code is written for current versions of Chrome, Edge, Firefox and Safari. For older ones, let the bundler compile it.
- Tailwind: use utilities for the page, keep the recipe's CSS file for what it owns, and set its variables (`[--gd-slide:min(23rem,78vw)]`).
- CMS and site builders: a recipe needs one module script and one stylesheet, served from the site.

## 10. Dependencies

A new dependency has to earn its place: what it brings that a recipe or fifty lines cannot, its weight once compressed, its licence, its maintenance. Pin it with the lockfile, install it from the registry of the project, and never load it from a CDN without a fixed version and an integrity hash.
