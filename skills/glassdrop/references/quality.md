# Quality: performance, accessibility, security, pitfalls

Contents: 1. Performance · 2. Accessibility · 3. Security and privacy · 4. Browser pitfalls · 5. Test pitfalls · 6. Final check

## 1. Performance

**Budgets** by profile are in [method.md](method.md). What costs, in order: pictures, fonts, scripts, then drawing.

- **Pictures**: AVIF or WebP, real display size (`srcset`), `width` and `height` always, `loading="lazy"` below the first screen, never on the largest picture of the first screen.
- **Fonts**: one or two variable files, subset, preloaded only if used on the first screen.
- **Scripts**: modules, loaded late. A scene is imported when it comes near: `new IntersectionObserver(..., { rootMargin: '400px' })`, then `import()`.
- **Drawing**: one animation frame loop per moving thing, that stops when nothing moves. `createStage` also stops it off screen and in a hidden tab, caps the pixel ratio and can lower the resolution on slow devices (`adaptive: true`).
- **Reading then writing**: measure everything first, then change styles. Alternating forces a layout each time.
- **`will-change`**: only on what is about to move, removed afterwards. Each layer takes video memory.
- **Memory**: `destroy()` for every `mount()`. A page allows about sixteen WebGL contexts, phones fewer: close the ones that are no longer visible.
- **Battery**: a moving background is a cost paid by the reader. Let it rest.

Measure on a real mid-range phone, or at least with the processor slowed down four times in the browser tools: largest paint under 2.5 s, interaction under 200 ms, layout shift under 0.1.

## 2. Accessibility

Target: WCAG 2.2 level AA. Most of it is free with native elements.

- **Structure**: one `h1`, headings in order, landmarks, a link to skip to the content, `lang` on the page.
- **Keyboard**: every action, in reading order, with a visible focus (3:1 contrast, never hidden by a fixed bar). No trap. Escape closes.
- **Native first**: `button`, `a`, `dialog`, `details`, `input`, `fieldset`. ARIA only for what HTML cannot say.
- **Contrast**: 4.5:1 for text, 3:1 for large text and controls: `python3 scripts/contrast.py`. Check text over pictures at the worst place.
- **Never colour alone**: add a shape, a word or a position.
- **Moving content** that starts by itself and lasts more than five seconds needs a way to pause: `motion.toggle()` in `lib/stage.js` stops every recipe of the page at once.
- **Reduced motion**: less movement, not less information. Recipes handle it; your own CSS must too.
- **Flashes**: never more than three per second.
- **3D and canvas**: the same information in HTML. A canvas that can be operated has a role, a name and keys; a decorative one is `aria-hidden`.
- **Dragging** always has an alternative: a button or a slider.
- **Targets**: 44 px for main controls, 24 px at least for the others.
- **Zoom**: usable at 200%, and at 320 px wide without horizontal scrolling.
- **Dynamic changes**: a polite live region says what changed, once.
- **Forced colours**: borders and focus must survive (`@media (forced-colors: active)`).

Automatic tools find about a third of the problems. Use the page with the keyboard, then with a screen reader if one is available, and say what was not tested.

## 3. Security and privacy

Think like the person who attacks the page, and like the one who has to answer for it.

- **Text goes through `textContent`.** Never `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write` with a value that is not a constant. No `eval`, no `new Function`, no `setTimeout("text")`.
- **Validate** what comes from outside: address parameters, `postMessage` (check `origin`), files, storage. Build links with `new URL()` and allow only `https:`, `mailto:`, `tel:`.
- **Content security policy**: begin with everything closed. All recipes work with this one:

```html
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; font-src 'self'; connect-src 'none'; object-src 'none'; base-uri 'none'; form-action 'none'; require-trusted-types-for 'script'; trusted-types 'none'">
```

  Open what the page needs, one line at a time. Do not weaken an existing policy: no `'unsafe-inline'`, no `'unsafe-eval'`.
