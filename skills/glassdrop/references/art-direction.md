# Art direction

Contents: 1. Families and their ingredients · 2. Type · 3. Colour · 4. Composition and rhythm · 5. Glass, done properly · 6. Pictures and objects · 7. Words · 8. What makes a page look generated

## 1. Families and their ingredients

Use this table to execute a direction found with [method.md](method.md). Mix, bend, invent: a direction that fits no row is a good sign.

| Family | Suits | Ingredients | Trap |
| --- | --- | --- | --- |
| Premium minimal | objects, studios, watches | one thing per screen, huge scale, one neutral palette, real pictures | emptiness without a strong moment looks unfinished |
| Editorial | magazines, essays, culture | a reading column, contrast of sizes, captions, real hierarchy of texts | imitation newspaper with thin lines everywhere |
| Technical | engineering, tools, science | tabular figures, diagrams, dense but aligned, honest units | fake terminals and decorative code |
| Architectural | buildings, interiors, planning | plans, sections, model photographs, long views, one light | grey on grey |
| Futurist | research, mobility, music | unusual letterforms, precise motion, light as material | neon on black |
| Brutalist | manifestos, events, schools | default colours, enormous type, visible structure, tables | ugliness as an excuse for bad reading |
| Organic | food, care, nature | irregular outlines, printing textures, slow springs | beige and leaves |
| Cinematic | films, hotels, travel, launches | full pictures, few words, time as a subject | text that cannot be read over the picture |
| Experimental | artists, labels, portfolios | one rule pushed to the end | several rules at once |
| Commercial | shops, landing pages | the product first, price and action always visible, proof | urgency tricks, invented reviews |
| Institutional | public services, health, law | plain words, large text, obvious paths, very little motion | boredom: care in details is allowed |
| Immersive | museums, games, science | one scene, the reader as a visitor, sound only on demand | losing the way out |
| Object-centred | makers, design, food | the object at real scale, its matter gives the palette | a fake object |
| Glass and transparency | interfaces above rich content | see section 5 | glass on a plain background |
| Dark | night subjects, light, video, tools used at night | dark grey tinted by the subject, light as the accent | pure black with one acid colour |
| Light | almost everything read by day | white tinted by the subject, shadows with a colour | cream background, serif title, terracotta accent |

A recipe has no style of its own. The demo of the project puts the same modules on an optician's chart, a cyanotype, a ferry timetable and a lamp shop, and nothing links the pages.

## 2. Type

- One family, or two that are clearly different. Choose them for the subject: signs, dials, optician's charts, ferry boards all have their letters.
- Character comes from scale, width and spacing more than from the number of fonts. A display size at least five times the text size.
- The larger, the tighter: about -0.05em above 5rem, -0.03em around 2.5rem, 0 for text. Line height 0.9 to 1.05 for display, 1.5 for text.
- Lines of 45 to 75 characters. `text-wrap: balance` on titles, `pretty` on paragraphs.
- `font-variant-numeric: tabular-nums` wherever figures align or change.
- Fonts: host them with the site, check the licence, subset to the needed alphabet, `font-display: swap` (or `block` when the type is the page). Variable fonts are one file for all weights.
- Avoid the reflex: the same three grotesques on every page, a high-contrast serif to look expensive, monospace to look technical.

## 3. Colour

- Take the palette from the subject: the object, the place, the printing process. Four to six named colours are enough.
- Neutrals are never neutral: tint white, black and grey with the dominant colour.
- Give colour a role (surface, text, action, state) and keep it. Strong colour covers a large area or a very small one, rarely a medium one.
- Let the content bring colour: a calm page with vivid objects ages better than the opposite.
- Check with `python3 scripts/contrast.py '#142446' '#d9dfe4'`: 4.5:1 for text, 3:1 for large text, icons, borders of controls.
- Both themes, light and dark, only when the use requires it. Then design the second one: it is not an inversion.

## 4. Composition and rhythm

- Decide what the eye sees first, second, third. Everything else goes away or gets smaller.
- Use the whole window. A column of 1100 px centred on every screen is a habit, not a decision.
- Alternate loud and quiet: after a strong scene, plain text. Four strong screens are worth more than seven average ones.
- Align on few lines. Break the alignment once, on purpose.
- Space follows meaning: small inside a group, large between groups.
- Boxes, borders and dividers only when they carry information. Three radii at most, each with a role.
- Sections go **through** one another when possible: a letter, a screen, a window leads to the next one.
- Very wide screens: let the composition grow (`clamp()`, `vw`, `svh`), or it floats.

## 5. Glass, done properly

Glass is a relation between a surface and what is behind it. No rich content behind, no glass.

- Reserve it for what floats and is touched: bars, controls, a close button. Never a reading panel.
- Recipe for a flat glass control over changing content:

```css
.glass {
  background: linear-gradient(rgb(255 255 255 / 0.72), rgb(255 255 255 / 0.5));
  backdrop-filter: blur(18px) saturate(1.6);
  box-shadow:
    inset 0 1px 0 rgb(255 255 255 / 0.9),   /* light on the top edge: without it, it looks like plastic */
    inset 0 0 0 1px rgb(0 0 0 / 0.06),      /* the cut of the glass */
    0 12px 32px -12px rgb(0 0 0 / 0.25);
}
@supports not (backdrop-filter: blur(1px)) { .glass { background: rgb(255 255 255 / 0.94); } }
@media (prefers-reduced-transparency: reduce) { .glass { background: #fff; backdrop-filter: none; } }
```

- Real refraction (edges that bend, colours that split) needs a shader: `liquid-lens`.
- Check the contrast over the lightest and the darkest content that can pass behind.
- One blurred layer costs a full-screen read. Do not stack them, do not animate their size.

## 6. Pictures and objects

- A real photograph of the real thing beats any illustration. Large, cut out, honest.
- **Never show a false picture of a true thing**: an invented screenshot, a diagram of a network that does not exist, a rendered product that differs from the real one. One such picture ruins the trust in the rest.
- Invented examples are fine when they say so.
- Remove metadata, look at the background: reflections, screens, badges, addresses, faces.
- Check the right to use each file, and keep the proof next to it.
- No picture available? Type, colour, a drawing made for the page, or an object built with [3d.md](3d.md).

## 7. Words

- Write what is true and can be checked. "We roast on Tuesday mornings" beats "an exceptional coffee experience".
- One idea per sentence. Read it aloud.
- Buttons say what happens: "Hold the ferry", then "Held".
- Errors say what went wrong and what to do now.
- No eyebrow label above each title, no slogan in place of information, no exclamation marks.
- Several languages: rewrite, do not translate word for word, and check the length of titles in each.

## 8. What makes a page look generated

Each one is acceptable for a reason. Together they are a signature.

- a title in the middle, a sentence, two buttons, three cards with icons, a row of figures, a call to action
- purple to blue gradients, glowing blobs, a grid of faint lines
- cream background, high-contrast serif, terracotta
- the same rounded card with the same grey shadow for everything
- small spaced capitals above each title, one word of the title in italics or in colour
- 01 / 02 / 03 when nothing is a sequence, middle dots between every two words, arrows glued to links
- everything fades and rises on scroll

Before delivering, **take one thing away**.
