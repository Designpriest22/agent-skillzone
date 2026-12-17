"""Large-format banners from the painted key art.

usage: python3 banners.py <workdir> <outdir> [names...]
<workdir> holds src/art_red.png, src/art_wide.png (the supplied key art), art_red_mask.png (rembg mask)
and tex/*.jpg (painted wall + machine panel textures). Sizes (px @ print ppi):
  30x10 ft -> 10800x3600 (30 ppi)   8x4 ft -> 5760x2880 (60 ppi)   flag 4x15 ft -> 2400x9000 (50 ppi)
"""
import os, sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
Image.MAX_IMAGE_PIXELS = None
WK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ONLY = sys.argv[3:]
D = os.path.dirname(os.path.abspath(__file__)); A = D + '/../assets/'
ANTON = A + 'fonts/Anton.ttf'
CREAM = (236, 226, 208)
KAL = Image.open(A + 'kal.png').convert('RGBA')
SPONS = Image.open(A + 'spons_nospade.png').convert('RGBA')

# ------------------------------------------------------------------ assets cut from the key art
def cached(name, fn):
    p = f'{WK}/cut_{name}.png'
    if not os.path.exists(p): fn().save(p)
    return Image.open(p).convert('RGBA')

def _red():
    return np.array(Image.open(f'{WK}/src/art_red.png').convert('RGB'))
def _mask():
    return np.array(Image.open(f'{WK}/art_red_mask.png').convert('L')).astype(np.float32) / 255

def cut_char():
    a = _red(); m = _mask(); H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    r, g, b = [a[..., i].astype(np.float32) for i in range(3)]
    title_key = (r > 150) & (g < 90) & (b < 90)
    m[(xx > 2745) & (yy < 1250)] = 0
    m[(yy >= 1250) & (xx > 2600)] = 0
    m[(yy >= 1250) & (xx > 2520) & title_key] = 0
    m = np.clip((m - 0.12) / 0.6, 0, 1)
    m = cv2.GaussianBlur(m, (0, 0), 1.2)
    im = Image.fromarray(np.dstack([a, (m * 255).astype(np.uint8)]), 'RGBA')
    return im.crop(im.getchannel('A').point(lambda v: 255 if v > 30 else 0).getbbox())

def cut_title_red():
    a = _red(); m = _mask(); H, W = m.shape
    yy, xx = np.mgrid[0:H, 0:W]
    keep = (xx > 2480) & (yy > 330) & (yy < 2180) & ~((xx < 2745) & (yy < 1250))
    r, g, b = [a[..., i].astype(np.float32) for i in range(3)]
    red = np.clip((r - np.maximum(g, b) - 60) / 70, 0, 1) * np.clip((r - 120) / 60, 0, 1)
    al = np.clip(np.maximum(m * 1.15 - 0.1, red), 0, 1) * keep
    al = np.where(al > 0.25, al, 0)
    im = Image.fromarray(np.dstack([a, (al * 255).astype(np.uint8)]), 'RGBA')
    return im.crop(im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox())

