"""
Paper-cut treatment for ZANKUVERSE.
Turns a matted cut-out (RGBA from assets/proc) into layered cut-paper:
 - luminance posterised into flat 'paper' layers (concept palette, dark->light)
 - soft shadow cast between stacked layers for depth
 - cream paper edge + thin keyline around the whole silhouette
 - faint paper grain
Faces stay recognisable: enough layers to keep facial structure.
Run: python3 tools/papercut.py            (regenerates all paper-cut assets)
"""
import numpy as np
from PIL import Image, ImageFilter
import os
P = 'assets/proc/'

def _g(a, r):
    return np.asarray(Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).filter(
        ImageFilter.GaussianBlur(r)), float)/255

def _hex(h):
    h = h.lstrip('#'); return np.array([int(h[i:i+2],16) for i in (0,2,4)], float)

def _shift(mask, dx, dy):
    out = np.zeros_like(mask)
    h, w = mask.shape
    xs0, xs1 = max(0,dx), min(w, w+dx); xd0, xd1 = max(0,-dx), min(w, w-dx)
    ys0, ys1 = max(0,dy), min(h, h+dy); yd0, yd1 = max(0,-dy), min(h, h-dy)
    out[ys0:ys1, xs0:xs1] = mask[yd0:yd1, xd0:xd1]
    return out

def papercut(src, colors, rim='#f3ecdb', key='#1a1512', rim_px=14, key_px=3,
             sh_off=(10,12), sh_blur=7, sh_str=0.42, grain=0.05, smooth=1.2,
             pre_lo=0.02, pre_span=0.9, pre_gamma=0.85, local=120, out_shadow=True):
    im = Image.open(P+src).convert('RGBA')
    arr = np.asarray(im, float)
    rgb, a = arr[...,:3], arr[...,3]/255
    al = a > 0.5
    # luminance + LOCAL CONTRAST so dark faces keep structure before banding
    Lim = Image.fromarray((np.clip(
        0.299*rgb[...,0]+0.587*rgb[...,1]+0.114*rgb[...,2],0,255)).astype('uint8'),'L')
    if local:
        Lim = Lim.filter(ImageFilter.UnsharpMask(5, local))
    L = np.asarray(Lim, float)/255
    L = _g(L, smooth)
    # shadow-lift / normalise WITHIN the subject so the face spreads across bands
    if al.any():
        lo = np.quantile(L[al], 0.04); hi = np.quantile(L[al], 0.985)
        L = np.clip((L - max(lo, pre_lo)) / max(hi-lo, 1e-3), 0, 1) ** pre_gamma
    K = len(colors)
    # even banding by quantiles within the subject
    qs = np.quantile(L[al], np.linspace(0,1,K+1))
    qs[0], qs[-1] = -1, 2
    idx = np.clip(np.digitize(L, qs[1:-1]), 0, K-1)
    cols = np.array([_hex(c) for c in colors])
    out = cols[idx].copy()
    # layered shadow: each lighter band (>=k) sits on top & shadows lower bands
    dx, dy = sh_off
    for k in range(1, K):
        upper = (idx >= k) & al
        sh = _g(_shift(upper.astype(float), dx, dy), sh_blur)
        sh = sh * (~upper) * al * sh_str
        out = out * (1 - sh[...,None])            # darken lower paper under the edge
    # faint grain
    if grain:
        n = np.random.default_rng(5).normal(0, 1, L.shape)
        out = np.clip(out*(1 + n[...,None]*grain), 0, 255)
    # ---- build silhouette with cream rim + keyline ----
    am = Image.fromarray((al*255).astype('uint8'),'L')
    rim_m = np.asarray(am.filter(ImageFilter.MaxFilter(2*rim_px+1)),float)/255
    key_m = np.asarray(am.filter(ImageFilter.MaxFilter(2*(rim_px+key_px)+1)),float)/255
    rimc, keyc = _hex(rim), _hex(key)
    H, W = L.shape
    canvas = np.zeros((H, W, 3), float)
    acc = np.zeros((H, W), float)
    # keyline (outermost), then rim, then the paper art
    canvas = np.where(key_m[...,None]>.5, keyc, canvas); acc = np.maximum(acc, key_m)
    canvas = np.where(rim_m[...,None]>.5, rimc, canvas); acc = np.maximum(acc, rim_m)
    canvas = np.where(al[...,None], out, canvas);        acc = np.maximum(acc, a)
    # soft anti-aliased outer alpha
    outer = _g(acc, 0.8)
    rgba = np.dstack([np.clip(canvas,0,255).astype('uint8'), (np.clip(outer,0,1)*255).astype('uint8')])
    return Image.fromarray(rgba, 'RGBA')

