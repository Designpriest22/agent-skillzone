#!/usr/bin/env python3
"""Five 5x3 ft flags for ODUMODUBLVCK: Rise of the Machine.
usage: countdown.py <w> <h> <outdir>  (renders 2x, saves at w x h)
"""
import sys, os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
SW, SH = int(sys.argv[1]), int(sys.argv[2]); OUT = sys.argv[3]; SS = 2  # supersample
os.makedirs(OUT, exist_ok=True)
D = os.path.dirname(os.path.abspath(__file__))
A = os.environ.get('ASSETS', D + '/../assets/')
FONTS = {'anton': A + 'fonts/Anton.ttf', 'archivo': A + 'fonts/ArchivoBlack.ttf',
         'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'}
W, H = SW * SS, SH * SS
u = min(W, H) / 1080.0
HOIST = SAFE = int(min(W, H) * 0.05)
RED = (227, 0, 15); BLK = (10, 9, 9); WHT = (242, 239, 234)

HEAD = Image.open(A + 'head.png').convert('RGBA')
TITLE = Image.open(A + 'title-chrome.png').convert('RGBA')
KAL = Image.open(A + 'kal.png').convert('RGBA')
SP = Image.open(A + 'spons.jpg').convert('RGB')
EYE = (678, 696)

# ------------------------------------------------------------------ helpers
_fc = {}
def font(name, px):
    k = (name, px)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FONTS[name], px)
    return _fc[k]

def mask(txt, name, px, track=0.0):
    f = font(name, px)
    if track == 0:
        bb = f.getbbox(txt)
        im = Image.new('L', (bb[2] - bb[0] + 4, bb[3] - bb[1] + 4), 0)
        ImageDraw.Draw(im).text((2 - bb[0], 2 - bb[1]), txt, font=f, fill=255)
    else:
        ws = [f.getlength(c) for c in txt]
        tw = int(sum(ws) + track * px * (len(txt) - 1)) + 8
        im = Image.new('L', (tw, int(px * 1.6)), 0)
        d = ImageDraw.Draw(im); x = 4
        for c, w_ in zip(txt, ws):
            d.text((x, 4), c, font=f, fill=255); x += w_ + track * px
    bb = im.getbbox()
    return im.crop(bb) if bb else im

def fit(txt, name, tw, th=None, track=0.0):
    m = mask(txt, name, 200, track)
    px = 200 * tw / m.width
    if th:
        px = min(px, 200 * th / m.height)
    return mask(txt, name, max(8, int(px)), track)

def solid(m, col):
    im = Image.new('RGBA', m.size, col + (255,)); im.putalpha(m); return im

def boxed(m, fg, bg, padx, pady):
    im = Image.new('RGBA', (m.width + 2 * padx, m.height + 2 * pady), bg + (255,))
    im.paste(Image.new('RGBA', m.size, fg + (255,)), (padx, pady), m)
    return im

def shadowed(m, fg, sh, off):
    im = Image.new('RGBA', (m.width + off, m.height + off), (0, 0, 0, 0))
    im.paste(Image.new('RGBA', m.size, sh + (255,)), (off, off), m)
    im.paste(Image.new('RGBA', m.size, fg + (255,)), (0, 0), m)
    return im

def outline(m, col, th):
    a = np.array(m)
    a = np.pad(a, th + 2)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th + 1, 2 * th + 1))
    e = cv2.subtract(cv2.dilate(a, k), a)
    return solid(Image.fromarray(e), col)

def put(cv, im, cx, cy, anchor='c'):
    x = int(cx - im.width / 2) if anchor in ('c', 'top') else int(cx)
    y = int(cy - im.height / 2) if anchor in ('c', 'l') else int(cy)
    cv.alpha_composite(im, (x, y))
    return im

def scaled(im, w=None, h=None):
    if w and not h: h = int(im.height * w / im.width)
    if h and not w: w = int(im.width * h / im.height)
    out = im.resize((int(w), int(h)), Image.LANCZOS)
    if w > im.width:   # print upscale: gentle unsharp to keep edges crisp
        arr = np.array(out).astype(np.float32)
        bl = cv2.GaussianBlur(arr, (0, 0), 1.2 * max(1, w / im.width) ** 0.5)
        sh = np.clip(arr + (arr - bl) * 0.6, 0, 255)
        sh[:, :, 3] = arr[:, :, 3]
        out = Image.fromarray(sh.astype(np.uint8), 'RGBA')
    return out

def star(px, col):
    im = Image.new('RGBA', (px, px), (0, 0, 0, 0)); c = px / 2; pts = []
    for k in range(10):
        r = c * (1 if k % 2 == 0 else 0.42); a = -math.pi / 2 + k * math.pi / 5
        pts.append((c + r * math.cos(a), c + r * math.sin(a) + px * 0.04))
    ImageDraw.Draw(im).polygon(pts, fill=col + (255,)); return im

