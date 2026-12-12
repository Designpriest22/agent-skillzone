# LOL FEST — LED screen content package

Production-ready content for the seven stage LED surfaces, built from the supplied screen specification. Screen sizes are exactly as specified and none were changed.

| Screen | File tag | Size (W × H) |
|---|---|---|
| MID SCREEN (blue) | `MID_2560x1792` | 2560 × 1792 |
| LEFT SIDE (pink) | `SIDE_LEFT_2048x1792` | 2048 × 1792 |
| LEFT FINGER (yellow) | `FINGER_LEFT_384x1792` | 384 × 1792 |
| RIGHT SIDE (pink) | `SIDE_RIGHT_2048x1792` | 2048 × 1792 |
| RIGHT FINGER (yellow) | `FINGER_RIGHT_384x1792` | 384 × 1792 |
| IMAG LEFT | `IMAG_LEFT_1280x2048` | 1280 × 2048 |
| IMAG RIGHT | `IMAG_RIGHT_1280x2048` | 1280 × 2048 |

## Folder structure (`out/LED/LOLFEST_LED_PACKAGE/`)
```
00_SCREEN_MAP.png                 pixel map / stage order used for the cross-screen motion
README.md, CONCEPTS.md            this file + concept book (concept, direction, keyframes, motion, 7-screen adaptation)
01_MAIN_LOGO_LOOPS/               6 logo animations, 15 s
02_WIZKID_FEATURES/               ICONIC, SUPERSTAR, AFROBEATS, HEADLINER, 15 s
03_TALENT_WALK_ONS/               one walk-on per confirmed act, 10 s (17 acts incl. Wizkid)
04_FESTIVAL_LOOPS/                10 festival animations, 15 s
05_STORYBOARDS/                   one keyframe sheet per animation (6 frames, all seven screens)
```
Each animation folder holds eight files: one per screen (`<NAME>__<SCREEN>_<W>x<H>.mp4`) plus `<NAME>__STAGE_PREVIEW_2496x512.mp4`, a review-only view of the whole stage.

## File spec
- H.264 High profile, 4:2:0, BT.709, 25 fps, CRF 16 (near-visually-lossless), keyframe every second, no audio.
- Rendered at native resolution. Nothing is scaled, stretched or cropped.
- All seven screen files of one animation are frame-locked: same length, same frame count, same start. Put them on the same cue/layer group in the media server (Resolume, Disguise, Pixera, Watchout, etc.) and trigger them together.
- Every animation opens from black and closes to black, so cues can loop, chain or cut without a flash.
- Timing is 125 BPM (12 frames per beat). It sits comfortably under DJ sets, and Resolume's BPM sync can retime the clips to the live tempo.
- Need HAP for the media server? Convert each file with `ffmpeg -i in.mp4 -c:v hap -format hap_q out.mov`. ProRes uses `-c:v prores_ks -profile:v 3`.

## Assumptions to confirm with the LED / video team
1. **Stage order.** The cross-screen motion assumes, left to right as the audience sees it: IMAG L · FINGER L · SIDE L · MID · SIDE R · FINGER R · IMAG R, with the 1792-high screens vertically centred. If the fingers sit elsewhere, each screen still works on its own, and the order is one line in `led/concepts.js` for a re-render.
2. **Side screens are pill-shaped.** Full rectangles are delivered. Key content stays inside the central ellipse, so the bulb-ring mask crops nothing important.
3. **IMAG screens normally carry the live camera.** The IMAG files are for walk-ins, changeovers and between-set moments.

## Copy rules applied
Only the brief's word list, the Wizkid feature titles, the WIZKID wordmark and the confirmed talent names appear. No venue, date, time, ticket, sponsor, URL, handle, footer or caption appears in any visual. The engine (`T()` in `led/concepts.js`) refuses to render any other word.

## Rebuilding
```
bash led/build_all.sh                 # everything (about 75 min on 4 CPUs)
bash led/build_all.sh L3 W2 dj-roomie # selected animations / talent slugs
bash led/storyboards.sh               # keyframe sheets
open led/led.html?c=L1                # live preview of the whole stage in a browser (serve the repo root)
```
Talent photos: put each act's cut-out at `led/talent_photos/<slug>.png` (slugs as in `led/talent.json`) and re-run that slug. The cut-out then appears on MID in front of the name.

## Rights
The Wizkid photographs and the WIZKID wordmark are used as supplied by the client. Confirm usage clearance with Wizkid's management before the show. Talent names come from the confirmed talent-flyer list. Confirm the line-up is final before playback.
