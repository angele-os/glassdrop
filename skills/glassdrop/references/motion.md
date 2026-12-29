# Motion

Contents: 1. Rules · 2. Time and springs · 3. CSS techniques · 4. Scroll · 5. Micro-interactions · 6. Choreography · 7. Touch · 8. Checking it

## 1. Rules

- **Motion says where a thing comes from and where it goes.** If it says nothing, remove it.
- **The gesture commands.** What follows a finger or the scroll is immediate and reversible. What belongs to the object (a machine starting, a tick) has its own duration.
- **Everything can be interrupted.** A second click during a movement continues from the current position with the current speed. Never lock the interface while something moves.
- **Animate `transform`, `opacity`, `clip-path`, `filter` on small areas.** Not `width`, `top` or `box-shadow` on large ones.
- **The page is complete before it moves.** Hidden starting states are added by the script, so that a failure leaves readable content.

## 2. Time and springs

| Movement | Duration |
| --- | --- |
| Answer to a press | under 100 ms |
| Small change (colour, tick, menu) | 120 to 220 ms |
| Panel, sheet, card | 300 to 560 ms, no overshoot when it touches the edges of the screen |
| A single entrance | up to 1.2 s |
| Atmosphere | very slow, 8 s and more, and stoppable |

Leaving is shorter than arriving. Curves: `cubic-bezier(0.2, 0.9, 0.25, 1)` to arrive, `cubic-bezier(0.4, 0, 1, 1)` to leave, `linear` only for constant movements.

Springs (`lib/spring.js`) are better as soon as a movement can be interrupted. Values that feel right:

| Use | Stiffness | Damping | Feels |
| --- | --- | --- | --- |
| Button | 380 | 17 | lively, slightly elastic |
| Thumb, leading edge / trailing edge | 420 / 210 | 34 / 25 | stretches like a drop |
| Card, carousel | 95 | 18.5 | heavy, no bounce |
| Lens, reflection that follows | 60 | 13 | floats |
| Camera | 46 | 13 | massive |

In CSS, a spring can be written with `linear()` (a list of points): use it for movements that are never interrupted.

## 3. CSS techniques

**Masks and clip-path**: reveal without fading.

```css
.photo { clip-path: inset(0 0 100% 0 round 24px); transition: clip-path 0.9s cubic-bezier(0.2, 0.9, 0.25, 1); }
.photo.is-in { clip-path: inset(0 0 0 0 round 24px); }
.title { mask: linear-gradient(100deg, #000 40%, #0003 60%) 100% 0 / 300% 100%; animation: sweep 1.4s forwards; }
@keyframes sweep { to { mask-position: 0 0; } }
```

Never read a `clip-path` back from the style: browsers rewrite it. Keep the number in a variable.

**Custom properties that interpolate**: register them to animate gradients, angles, numbers.

```css
@property --angle { syntax: "<angle>"; inherits: false; initial-value: 0deg; }
.dial { background: conic-gradient(currentColor var(--angle), transparent 0); transition: --angle 0.6s; }
```

**Scroll-driven animations**: no script, run by the compositor.

```css
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) {
    .plate { animation: settle linear both; animation-timeline: view(); animation-range: entry 10% cover 45%; }
    @keyframes settle { from { transform: rotate(-4deg) translateY(12vh); } }
  }
}
```

The final state is the normal style, so browsers without support show the finished page.

**View Transitions**: one name before, the same name after, the browser draws the journey (`morph-sheet`, `page-transitions`). Lessons learnt: no overshoot, `object-fit: cover` on both pictures, keep the old picture opaque under the new one (the default cross-fade whitens dark cards), decode images before starting.

**3D transforms**: `perspective` on the parent, `transform-style: preserve-3d` on each level, `backface-visibility: hidden`. CSS has no light: change the brightness with the angle. Browsers enlarge 3D layers as pictures: draw at the largest size and scale down.

**Light and matter**: a highlight is a radial gradient moved with a custom property; grain is a small tiled noise picture or an SVG `feTurbulence` rendered once; a shadow has the colour of the ground and gets softer with distance (two or three layers).

**Displacement**: SVG filters (`feTurbulence` + `feDisplacementMap`) deform text and pictures without WebGL. Fine on small areas; slow when animated on large ones.

## 4. Scroll

- The scroll belongs to the reader. No library that replaces it, no wheel interception, no fixed steps imposed with a script. `scroll-snap` with `proximity` is acceptable.
- A picture can **follow** the scroll with some delay: `seen += (goal - seen) * (1 - Math.exp(-dt * 9))`. The scroll itself stays direct.
- Pinned scenes: `position: sticky`, heights in `svh` for content, `lvh` for full backgrounds. Eight steps at most.
- A zoom looks regular when it multiplies: `scale = K ** progress`.
- Offer a way to skip: headings, links, normal Page Down.

Recipes: `scroll-stage`, `scene-story`, `text-reveal`.

## 5. Micro-interactions

For each control, design all its states: rest, hover, focus, pressed, busy, done, failed, disabled, empty.

| Control | What motion adds | Recipe |
| --- | --- | --- |
| Button | weight, then the truth about the action | `press-button` |
| Tabs, choices | where the selection went | `segmented-control` |
| Menu, panel | grows from its button (`transform-origin`), 160 ms | CSS |
| Navigation | the current mark slides between links | the thumb of `segmented-control`, or a View Transition |
| Search, actions | speed: no animation longer than 200 ms | CSS |
| Form field | the error appears next to the field; a short shake at most once, and never alone | CSS |
| Notification | piles up, waits for the reader, can be undone | CSS |
| Dialog, sheet | comes from what opened it | `morph-sheet` |
| Loading | under 300 ms nothing; then a skeleton with the real shape; a percentage only if it is true | CSS |
| Number that changes | digits roll, the real value stays in the text | springs |
| Cursor | keep the system one; add a companion only when it says something (drag, zoom) | |
| List that changes | elements travel to their new place (View Transition with one name per item) | |

Feedback gets smaller with repetition: what charms once irritates the hundredth time.

## 6. Choreography

- One entrance per page, at most two seconds, that the reader never has to wait for.
- Stagger by 40 to 80 ms, and never more than about ten elements.
- What moves together belongs together. Different speeds mean different depths.
- Exits, returns and errors deserve the same care as entrances.
- End on stillness. A page that never rests is tiring.

## 7. Touch

- There is no hover: whatever hover reveals must be visible or reachable with a tap.
- `touch-action: pan-y pinch-zoom` on horizontal gestures: vertical swipes keep scrolling the page.
- Pointer events with `setPointerCapture`, and handle `pointercancel`.
- A gesture always has a visible equivalent (button, slider): some people cannot drag.
- Targets of at least 44 px for main controls (24 px is the legal minimum of WCAG 2.2).

## 8. Checking it

1. Watch it at a quarter of the speed (browser tools, Animations panel). Defects appear at once.
2. Click three times in a row, change your mind in the middle, resize during the movement.
3. Turn on reduced motion, then turn off JavaScript.
4. Use the page for two minutes. What annoys you is too much.
