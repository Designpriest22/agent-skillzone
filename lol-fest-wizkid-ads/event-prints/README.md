# LOL FEST event prints: banners and box wraps

Eighteen print designs that use only the LIVE OUT LOUD logo, as supplied, with graphic prints built from its chevrons, zigzag and colours. No other text, dates, venue or sponsors.

| Item | Size (W x H) | Designs | Files |
|---|---|---|---|
| Banner | 40 x 10 ft | 1: Panorama | `BANNER_40x10_PANORAMA` |
| Banner | 30 x 10 ft | 3: A Sunburst, B Afro Pattern, C Step and Repeat | `BANNER_30x10_*` |
| Banner | 20 x 10 ft | 2: A Equalizer, B Soundwaves | `BANNER_20x10_*` |
| Box, front and back | 4 x 8 ft | 6: Sunburst, Afro Pattern, Halftone Heat, Chevron Rise, Equalizer, Soundwaves | `BOX<n>_*_FRONT_BACK_4x8` |
| Box, sides | 2 x 8 ft | 6, matching each box | `BOX<n>_*_SIDE_2x8` |

Boxes are read as pillars 8 ft tall, 4 ft wide and 2 ft deep. Print each FRONT_BACK file twice (front and back) and each SIDE file twice (left and right).

## Files for the printer
- `*_PRINT_50ppi.jpg`: full size, RGB, 50 pixels per inch at actual size (a 40 ft banner is 24000 x 6000 px). This is the file to print on flex or vinyl.
- `*_VECTOR_1to10_scale.pdf`: the same design as a vector PDF at 1:10 scale (a 30 x 10 ft banner is a 36 x 12 in page). Scale it up 1000%. Patterns stay sharp at any size.
- No bleed or hems are added. The artwork runs edge to edge, and nothing important is within 3 in of an edge. Add hem or eyelet allowance at the print shop.
- The logo is the supplied 1065 px PNG. At banner sizes it prints soft (about 10 to 25 px per inch). Swap in a vector or high-resolution logo if one exists.

## Rebuild
```
node event-prints/render.mjs preview <dir>             # small previews
node event-prints/render.mjs print out/PRINTS/LOLFEST_EVENT_PRINTS [ids]
python3 event-prints/proofs.py <preview dir> <out dir>  # proof sheets
```
Designs live in `prints.html` (drawn in inches). Ids: B40_1, B30_1..3, B20_1..2, BOX1..6_FRONT, BOX1..6_SIDE.

## Main screen loops (MID LED, 2560 x 1792)
Six 15-second seamless loops in the same six styles as the boxes: Sunburst, Afro Pattern, Equalizer, Soundwaves, Chevron Rise, Halftone Heat. Motion runs at 120 BPM (30 beats per loop), 25 fps, H.264, no audio; a PNG still of each is included.
```
node event-prints/render_screens.mjs out/LED/LOLFEST_MAIN_SCREEN_PRINT_SERIES [M1..M6] [--still]
```
Designs live in `screens.html`; shared pattern code is in `motifs.js` (also used by `prints.html`).

## Vendor banners, 10 x 4 ft (samples)
Three layouts: A Split, B Afro Frame, C Equalizer (ids V1, V2, V3). The vendor's own logo sits in the middle on a white plate, unaltered: put it in `event-prints/vendor_logos/<slug>.png` (git-ignored) and render with `Q=vlogo=<slug> SUFFIX=__<NAME> node event-prints/render.mjs print <dir> V1 V2 V3`. With no logo, `?name=` sets the vendor name in type instead.

Final template: **B, Afro Frame (V2)**. Add `&vbg=<hex>` to `Q` when a vendor's logo is drawn on a coloured background (e.g. `vbg=000000` for a black logo) so the centre plate matches it:
```
Q="vlogo=johnny-kings-food&vbg=000000" SUFFIX=__JOHNNY_KINGS_FOOD node event-prints/render.mjs print out/PRINTS/LOLFEST_VENDOR_BANNERS_FINAL V2
```

## Vendor posters, A2 portrait (samples)
Four layouts: A Afro Frame, B Split, C Equalizer, D Soundwaves (ids P1 to P4), with the vendor logo in the centre panel. Drawn in 0.1 in units; print JPG at 150 ppi (2480 x 3508) and a vector PDF at actual A2 size.
```
Q="vlogo=nosh-by-tipsy" SUFFIX=__NOSH_BY_TIPSY node event-prints/render.mjs print out/PRINTS/LOLFEST_VENDOR_POSTER_SAMPLES P1 P2 P3 P4
```

## Vendor posters, A2 portrait (FINAL: template D, id P5)
Soundwaves template plus a VENDOR tag, the event details (DECEMBER 13, 2026 / EAGLE SQUARE, ABUJA),
GET TICKETS AT + WIZKID.TIX.AFRICA, and all 16 sponsor logos as supplied (client display order, equal optical area,
no effects; Soundcity gets a soft light behind it, no box). The ticket pill is sized to its text.
```
Q="vlogo=<slug>&vbg=<hex>" SUFFIX=__<NAME> node event-prints/render.mjs preview|print out/PRINTS/LOLFEST_VENDOR_POSTERS_FINAL P5
```

## Vendor banner 10x4, logo-only (id V4)
Template B frame with the LOL logo in the middle and no vendor plate.
`node event-prints/render.mjs preview|print out/PRINTS/LOLFEST_VENDOR_BANNER_LOGO_ONLY V4`
