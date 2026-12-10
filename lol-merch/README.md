# LOL FEST 2026: Official Merch Collection

A concept board and studio mockups for Live Out Loud Music Festival merchandise. The festival is headlined by Wizkid on Sunday 13 December 2026 at Eagle Square, Abuja.

**Concept, "Fixture: DEC 13":** the official LOL logo is worn like a club crest on the chest, and "DEC 13" like a squad number on the back.

## Outputs (`out/`)
- `LOL-FEST-2026-merch-board.png` / `.pdf`: the full concept board (2400 px wide)
- `mockups/`: 24 garment views (4 garments × 3 colourways × front/back) plus close-ups
  - Views are named `<tee|tank|jersey|polo>-<onyx|chalk|ember>-<front|back>.png`
  - Close-ups are named `…-front-logo.png`, `…-back-number.png` and, for the clean-back polo, `…-back-nape.png`

## How it's built
- `tools/cut_logo.py` cuts the logo from the official flyer. The original pixels are kept and only the background is removed. For production, use the festival's master logo file.
- `merch.js` contains everything that defines the garments:
  - the silhouettes, colourways and custom 1/3 numerals
  - the layered tackle-twill number treatment and the crest badge
  - the trims, fabric textures, lighting and print warp
- `view.html` renders one view. `render.mjs` renders them all, and `board.mjs` builds the board.

```
npm install
node render.mjs && node board.mjs     # needs Playwright + Chromium
```

To change a colourway, edit `CW` in `merch.js`. To move a print, edit the `crestFront` and `numBack` values on each garment in `G`.

## Print files (`out/print/`, git-ignored, regenerate)
Production artwork for every print placement in every colourway, at actual size for size L (1 grid unit = 1.05 mm):
- `<colourway>/<garment>/LOLFEST26_<GARMENT>_<COLOURWAY>_<PLACEMENT>_<W>x<H>mm.png`: 300 dpi with a transparent background.
- The same names as `.pdf`: vector, at actual size.
- `LOLFEST26_HEM-TAG_99x59mm.png/.pdf`: the woven hem tag.
- `LOLFEST26_PRINT-SPEC.pdf`: sizes, positions from the HPS, methods, colours and size grading.

Differences from the mockups:
- The artwork is flat: no satin, raise or gloss effects.
- The outline gap on the numbers and DEC is knocked out to the garment colour.
- The logo is `assets/lol-logo-print.png`, the official 3× web logo upscaled 2.5×. Replace it with the master vector logo before production.

```
node print.mjs && node spec.mjs
```