def papercut_photo(src, ncolors=11, blur=1.4, sharp=90, grain=0.045):
    """Flat 'cut-paper' version of a rectangular colour photo: smooth into
    clean regions, quantise to a few flat paper colours, keep crisp edges.
    CSS adds the cream border / drop shadow / torn edge."""
    im = Image.open(src).convert('RGB').filter(ImageFilter.GaussianBlur(blur))
    im = im.filter(ImageFilter.UnsharpMask(3, sharp))
    q = im.quantize(colors=ncolors, method=Image.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
    arr = np.asarray(q, float)
    if grain:
        n = np.random.default_rng(3).normal(0,1,arr.shape[:2])[...,None]
        arr = np.clip(arr*(1+n*grain),0,255)
    return Image.fromarray(arr.astype('uint8'))

def save(im, name): im.save(P+name); print('  ->', name, im.size)

if __name__ == '__main__':
    print('paper-cut portraits...')
    # C01 — warm newsprint paper tones (+ an ember top light)
    save(papercut('blk-cut.png',
        ['#171310','#3c362e','#726a58','#b3a789','#ece0c4'],
        sh_off=(11,13), sh_str=0.46), 'blk-paper-warm.png')
    # C02 — cobalt-blue paper layers
    save(papercut('crm-cut.png',
        ['#070d33','#1b2f86','#3f6ad2','#86a9ef','#dde8ff'], rim='#eaf0ff', key='#0a1140',
        sh_off=(12,14), sh_str=0.5, pre_gamma=0.52, local=170), 'crm-paper-blue.png')
    # C03 — monochrome paper (green comes from the layout)
    save(papercut('blk-cut.png',
        ['#121210','#39382f','#6f6b5c','#aaa08c','#ebe6d6'],
        rim='#efe9da', key='#121210', sh_off=(10,12), sh_str=0.44), 'blk-paper-mono.png')
    # C04 — red / ember paper
    save(papercut('red-cut.png',
        ['#230608','#6f0f1c','#c62b2a','#ef9a46','#f6e6c6'], rim='#f5e7c7', key='#1b0a08',
        sh_off=(11,13), sh_str=0.48), 'red-paper-warm.png')
    # C05 — cream/full paper + red paper inset
    save(papercut('crm-cut.png',
        ['#241a12','#6a4a2c','#9c8152','#cdb98a','#f3ecd7'], rim='#f6efdd', key='#201a12',
        sh_off=(11,13), sh_str=0.45, pre_gamma=0.52, local=170), 'crm-paper-cream.png')
    save(papercut('red-cut.png',
        ['#230608','#6f0f1c','#c62b2a','#ef9a46','#f6e6c6'], rim='#f6efdd', key='#201210',
        sh_off=(10,12), sh_str=0.46), 'red-paper-red.png')
    print('paper-cut lagos...')
    save(papercut_photo('assets/src/lagos-canoes.jpg', ncolors=12), 'can-paper.jpg')
    save(papercut_photo('assets/src/lagos-statues.jpg', ncolors=10), 'sta-paper.jpg')
    save(papercut_photo('assets/src/lagos-theatre.jpg', ncolors=11), 'the-paper.jpg')
    save(papercut_photo('assets/src/lagos-skyline.jpg', ncolors=10), 'sky-paper.jpg')
    print('done.')
