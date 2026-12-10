# Live Out Loud × Wizkid: talent flyers

1600×2000 (4:5) flyers built on the headline flyer's layout. The talent's name replaces the WIZKID wordmark, and the black-and-white cut-out replaces his photo. LIVE / ABUJA, 13 DEC, the LOL logo, tickets, venue and the full sponsor strip stay the same.

- `talent.json`: slug to display name (edit names here)
- `tools/cutout.py <photos dir> [slug ...]`: cuts out and grades each photo into `assets/cut/` (`pip install rembg onnxruntime pillow-heif scipy`)
- `flyer.html?name=…&img=<slug>`: the template
- `node render.mjs [slug ...]`: writes `out/LOLFEST_TALENT_<NAME>_1600x2000.png/.jpg`

Talent photos, cut-outs and rendered flyers are git-ignored (public repo, line-up not yet public).

## Stories
`node render.mjs --story` writes `out/story/LOLFEST_TALENT_<NAME>_STORY_1080x1920.png/.jpg`. The same layout sits centred on a 9:16 canvas, which leaves about 285 px clear at the top and bottom for the Instagram and WhatsApp UI.
