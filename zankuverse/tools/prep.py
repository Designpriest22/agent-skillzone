"""
ZANKUVERSE asset treatments.
Builds cut-outs (alpha mattes), xerox halftones, duotones, high-contrast mono
and punchy colour versions of the real Zlatan + Lagos photographs.
No generative AI on faces -- every pixel comes from the uploaded photos.
Run:  python3 tools/prep.py
"""
import numpy as np
from PIL import Image, ImageFilter, ImageOps, ImageChops, ImageDraw
import os

SRC, OUT = 'assets/src/', 'assets/proc/'
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- helpers
def load(name):
    return Image.open(SRC + name).convert('RGB')

def up(im, scale):
    return im.resize((int(im.width*scale), int(im.height*scale)), Image.LANCZOS)

def smooth(x, a, b):
    t = np.clip((x - a) / (b - a + 1e-9), 0, 1)
    return t * t * (3 - 2 * t)

def gauss(a, r):
    return np.asarray(Image.fromarray((a*255).astype('uint8')).filter(
        ImageFilter.GaussianBlur(r)), float) / 255

from scipy import ndimage
def _fill_holes(subj):
    """Fill enclosed interior holes (e.g. a silver pendant that matches the
    background colour) while leaving the exterior background untouched."""
    return ndimage.binary_fill_holes(subj)

def _keep_largest(subj, min_frac=0.004):
    """Drop detached specks; keep the main subject blob(s)."""
    lab, n = ndimage.label(subj)
    if n <= 1:
        return subj
    sizes = ndimage.sum(np.ones_like(lab), lab, range(1, n+1))
    big = sizes.max()
    keep = {i+1 for i, s in enumerate(sizes) if s >= max(big*0.08, subj.size*min_frac)}
    return np.isin(lab, list(keep))

def matte(name, bg, T, feather=1.6, erode=1, close=4, open_=1, fill_holes=True, ramp=26):
    """Matte by colour distance to MEASURED background colours, then recover
    enclosed interior holes. Clean because skin/clothing sit >100 from these
    backgrounds; only bg-coloured interior bits (pendant) need hole-filling."""
    im = load(name)
    arr = np.asarray(im, float)
    seeds = np.array([np.array(c, float) for c in bg])
    dist = np.min(np.sqrt(((arr[:, :, None, :] - seeds[None, None]) ** 2).sum(-1)), axis=2)
    subj = dist > T
    if fill_holes:
        subj = _fill_holes(subj)
    ai = Image.fromarray(subj.astype('uint8')*255, 'L')
    if open_:                                           # drop stray bg specks
        ai = ai.filter(ImageFilter.MinFilter(2*open_+1)).filter(ImageFilter.MaxFilter(2*open_+1))
    if close:                                           # close small gaps
        ai = ai.filter(ImageFilter.MaxFilter(2*close+1)).filter(ImageFilter.MinFilter(2*close+1))
    subj2 = np.asarray(ai) > 127
    subj2 = _keep_largest(subj2)                        # drop detached specks
    if fill_holes:
        subj2 = _fill_holes(subj2)                      # re-fill after morphology
    ai = Image.fromarray(subj2.astype('uint8')*255, 'L')
    if erode:                                           # pull in bg halo
        ai = ai.filter(ImageFilter.MinFilter(2*erode+1))
    hard = np.asarray(ai, float)/255
    a = np.clip((gauss(hard, feather) - 0.42) / 0.32, 0, 1)   # feathered edge
    rgba = np.dstack([arr.astype('uint8'), (a*255).astype('uint8')])
    return Image.fromarray(rgba, 'RGBA')

def lum(im):
    return np.asarray(im.convert('L'), float) / 255

def screen(l, cell=6, angle=45):
    """halftone dot screen -> bool (True=paper)."""
    h, w = l.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    a = np.deg2rad(angle)
    u = (xx*np.cos(a) + yy*np.sin(a)) / cell
    v = (-xx*np.sin(a) + yy*np.cos(a)) / cell
    d = np.hypot(u-np.round(u), v-np.round(v)) / .7071
    return l > (1 - d) ** .9

def halftone_rgba(rgba, cell=6, lo=.03, span=.6, gamma=.8, ink=(18,16,15), paper=(244,238,228)):
    a = np.asarray(rgba)[..., 3]
    g = np.asarray(rgba.convert('L'), float) / 255
    g = np.clip((g-lo)/span, 0, 1) ** gamma
    pap = screen(g, cell)
    rgb = np.where(pap[..., None], np.array(paper), np.array(ink)).astype('uint8')
    return Image.fromarray(np.dstack([rgb, a]), 'RGBA')

def halftone_jpg(im, cell=6, lo=.04, span=.62, gamma=.85, ink=(16,15,14), paper=(238,232,222)):
    g = lum(im); g = np.clip((g-lo)/span, 0, 1) ** gamma
    pap = screen(g, cell)
    rgb = np.where(pap[..., None], np.array(paper), np.array(ink)).astype('uint8')
    return Image.fromarray(rgb)

