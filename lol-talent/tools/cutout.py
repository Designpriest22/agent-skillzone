"""Cut each talent out of their photo and grade it black & white like the headline flyer.
    python3 tools/cutout.py <photos dir>  -> assets/cut/<slug>.png (RGBA, grayscale)"""
import sys, glob, os, re
import numpy as np
from PIL import Image, ImageOps, ImageFilter
import pillow_heif
from rembg import remove, new_session
from scipy import ndimage as ndi
pillow_heif.register_heif_opener()
HUMAN = {'big-03', 'dj-obidi', 'psycho-yp', 'dj-macqueen'}   # clothing close to the backdrop: person model does better
sess, hsess = new_session('isnet-general-use'), new_session('u2net_human_seg')
ONLY = set(sys.argv[2:])
slug = lambda f: re.sub(r'[^a-z0-9]+', '-', os.path.splitext(os.path.basename(f))[0].lower()).strip('-')
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*'))):
    if ONLY and slug(f) not in ONLY: continue
    im = ImageOps.exif_transpose(Image.open(f)).convert('RGB')
    if max(im.size) > 2400: im.thumbnail((2400, 2400), Image.LANCZOS)
    a = np.asarray(remove(im, session=hsess if slug(f) in HUMAN else sess, only_mask=True)).astype(float) / 255
    a = np.clip((a - .25) / .5, 0, 1)                                     # firm edge: no see-through clothing
    a = np.maximum(a, ndi.binary_fill_holes(a > .5).astype(float))
    # keep the largest connected subjects (duos keep both), drop specks and watermarks
    m = a > .5; lab, n = ndi.label(m)
    if n:
        sz = ndi.sum(m, lab, range(1, n + 1)); keep = np.zeros(n + 1, bool); keep[1:] = sz > sz.max() * (.35 if slug(f) == 'dj-macqueen' else .12); a = a * keep[lab]
    g = np.asarray(im.convert('L')).astype(float) / 255
    sel = a > .5
    lo, hi = np.percentile(g[sel], 2), np.percentile(g[sel], 99.5)
    g = np.clip((g - lo) / (hi - lo), 0, 1); g = g ** 1.08            # gentle contrast, like the headline photo
    out = Image.fromarray(np.dstack([(g * 236 + 8).astype('uint8')] * 3 + [(a * 255).astype('uint8')]), 'RGBA')
    out = out.crop(out.getbbox()); out.save(f'assets/cut/{slug(f)}.png'); print(slug(f), out.size)
