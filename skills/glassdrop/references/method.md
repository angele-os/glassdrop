# Method: from a request to a direction

Contents: 1. Read the situation · 2. The brief card · 3. Find the direction · 4. Choose the technique · 5. Should it move? · 6. Three profiles · 7. Working on one part · 8. Explain the choices

## 1. Read the situation

Twelve things decide the page. Look for each in the request, the files, the existing site. Most can be read or deduced.

| Input | Where to find it | If unknown |
| --- | --- | --- |
| Subject | request, name, domain | ask: nothing good starts without it |
| Goal | what should people do or feel at the end? | one main action, written as a verb |
| Audience | who, how old, how hurried, on what device | the people who would really search for this |
| Brand | logo, colours, type, tone already in use | free, but say so |
| Content | texts, pictures, figures | write honest copy, mark what must be supplied |
| Tone | adjectives in the request, competitors | one adjective and its opposite: "precise, never cold" |
| Constraints | law, deadline, hosting, CMS, language | none |
| Stack | `python3 scripts/detect_stack.py <folder>` | plain HTML, CSS and JavaScript |
| Functions | form, search, booking, payment | none |
| Interactivity | browse, configure, play, read | read |
| Devices | analytics, audience | phone first, then everything |
| Performance | network, age of the devices | a mid-range phone on 4G |

Ask only what cannot be deduced and would change the result: at most three questions, in one message. In an unattended session, choose, and write down what was chosen.

**Never invent a fact**: a figure, a client, a review, an award, a certification. Leave the place empty and say what is missing.

## 2. The brief card

Write it before any code. Ten lines, for yourself and for the person.

```
Subject      a bakery that only opens at night
For whom     people who finish work after midnight
One action   see tonight's hours and come
Feeling      warm, awake, a little secret (not: rustic, not: trendy)
From its world   oven light on wet pavement, handwritten hour signs, paper bags
Direction    a dark street where only the shop window is lit
Bold thing   the window: it lights up according to the real time
Type         a condensed sign-painter face for hours, a plain grotesque for the rest
Colour       asphalt blue, oven orange, flour white
Profile      advanced (one lit scene, CSS and SVG only)
```

## 3. Find the direction

A direction comes from the subject, never from a list of styles.

1. **List its world**: objects, places, documents, tools, gestures, light, sounds, vocabulary. Twenty items, quickly. The interesting ones are not the first five.
2. **Find a source with a form of its own**: an optician's chart, a cyanotype, a departure board, a cutting pattern, a score, a seed packet. It brings its own type, colours, layout and motion, and they agree with each other.
3. **Write three directions**, one sentence each. Drop the first: it is the one everybody has.
4. **Swap test**: replace the name by a competitor's. If the page still works, the direction is generic.
5. **Say it in one sentence** that a child could draw.

The recipes of [art-direction.md](art-direction.md) help to execute a direction, not to choose it.

When the brand already has a strong identity, the direction is that identity, pushed: its shapes, its colours, its voice, applied with more courage.

## 4. Choose the technique

Take the cheapest technique that gives the full effect. Each step down costs weight, battery, time and accessibility work.

1. HTML and CSS: layout, type, colour, gradients, masks, filters, transitions, 3D transforms
2. SVG: shapes, drawings, morphing, diagrams, masks
3. A small script that sets custom properties
4. 2D canvas: many simple elements, picture processing
5. WebGL2 with a shader: light, matter, thousands of points, objects
6. Three.js: imported models, skeletons, complex scenes, post-processing

| What the page needs | Start with |
| --- | --- |
| Emphasise one sentence | `text-reveal` |
| Make a wordmark physical | `liquid-lens` |
| Show an object from all sides, or its inside | `orbit-studio` |
| Tell a process or visit a place | `scroll-stage`, `scene-story` |
| A mood without a video | `shader-surface`, `image-melt` |
| A diagram that explains itself | SVG strokes drawn with `stroke-dashoffset`, see [motion.md](motion.md) |
| Browse a few items | `spring-carousel`, then `morph-sheet` for the details |
| Tools used every day | `segmented-control`, `press-button` |
| Link the pages of a site | `page-transitions` |
| A complete showcase page in one evening | [showcase-kit.md](showcase-kit.md) |

Nothing fits? Write it: `lib/` gives the lifecycle, springs, WebGL, geometry and a renderer. Follow the shape of a recipe (`mount(host, options)` returns a handle with `destroy()`).

## 5. Should it move?

Motion is justified by one of these:

- it shows **where something comes from or goes** (a card that becomes a sheet)
- it **answers a gesture** (a button that sinks)
- it **explains** (parts that separate, a sun that turns)
- it is **the one moment** people will remember

Otherwise, no motion. Say so plainly when somebody asks for "more animation" on a page that needs clarity: name the cost (attention, battery, reading speed) and offer the one place where it would help.

Always refuse: fade-and-rise on every section, decorative parallax, custom scrolling that replaces the native one, a loader that hides a page that is ready, autoplay with sound, a cursor that is harder to use than the normal one.

**One bold thing per screen.** Everything around it stays quiet. Two remarkable effects side by side cancel each other.

## 6. Three profiles

| | Light | Advanced | Immersive |
| --- | --- | --- | --- |
| For | institutions, forms, content sites, slow networks | most showcase, product and portfolio pages | launches, culture, one-off experiences |
| Techniques | CSS, SVG | + springs, View Transitions, one canvas | + WebGL scene, scroll story |
| Script (compressed) | under 10 kB | under 60 kB | under 150 kB, loaded when needed |
| First screen on 4G | under 1.5 s | under 2 s | under 2.5 s, readable before the scene |
| Moving at the same time | nothing on its own | one thing | one scene |

Start from the light version of the page, complete and good-looking. Add the rest on top. Choose the profile for the audience, not for the pleasure of building it.

## 7. Working on one part

A button, a menu, a hero for an existing site:

- read the existing code first: names, spacing, colours, radius, type, framework, conventions
- keep them. The new part must look as if it had always been there, only better made
- change nothing else, and say what else you noticed, in one line

Improving a whole existing page: keep what people already know (order, words, places of the controls), fix what hurts, and add one memorable thing.

## 8. Explain the choices

Three to five lines when delivering: the source of the direction, the bold thing, what was refused and why, what remains to be supplied. No list of effects.