def duotone(im, shadow, mid, high, lo=.02, span=.5, gamma=.8):
    g = lum(im); g = np.clip((g-lo)/span, 0, 1) ** gamma
    stops = np.array([shadow, mid, high], float)
    loo = np.clip(g*2, 0, 1)[..., None]; hi = np.clip(g*2-1, 0, 1)[..., None]
    duo = stops[0]*(1-loo) + stops[1]*loo
    duo = duo*(1-hi) + stops[2]*hi
    return Image.fromarray(duo.astype('uint8'))

def duotone_rgba(rgba, shadow, mid, high, **kw):
    a = np.asarray(rgba)[..., 3]
    d = duotone(rgba.convert('RGB'), shadow, mid, high, **kw)
    return Image.fromarray(np.dstack([np.asarray(d), a]), 'RGBA')

def mono(im, lo=.06, span=.74, gamma=1.05, sharp=130):
    im = im.filter(ImageFilter.UnsharpMask(3, sharp))
    g = lum(im); g = np.clip((g-lo)/span, 0, 1) ** gamma
    return Image.fromarray((g*235+8).astype('uint8'))

def punchy(im, sat=1.35, contrast=1.18, sharp=140):
    im = im.filter(ImageFilter.UnsharpMask(3, sharp))
    from PIL import ImageEnhance
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    return im

def save(im, name):
    p = OUT + name
    im.save(p)
    print('  ->', name, im.size, im.mode)

# ---------------------------------------------------------------- PORTRAITS
print('portraits...')
# zlatan-black : mottled teal/gold bg, dark subject -> cut-out
blk = matte('zlatan-black.jpg',
            bg=[(164,180,155),(142,171,161),(150,155,140),(152,156,149),(137,133,126),(130,150,150),(170,172,158)],
            T=78, feather=1.6, erode=1, close=4, open_=1)
save(blk, 'blk-cut.png')
save(halftone_rgba(up(blk, 1.6), cell=7, lo=.02, span=.52, gamma=.78), 'blk-half.png')
save(duotone_rgba(blk, (16,24,20), (28,150,90), (224,255,120), lo=.02, span=.52, gamma=.8), 'blk-duo-green.png')
save(duotone_rgba(blk, (10,14,40), (40,70,230), (210,225,255)), 'blk-duo-blue.png')

# zlatan-cream : green bg, bright suit + brown face -> cut-out (full body)
crm = matte('zlatan-cream.jpg', bg=[(5,74,46),(14,52,37),(17,60,40),(8,81,47),(20,58,38)], T=58, feather=1.7, erode=1, close=5, open_=1)
save(crm, 'crm-cut.png')
save(duotone_rgba(crm, (8,12,36), (36,74,224), (214,228,255), lo=.03, span=.55, gamma=.82), 'crm-duo-blue.png')
save(duotone_rgba(crm, (30,6,10), (205,36,42), (255,226,180), lo=.03, span=.55), 'crm-duo-red.png')
save(halftone_rgba(up(crm,1.5), cell=7, lo=.05, span=.6, gamma=.82), 'crm-half.png')

# zlatan-red : red bg -> cut-out
red = matte('zlatan-red.jpg', bg=[(177,0,11),(166,0,13),(222,20,16),(212,2,13),(200,10,14),(150,2,10)], T=80, feather=1.5, erode=1, close=4, open_=1)
save(up(red,1.8), 'red-cut.png')
save(halftone_rgba(up(red,2.0), cell=6, lo=.02, span=.5, gamma=.74), 'red-half.png')
save(duotone_rgba(up(red,1.8), (28,4,8), (200,30,36), (255,214,120)), 'red-duo.png')
save(duotone_rgba(up(red,1.8), (18,22,16), (36,150,80), (235,255,140), lo=.02,span=.52), 'red-duo-green.png')

# ---------------------------------------------------------------- LAGOS
print('lagos...')
sky = load('lagos-skyline.jpg'); sta = load('lagos-statues.jpg')
the = load('lagos-theatre.jpg'); can = load('lagos-canoes.jpg')

save(mono(up(sky,2.4)), 'sky-mono.jpg')
save(halftone_jpg(up(sky,2.4), cell=6), 'sky-half.jpg')
save(duotone(up(sky,2.4), (6,10,34),(38,70,210),(210,224,255), lo=.02,span=.5), 'sky-duo-blue.jpg')

save(mono(up(sta,2.2)), 'sta-mono.jpg')
save(halftone_jpg(up(sta,2.2), cell=6), 'sta-half.jpg')
save(duotone(up(sta,2.2), (6,10,34),(40,74,214),(214,228,255)), 'sta-duo-blue.jpg')
save(duotone(up(sta,2.2), (14,20,16),(30,150,86),(228,255,130), lo=.02,span=.5), 'sta-duo-green.jpg')

save(mono(up(the,2.6)), 'the-mono.jpg')
save(halftone_jpg(up(the,2.6), cell=6), 'the-half.jpg')
save(duotone(up(the,2.6), (8,10,30),(44,66,210),(206,222,255)), 'the-duo-blue.jpg')

save(punchy(up(can,2.3)), 'can-punchy.jpg')
save(halftone_jpg(up(can,2.3), cell=6), 'can-half.jpg')
save(mono(up(can,2.3)), 'can-mono.jpg')

print('prep done.')