def cut_wide(region, kind):
    a = np.array(Image.open(f'{WK}/src/art_wide.png').convert('RGB'))
    x0, y0, x1, y1 = region; c = a[y0:y1, x0:x1].astype(np.float32)
    mn, mx = c.min(2), c.max(2)
    if kind == 'cream':
        al = np.clip((mn - 105) / 70, 0, 1)
    else:   # black brush lettering on the red wall
        al = np.clip((72 - mx) / 34, 0, 1)
    al = cv2.morphologyEx(al, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    rgb = c if kind == 'cream' else np.minimum(c, 40)
    im = Image.fromarray(np.dstack([rgb.astype(np.uint8), (al * 255).astype(np.uint8)]), 'RGBA')
    return im.crop(im.getchannel('A').point(lambda v: 255 if v > 60 else 0).getbbox())

def clean(im, min_area, keep_fn=None):
    """Drop speckles and stray pieces: keep connected components above min_area (and passing keep_fn)."""
    a = np.array(im); al = a[..., 3]
    n, lab, st, _ = cv2.connectedComponentsWithStats((al > 50).astype(np.uint8), 8)
    keep = np.zeros(n, bool)
    for i in range(1, n):
        x, y, w, h, ar = st[i]
        keep[i] = ar >= min_area and (keep_fn is None or keep_fn(x, y, w, h, al.shape))
    m = keep[lab].astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    a[..., 3] = np.minimum(al, m)
    out = Image.fromarray(a, 'RGBA')
    return out.crop(out.getchannel('A').point(lambda v: 255 if v > 50 else 0).getbbox())

def _tred():
    im = cut_title_red(); a = np.array(im).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h, w = a.shape[:2]; xx = np.arange(w)[None, :]
    notred = (r - np.maximum(g, b)) < 50
    a[..., 3] *= ~((xx < w * 0.08) & notred)          # elbow of the character at the left edge
    yy = np.arange(h)[:, None]
    a[..., 3] *= ~((xx < w * 0.125) & (yy < h * 0.56))   # fist fragment
    a[..., 3] *= ~(xx > w * 0.96)
    return clean(Image.fromarray(a.astype(np.uint8), 'RGBA'), 1500)

def _tblk():
    im = cut_wide((3450, 640, 5900, 2330), 'black'); a = np.array(im)
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w]
    a[..., 3][(xx > w * 0.86) & (yy > h * 0.5)] = 0
    a[..., 3][(xx > w * 0.8) & (yy > h * 0.7)] = 0   # machine panel bottom-right
    a[..., 3][xx > w * 0.965] = 0
    a[..., 3][xx < w * 0.035] = 0                     # end of the gun barrel
    return clean(Image.fromarray(a, 'RGBA'), 2500)

CHAR = cached('char', cut_char)
TRED = cached('title_red5', _tred)
ODU = cached('odu_cream', lambda: cut_wide((2700, 120, 5150, 720), 'cream'))
TBLK = cached('title_black5', _tblk)

# ------------------------------------------------------------------ painted wall
def tex(name):
    return Image.open(f'{WK}/tex/{name}.jpg').convert('RGB')