def date_line(tw, a='DEC. 18TH', b='ABUJA', tcol=WHT, scol=RED):
    ma, mb = mask(a, 'archivo', 400, 0.02), mask(b, 'archivo', 400, 0.02)
    st = star(int(ma.height * 0.95), scol); gap = 90
    hh = max(ma.height, st.height); w_ = ma.width + mb.width + st.width + 2 * gap
    im = Image.new('RGBA', (w_, hh), (0, 0, 0, 0))
    im.alpha_composite(solid(ma, tcol), (0, (hh - ma.height) // 2))
    im.alpha_composite(st, (ma.width + gap, (hh - st.height) // 2))
    im.alpha_composite(solid(mb, tcol), (ma.width + st.width + 2 * gap, (hh - mb.height) // 2))
    return scaled(im, w=tw)

def texture(lo, hi, seed, cy=0.45, cx=0.5, spread=1.5, speckle=0.9):
    r = np.random.default_rng(seed)
    s = 4
    h, w = H // s, W // s
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w * cx) / w) ** 2 + ((yy - h * cy) / h) ** 2)
    base = np.clip(1 - d * spread, 0, 1)[:, :, None]
    img = np.array(lo, np.float32) + (np.array(hi, np.float32) - np.array(lo, np.float32)) * base
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_LINEAR)
    n = r.random((H // 2 + 1, W // 2 + 1), dtype=np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)
    img *= (1 - speckle / 2 + speckle * n)[:, :, None]
    return np.clip(img, 0, 255).astype(np.uint8)

def to_canvas(arr):
    return Image.fromarray(arr, 'RGB').convert('RGBA')

def glow(cv, x, y, r, inten, col=(255, 25, 25)):
    arr = np.array(cv).astype(np.float32)
    r = int(r); x0, y0 = int(x - r), int(y - r)
    yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
    g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (r / 3) ** 2)) * inten
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x0 + 2 * r), min(H, y0 + 2 * r)
    gg = g[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0, None]
    arr[cy0:cy1, cx0:cx1, :3] = np.clip(arr[cy0:cy1, cx0:cx1, :3] + gg * np.array(col), 0, 255)
    return Image.fromarray(arr.astype(np.uint8), 'RGBA')

def grain(cv, amt=7):
    arr = np.array(cv.convert('RGB')).astype(np.int16)
    n = np.random.default_rng(3).normal(0, amt, (H // 2 + 1, W // 2 + 1)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST).astype(np.int16)
    return Image.fromarray(np.clip(arr + n[:, :, None], 0, 255).astype(np.uint8), 'RGB')

def mono(txt, px, fg=WHT, bg=None, track=0.1):
    m = mask(txt, 'mono', int(px), track)
    return boxed(m, fg, bg, int(px * 0.5), int(px * 0.35)) if bg else solid(m, fg)

def reticle(cv, x0, y0, x1, y1, col=RED, th=None):
    d = ImageDraw.Draw(cv); th = th or max(3, int(5 * u)); L = int(min(x1 - x0, y1 - y0) * 0.22)
    for (cx, cy, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(cx, cy), (cx + sx * L, cy)], fill=col, width=th); d.line([(cx, cy), (cx, cy + sy * L)], fill=col, width=th)

def hud_corners(cv, col=WHT):
    d = ImageDraw.Draw(cv); L = int(70 * u); th = max(3, int(5 * u))
    for (x, y, sx, sy) in [(HOIST, SAFE, 1, 1), (W - SAFE, SAFE, -1, 1), (HOIST, H - SAFE, 1, -1), (W - SAFE, H - SAFE, -1, -1)]:
        d.line([(x, y), (x + sx * L, y)], fill=col, width=th); d.line([(x, y), (x, y + sy * L)], fill=col, width=th)

def ticker(cv, y, txt, fg, bg, h):
    band = Image.new('RGBA', (W, h), bg + (255,))
    m = solid(mask(txt, 'mono', int(h * 0.55), 0.12), fg)
    x = -int(h * 2)
    while x < W:
        band.alpha_composite(m, (x, (h - m.height) // 2)); x += m.width
    cv.alpha_composite(band, (0, int(y)))


# ================================================================ COUNTDOWN FLYERS (7 days -> event day)
LAY = 'tall' if W / H < 0.7 else 'mid' if W / H < 0.9 else 'sq'
NAME = {'tall': 'story_1080x1920', 'mid': 'feed_1080x1350', 'sq': 'square_1080x1080'}[LAY]

def lerp(a, b, p):
    return tuple(int(x + (y - x) * p) for x, y in zip(a, b))

def power_bar(cv, cx, cy, w, h, filled):
    """7-segment charge bar: one block per day, a graphic with no text."""
    d = ImageDraw.Draw(cv)
    gap = int(w * 0.02); sw = (w - gap * 6) / 7
    x0 = cx - w / 2
    for i in range(7):
        xa = x0 + i * (sw + gap)
        box = [int(xa), int(cy - h / 2), int(xa + sw), int(cy + h / 2)]
        if i < filled:
            d.rectangle(box, fill=WHT, outline=WHT, width=max(2, int(3 * u)))
        else:
            d.rectangle(box, outline=WHT, width=max(2, int(3 * u)))

def url_box(tw):
    url = fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'archivo', int(tw))
    pad = int(url.height * 0.38)
    return boxed(url, WHT, RED, pad, pad)

def count_block(days, tw, th):
    """Giant numeral plus a 'DAYS TO GO' block, or TODAY on event day."""
    if days == 0:
        big = fit('TODAY', 'anton', tw, th)
        return [shadowed(big, WHT, BLK, int(big.height * 0.04))]
    big = fit(str(days), 'anton', tw, th)
    lab = fit('DAY TO GO' if days == 1 else 'DAYS TO GO', 'anton', int(tw * 1.0), int(th * 0.2))
    return [shadowed(big, WHT, BLK, int(big.height * 0.035)),
            boxed(lab, WHT, BLK, int(lab.height * 0.14), int(lab.height * 0.09))]

def grunge_bg(img, seed):
    """Poster-style grunge: blotchy distress, heavy speckle grain, scratches and dust."""
    r = np.random.default_rng(seed)
    f = img.astype(np.float32)
    acc = np.zeros((H, W), np.float32)
    for sc, wt in [(6, 0.18), (14, 0.3), (40, 0.32), (110, 0.2)]:
        n = r.random((H // sc + 2, W // sc + 2)).astype(np.float32)
        acc += cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC) * wt
    acc = (acc - acc.mean()) / (acc.std() + 1e-6)
    f *= (1 + 0.16 * acc)[:, :, None]
    # coarse dark mottling
    m = cv2.resize(r.random((H // 220 + 2, W // 220 + 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    f *= (0.78 + 0.3 * m)[:, :, None]
    # heavy speckle (sandpaper grain like the poster)
    n = r.random((H // 2 + 1, W // 2 + 1)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_NEAREST)
    f[n > 0.965] = f[n > 0.965] * 0.55 + np.array([235, 200, 200], np.float32) * 0.45
    f[n < 0.05] *= 0.45
    # scratches and dust
    sc_ = np.zeros((H, W), np.float32)
    for _ in range(70):
        x0, y0 = r.uniform(0, W), r.uniform(0, H)
        ang = r.normal(math.pi / 2, 0.5); ln = r.uniform(0.05, 0.4) * H
        x1, y1 = x0 + math.cos(ang) * ln, y0 + math.sin(ang) * ln
        cv2.line(sc_, (int(x0), int(y0)), (int(x1), int(y1)), float(r.uniform(0.3, 1)), max(1, int(r.uniform(1, 2.5) * u)), cv2.LINE_AA)
    for _ in range(500):
        cv2.circle(sc_, (int(r.uniform(0, W)), int(r.uniform(0, H))), max(1, int(r.uniform(1, 4) * u)), float(r.uniform(0.3, 1)), -1, cv2.LINE_AA)
    sc_ = cv2.GaussianBlur(sc_, (0, 0), 0.8 * u)
    f += sc_[:, :, None] * np.array([42, 22, 22], np.float32)
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    v = np.clip(1 - 0.75 * (((xx - W / 8) / (W / 8)) ** 2 + ((yy - H / 8 * 0.9) / (H / 8)) ** 2) ** 0.9, 0.18, 1)
    f *= cv2.resize(v, (W, H))[:, :, None]      # heavy vignette
    return np.clip(f, 0, 255).astype(np.uint8)

def grunge_over(cv, seed, amt=0.35):
    """Light distress over everything (type included) so it sits in the same print texture."""
    r = np.random.default_rng(seed + 999)
    arr = np.array(cv.convert('RGB')).astype(np.float32)
    n = cv2.resize(r.random((H // 2 + 1, W // 2 + 1)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    arr[n < 0.035 * amt / 0.35] *= 0.6
    arr[n > 1 - 0.02 * amt / 0.35] = arr[n > 1 - 0.02 * amt / 0.35] * 0.7 + 255 * 0.3
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB')

SPC = Image.open(A + os.environ.get('SPONS', 'spons_clean.png')).convert('RGBA')   # logos keyed off the poster texture
def sponsors(w):
    w = w * SPC.width / 1500   # keep logo scale constant whatever the strip length
    return SPC.resize((int(w), int(SPC.height * w / SPC.width)), Image.LANCZOS)

VENUE = 'OLD PARADE GROUND, ABUJA'
STROKE = os.environ.get('STROKE', 'white')

def bold_text(m, fill=WHT, stroke_frac=0.035, shadow_frac=0.06):
    """Heavy black stroke + deep drop shadow + white fill."""
    a = np.array(m)
    st = max(2, int(m.height * stroke_frac)); sh = max(2, int(m.height * shadow_frac))
    pad = st + sh + 2
    a = np.pad(a, pad)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * st + 1, 2 * st + 1))
    stroke = cv2.dilate(a, k)
    shadow = np.roll(np.roll(stroke, sh, 0), sh, 1)
    out = Image.new('RGBA', (a.shape[1], a.shape[0]), (0, 0, 0, 0))
    out.alpha_composite(solid(Image.fromarray(shadow), (0, 0, 0)))
    out.alpha_composite(solid(Image.fromarray(stroke), BLK))
    out.alpha_composite(solid(Image.fromarray(a), fill))
    bb = out.getbbox()
    return out.crop(bb)

def count_block_bold(days, max_w, h):
    """Big outlined numeral with DAYS / TO GO stacked beside it (TODAY on event day)."""
    if days == 0:
        return bold_text(fit('TODAY', 'anton', int(max_w), int(h)))
    num = bold_text(fit(str(days), 'anton', int(max_w * 0.5), int(h)))
    l1 = bold_text(fit('DAY' if days == 1 else 'DAYS', 'anton', int(max_w * 0.5), int(h * 0.46)), stroke_frac=0.05, shadow_frac=0.07)
    l2 = bold_text(fit('TO GO', 'anton', int(max_w * 0.5), int(h * 0.46)), stroke_frac=0.05, shadow_frac=0.07)
    lw = max(l1.width, l2.width); gap = int(h * 0.06)
    lab = Image.new('RGBA', (lw, l1.height + l2.height + gap), (0, 0, 0, 0))
    lab.alpha_composite(l1, (0, 0)); lab.alpha_composite(l2, (0, l1.height + gap))
    g2 = int(h * 0.1)
    out = Image.new('RGBA', (num.width + g2 + lab.width, max(num.height, lab.height)), (0, 0, 0, 0))
    out.alpha_composite(num, (0, (out.height - num.height) // 2))
    out.alpha_composite(lab, (num.width + g2, (out.height - lab.height) // 2))
    return out

def head_halo(hd, col=(200, 10, 20), op=0.75):
    a = np.array(hd)[:, :, 3].astype(np.float32)
    pad = int(hd.width * 0.12)
    a = np.pad(a, pad)
    b = cv2.GaussianBlur(a, (0, 0), hd.width * 0.045)
    b = np.clip(b * 1.4 * op, 0, 255).astype(np.uint8)
    return solid(Image.fromarray(b), col), pad

def flyer(days):
    p = (7 - days) / 7.0                     # 0 -> 1 as the event nears: the machine charges
    lo = lerp((3, 2, 2), (38, 1, 4), p)       # dark tone: near-black -> deep blood red
    hi = lerp((34, 4, 6), (132, 8, 14), p)
    cv = to_canvas(grunge_bg(texture(lo, hi, 40 + days, cy=0.4, spread=1.2, speckle=0.6), 40 + days))
    G = 0.4 + 0.6 * p                      # eye glow intensity

    if LAY == 'mid':   # layered: solid numeral behind the head, head in front, numeral outline over the head
        kal = scaled(KAL, w=int(W * 0.14)); put(cv, kal, W / 2, H * 0.05)
        word = 'TODAY' if days == 0 else str(days)
        nmask = fit(word, 'anton', int(W * (0.9 if days == 0 else 0.6)), int(H * (0.3 if days == 0 else 0.47)))
        ncx, ncy = W / 2, H * 0.455
        # head geometry first (needed for the fade)
        hd = scaled(HEAD, w=int(W * 0.72))
        hy = H * 0.172 + hd.height / 2 - hd.height * 0.114
        # 1) solid bold numeral behind everything, fading to black beneath the head
        solid_n = shadowed(nmask, WHT, BLK, int(nmask.height * 0.03))
        arr = np.array(solid_n).astype(np.float32)
        top = ncy - solid_n.height / 2
        ys = top + np.arange(solid_n.height)
        f0, f1 = H * 0.5, H * 0.64                     # fade band under the chin
        fade = np.clip(1 - (ys - f0) / (f1 - f0), 0, 1)
        arr[:, :, 3] *= fade[:, None]
        put(cv, Image.fromarray(arr.astype(np.uint8), 'RGBA'), ncx, ncy)
        # soft black pool under the head so it melts into the background
        pool = np.zeros((H // 4, W // 4), np.float32)
        by = (hy + hd.height * 0.43) / 4                    # the head's base (beard point + lower claws)
        cv2.ellipse(pool, (W // 8, int(by)), (int(W * 0.38 / 4), int(H * 0.075 / 4)), 0, 0, 360, 1.0, -1)
        pool = cv2.GaussianBlur(pool, (0, 0), W / 4 * 0.07)
        pool = cv2.resize(pool, (W, H))
        base = np.array(cv).astype(np.float32)
        base[:, :, :3] *= (1 - 0.97 * np.clip(pool * 1.3, 0, 1))[:, :, None]
        cv = Image.fromarray(base.astype(np.uint8), 'RGBA')
        # 2) artist name on top of the numeral
        nm = fit('ODUMODUBLVCK', 'anton', int(W * 0.84), int(H * 0.105))
        put(cv, shadowed(nm, WHT, BLK, int(nm.height * 0.03)), W / 2, H * 0.158)
        # 3) the head in front, with halo; hat overlaps the name
        # feather the bottom of the art so the flat neck cut never shows
        ha = np.array(hd).astype(np.float32)
        yy_ = np.linspace(0, 1, ha.shape[0])
        ha[:, :, 3] *= np.clip(1 - (yy_ - 0.80) / (0.99 - 0.80), 0, 1)[:, None] ** 1.4
        hdf = Image.fromarray(ha.astype(np.uint8), 'RGBA')
        halo, pad = head_halo(hdf, op=0.55 + 0.35 * p)
        put(cv, halo, W / 2, hy)
        put(cv, hdf, W / 2, hy)
        s = hd.width / HEAD.width
        cv = glow(cv, W / 2 + (EYE[0] - HEAD.width / 2) * s, hy + (EYE[1] - HEAD.height / 2) * s, 95 * u * (1 + p), G)
        # 4) outline-only numeral over the head
        th = max(2, int(nmask.height * 0.0065))
        a = np.pad(np.array(nmask), th + 40)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th + 1, 2 * th + 1))
        edge = cv2.subtract(cv2.dilate(a, k), cv2.erode(a, k))
        if STROKE == 'red':
            # metallic red: vertical sheen (deep red -> hot red -> pale highlight -> red) plus red glow
            hh = edge.shape[0]
            th2 = max(3, int(nmask.height * 0.011))
            k2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th2 + 1, 2 * th2 + 1))
            edge = cv2.subtract(cv2.dilate(a, k2), cv2.erode(a, k2))
            # soft red glow, kept tight so the face stays clear
            gl = cv2.GaussianBlur(edge, (0, 0), max(3, nmask.height * 0.012)).astype(np.float32) / 255
            gimg = np.zeros(edge.shape + (4,), np.uint8)
            gimg[..., 0] = 255; gimg[..., 1] = 18; gimg[..., 2] = 28
            gimg[..., 3] = np.clip(gl * 1.1 * 255, 0, 255).astype(np.uint8)
            put(cv, Image.fromarray(gimg, 'RGBA'), ncx, ncy)
            # metallic sheen: banded chrome reflections in red, with hot highlights and dark troughs
            yy = np.linspace(0, 1, hh)[:, None]; xx = np.linspace(0, 1, edge.shape[1])[None, :]
            band = 0.5 + 0.5 * np.sin((yy * 3.2 + xx * 0.6) * 2 * np.pi)
            hi = np.clip((band - 0.78) / 0.22, 0, 1) ** 1.5          # specular streaks
            lo = np.clip((0.3 - band) / 0.3, 0, 1)                    # dark troughs
            col = np.zeros(edge.shape + (3,), np.float32)
            col[..., 0] = 175 + 70 * band - 80 * lo + 10 * hi
            col[..., 1] = 10 + 6 * band + 205 * hi
            col[..., 2] = 18 + 6 * band + 195 * hi
            # bevel: darker outer rim, brighter inner core
            core = cv2.erode(edge, np.ones((max(1, th2 // 2), max(1, th2 // 2)), np.uint8)).astype(np.float32) / 255
            col *= (0.62 + 0.38 * core)[..., None]
            ol = np.dstack([np.clip(col, 0, 255).astype(np.uint8), edge])
            put(cv, Image.fromarray(ol, 'RGBA'), ncx, ncy)
        else:
            put(cv, solid(Image.fromarray(edge), WHT), ncx, ncy)
        # 5) label + event info
        if days:
            lab = bold_text(fit('DAY TO GO' if days == 1 else 'DAYS TO GO', 'anton', int(W * 0.38), int(H * 0.042)), stroke_frac=0.05, shadow_frac=0.07)
            put(cv, lab, W / 2, H * 0.735)
        power_bar(cv, W / 2, H * 0.783, W * 0.5, H * 0.009, 7 - days)
        put(cv, scaled(TITLE, w=int(W * 0.6)), W / 2, H * 0.822)
        put(cv, date_line(int(W * 0.74), 'DEC. 18TH', VENUE, scol=WHT), W / 2, H * 0.873)
        put(cv, url_box(W * 0.5), W / 2, H * 0.908)
        put(cv, sponsors(W * 0.5), W / 2, H * 0.963)
    elif LAY == 'tall':
        L = {'tall': dict(kal=(0.035, 0.11), name=(0.088, 0.84), head=(0.282, 0.62), cnt=(0.54, 0.205), bar=0.742,
                          title=(0.788, 0.84), date=(0.838, 0.84), url=(0.881, 0.72), sp=(0.945, 0.8)),
             'mid': dict(kal=(0.026, 0.06), name=(0.082, 0.56), head=(0.293, 0.47), cnt=(0.51, 0.225), bar=0.722,
                         title=(0.768, 0.68), date=(0.823, 0.74), url=(0.864, 0.58), sp=(0.94, 0.68))}[LAY]
        kal = scaled(KAL, w=int(W * L['kal'][1])); put(cv, kal, W / 2, H * L['kal'][0])
        nm = fit('ODUMODUBLVCK', 'anton', int(W * L['name'][1]), int(H * (0.08 if LAY == 'tall' else 0.055)))
        put(cv, shadowed(nm, WHT, BLK, int(nm.height * 0.04)), W / 2, H * L['name'][0])
        hd = scaled(HEAD, w=int(W * L['head'][1]))
        hy = H * L['head'][0]
        put(cv, hd, W / 2, hy)
        s = hd.width / HEAD.width
        cv = glow(cv, W / 2 + (EYE[0] - HEAD.width / 2) * s, hy + (EYE[1] - HEAD.height / 2) * s, 90 * u * (1 + p), G)
        blocks = count_block(days, int(W * (0.62 if days else 0.84)), int(H * L['cnt'][1]))
        y = H * L['cnt'][0] - blocks[0].height / 2
        for b in blocks:
            put(cv, b, W / 2, y, 'top'); y += b.height + int(10 * u)
        power_bar(cv, W / 2, H * L['bar'], W * 0.6, H * 0.011, 7 - days)
        put(cv, scaled(TITLE, w=int(W * L['title'][1])), W / 2, H * L['title'][0])
        put(cv, date_line(int(W * L['date'][1]), 'DEC. 18TH', VENUE, scol=WHT), W / 2, H * L['date'][0])
        put(cv, url_box(W * L['url'][1]), W / 2, H * L['url'][0])
        put(cv, sponsors(W * L['sp'][1]), W / 2, H * L['sp'][0])
    else:  # square: count on the left, key art on the right
        kal = scaled(KAL, w=int(W * 0.09)); put(cv, kal, W * 0.06, H * 0.045, 'tl')
        nm = fit('ODUMODUBLVCK', 'anton', int(W * 0.44), int(H * 0.09))
        put(cv, shadowed(nm, WHT, BLK, int(nm.height * 0.04)), W * 0.06, H * 0.175, 'l')
        hd = scaled(HEAD, w=int(W * 0.46))
        hx, hy = W * 0.74, H * 0.36
        put(cv, hd, hx, hy)
        s = hd.width / HEAD.width
        cv = glow(cv, hx + (EYE[0] - HEAD.width / 2) * s, hy + (EYE[1] - HEAD.height / 2) * s, 80 * u * (1 + p), G)
        blocks = count_block(days, int(W * (0.3 if days else 0.42)), int(H * 0.27))
        y = H * 0.385 - blocks[0].height / 2
        for b in blocks:
            put(cv, b, W * 0.06, y, 'tl'); y += b.height + int(8 * u)
        power_bar(cv, W * 0.5, H * 0.63, W * 0.62, H * 0.015, 7 - days)
        put(cv, scaled(TITLE, w=int(W * 0.64)), W / 2, H * 0.7)
        put(cv, date_line(int(W * 0.72), 'DEC. 18TH', VENUE, scol=WHT), W / 2, H * 0.775)
        put(cv, url_box(W * 0.5), W / 2, H * 0.828)
        put(cv, sponsors(W * 0.64), W / 2, H * 0.925)
    rgb = grain(grunge_over(cv, days).convert('RGBA'), 5)
    out = rgb.resize((SW, SH), Image.LANCZOS)
    tag = 'EVENT-DAY' if days == 0 else f'{days}-DAY' + ('S' if days > 1 else '')
    sfx = '_red-metal' if (LAY == 'mid' and STROKE == 'red') else ''
    fn = f'{OUT}/ROTM_COUNTDOWN_{7 - days + 1:02d}_{tag}_{NAME}{sfx}.png'
    out.save(fn, optimize=True)
    print('saved', fn.split('/')[-1])


# ================================================================ TALENT FLYERS (4:5, 1080x1350)
import pillow_heif; pillow_heif.register_heif_opener()
TALENT_DIR = os.environ['TALENT_DIR']
NAMES = {'SHAGBA': 'SHAGBA', 'RUGER': 'RUGER', '6UFF': '6UFF', 'JUNO': 'JUNO', 'XL': 'XL', 'FAZI': 'FAZI', 'CHIPIOTHESPIRIT': 'CHIPIOTHESPIRIT', 'DJ_MACQUEEN': 'DJ MACQUEEN', 'FLOWKEY': 'FLOWKEY', 'NAPOLEON_TBFI': 'NAPOLEON TBFI', 'VICE_VERSA': 'VICE VERSA', 'HUNCHOBABZ': 'HUNCHOBABZ', 'SMILEY_SKINNY': 'SMILEY & SKINNY', 'DAVIDSON': 'DJ DAVIDSON', 'DJ_MARSHALL_TPE': 'DJ MARSHALL TPE', 'DJ_MONO_P': 'DJ MONO P', 'DJ_ROOMIE': 'DJ ROOMIE',
         'Dr_kells': 'DR KELLS', 'EESKAY': 'EESKAY', 'Fatboy_E': 'FATBOY E', 'GOODY': 'GOODY', 'JESUS_BOYS': 'JESUS BOYS',
         'KINGEORGE': 'KING GEORGE', 'Kaartoon_k': 'KAARTOON.K', 'Lamba': 'LAMBA', 'MOB': 'MOB', 'Monstarrboi': 'MONSTARR BOI',
         'OBEY_THE_HYPEMAN': 'OBEY', 'OctobersRich': 'OCTOBERSRICH', 'PIIZII': 'PIIZII', 'Psycho_YP': 'PSYCHO YP',
         'Qiqii': 'QIIQII', 'REEPLAY': 'REEPLAY', 'RHIA_BELLO': 'RHIA B', 'Richmond_DJ': 'RICHMOND DJ', 'SMADA': 'SMADA',
         'SOUND': 'SOUND', 'SWAGGER_P': 'SWAGGER P', 'Star_lhinz': 'STAR LHINZ', 'Straffitti': 'STRAFFITI',
         'Suono_Sai': 'SUONO SAI', 'TOBII_WTW': 'TOBII WTW', 'UNCLE_WALES': 'UNCLE WALES', 'ZINO': 'ZINO'}
FOCUS = {'DAVIDSON': 0.25, 'GOODY': 0.2, 'MOB': 0.25, 'SOUND': 0.3, 'Dr_kells': 0.3}

def trim_edges(im, dark=False):
    a = np.array(im.convert('L')).astype(np.float32)
    rows = (a.mean(1) > 30) & (a.std(1) > 10) if dark else a.std(1) > 9
    cols = (a.mean(0) > 30) & (a.std(0) > 10) if dark else a.std(0) > 9
    ys = np.where(rows)[0]; xs = np.where(cols)[0]
    if len(ys) < 10 or len(xs) < 10:
        return im
    m = 6
    return im.crop((xs.min() + m, ys.min() + m, xs.max() - m, ys.max() - m))

def load_photo(key):
    im = ImageOps.exif_transpose(Image.open(f'{TALENT_DIR}/{key}.jpg')).convert('RGB')
    if key == 'Lamba':        # phone screenshot: keep only the photo band
        a = np.array(im.convert('L')).astype(np.float32)
        rows = np.where(a.mean(1) > 40)[0]
        im = im.crop((0, rows.min() + 4, im.width, rows.max() - 4))
    if key == 'DJ_ROOMIE':    # cream print border
        im = trim_edges(im)
    return im

LUT_RED = None
def grade(img):
    """Unify mixed backdrops: contrast + partial red-mono grade (poster look), skin kept warm."""
    global LUT_RED
    if LUT_RED is None:
        x = np.linspace(0, 1, 256)
        stops = [(0, (6, 2, 3)), (0.35, (70, 6, 10)), (0.62, (190, 40, 38)), (0.85, (238, 170, 150)), (1, (255, 240, 232))]
        LUT_RED = np.stack([np.interp(x, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], 1).astype(np.float32)
    a = np.array(img).astype(np.float32) / 255
    a = a + (a * a * (3 - 2 * a) - a) * 0.6                     # S-curve contrast
    g = (0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2])
    mono = LUT_RED[np.clip(g * 255, 0, 255).astype(np.uint8)] / 255
    out = a * 0.28 + mono * 0.72
    out *= 0.9
    return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))

def photo_layer(key, pw, ph):
    im = load_photo(key)
    if key == 'JESUS_BOYS':   # finished group artwork: keep it as-is in a framed card
        card = ImageOps.contain(im, (int(pw * 0.92), int(ph * 0.95)), Image.LANCZOS).convert('RGBA')
        b = max(4, int(card.width * 0.012))
        fr = Image.new('RGBA', (card.width + 2 * b, card.height + 2 * b), (200, 14, 24, 255))
        fr.alpha_composite(card, (b, b))
        return fr, False
    crop = ImageOps.fit(im, (pw, ph), Image.LANCZOS, centering=(0.5, FOCUS.get(key, 0.32)))
    crop = grade(crop).convert('RGBA')
    yy = np.linspace(0, 1, ph)[:, None]; xx = np.linspace(0, 1, pw)[None, :]
    sm = lambda v: v * v * (3 - 2 * v)
    fade = sm(np.clip(yy / 0.16, 0, 1)) * sm(np.clip((1 - yy) / 0.4, 0, 1))
    fade = fade * sm(np.clip(xx / 0.22, 0, 1)) * sm(np.clip((1 - xx) / 0.22, 0, 1))
    al = np.array(crop)[..., 3].astype(np.float32) * fade
    arr = np.array(crop); arr[..., 3] = al.astype(np.uint8)
    return Image.fromarray(arr, 'RGBA'), True

def name_block(text, maxw, maxh):
    m = fit(text, 'anton', maxw, maxh)
    if m.height < maxh * 0.62 and ' ' in text:          # long name: stack on two lines
        words = text.split(' ')
        best = min(range(1, len(words)), key=lambda i: abs(len(' '.join(words[:i])) - len(' '.join(words[i:]))))
        l1, l2 = ' '.join(words[:best]), ' '.join(words[best:])
        a = bold_text(fit(l1, 'anton', maxw, int(maxh * 0.7)))
        b = bold_text(fit(l2, 'anton', maxw, int(maxh * 0.7)))
        out = Image.new('RGBA', (max(a.width, b.width), a.height + b.height - int(maxh * 0.06)), (0, 0, 0, 0))
        out.alpha_composite(a, ((out.width - a.width) // 2, 0)); out.alpha_composite(b, ((out.width - b.width) // 2, out.height - b.height))
        return out
    return bold_text(m)

def talent_flyer(key):
    cv = to_canvas(grunge_bg(texture((3, 2, 2), (60, 3, 7), 77, cy=0.4, spread=1.2, speckle=0.6), 77))
    pw, ph = int(W * 0.82), int(H * 0.66)
    ptop = H * 0.085
    ph_l, graded = photo_layer(key, pw, ph)
    pcx, pcy = W / 2, ptop + ph / 2 if graded else ptop + ph * 0.47
    halo, _ = head_halo(ph_l, op=0.55)
    put(cv, halo, pcx, pcy)
    put(cv, ph_l, pcx, pcy)
    put(cv, scaled(KAL, w=int(W * 0.13)), W / 2, H * 0.045)
    nb = name_block(NAMES[key], int(W * 0.84), int(H * 0.105))
    put(cv, nb, W / 2, H * 0.708 - max(0, nb.height - H * 0.11) * 0.5)
    put(cv, scaled(TITLE, w=int(W * 0.6)), W / 2, H * 0.818)
    put(cv, date_line(int(W * 0.74), 'DEC. 18TH', VENUE, scol=WHT), W / 2, H * 0.868)
    put(cv, url_box(W * 0.5), W / 2, H * 0.905)
    put(cv, sponsors(W * 0.5), W / 2, H * 0.962)
    rgb = grain(grunge_over(cv, 77).convert('RGBA'), 5)
    out = rgb.resize((SW, SH), Image.LANCZOS)
    fn = f'{OUT}/ROTM_TALENT_{NAMES[key].replace(" ", "-")}_4x5_1080x1350.png'
    out.save(fn, optimize=True)
    print('saved', fn.split('/')[-1])

from PIL import ImageOps
# ---------------------------------------------------------------- poster-matched talent layout
FONTS.update({'inter_b': '/usr/share/fonts/opentype/inter/Inter-Bold.otf',
              'inter_sb': '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',
              'inter_m': '/usr/share/fonts/opentype/inter/Inter-Medium.otf'})
PINK = (226, 186, 186); PRED = (215, 22, 28)

def poster_date(tw):
    parts = [('*', PRED), ('DEC.', WHT), ('18TH', PINK), ('*', PRED), ('ABUJA', WHT), ('*', PRED)]
    px = 300
    ms = []
    for txt, col in parts:
        if txt == '*':
            ref = mask('D', 'inter_b', px)
            ms.append(star(int(ref.height * 0.62), col))
        else:
            ms.append(solid(mask(txt, 'inter_b', px, 0.01), col))
    gap = int(px * 0.34)
    hh = max(m.height for m in ms)
    out = Image.new('RGBA', (sum(m.width for m in ms) + gap * (len(ms) - 1), hh), (0, 0, 0, 0))
    x = 0
    for m in ms:
        out.alpha_composite(m, (x, (hh - m.height) // 2)); x += m.width + gap
    return scaled(out, w=int(tw))

def poster_name(text, maxw, maxh):
    m = fit(text, 'anton', maxw, maxh)
    if m.height < maxh * 0.6 and ' ' in text:
        words = text.split(' ')
        best = min(range(1, len(words)), key=lambda i: abs(len(' '.join(words[:i])) - len(' '.join(words[i:]))))
        a = fit(' '.join(words[:best]), 'anton', maxw, int(maxh * 0.62)); b = fit(' '.join(words[best:]), 'anton', maxw, int(maxh * 0.62))
        g = int(maxh * 0.05)
        mm = Image.new('L', (max(a.width, b.width), a.height + b.height + g), 0)
        mm.paste(a, ((mm.width - a.width) // 2, 0)); mm.paste(b, ((mm.width - b.width) // 2, a.height + g))
        m = mm
    return shadowed(m, (232, 228, 226), (40, 4, 6), max(2, int(m.height * 0.025)))

def oval_feather(im):
    w, h = im.size
    yy = np.linspace(-1, 1, h)[:, None]; xx = np.linspace(-1, 1, w)[None, :]
    d = np.sqrt((xx / 1.0) ** 2 + ((yy + 0.08) / 1.05) ** 2)
    f = np.clip((1.0 - d) / 0.42, 0, 1); f = f * f * (3 - 2 * f)
    top = np.clip((yy + 1) / 0.25, 0, 1)
    arr = np.array(im.convert('RGBA')).astype(np.float32)
    arr[..., 3] *= f * top
    return Image.fromarray(arr.astype(np.uint8), 'RGBA')

def talent_poster(key):
    cv = to_canvas(grunge_bg(texture((62, 6, 9), (178, 22, 26), 91, cy=0.45, spread=1.15, speckle=0.7), 91))
    # photo (graded red, oval-feathered into the red ground)
    pw, ph = int(W * 0.8), int(H * 0.6)
    pcy = H * 0.455
    if key == 'JESUS_BOYS':
        art = ImageOps.contain(load_photo(key), (int(W * 0.62), int(H * 0.5)), Image.LANCZOS).convert('RGBA')
        b = max(4, int(art.width * 0.012))
        fr = Image.new('RGBA', (art.width + 2 * b, art.height + 2 * b), (18, 4, 6, 255)); fr.alpha_composite(art, (b, b))
        halo, _ = head_halo(fr, op=0.6); put(cv, halo, W / 2, pcy); put(cv, fr, W / 2, pcy)
    else:
        crop = ImageOps.fit(load_photo(key), (pw, ph), Image.LANCZOS, centering=(0.5, FOCUS.get(key, 0.3)))
        ph_l = oval_feather(grade(crop))
        halo, _ = head_halo(ph_l, op=0.5)
        put(cv, halo, W / 2, pcy); put(cv, ph_l, W / 2, pcy)
    put(cv, scaled(KAL, w=int(W * 0.21)), W / 2, H * 0.075)
    put(cv, poster_name(NAMES[key], int(W * 0.84), int(H * 0.1)), W / 2, H * 0.2)
    put(cv, scaled(TITLE, w=int(W * 0.78)), W / 2, H * 0.69)
    put(cv, poster_date(W * 0.6), W / 2, H * 0.785)
    put(cv, solid(fit('GET TICKETS AT', 'inter_m', int(W * 0.29), track=0.06), (232, 228, 226)), W / 2, H * 0.828)
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_sb', int(W * 0.66), track=0.06), WHT), W / 2, H * 0.858)
    put(cv, solid(fit('OLD PARADE GROUND ABUJA', 'inter_sb', int(W * 0.6), track=0.03), PINK), W / 2, H * 0.896)
    put(cv, sponsors(W * 0.82), W / 2, H * 0.955)
    rgb = grain(grunge_over(cv, 91).convert('RGBA'), 6)
    out = rgb.resize((SW, SH), Image.LANCZOS)
    fn = f'{OUT}/ROTM_TALENT_{NAMES[key].replace(" ", "-")}_4x5_1080x1350.png'
    out.save(fn, optimize=True)
    print('saved', fn.split('/')[-1])


# ---------------------------------------------------------------- stacked styles (talent cut out, layered with the name)
CUT_DIR = os.environ.get('CUT_DIR', '')

PHOTO_KEYS = set(filter(None, os.environ.get('PHOTO_KEYS', '').split(',')))   # real photos mixed into an AI run

def cutout(key):
    im = Image.open(f'{CUT_DIR}/{key}.png').convert('RGBA')
    al = np.array(im.getchannel('A')).astype(np.float32)
    hh0, ww0 = al.shape; fw = int(ww0 * 0.08)
    ramp = np.linspace(0, 1, fw) ** 1.4
    if al[:, :3].mean() > 8:      # person runs off the left edge of the photo
        al[:, :fw] *= ramp[None, :]
    if al[:, -3:].mean() > 8:     # ... or the right edge
        al[:, -fw:] *= ramp[::-1][None, :]
    im.putalpha(Image.fromarray(al.astype(np.uint8)))
    bb = im.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    global CUT_BB; CUT_BB = bb
    im = im.crop(bb)
    a = np.array(im).astype(np.float32)
    rgb = a[..., :3] / 255
    rgb = rgb + (rgb * rgb * (3 - 2 * rgb) - rgb) * 0.35
    g = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    mono = LUT_RED[np.clip(g * 255, 0, 255).astype(np.uint8)] / 255 if LUT_RED is not None else rgb
    if os.environ.get('CUT_RAW') and key not in PHOTO_KEYS:
        rgb = x0 if False else a[..., :3] / 255           # AI art is already graded
    else:
        rgb = rgb * 0.72 + mono * 0.28
    a[..., :3] = np.clip(rgb * 255, 0, 255)
    # feather the bottom where the photo frame cut the body
    hh = a.shape[0]; yy = np.linspace(0, 1, hh)
    a[..., 3] *= np.clip((1 - yy) / 0.16, 0, 1)[:, None] ** 1.3
    return Image.fromarray(a.astype(np.uint8), 'RGBA')

def place_person(cv, key, top, bottom, maxw):
    p = cutout(key)
    s = min(maxw / p.width, (bottom - top) / p.height)
    p = p.resize((int(p.width * s), int(p.height * s)), Image.LANCZOS)
    cy = bottom - p.height / 2
    halo, _ = head_halo(p, op=0.6)
    put(cv, halo, W / 2, cy)
    put(cv, p, W / 2, cy)
    return p, cy

def footer(cv, dark=False):
    put(cv, scaled(KAL, w=int(W * 0.19)), W / 2, H * 0.06)
    put(cv, scaled(TITLE, w=int(W * 0.76)), W / 2, H * 0.712)
    put(cv, poster_date(W * 0.58), W / 2, H * 0.79)
    put(cv, solid(fit('GET TICKETS AT', 'inter_m', int(W * 0.27), track=0.06), (232, 228, 226)), W / 2, H * 0.829)
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_sb', int(W * 0.64), track=0.06), WHT), W / 2, H * 0.856)
    put(cv, solid(fit('OLD PARADE GROUND ABUJA', 'inter_sb', int(W * 0.56), track=0.03), PINK), W / 2, H * 0.889)
    put(cv, sponsors(W * 0.66), W / 2, H * 0.948)

def red_bg(seed):
    return to_canvas(grunge_bg(texture((92, 10, 12), (196, 26, 30), seed, cy=0.42, spread=1.1, speckle=0.6), seed))

def name_lines(text, maxw, maxh, max_lines=3):
    words = text.split(' ')
    if len(words) == 1:
        return [text]
    if len(words) == 2 or max_lines == 2:
        best = min(range(1, len(words)), key=lambda i: abs(len(' '.join(words[:i])) - len(' '.join(words[i:]))))
        return [' '.join(words[:best]), ' '.join(words[best:])]
    return words[:max_lines - 1] + [' '.join(words[max_lines - 1:])]

def style_A(key):   # poster stack: big name on top, talent in front overlapping its lower part
    cv = red_bg(91)
    nm = poster_name(NAMES[key], int(W * 0.86), int(H * 0.11))
    put(cv, nm, W / 2, H * 0.185)
    place_person(cv, key, H * 0.185 + nm.height * 0.12, H * 0.72, W * 0.9)
    footer(cv)
    return cv

def style_B(key):   # giant stacked name behind, talent in front, outline of the name over the talent
    cv = to_canvas(grunge_bg(texture((4, 2, 3), (70, 6, 10), 93, cy=0.4, spread=1.2, speckle=0.6), 93))
    lines = name_lines(NAMES[key], 0, 0)
    avail = H * 0.5; gap = int(H * 0.008)
    masks = [fit(l, 'anton', int(W * 0.92), int((avail - gap * (len(lines) - 1)) / len(lines))) for l in lines]
    tot = sum(m.height for m in masks) + gap * (len(masks) - 1)
    y = H * 0.415 - tot / 2
    pos = []
    for m in masks:
        put(cv, solid(m, (238, 234, 230)), W / 2, y + m.height / 2); pos.append((m, y + m.height / 2)); y += m.height + gap
    place_person(cv, key, H * 0.14, H * 0.72, W * 0.86)
    for m, cy in pos:   # outline-only name over the talent
        th = max(2, int(m.height * 0.012))
        a_ = np.pad(np.array(m), th + 4)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th + 1, 2 * th + 1))
        e = cv2.subtract(cv2.dilate(a_, k), cv2.erode(a_, k))
        put(cv, solid(Image.fromarray(e), (238, 234, 230)), W / 2, cy)
    footer(cv)
    return cv

def style_C(key):   # echo rows: the name repeated in outline rows behind the talent, centre row solid
    cv = red_bg(95)
    m = fit(NAMES[key], 'anton', int(W * 0.94), int(H * 0.1))
    rows = 5; pitch = m.height * 1.02
    y0 = H * 0.4 - pitch * (rows - 1) / 2
    th = max(2, int(m.height * 0.02))
    a_ = np.pad(np.array(m), th + 4)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * th + 1, 2 * th + 1))
    ol = Image.fromarray(cv2.subtract(cv2.dilate(a_, k), cv2.erode(a_, k)))
    for r in range(rows):
        cy = y0 + r * pitch
        if r == rows // 2:
            put(cv, shadowed(m, (238, 234, 230), (40, 4, 6), int(m.height * 0.03)), W / 2, cy)
        else:
            op = 0.75 - 0.18 * abs(r - rows // 2)
            o = solid(ol, (238, 234, 230)); oa = np.array(o); oa[..., 3] = (oa[..., 3] * op).astype(np.uint8)
            put(cv, Image.fromarray(oa), W / 2, cy)
    place_person(cv, key, H * 0.25, H * 0.72, W * 0.7)
    footer(cv)
    return cv

WINGS = Image.open(A + 'machine_wings.png').convert('RGBA')

def circuits(seed, cx, cy, spread_w, spread_h, n=22):
    """Red circuit traces with nodes, routed outward from behind the talent (45/90 degree turns)."""
    r = np.random.default_rng(seed)
    lay = np.zeros((H, W), np.float32)
    th = max(2, int(2.2 * u))
    for _ in range(n):
        side = -1 if r.random() < 0.5 else 1
        x = cx + side * r.uniform(0.15, 0.3) * spread_w; y = cy + r.uniform(-0.45, 0.45) * spread_h
        pts = [(x, y)]
        for _seg in range(int(r.integers(3, 6))):
            if r.random() < 0.6:
                x += side * r.uniform(0.04, 0.14) * W
            else:
                d = r.uniform(0.03, 0.09) * W; x += side * d; y += d * (1 if r.random() < 0.5 else -1)
            pts.append((x, y))
        p = np.array(pts, np.int32)
        cv2.polylines(lay, [p.reshape(-1, 1, 2)], False, 1.0, th, cv2.LINE_AA)
        cv2.circle(lay, tuple(p[-1]), int(7 * u), 1.0, max(2, int(2 * u)), cv2.LINE_AA)
        cv2.circle(lay, tuple(p[0]), int(4 * u), 1.0, -1, cv2.LINE_AA)
    glow_ = cv2.GaussianBlur(lay, (0, 0), 6 * u)
    a = np.clip(lay * 0.55 + glow_ * 0.9, 0, 1)
    out = np.zeros((H, W, 4), np.uint8)
    out[..., 0] = 235; out[..., 1] = 30; out[..., 2] = 38; out[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')

def rim_and_glitch(p, seed):
    arr = np.array(p).astype(np.float32)
    al = arr[..., 3]
    k = max(3, int(p.width * 0.006)) | 1
    inner = np.clip(al - cv2.erode(al, np.ones((k, k), np.uint8)), 0, 255) / 255
    inner = cv2.GaussianBlur(inner, (0, 0), k * 0.6)
    arr[..., :3] = arr[..., :3] * (1 - 0.55 * inner[..., None]) + np.array([255, 40, 45], np.float32) * 0.55 * inner[..., None]
    # a few thin glitch slices with RGB split, kept to the body (away from faces)
    r = np.random.default_rng(seed); hh = arr.shape[0]
    for _ in range(3):
        y = int(r.uniform(0.55, 0.85) * hh); bh = int(r.uniform(0.004, 0.009) * hh); dx = int(r.choice([-1, 1]) * r.uniform(0.008, 0.02) * p.width)
        band = arr[y:y + bh].copy()
        band = np.roll(band, dx, axis=1)
        band[..., 0] = np.roll(band[..., 0], 6, axis=1); band[..., 2] = np.roll(band[..., 2], -6, axis=1)
        arr[y:y + bh] = band
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')

def style_M(key):   # Style A + machine elements (electric wings, circuit traces, rim light, glitch slices)
    cv = red_bg(91)
    nm = poster_name(NAMES[key], int(W * 0.86), int(H * 0.11))
    put(cv, nm, W / 2, H * 0.185)
    top, bottom, maxw = H * 0.185 + nm.height * 0.12, H * 0.72, W * 0.9
    p = cutout(key)
    sc = min(maxw / p.width, (bottom - top) / p.height)
    p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    pcy = bottom - p.height / 2
    # circuits + wings behind the talent
    put(cv, circuits(hash(key) % 1000, W / 2, H * 0.45, W * 0.9, H * 0.45), W / 2, H / 2)
    head_w = min(p.width, p.height * 0.8)
    wsc = (head_w * 1.25) / 860
    wg = WINGS.resize((int(WINGS.width * wsc), int(WINGS.height * wsc)), Image.LANCZOS)
    wcy = (bottom - p.height) + p.height * 0.3 + wg.height * 0.12
    wl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); wl.alpha_composite(wg, (int(W / 2 - wg.width / 2), int(wcy - wg.height / 2)))
    wa = np.array(wl).astype(np.float32); gy = np.arange(H) / H
    wa[..., 3] *= np.clip((0.655 - gy) / 0.09, 0, 1)[:, None]      # gone before the title
    put(cv, Image.fromarray(wa.astype(np.uint8), 'RGBA'), W / 2, H / 2)
    halo, _ = head_halo(p, op=0.65)
    put(cv, halo, W / 2, pcy)
    put(cv, rim_and_glitch(p, hash(key) % 997), W / 2, pcy)
    footer(cv)
    return cv

import json as _json
FACES_CUT = _json.load(open(os.environ['CUT_FACES'])) if os.environ.get('CUT_FACES') else {}

def face_mask(key, w, h, sc):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    fb = FACES_CUT.get(key) or []
    if fb:
        fx, fy, fw, fh = fb[0]
        cx = (fx - CUT_BB[0] + fw / 2) * sc; cy = (fy - CUT_BB[1] + fh / 2) * sc
        rx, ry = fw * sc * 0.75, fh * sc * 0.95
    else:                       # fallback: protect the head at the top of the figure
        cx, cy, rx, ry = w * 0.45, h * 0.2, w * 0.3, h * 0.22
    d = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    m = np.clip((1.25 - d) / 0.35, 0, 1)
    return m * m * (3 - 2 * m), (cx, cy, rx, ry)

def body_circuits(w, h, seed, top):
    r = np.random.default_rng(seed); lay = np.zeros((h, w), np.float32)
    th = max(2, int(2.0 * u))
    for _ in range(26):
        x = r.uniform(0.15, 0.85) * w; y = r.uniform(top, 0.95) * h
        pts = [(x, y)]
        for _s in range(int(r.integers(2, 5))):
            if r.random() < 0.5:
                x += r.choice([-1, 1]) * r.uniform(0.05, 0.16) * w
            else:
                d = r.uniform(0.03, 0.08) * w; x += r.choice([-1, 1]) * d; y += d
            pts.append((x, y))
        p_ = np.array(pts, np.int32)
        cv2.polylines(lay, [p_.reshape(-1, 1, 2)], False, 1.0, th, cv2.LINE_AA)
        cv2.circle(lay, tuple(p_[-1]), int(6 * u), 1.0, max(2, int(2 * u)), cv2.LINE_AA)
    return lay

def machine_person(key, maxw, maxh, seed):
    """Bold, abstracted 'machine' treatment of the cut-out talent; face kept clean."""
    p = cutout(key)
    sc = min(maxw / p.width, maxh / p.height)
    p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    sc_total = sc
    arr = np.array(p).astype(np.float32); h, w = arr.shape[:2]
    al = arr[..., 3] / 255
    fm, (fcx, fcy, frx, fry) = face_mask(key, w, h, sc_total)
    rgb = arr[..., :3]
    # bold: clarity + contrast
    bl = cv2.GaussianBlur(rgb, (0, 0), 3 * u)
    rgb = np.clip(rgb + (rgb - bl) * 0.7, 0, 255)
    x = rgb / 255; rgb = (x + (x * x * (3 - 2 * x) - x) * 0.35) * 255
    body = (1 - fm) * (al > 0.05)
    # machine-vision etch from the photo's own edges
    g = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    e = cv2.Canny(cv2.GaussianBlur(g, (5, 5), 0), 40, 110).astype(np.float32) / 255
    e = cv2.dilate(e, np.ones((2, 2), np.uint8))
    eg = cv2.GaussianBlur(e, (0, 0), 3 * u)
    etch = np.clip(e * 0.8 + eg * 1.2, 0, 1) * al * (0.7 * body + 0.08 * fm)
    # circuit traces on clothing
    ci = body_circuits(w, h, seed, (fcy + fry * 1.1) / h)
    ci = np.clip(ci * 0.9 + cv2.GaussianBlur(ci, (0, 0), 4 * u) * 1.2, 0, 1) * al * body
    # scanlines + red scan band
    sl = np.ones(h, np.float32); sl[::max(2, int(5 * u))] = 0.78
    rgb *= (sl[:, None] * (1 - 0.8 * fm) + 0.8 * fm * 1.0)[..., None] if False else (1 - (1 - sl[:, None]) * (1 - 0.85 * fm))[..., None]
    band_y = fcy + fry * 1.6
    band = np.exp(-((np.arange(h) - band_y) / (6 * u)) ** 2)[:, None] * al * body
    red = np.array([255, 34, 40], np.float32)
    rgb = rgb * (1 - etch[..., None] * 0.85) + red * etch[..., None] * 0.85
    rgb = rgb * (1 - ci[..., None] * 0.8) + red * ci[..., None] * 0.8
    rgb = rgb * (1 - band[..., None] * 0.6) + np.array([255, 120, 120], np.float32) * band[..., None] * 0.6
    # inner red rim light
    k = max(3, int(w * 0.007)) | 1
    inner = np.clip(arr[..., 3] - cv2.erode(arr[..., 3], np.ones((k, k), np.uint8)), 0, 255) / 255
    inner = cv2.GaussianBlur(inner, (0, 0), k * 0.6)
    rgb = rgb * (1 - 0.6 * inner[..., None]) + red * 0.6 * inner[..., None]
    arr[..., :3] = np.clip(rgb, 0, 255)
    # digital break-up: blocks on one side detach and drift outward
    r = np.random.default_rng(seed + 1)
    side = 1 if r.random() < 0.5 else -1
    padx = int(w * 0.28)
    big = np.zeros((h, w + 2 * padx, 4), np.float32); big[:, padx:padx + w] = arr
    bs = max(8, int(15 * u))
    xs = np.where(al.max(0) > 0.2)[0]; x0, x1 = xs.min(), xs.max()
    for by in range(int(fcy + fry * 0.9), h - bs, bs):
        for bx in range(0, w - bs, bs):
            rel = (bx - x0) / max(1, x1 - x0)
            t = rel if side > 0 else 1 - rel
            if t < 0.62 or al[by:by + bs, bx:bx + bs].mean() < 0.5 or fm[by:by + bs, bx:bx + bs].max() > 0.2:
                continue
            pr = (t - 0.62) / 0.38
            if r.random() > 0.25 + 0.65 * pr:
                continue
            blk = arr[by:by + bs, bx:bx + bs].copy()
            big[by:by + bs, padx + bx:padx + bx + bs, 3] *= r.uniform(0.0, 0.35)   # hole in the body
            for j in range(int(r.integers(1, 3))):
                dx = side * int(bs * r.uniform(1.0, 6.0) * (0.6 + pr))
                dy = int(bs * r.uniform(-0.6, 0.6))
                tx, ty = padx + bx + dx, by + dy
                if 0 <= tx < big.shape[1] - bs and 0 <= ty < h - bs:
                    b2 = blk.copy(); b2[..., 3] *= r.uniform(0.45, 0.95) * (1 - 0.3 * j)
                    if r.random() < 0.4:
                        b2[..., :3] = b2[..., :3] * 0.4 + red * 0.6
                    reg = big[ty:ty + bs, tx:tx + bs]
                    a2 = b2[..., 3:4] / 255
                    reg[..., :3] = reg[..., :3] * (1 - a2) + b2[..., :3] * a2
                    reg[..., 3] = np.maximum(reg[..., 3], b2[..., 3])
    return Image.fromarray(np.clip(big, 0, 255).astype(np.uint8), 'RGBA')

def style_X(key):   # Style A, bold machine-treated talent
    cv = red_bg(91)
    nm = poster_name(NAMES[key], int(W * 0.88), int(H * 0.115))
    put(cv, nm, W / 2, H * 0.183)
    top, bottom = H * 0.183 + nm.height * 0.05, H * 0.73
    seed = sum(map(ord, key))
    pm = machine_person(key, W * 0.9, bottom - top, seed)
    pcy = bottom - pm.height / 2
    put(cv, circuits(seed, W / 2, H * 0.45, W * 0.9, H * 0.45), W / 2, H / 2)
    # wings (poster DNA) around the head
    head_w = W * 0.34
    wsc = (head_w * 1.3) / 860
    wg = WINGS.resize((int(WINGS.width * wsc), int(WINGS.height * wsc)), Image.LANCZOS)
    wl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); wl.alpha_composite(wg, (int(W / 2 - wg.width / 2), int(top + H * 0.07 - wg.height * 0.12)))
    wa = np.array(wl).astype(np.float32); gy = np.arange(H) / H
    wa[..., 3] *= np.clip((0.655 - gy) / 0.09, 0, 1)[:, None]
    put(cv, Image.fromarray(wa.astype(np.uint8), 'RGBA'), W / 2, H / 2)
    # dark backlight shadow + red halo to seat the figure
    sh = np.array(pm).astype(np.float32)[..., 3]
    shb = cv2.GaussianBlur(sh, (0, 0), W * 0.02)
    shadow = np.zeros(sh.shape + (4,), np.uint8); shadow[..., 3] = np.clip(shb * 0.75, 0, 255).astype(np.uint8)
    put(cv, Image.fromarray(shadow, 'RGBA'), W / 2 + W * 0.012, pcy + H * 0.01)
    halo, _ = head_halo(pm, op=0.75)
    put(cv, halo, W / 2, pcy)
    # bottom fade so the figure sinks into the title area
    pa = np.array(pm).astype(np.float32); yy = np.linspace(0, 1, pa.shape[0])
    pa[..., 3] *= np.clip((1 - yy) / 0.2, 0, 1)[:, None] ** 1.2
    put(cv, Image.fromarray(pa.astype(np.uint8), 'RGBA'), W / 2, pcy)
    footer(cv)
    return cv


def machine_bg(seed=91):
    """Machine background: riveted armour plating, seams, vents, red circuitry and a turbine ring behind the talent."""
    r = np.random.default_rng(seed)
    f = np.zeros((H, W), np.float32)            # luminance of the plating
    # brushed-metal streak maps (horizontal / vertical)
    bh = cv2.resize(r.random((H // 2, 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    bv = cv2.resize(r.random((24, W // 2)).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    panels = []
    def split(x0, y0, x1, y1, d):
        w, h = x1 - x0, y1 - y0
        if d > 4 or (w < W * 0.34 and h < H * 0.26) or (d > 1 and r.random() < 0.18):
            panels.append((x0, y0, x1, y1)); return
        if w / W > h / H:
            m = int(x0 + w * r.uniform(0.32, 0.68)); split(x0, y0, m, y1, d + 1); split(m, y0, x1, y1, d + 1)
        else:
            m = int(y0 + h * r.uniform(0.32, 0.68)); split(x0, y0, x1, m, d + 1); split(x0, m, x1, y1, d + 1)
    split(-int(W * 0.02), -int(H * 0.02), int(W * 1.02), int(H * 1.02), 0)
    seam = max(3, int(4 * u)); bev = max(2, int(3 * u))
    hi = np.zeros((H, W), np.float32); sh = np.zeros((H, W), np.float32); dots = np.zeros((H, W), np.float32)
    for (x0, y0, x1, y1) in panels:
        a0, b0, a1, b1 = max(0, x0 + seam), max(0, y0 + seam), min(W, x1 - seam), min(H, y1 - seam)
        if a1 <= a0 or b1 <= b0: continue
        tone = r.uniform(0.5, 1.2)
        br = bh if r.random() < 0.6 else bv
        f[b0:b1, a0:a1] = tone * (0.62 + 0.6 * br[b0:b1, a0:a1] ** 1.5)
        cv2.line(hi, (a0, b0), (a1, b0), 1.0, bev); cv2.line(hi, (a0, b0), (a0, b1), 1.0, bev)
        cv2.line(sh, (a0, b1), (a1, b1), 1.0, bev); cv2.line(sh, (a1, b0), (a1, b1), 1.0, bev)
        ins = int(16 * u); rad = max(3, int(5 * u))
        for (cx_, cy_) in [(a0 + ins, b0 + ins), (a1 - ins, b0 + ins), (a0 + ins, b1 - ins), (a1 - ins, b1 - ins)]:
            cv2.circle(sh, (cx_ + 2, cy_ + 2), rad, 0.9, -1, cv2.LINE_AA)
            cv2.circle(dots, (cx_, cy_), rad, 1.0, -1, cv2.LINE_AA)
        pw, ph = a1 - a0, b1 - b0
        if r.random() < 0.3 and pw > W * 0.12 and ph > H * 0.08:   # vent grille
            n = int(r.integers(5, 10)); sx = int(pw * 0.15); sy = int(ph * 0.2)
            gap = (ph - 2 * sy) / n
            for i in range(n):
                y = int(b0 + sy + gap * (i + 0.5))
                cv2.line(sh, (a0 + sx, y), (a1 - sx, y), 1.0, max(3, int(gap * 0.45)), cv2.LINE_AA)
                cv2.line(hi, (a0 + sx, y + int(gap * 0.28)), (a1 - sx, y + int(gap * 0.28)), 0.6, max(1, int(1.5 * u)), cv2.LINE_AA)
    f = f * (1 - 0.9 * np.clip(sh, 0, 1)) + 0.9 * hi + 1.1 * dots
    # lighting: bright red core behind the talent, dark machine edges
    yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
    d = np.sqrt(((xx - W / 8) / (W / 4)) ** 2 + ((yy - H / 4 * 0.42) / (H / 4)) ** 2)
    L = cv2.resize(np.clip(1.2 - d * 1.75, 0.12, 1.2), (W, H))
    base = np.array([125, 20, 24], np.float32)
    img = f[..., None] * L[..., None] * base
    # turbine ring behind the talent
    ring = np.zeros((H, W), np.float32); rg = np.zeros((H, W), np.float32)
    c = (W // 2, int(H * 0.45)); R = int(W * 0.47)
    for rr, th, val in [(R, 6, 0.9), (int(R * 0.93), 2, 0.6), (int(R * 0.78), 4, 0.7), (int(R * 0.62), 2, 0.5)]:
        cv2.circle(ring, c, rr, val, max(1, int(th * u)), cv2.LINE_AA)
    for k in range(48):   # gear teeth
        a = 2 * math.pi * k / 48
        p1 = (int(c[0] + math.cos(a) * R), int(c[1] + math.sin(a) * R))
        p2 = (int(c[0] + math.cos(a) * R * 1.05), int(c[1] + math.sin(a) * R * 1.05))
        cv2.line(ring, p1, p2, 0.8, max(3, int(14 * u)))
    for k in range(120):  # tick marks
        a = 2 * math.pi * k / 120; l = 0.05 if k % 10 == 0 else 0.025
        p1 = (int(c[0] + math.cos(a) * R * 0.78), int(c[1] + math.sin(a) * R * 0.78))
        p2 = (int(c[0] + math.cos(a) * R * (0.78 + l)), int(c[1] + math.sin(a) * R * (0.78 + l)))
        cv2.line(ring, p1, p2, 0.7, max(1, int(2 * u)), cv2.LINE_AA)
    for k in range(6):    # glowing arc segments
        st = k * 60 + 8
        cv2.ellipse(rg, c, (int(R * 0.86), int(R * 0.86)), 0, st, st + 38, 1.0, max(3, int(7 * u)), cv2.LINE_AA)
    ring = cv2.GaussianBlur(ring, (0, 0), 0.8 * u)
    img = img * (1 - 0.35 * ring[..., None]) + ring[..., None] * np.array([120, 70, 72], np.float32) * L[..., None]
    # red circuitry + glowing arcs
    lay = np.zeros((H, W), np.float32)
    th = max(2, int(2 * u))
    for _ in range(30):
        side = -1 if r.random() < 0.5 else 1
        x = W / 2 + side * r.uniform(0.3, 0.45) * W; y = r.uniform(0.05, 0.95) * H
        pts = [(x, y)]
        for _s in range(int(r.integers(2, 5))):
            if r.random() < 0.55: x += side * r.uniform(0.03, 0.1) * W
            else:
                dd = r.uniform(0.02, 0.06) * W; x += side * dd; y += dd * (1 if r.random() < 0.5 else -1)
            pts.append((x, y))
        pp = np.array(pts, np.int32)
        cv2.polylines(lay, [pp.reshape(-1, 1, 2)], False, 1.0, th, cv2.LINE_AA)
        cv2.circle(lay, tuple(pp[-1]), int(6 * u), 1.0, max(2, int(2 * u)), cv2.LINE_AA)
    lay = np.maximum(lay * 0.8, rg)
    gl = cv2.GaussianBlur(lay, (0, 0), 7 * u)
    a = np.clip(lay * 0.7 + gl * 1.1, 0, 1)[..., None]
    img = img * (1 - a) + a * np.array([255, 40, 40], np.float32)
    # fine grain + light scratches so it sits with the print texture
    n = cv2.resize(r.random((H // 2 + 1, W // 2 + 1)).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    img *= (0.9 + 0.2 * n)[..., None]
    return to_canvas(np.clip(img, 0, 255).astype(np.uint8))

TOPADJ = {'SHAGBA': 0.045, 'DJ_MACQUEEN': 0.05, 'RUGER': 0.06, '6UFF': 0.06, 'JUNO': 0.06, 'XL': 0.09, 'FAZI': 0.06, 'OBEY_THE_HYPEMAN': 0.055, 'SMILEY_SKINNY': 0.06, 'VICE_VERSA': 0.05, 'Qiqii': 0.045, 'Fatboy_E': 0.06, 'Straffitti': 0.06, 'Kaartoon_k': 0.05, 'SMADA': 0.05,
          'Star_lhinz': 0.06, 'REEPLAY': 0.035, 'EESKAY': 0.03, 'Richmond_DJ': 0.05, 'SWAGGER_P': 0.03}   # push tall/wide heads down so the name stays legible

def style_AI(key):   # poster stack with the AI cyborg portrait
    cv = machine_bg(91) if os.environ.get('AIBG', 'machine') == 'machine' else red_bg(91)
    nm = poster_name(NAMES[key], int(W * 0.88), int(H * 0.115))
    put(cv, nm, W / 2, H * 0.183)
    if key == 'JESUS_BOYS':   # finished group artwork: framed, overlapping the name like the portraits
        art = ImageOps.contain(load_photo(key), (int(W * 0.5), int(H * 0.4)), Image.LANCZOS).convert('RGBA')
        b = max(4, int(art.width * 0.01))
        fr = Image.new('RGBA', (art.width + 2 * b, art.height + 2 * b), (20, 4, 6, 255)); fr.alpha_composite(art, (b, b))
        cy = H * 0.655 - fr.height / 2
        wg = WINGS.resize((int(W * 1.0), int(WINGS.height * W * 1.0 / WINGS.width)), Image.LANCZOS)
        wl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); wl.alpha_composite(wg, (int(W / 2 - wg.width / 2), int(cy - wg.height * 0.42)))
        wa = np.array(wl).astype(np.float32); gy = np.arange(H) / H
        wa[..., 3] *= np.clip((0.66 - gy) / 0.08, 0, 1)[:, None]
        put(cv, Image.fromarray(wa.astype(np.uint8), 'RGBA'), W / 2, H / 2)
        halo, _ = head_halo(fr, op=0.7); put(cv, halo, W / 2, cy)
        put(cv, fr, W / 2, cy)
        footer(cv)
        return cv
    top, bottom = H * (0.183 + TOPADJ.get(key, 0)) + nm.height * 0.02, H * 0.735
    p = cutout(key)
    sc = min(W * 0.96 / p.width, (bottom - top) / p.height)
    p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    pcy = bottom - p.height / 2
    if os.environ.get('RIM') or key in PHOTO_KEYS:   # real photo (no AI render): red machine rim light on the figure's edges
        arr = np.array(p).astype(np.float32); al = arr[..., 3]
        k = max(3, int(p.width * 0.012)) | 1
        inner = cv2.GaussianBlur(np.clip(al - cv2.erode(al, np.ones((k, k), np.uint8)), 0, 255) / 255, (0, 0), k * 0.8)
        arr[..., :3] = arr[..., :3] * (1 - 0.6 * inner[..., None]) + np.array([255, 35, 40], np.float32) * 0.6 * inner[..., None]
        arr[..., :3] = arr[..., :3] * 0.92 + np.array([40, 0, 0], np.float32) * 0.08
        p = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    sh = np.array(p).astype(np.float32)[..., 3]
    shb = cv2.GaussianBlur(sh, (0, 0), W * 0.02)
    shadow = np.zeros(sh.shape + (4,), np.uint8); shadow[..., 3] = np.clip(shb * 0.7, 0, 255).astype(np.uint8)
    put(cv, Image.fromarray(shadow, 'RGBA'), W / 2 + W * 0.01, pcy + H * 0.01)
    halo, _ = head_halo(p, op=0.6)
    put(cv, halo, W / 2, pcy)
    put(cv, p, W / 2, pcy)
    footer(cv)
    return cv

AI_DIR = os.environ.get('AI_DIR', '')

def head_metrics(alpha):
    a = alpha > 128
    rows = np.where(a.any(1))[0]
    top, bot = rows.min(), rows.max(); bh = bot - top
    ws, cs = [], []
    for y in range(int(top + 0.04 * bh), max(int(top + 0.14 * bh), int(top + 0.04 * bh) + 2)):
        xs = np.where(a[y])[0]
        if len(xs): ws.append(xs.max() - xs.min()); cs.append((xs.max() + xs.min()) / 2)
    if not ws:
        xs = np.where(a.any(0))[0]; ws = [xs.max() - xs.min()]; cs = [(xs.max() + xs.min()) / 2]
    print('  head', int(top), int(np.median(ws)), int(np.median(cs)), 'bh', int(bh))
    return top, float(np.median(ws)), float(np.median(cs))

def machine_crown(key):
    """Spikes / chrome / red tendrils from the AI render, with the AI person removed."""
    ai = np.array(Image.open(f'{AI_DIR}/{key}_cut.png')).astype(np.float32)
    pm = np.array(Image.open(f'{AI_DIR}/person_{key}.png').getchannel('A')).astype(np.float32)
    pm_d = cv2.dilate(pm, np.ones((9, 9), np.uint8))
    ai[..., 3] *= np.clip(1 - pm_d / 255, 0, 1)
    return Image.fromarray(ai.astype(np.uint8), 'RGBA'), pm

def style_HY(key):   # hybrid: the real photo (exact likeness) + AI machine crown behind + cyber touches
    cv = red_bg(91)
    nm = poster_name(NAMES[key], int(W * 0.88), int(H * 0.115))
    put(cv, nm, W / 2, H * 0.183)
    top, bottom = H * 0.183 + nm.height * 0.08, H * 0.735
    p = cutout(key)
    sc = min(W * 0.92 / p.width, (bottom - top) / p.height)
    p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    px0, py0 = W / 2 - p.width / 2, bottom - p.height
    # align the AI crown to the real head (head top + head width)
    crown, pm = machine_crown(key)
    rt, rw, rc = head_metrics(np.array(p.getchannel('A')))
    at, aw, ac = head_metrics(pm)
    s2 = rw / aw
    crown = crown.resize((int(crown.width * s2), int(crown.height * s2)), Image.LANCZOS)
    cx0 = px0 + rc - ac * s2; cy0 = py0 + rt - at * s2
    ca = np.array(crown).astype(np.float32)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); lay.alpha_composite(Image.fromarray(ca.astype(np.uint8)), (int(cx0), int(cy0)))
    la = np.array(lay).astype(np.float32); gy = np.arange(H) / H
    la[..., 3] *= np.clip((0.7 - gy) / 0.08, 0, 1)[:, None]
    put(cv, Image.fromarray(la.astype(np.uint8), 'RGBA'), W / 2, H / 2)
    # seat + light the real photo
    pcy = bottom - p.height / 2
    sh = np.array(p).astype(np.float32)[..., 3]
    shadow = np.zeros(sh.shape + (4,), np.uint8); shadow[..., 3] = np.clip(cv2.GaussianBlur(sh, (0, 0), W * 0.02) * 0.7, 0, 255).astype(np.uint8)
    put(cv, Image.fromarray(shadow, 'RGBA'), W / 2 + W * 0.01, pcy + H * 0.01)
    halo, _ = head_halo(p, op=0.55)
    put(cv, halo, W / 2, pcy)
    arr = np.array(p).astype(np.float32); al = arr[..., 3]
    k = max(3, int(p.width * 0.008)) | 1
    inner = cv2.GaussianBlur(np.clip(al - cv2.erode(al, np.ones((k, k), np.uint8)), 0, 255) / 255, (0, 0), k * 0.7)
    arr[..., :3] = arr[..., :3] * (1 - 0.6 * inner[..., None]) + np.array([255, 40, 45], np.float32) * 0.6 * inner[..., None]
    put(cv, Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA'), W / 2, pcy)
    footer(cv)
    return cv

CROWN = Image.open(A + 'machine_crown.png').convert('RGBA')
CROWN_G = _json.load(open(A + 'machine_crown.json'))

def style_CR(key):   # real photo (exact likeness) + AI chrome/electric crown mounted behind the head
    cv = red_bg(91)
    nm = poster_name(NAMES[key], int(W * 0.88), int(H * 0.115))
    top, bottom = H * 0.2, H * 0.735
    p = cutout(key)
    sc = min(W * 0.9 / p.width, (bottom - top) / p.height)
    p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    px0, py0 = W / 2 - p.width / 2, bottom - p.height
    rt, rw, rc = head_metrics(np.array(p.getchannel('A')))
    hx, hy = px0 + rc, py0 + rt + rw * 0.58           # head centre
    s2 = (rw * 0.6) / CROWN_G['r']
    cr = CROWN.resize((int(CROWN.width * s2), int(CROWN.height * s2)), Image.LANCZOS)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lay.alpha_composite(cr, (int(hx - CROWN_G['cx'] * s2), int(hy - CROWN_G['cy'] * s2)))
    la = np.array(lay).astype(np.float32); gy = np.arange(H) / H
    la[..., 3] *= np.clip((0.72 - gy) / 0.08, 0, 1)[:, None]
    put(cv, Image.fromarray(la.astype(np.uint8), 'RGBA'), W / 2, H / 2)
    put(cv, nm, W / 2, H * 0.183)          # name sits over the crown, under the talent
    pcy = bottom - p.height / 2
    sh = np.array(p).astype(np.float32)[..., 3]
    shadow = np.zeros(sh.shape + (4,), np.uint8); shadow[..., 3] = np.clip(cv2.GaussianBlur(sh, (0, 0), W * 0.018) * 0.75, 0, 255).astype(np.uint8)
    put(cv, Image.fromarray(shadow, 'RGBA'), W / 2 + W * 0.008, pcy + H * 0.008)
    arr = np.array(p).astype(np.float32); al = arr[..., 3]
    k = max(3, int(p.width * 0.008)) | 1
    inner = cv2.GaussianBlur(np.clip(al - cv2.erode(al, np.ones((k, k), np.uint8)), 0, 255) / 255, (0, 0), k * 0.7)
    arr[..., :3] = arr[..., :3] * (1 - 0.55 * inner[..., None]) + np.array([255, 40, 45], np.float32) * 0.55 * inner[..., None]
    put(cv, Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA'), W / 2, pcy)
    footer(cv)
    return cv

def save_flyer(cv, key, style):
    rgb = grain(grunge_over(cv, 91).convert('RGBA'), 6)
    out = rgb.resize((SW, SH), Image.LANCZOS)
    fn = f'{OUT}/ROTM_TALENT_{style}_{NAMES[key].replace(" ", "-")}_4x5_1080x1350.png'
    out.save(fn, optimize=True); print('saved', fn.split('/')[-1])

if __name__ == '__main__':
    grade(Image.new('RGB', (2, 2)))   # initialise LUT_RED
    keys = os.environ.get('KEYS', '').split(',') if os.environ.get('KEYS') else list(NAMES)
    styles = os.environ.get('STYLES', 'A,B,C').split(',')
    fns = {'A': style_A, 'B': style_B, 'C': style_C, 'M': style_M, 'X': style_X, 'AI': style_AI, 'HY': style_HY, 'CR': style_CR}
    for k in keys:
        for st in styles:
            save_flyer(fns[st](k), k, st)
