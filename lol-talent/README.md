# Live Out Loud × Wizkid: talent flyers

1600×2000 (4:5) flyers built on the headline flyer's layout. The talent's name replaces the WIZKID wordmark, and the black-and-white cut-out replaces his photo. LIVE / ABUJA, 13 DEC, the LOL logo, tickets, venue and the full sponsor strip stay the same.

- `talent.json`: slug to display name (edit names here)
- `tools/cutout.py <photos dir> [slug ...]`: cuts out and grades each photo into `assets/cut/` (`pip install rembg onnxruntime pillow-heif scipy`)
- `flyer.html?name=…&img=<slug>`: the template
- `node render.mjs [slug ...]`: writes `out/LOLFEST_TALENT_<NAME>_1600x2000.png/.jpg`

Talent photos, cut-outs and rendered flyers are git-ignored (public repo, line-up not yet public).