def wall(w, h, names, tile, seed, tone=1.0, sat=1.0):
    """Quilt painted-wall tiles (random flips, feathered overlaps) into a w x h plate."""
    r = np.random.default_rng(seed)
    acc = np.zeros((h, w, 3), np.float32); wt = np.zeros((h, w, 1), np.float32)
    step = int(tile * 0.7)
    fe = np.minimum(np.linspace(0, 1, tile), np.linspace(1, 0, tile)); fe = np.clip(fe / 0.18, 0, 1)
    F = (fe[:, None] * fe[None, :])[..., None] + 1e-3
    srcs = [np.array(tex(n).resize((tile, tile), Image.LANCZOS)).astype(np.float32) for n in names]
    for y in range(-step // 2, h, step):
        for x in range(-step // 2, w, step):
            t = srcs[r.integers(len(srcs))]
            if r.random() < 0.5: t = t[:, ::-1]
            if r.random() < 0.5: t = t[::-1, ::-1]
            x0, y0 = x + int(r.integers(-step // 6, step // 6)), y + int(r.integers(-step // 6, step // 6))
            ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(w, x0 + tile), min(h, y0 + tile)
            if ax1 <= ax0 or ay1 <= ay0: continue
            sl = (slice(ay0 - y0, ay1 - y0), slice(ax0 - x0, ax1 - x0))
            acc[ay0:ay1, ax0:ax1] += t[sl] * F[sl]; wt[ay0:ay1, ax0:ax1] += F[sl]
    img = acc / np.maximum(wt, 1e-3)
    g = img.mean(2, keepdims=True); img = g + (img - g) * sat
    return np.clip(img * tone, 0, 255)

def vignette(img, k=0.55, cx=0.5, cy=0.5):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h // 8, 0:w // 8].astype(np.float32)
    d = np.sqrt(((xx / (w / 8) - cx) * 1.0) ** 2 + ((yy / (h / 8) - cy) * (h / w) * 1.4) ** 2)
    v = cv2.resize(np.clip(1 - k * d ** 1.6, 0.25, 1), (w, h))
    return img * v[..., None]

def glow(img, cx, cy, rx, ry, inten, col=(255, 30, 20)):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h // 8, 0:w // 8].astype(np.float32)
    g = np.exp(-(((xx * 8 - cx) / rx) ** 2 + ((yy * 8 - cy) / ry) ** 2))
    g = cv2.resize(g, (w, h))[..., None]
    return img + g * inten * np.array(col, np.float32)

def to_img(arr):
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')

def machine_panel(w, h, which='mach1', crop=None):
    t = tex(which)
    if crop: t = t.crop(crop)
    t = t.resize((w, h), Image.LANCZOS).convert('RGBA')
    m = np.ones((h, w), np.float32)
    f = int(min(w, h) * 0.08)
    for i in range(f):
        v = (i / f) ** 1.5
        m[i, :] *= v; m[-1 - i, :] *= v; m[:, i] *= v; m[:, -1 - i] *= v
    t.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    return t

# ------------------------------------------------------------------ type + placement helpers
def put(cv, im, cx, cy, anchor='c'):
    x = int(cx - im.width / 2) if anchor in 'c' else int(cx) if anchor == 'l' else int(cx - im.width)
    cv.alpha_composite(im, (x, int(cy - im.height / 2)))

def fit(im, w=None, h=None):
    s = min(w / im.width if w else 1e9, h / im.height if h else 1e9)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def shadow(im, off, blur, op=0.75):
    a = im.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    s = Image.new('RGBA', (im.width + 4 * off, im.height + 4 * off), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (10, 0, 0, 255)); sh.putalpha(a)
    s.alpha_composite(sh, (2 * off + off, 2 * off + off)); s.alpha_composite(im, (2 * off, 2 * off))
    return s

def text(t, h, col=CREAM, track=0.04):
    f = ImageFont.truetype(ANTON, int(h * 1.35))
    l, tp, r, b = f.getbbox(t)
    tw = sum(f.getlength(c) for c in t) + track * h * (len(t) - 1)
    im = Image.new('L', (int(tw + h), int((b - tp) + h * 0.4)), 0); d = ImageDraw.Draw(im); x = h * 0.5
    for c in t:
        d.text((x, -tp + h * 0.2), c, font=f, fill=255); x += f.getlength(c) + track * h
    im = im.crop(im.getbbox())
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    # painted texture inside the letters (slight unevenness like the key art)
    n = np.random.default_rng(len(t)).random((im.height // 6 + 2, im.width // 6 + 2)).astype(np.float32)
    n = cv2.resize(n, im.size, interpolation=cv2.INTER_CUBIC)
    rgb = np.ones((im.height, im.width, 3), np.float32) * np.array(col, np.float32) * (0.88 + 0.14 * n)[..., None]
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.array(im)]), 'RGBA')

def dot(h, col=(220, 20, 25)):
    im = Image.new('RGBA', (h, h), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((0, 0, h - 1, h - 1), fill=col + (255,)); return im

def row(items, gap):
    w = sum(i.width for i in items) + gap * (len(items) - 1); h = max(i.height for i in items)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); x = 0
    for i in items: im.alpha_composite(i, (x, (h - i.height) // 2)); x += i.width + gap
    return im

def stack(items, gap, align='c'):
    w = max(i.width for i in items); h = sum(i.height for i in items) + gap * (len(items) - 1)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); y = 0
    for i in items:
        x = (w - i.width) // 2 if align == 'c' else 0 if align == 'l' else w - i.width
        im.alpha_composite(i, (x, y)); y += i.height + gap
    return im

def info_block(width, date_h, venue_h, align='c', url=False):
    items = [text('DEC. 18TH', date_h), text('OLD PARADE GROUND, ABUJA', venue_h, col=(240, 70, 60))]
    if url:
        items += [text('TICKETS: ODUMODUBLVCK.MYFLEXTICKETS.COM', int(venue_h * 0.62))]
    b = stack(items, int(venue_h * 0.35), align)
    return fit(b, w=width) if b.width > width else b

def spons(w):
    return fit(SPONS, w=w)

def kal(w):
    return fit(KAL, w=w)

def char(h=None, w=None, fade=0.0):
    c = fit(CHAR, w=w, h=h)
    if fade:
        a = np.array(c).astype(np.float32); hh = a.shape[0]
        yy = np.linspace(0, 1, hh)[:, None]
        a[..., 3] *= np.clip((1 - yy) / fade, 0, 1) ** 1.4
        c = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return c

def save(cv, name):
    cv = cv.convert('RGB')
    cv.save(f'{OUT}/{name}.jpg', quality=93, dpi=(30, 30))
    pv = cv.copy(); pv.thumbnail((2400, 2400)); pv.save(f'{OUT}/preview_{name}.jpg', quality=85)
    print('saved', name, cv.size); sys.stdout.flush()

def want(n): return not ONLY or n in ONLY

# ================================================================== 30 x 10 ft  (10800 x 3600)
BW, BH = 10800, 3600

def b1():   # the wide key art, extended with a machine bay carrying the info
    art = Image.open(f'{WK}/src/art_wide.png').convert('RGBA')
    art = fit(art, h=BH)                                   # 9000 x 3600
    base = wall(BW, BH, ['wall1', 'wall3', 'wall2'], 1600, 11, tone=0.8, sat=0.9)
    cv = to_img(vignette(base, 0.35, 0.8))
    ex = BW - art.width
    cv.alpha_composite(art, (0, 0))
    # feather the seam
    sx = art.width; f = 260
    seam = np.array(cv.crop((sx - f, 0, sx, BH))).astype(np.float32)
    bg = np.array(to_img(base[:, sx - f:sx])).astype(np.float32)
    ramp = np.linspace(0, 1, f)[None, :, None] ** 1.5
    cv.paste(Image.fromarray((seam * (1 - ramp) + bg * ramp).astype(np.uint8)), (sx - f, 0))
    pnl = machine_panel(int(ex * 1.05), int(BH * 0.3), 'mach2', (300, 0, 1408, 704))
    cv.alpha_composite(pnl, (BW - pnl.width, BH - pnl.height))
    put(cv, kal(int(ex * 0.62)), sx + ex / 2, BH * 0.12)
    ib = info_block(int(ex * 0.9), 480, 165)
    put(cv, shadow(ib, 12, 18), sx + ex / 2, BH * 0.38)
    put(cv, shadow(spons(int(ex * 0.86)), 8, 12), sx + ex / 2, BH * 0.6)
    return cv

def b2():   # red title key art + big date bay
    art = fit(Image.open(f'{WK}/src/art_red.png').convert('RGBA'), h=BH)   # 6300 x 3600
    base = wall(BW, BH, ['dark1', 'dark2'], 1700, 21, tone=0.95)
    base = glow(base, BW * 0.78, BH * 0.45, BW * 0.25, BH * 0.6, 0.18)
    cv = to_img(vignette(base, 0.3, 0.75))
    cv.alpha_composite(art, (0, 0))
    sx = art.width; f = 900
    seam = np.array(cv.crop((sx - f, 0, sx, BH))).astype(np.float32)
    bg = np.array(to_img(base[:, sx - f:sx])).astype(np.float32)
    ramp = np.linspace(0, 1, f)[None, :, None] ** 1.3
    cv.paste(Image.fromarray((seam * (1 - ramp) + bg * ramp).astype(np.uint8)), (sx - f, 0))
    ex = BW - sx; cx = sx + ex * 0.5
    put(cv, kal(int(ex * 0.26)), cx, BH * 0.085)
    put(cv, shadow(fit(ODU, w=int(ex * 0.88)), 14, 22), cx, BH * 0.32)
    put(cv, shadow(text('DEC. 18TH', 760), 16, 26), cx, BH * 0.56)
    put(cv, shadow(text('OLD PARADE GROUND, ABUJA', 210, col=(240, 70, 60)), 10, 16), cx, BH * 0.735)
    put(cv, shadow(spons(int(ex * 0.62)), 8, 12), cx, BH * 0.89)
    return cv

def b3():   # centre stage: character in the middle, name left, title right
    base = wall(BW, BH, ['dark2', 'dark1', 'wall2'], 1800, 31, tone=0.75, sat=0.95)
    base = glow(base, BW / 2, BH * 0.5, BW * 0.16, BH * 0.55, 0.32)
    cv = to_img(vignette(base, 0.5))
    for x, flip in [(0, False), (BW, True)]:
        p = machine_panel(int(BW * 0.17), BH, 'mach1', (0, 0, 560, 704))
        if flip: p = p.transpose(Image.FLIP_LEFT_RIGHT)
        cv.alpha_composite(p, (0 if not flip else BW - p.width, 0))
    c = char(h=int(BH * 0.98)); cv.alpha_composite(c, (int(BW / 2 - c.width * 0.5), BH - c.height))
    put(cv, shadow(fit(ODU, w=int(BW * 0.25)), 14, 22), BW * 0.2, BH * 0.33)
    put(cv, shadow(info_block(int(BW * 0.24), 330, 120), 12, 18), BW * 0.2, BH * 0.62)
    put(cv, shadow(fit(TRED, h=int(BH * 0.66)), 14, 24), BW * 0.79, BH * 0.4)
    put(cv, shadow(spons(int(BW * 0.2)), 8, 12), BW * 0.79, BH * 0.86)
    put(cv, kal(int(BW * 0.1)), BW * 0.2, BH * 0.1)
    return cv

def b4():   # title wall: giant black brush title on bright paint, character on the right
    base = wall(BW, BH, ['wall1', 'wall2', 'wall3'], 1500, 41, tone=0.92)
    cv = to_img(vignette(base, 0.35, 0.45))
    c = char(h=BH); cv.alpha_composite(c, (BW - c.width - int(BW * 0.02), 0))
    put(cv, fit(ODU, w=int(BW * 0.4)), BW * 0.33, BH * 0.12)
    put(cv, fit(TBLK, h=int(BH * 0.6)), BW * 0.33, BH * 0.55)
    ib = info_block(int(BW * 0.3), 300, 110); put(cv, shadow(ib, 10, 16), BW * 0.1 + ib.width / 2, BH * 0.86)
    put(cv, shadow(spons(int(BW * 0.24)), 8, 12), BW * 0.47, BH * 0.9)
    put(cv, kal(int(BW * 0.08)), BW * 0.06, BH * 0.1)
    return cv

def b5():   # machine bay: industrial panels across the wall, huge date
    base = wall(BW, BH, ['dark1', 'dark2'], 1700, 51, tone=0.85)
    cv = to_img(vignette(base, 0.3))
    for i, x in enumerate(range(0, BW, int(BW * 0.25))):
        p = machine_panel(int(BW * 0.27), int(BH * 0.62), ['mach1', 'mach2'][i % 2])
        cv.alpha_composite(p, (x - int(BW * 0.01), int(BH * 0.38)))
    arr = np.array(cv.convert('RGB')).astype(np.float32)
    arr = glow(arr, BW * 0.3, BH * 0.55, BW * 0.16, BH * 0.5, 0.25)
    yy = np.linspace(0, 1, BH)[:, None, None]; arr *= (0.55 + 0.45 * np.clip(1 - yy * 0.6, 0, 1))
    cv = to_img(arr)
    c = char(h=int(BH * 1.0)); cv.alpha_composite(c, (int(BW * 0.06), BH - c.height))
    put(cv, shadow(fit(ODU, w=int(BW * 0.3)), 14, 22), BW * 0.56, BH * 0.16)
    put(cv, shadow(fit(TRED, h=int(BH * 0.6)), 14, 24), BW * 0.56, BH * 0.56)
    put(cv, shadow(text('DEC.', 520), 16, 24), BW * 0.83, BH * 0.25)
    put(cv, shadow(text('18TH', 1150), 18, 30), BW * 0.83, BH * 0.5)
    put(cv, shadow(text('OLD PARADE GROUND, ABUJA', 150, col=(240, 70, 60)), 10, 14), BW * 0.83, BH * 0.72)
    put(cv, shadow(spons(int(BW * 0.2)), 8, 12), BW * 0.83, BH * 0.86)
    put(cv, kal(int(BW * 0.08)), BW * 0.83, BH * 0.07)
    return cv

# ================================================================== 8 x 4 ft  (5760 x 2880)
SW_, SH_ = 5760, 2880
def s1():
    base = wall(SW_, SH_, ['wall1', 'wall3'], 1300, 61, tone=0.9)
    cv = to_img(vignette(base, 0.4, 0.4))
    c = char(h=SH_); cv.alpha_composite(c, (-int(c.width * 0.06), 0))
    cx = SW_ * 0.69
    put(cv, kal(int(SW_ * 0.1)), cx, SH_ * 0.065)
    put(cv, fit(ODU, w=int(SW_ * 0.46)), cx, SH_ * 0.185)
    put(cv, fit(TBLK, h=int(SH_ * 0.42)), cx, SH_ * 0.465)
    put(cv, shadow(info_block(int(SW_ * 0.5), 230, 90, url=True), 10, 14), cx, SH_ * 0.775)
    put(cv, shadow(spons(int(SW_ * 0.3)), 6, 10), cx, SH_ * 0.945)
    return cv

def s2():
    base = wall(SW_, SH_, ['dark1', 'dark2'], 1300, 71, tone=0.95)
    base = glow(base, SW_ * 0.68, SH_ * 0.5, SW_ * 0.2, SH_ * 0.6, 0.3)
    cv = to_img(vignette(base, 0.45, 0.6))
    p = machine_panel(int(SW_ * 0.5), int(SH_ * 0.5), 'mach2'); cv.alpha_composite(p, (SW_ - p.width, SH_ - p.height))
    c = char(h=int(SH_ * 1.0)); cv.alpha_composite(c, (SW_ - c.width + int(c.width * 0.04), 0))
    cx = SW_ * 0.27
    put(cv, kal(int(SW_ * 0.1)), cx, SH_ * 0.065)
    put(cv, shadow(fit(ODU, w=int(SW_ * 0.42)), 10, 16), cx, SH_ * 0.185)
    put(cv, shadow(fit(TRED, h=int(SH_ * 0.44)), 12, 18), cx, SH_ * 0.47)
    put(cv, shadow(info_block(int(SW_ * 0.46), 220, 86, url=True), 10, 14), cx, SH_ * 0.78)
    put(cv, shadow(spons(int(SW_ * 0.28)), 6, 10), cx, SH_ * 0.945)
    return cv

# ================================================================== flag 4 x 15 ft, vertical (2400 x 9000)
FW_, FH_ = 2400, 9000
def f1():
    base = wall(FW_, FH_, ['dark1', 'dark2', 'wall2'], 1200, 81, tone=0.85)
    base = glow(base, FW_ / 2, FH_ * 0.45, FW_ * 0.6, FH_ * 0.2, 0.3)
    cv = to_img(vignette(base, 0.35))
    p = machine_panel(FW_, int(FH_ * 0.13), 'mach1'); cv.alpha_composite(p, (0, int(FH_ * 0.67)))
    put(cv, kal(int(FW_ * 0.42)), FW_ / 2, FH_ * 0.045)
    put(cv, shadow(fit(ODU, w=int(FW_ * 0.9)), 10, 14), FW_ / 2, FH_ * 0.12)
    c = char(w=int(FW_ * 1.2), fade=0.22); cv.alpha_composite(c, (int(FW_ / 2 - c.width * 0.5), int(FH_ * 0.165)))
    put(cv, shadow(fit(TRED, w=int(FW_ * 0.9)), 12, 18), FW_ / 2, FH_ * 0.555)
    put(cv, shadow(text('DEC. 18TH', 460), 12, 18), FW_ / 2, FH_ * 0.82)
    put(cv, shadow(fit(text('OLD PARADE GROUND, ABUJA', 160, col=(240, 70, 60)), w=int(FW_ * 0.86)), 8, 12), FW_ / 2, FH_ * 0.87)
    put(cv, shadow(fit(spons(int(FW_ * 0.85)), w=int(FW_ * 0.85)), 6, 10), FW_ / 2, FH_ * 0.94)
    return cv

JOBS = [('ROTM_BANNER_30x10ft_D1', b1), ('ROTM_BANNER_30x10ft_D2', b2), ('ROTM_BANNER_30x10ft_D3', b3),
        ('ROTM_BANNER_30x10ft_D4', b4), ('ROTM_BANNER_30x10ft_D5', b5),
        ('ROTM_BANNER_8x4ft_A', s1), ('ROTM_BANNER_8x4ft_B', s2), ('ROTM_FLAG_4x15ft_STAGE', f1)]
for n, fn in JOBS:
    if want(n): save(fn(), n)
