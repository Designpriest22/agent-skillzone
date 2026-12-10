# ZANKUVERSE — 5 flyer concepts (Zlatan Ibile · Lagos)

Underground street-culture flyer campaign. Each concept is built as an HTML/CSS
composition and rendered to a 3240×4050 (4:5) PNG with headless Chromium, so
Zlatan's face is the REAL photograph (cut-out / halftone / duotone of the
uploaded images) — never an AI reinterpretation. Lagos imagery is the uploaded
photos, treated (xerox halftone, duotone, mono, stencil, torn paste-up).

## Concepts
- **01 Lagos Underground** — newsprint editorial · black / off-white / acid orange
- **02 The Zankuverse** — surreal cobalt-blue "alternate city" · planets = real Lagos landmarks
- **03 Hip-Hop Editorial** — acid-green + monochrome magazine cover
- **04 Graffiti Takeover** — custom graffiti lettering on a concrete wall · yellow / burgundy
- **05 Culture Collage** — mixed-media ransom-note collage · red / blue / kraft

## Build
- `tools/prep.py`     — portrait mattes (colour-distance + scipy hole-fill), halftone, duotone, mono
- `tools/textures.py` — paper / concrete / grain / halftone dots / tape / splatter substrates
- `fonts.css`         — type kit (Anton, Archivo Black, Bebas, Bungee, Permanent Marker, Oswald, Barlow Condensed…)
- `c01..c05.html`     — the five layouts
- `render.mjs`        — `node render.mjs` renders all; `node render.mjs c03` renders one
- Output: `out/c0X.png` + `out/zankuverse_gallery.png`

Assets: `assets/src` (originals) · `assets/proc` (treatments) · `assets/tex` (substrates)