- **Server headers** do what a tag cannot: `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `frame-ancestors 'none'`, `Referrer-Policy`, `Permissions-Policy`.
- **Outside resources**: none by default. Otherwise a fixed version, `integrity` and `crossorigin`.
- **Dependencies**: lockfile, `npm audit`, few of them, no install scripts you have not read.
- **Secrets** never reach the browser: no key, token or internal address in the code, the comments, the source maps or the history of the repository.
- **Personal data**: no phone number, private address, date of birth, client name or internal screenshot without a clear agreement. Pictures speak: metadata, screens, badges, reflections. Remove metadata.
- **No tracking** unless the person asks for it. Then with consent, and written down.

```bash
python3 scripts/security_scan.py path/to/site        # exit code 0: clean, 1: something to fix, 3: INCOMPLETE, something was not read
```

It is a filter, not an audit. It cannot understand logic: read the code that receives data. **INCOMPLETE is not a success**: say what was not read. A comment in the project accepts nothing, because its author may be the attacker: findings are accepted in a list kept by the person, with `--accept`.

A symbolic link is always an error: a tool that copies the site publishes what is at its other end. `--skip dist` leaves out every folder of that name, `--skip ./dist` only the one at the top. What was found is described, never printed.

A number that comes from outside (an address, a file, a form) and sets an amount of work can freeze the page: `within(value, least, most, otherwise)` from `lib/stage.js` keeps it between two limits. The recipes do it for their own options, and no canvas is larger than a 4K screen.

## 4. Browser pitfalls

| Symptom | Cause | Remedy |
| --- | --- | --- |
| A gap under the address bar of a phone | `100vh` | `svh` for content, `lvh` for backgrounds |
| Sticky does not stick | an ancestor has `overflow: hidden` | `overflow: clip` |
| Dark cards turn white during a transition | the default cross-fade adds both pictures | keep the old one opaque underneath |
| A text enlarged by a transform is blurred | the layer is enlarged as a picture | SVG, or draw large and scale down |
| `getBBox()` is wrong in Firefox | the element is inside `<defs>` | measure an element that is displayed |
| Thin lines between two 3D panels | rounding of edges | let them overlap by half a pixel |
| A canvas is blurred | its size ignores the pixel ratio | `createStage` gives `dpr` |
| White page after some time in the background | WebGL context lost | `watchContextLoss`, and a picture underneath |
| Feedback loop error in WebGL | a texture is read while it is drawn | unbind it before drawing into it |
| The layout jumps when the script arrives, and falls apart without it | its shape depends on a class added by the script | write the class in the HTML |
| The page jumps when a font arrives | metrics differ | `size-adjust`, or measure again after `document.fonts.ready` |
| A swipe does nothing | the gesture took the vertical scroll | `touch-action: pan-y pinch-zoom` |
| The focus disappears after closing | the element that had it was removed | move the focus first |

## 5. Test pitfalls

- A capture taken during a transition shows a false defect: wait, or finish animations first.
- Pictures loaded lazily are missing from a full-page capture: scroll first.
- Playwright's `wait_for_function` with a string is blocked by a strict policy: pass a function.
- Software rendering says nothing about speed. Recipes stay still on a machine without a graphics card (virtual machine, remote desktop). To photograph the scenes there, set `window.GLASSDROP_SOFTWARE = true` before the scripts of the page: `verify_web.py` does it.
- The view without JavaScript is part of the page: look at its picture too, and take away the controls that do nothing there (a stylesheet inside `<noscript>`).
- A green test does not see an ugly crop, a word cut in half or an object over a title. **Look at the pictures.**

## 6. Final check

```bash
python3 scripts/verify_web.py path/to/site --out checks     # captures on several screens, errors, overflow, reduced motion, no script, no WebGL
#   pages that use files above their folder: --root path/to/project      pages that need another site: --allow-network
#   a site of your own network, given by its address: --private-address (refused without it; localhost is accepted)
#   as root it refuses, because Chromium has no sandbox there: add --no-sandbox only for your own page, or in a container that holds nothing private
python3 scripts/security_scan.py path/to/site
```

- [ ] every capture opened and looked at, from 360 to 1920 px, portrait and landscape
- [ ] zero console error, zero blocked resource, zero horizontal scrolling
- [ ] keyboard alone, then reduced motion, then without JavaScript
- [ ] no invented fact, no placeholder text, no dead link
- [ ] title, description, sharing picture, icon
- [ ] what was not tested is written down: real phones, Safari, graphics cards, screen readers
- [ ] one thing removed
