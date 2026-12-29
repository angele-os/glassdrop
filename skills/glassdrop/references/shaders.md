# Shaders

Contents: 1. When · 2. Write a surface · 3. Vocabulary · 4. Matter and light · 5. Moving points in the vertex shader · 6. Pictures · 7. Speed · 8. Debugging

## 1. When

A shader is right for light, liquids, matter and very large numbers of elements. It is wrong for text, layout, icons, and for gradients that CSS draws.

Recipes that contain readable shaders: `shader-surface` (surfaces), `liquid-lens` (distance fields, refraction, dispersion), `image-melt` (pictures), `lib/studio.js` (materials, reflections, shadows).

## 2. Write a surface

`shader-surface` provides the uniforms and the noise. A surface is one `main()`:

```glsl
// uTime (s), uResolution (px), uPointer (x, y from 0 to 1, strength), uColor0..2 (dark, middle, light)
void main() {
  vec2 p = gl_FragCoord.xy / uResolution.y;             // square units: circles stay round
  float dunes = gdFbm(vec2(p.x * 1.4 + uTime * 0.02, p.y * 5.0));
  float crest = smoothstep(0.48, 0.5, dunes) - smoothstep(0.5, 0.62, dunes);
  vec3 c = mix(uColor0, uColor1, dunes) + uColor2 * crest * 0.35;
  outColor = vec4(c, 1.0);
}
```

Add it to `PRESETS` in the copied recipe, choose three colours, then change one number at a time while looking.

## 3. Vocabulary

| Tool | Gives |
| --- | --- |
| `gdNoise(p)` | soft bumps |
| `gdFbm(p)` | the same at five sizes: clouds, stone, water |
| `gdFbm(p + k * vec2(gdFbm(p), gdFbm(p + 5.2)))` | folds: ink, marble, smoke (domain warping) |
| distance to the nearest random point, second minus first | cells: caustics, scales, cracked earth |
| `length(p) - r`, `max(abs(p.x) - w, abs(p.y) - h)` | exact shapes (signed distance: negative inside) |
| `smin(a, b, k)` | two shapes that merge like drops |
| `smoothstep(-aa, aa, d)` with `aa = fwidth(d)` | clean edges at any size |
| `exp(-d * k)` | glow, fog, shadow |
| `mix(a, b, t)` between three colours | palettes that stay in the chosen colours |

Hashes built on `fract(sin(x) * 43758.5)` break on some phones. Use the integer hash of `NOISE_GLSL` in `lib/gl.js`.

## 4. Matter and light

- **Normal**: the gradient of a height or of a distance field. Everything else follows from it.
- **Refraction**: read the background at `uv + normal.xy * strength`, stronger near the edge. `liquid-lens` uses `pow(1.0 - t, 5.0)`, where `t` goes from 0 at the edge to 1 in the middle.
- **Dispersion**: the same read three times with slightly different strengths for red, green and blue. A little is enough: 5 to 10%.
- **Fresnel**: `pow(1.0 - dot(n, v), 5.0)`. Glass, water and lacquer reflect more at grazing angles.
- **Caustics**: light gathers opposite the lamp. It is the detail that makes a drop believable.
- **Metal**: reflections take the colour of the metal. Brushed metal stretches them across the scratches.
- **Fabric**: more light at grazing angles, less in the hollows.
- **Colour space**: compute light in linear values, convert at the end (`pow(c, vec3(1.0 / 2.2))`), after an exposure curve.
- **Banding** on dark gradients: add `(gdHash(ivec2(gl_FragCoord.xy)) - 0.5) / 255.0`.

## 5. Moving points in the vertex shader

Send each point its start, its goal and a random number once. Then only send the progress:

```glsl
float m = smoothstep(0.0, 1.0, clamp(uMix * 1.35 - aSeed * 0.35, 0.0, 1.0));   // everyone leaves at a different time
vec3 p = mix(aFrom, aTo, m) + turbulence(p, uTime) * sin(3.14159 * m);          // disturbed on the way, calm at both ends
```

The same idea deforms a surface: move the vertices along their normal with a noise, then rebuild the normal from two neighbouring points.

## 6. Pictures

- Load from the same origin, decode before uploading (`await img.decode()`), and cap the size at 4096 px and at `MAX_TEXTURE_SIZE`.
- Displacement: read the picture at `uv + (noise - 0.5) * amount`, where `amount` is zero at rest: the picture must be exact when nothing happens. `image-melt` is a complete example with two pictures.
- Keep the real `<img>` in the page, under the canvas: it is the fallback, it is what search engines and screen readers find, and it can be printed.

## 7. Speed

- Cost = pixels × work per pixel. Halving the resolution divides it by four: soft pictures do not show it.
- Avoid loops of more than about twenty texture reads, and `pow`, `exp`, noise inside loops.
- `highp` for positions and time, `mediump` is enough for colours.
- Keep `uTime` small (wrap it, or restart from a constant): large values lose precision on phones.
- One full-screen triangle, not two. `gl.scissor` when only a part changes.
- Draw only when something changed, and never off screen or in a hidden tab (`createStage` does it).
- Compile once, at the beginning or while idle: compilation can block for 100 ms.

## 8. Debugging

- Output an intermediate value as a colour: `outColor = vec4(n * 0.5 + 0.5, 1.0); return;`
- Black screen: read the console (compile errors carry a line number), then check the attributes, the viewport, `depthMask`, and NaN (`sqrt` or `pow` of a negative number, `normalize(vec3(0.0))`).
- Differences between machines: precision, uninitialised variables, derivatives inside a condition.
- Without a graphics card, Chrome renders in software: judge the picture, not the speed.
- No flash: never more than three strong changes of light per second.
