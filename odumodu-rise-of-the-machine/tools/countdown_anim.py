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

SPC = Image.open(A + 'spons_clean.png').convert('RGBA')   # logos keyed off the poster texture
def sponsors(w):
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


# ================================================================ 8 s ANIMATED COUNTDOWN (4:5, 1080x1350)
import subprocess, time as _time
FPS = 30; DUR = 8.0; NF = int(FPS * DUR)
FW, FH = SW, SH
AOFF = 10.88                                  # song from src 10.88 s: the drop lands at 1.0 s
KICKS = [k - AOFF for k in [11.877, 12.156, 12.597, 13.015, 13.619, 13.897, 15.662, 15.94, 16.219, 17.252, 17.67, 18.541]]

def half(im):
    return np.array(im.resize((max(1, im.width // 2), max(1, im.height // 2)), Image.LANCZOS)).astype(np.float32)

class Layer:
    def __init__(self, im2x, cx2, cy2):   # built at 2x, centre given in 2x coords
        self.a = half(im2x)
        self.cx, self.cy = cx2 / 2, cy2 / 2

def comp(cv, arr, cx, cy, op=1.0, sc=1.0, dx=0, dy=0):
    if op <= 0.002:
        return
    if abs(sc - 1) > 1e-3:
        arr = cv2.resize(arr, (max(1, int(arr.shape[1] * sc)), max(1, int(arr.shape[0] * sc))), interpolation=cv2.INTER_LINEAR)
    h, w = arr.shape[:2]
    x = int(round(cx - w / 2 + dx)); y = int(round(cy - h / 2 + dy))
    x0, y0, x1, y1 = max(0, x), max(0, y), min(FW, x + w), min(FH, y + h)
    if x1 <= x0 or y1 <= y0:
        return
    sub = arr[y0 - y:y1 - y, x0 - x:x1 - x]
    a = sub[:, :, 3:4] / 255.0 * op
    cv[y0:y1, x0:x1] = cv[y0:y1, x0:x1] * (1 - a) + sub[:, :, :3] * a

def add_glow(cv, x, y, r, inten, col=(255, 25, 25)):
    r = int(max(3, r)); x0, y0 = int(x - r), int(y - r)
    yy, xx = np.mgrid[-r:r, -r:r].astype(np.float32)
    g = np.exp(-(xx ** 2 + yy ** 2) / (2 * (r / 3) ** 2)) * inten
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(FW, x0 + 2 * r), min(FH, y0 + 2 * r)
    if cx1 <= cx0 or cy1 <= cy0:
        return
    cv[cy0:cy1, cx0:cx1] += g[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0, None] * np.array(col, np.float32)

def slam(t, t0):
    k = int((t - t0) * FPS + 1e-6)
    return [1.45, 1.18, 1.05][k] if 0 <= k < 3 else 1.0

def kick_env(t, d=0.14):
    a = 0.0
    for k in KICKS:
        if 0 <= t - k < d:
            a = max(a, 1 - (t - k) / d)
    return a

def ease(x):
    x = min(1, max(0, x)); return 1 - (1 - x) ** 3

def build(days):
    """Same construction as the 4:5 flyer, kept as separate layers for animation."""
    p = (7 - days) / 7.0
    lo = lerp((3, 2, 2), (38, 1, 4), p); hi = lerp((34, 4, 6), (132, 8, 14), p)
    bg = grunge_bg(texture(lo, hi, 40 + days, cy=0.4, spread=1.2, speckle=0.6), 40 + days).astype(np.float32)
    word = 'TODAY' if days == 0 else str(days)
    nmask = fit(word, 'anton', int(W * (0.9 if days == 0 else 0.6)), int(H * (0.3 if days == 0 else 0.47)))
    ncx, ncy = W / 2, H * 0.455
    hd = scaled(HEAD, w=int(W * 0.72))
    hy = H * 0.172 + hd.height / 2 - hd.height * 0.114
    # black pool under the head baked into the background
    pool = np.zeros((H // 4, W // 4), np.float32)
    by = (hy + hd.height * 0.43) / 4
    cv2.ellipse(pool, (W // 8, int(by)), (int(W * 0.38 / 4), int(H * 0.075 / 4)), 0, 0, 360, 1.0, -1)
    pool = cv2.resize(cv2.GaussianBlur(pool, (0, 0), W / 4 * 0.07), (W, H))
    bg *= (1 - 0.97 * np.clip(pool * 1.3, 0, 1))[:, :, None]
    L = {}
    L['bg'] = cv2.resize(bg, (FW, FH), interpolation=cv2.INTER_AREA)
    solid_n = shadowed(nmask, WHT, BLK, int(nmask.height * 0.03))
    arr = np.array(solid_n).astype(np.float32)
    ys = ncy - solid_n.height / 2 + np.arange(solid_n.height)
    arr[:, :, 3] *= np.clip(1 - (ys - H * 0.5) / (H * 0.14), 0, 1)[:, None]
    L['num'] = Layer(Image.fromarray(arr.astype(np.uint8), 'RGBA'), ncx, ncy)
    nm = fit('ODUMODUBLVCK', 'anton', int(W * 0.84), int(H * 0.105))
    L['name'] = Layer(shadowed(nm, WHT, BLK, int(nm.height * 0.03)), W / 2, H * 0.158)
    L['kal'] = Layer(scaled(KAL, w=int(W * 0.14)), W / 2, H * 0.05)
    ha = np.array(hd).astype(np.float32)
    yy_ = np.linspace(0, 1, ha.shape[0])
    ha[:, :, 3] *= np.clip(1 - (yy_ - 0.80) / 0.19, 0, 1)[:, None] ** 1.4
    hdf = Image.fromarray(ha.astype(np.uint8), 'RGBA')
    halo, _ = head_halo(hdf, op=0.55 + 0.35 * p)
    L['halo'] = Layer(halo, W / 2, hy)
    L['head'] = Layer(hdf, W / 2, hy)
    s = hd.width / HEAD.width
    L['eye'] = ((W / 2 + (EYE[0] - HEAD.width / 2) * s) / 2, (hy + (EYE[1] - HEAD.height / 2) * s) / 2)
    L['p'] = p
    # numeral outline (at 1x): contour path for draw-on + metallic colour field
    m1 = np.array(nmask.resize((nmask.width // 2, nmask.height // 2), Image.LANCZOS))
    pad = 40
    m1 = np.pad(m1, pad)
    cs, _ = cv2.findContours((m1 > 127).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    L['contours'] = [c[:, 0, :] for c in cs if len(c) > 20]
    th2 = max(2, int(m1.shape[0] * 0.011))
    L['th'] = th2
    hh, ww = m1.shape
    yy = np.linspace(0, 1, hh)[:, None]; xx = np.linspace(0, 1, ww)[None, :]
    L['sheen_xy'] = (yy, xx)
    L['ol_size'] = (ww, hh)
    L['ol_c'] = (ncx / 2, ncy / 2)
    if days:
        lab = bold_text(fit('DAY TO GO' if days == 1 else 'DAYS TO GO', 'anton', int(W * 0.38), int(H * 0.042)), stroke_frac=0.05, shadow_frac=0.07)
        L['lab'] = Layer(lab, W / 2, H * 0.735)
    L['title'] = Layer(scaled(TITLE, w=int(W * 0.6)), W / 2, H * 0.822)
    L['date'] = Layer(date_line(int(W * 0.74), 'DEC. 18TH', VENUE, scol=WHT), W / 2, H * 0.873)
    L['url'] = Layer(url_box(W * 0.5), W / 2, H * 0.908)
    L['sp'] = Layer(sponsors(W * 0.5), W / 2, H * 0.963)
    L['filled'] = 7 - days
    return L

def metal(L, t):
    yy, xx = L['sheen_xy']
    band = 0.5 + 0.5 * np.sin((yy * 3.2 + xx * 0.6 - t * 0.35) * 2 * np.pi)   # sheen slides slowly
    hi = np.clip((band - 0.78) / 0.22, 0, 1) ** 1.5
    lo = np.clip((0.3 - band) / 0.3, 0, 1)
    col = np.empty(band.shape + (3,), np.float32)
    col[..., 0] = 175 + 70 * band - 80 * lo + 10 * hi
    col[..., 1] = 10 + 6 * band + 205 * hi
    col[..., 2] = 18 + 6 * band + 195 * hi
    return col

def outline_layer(L, prog, t, glow_boost):
    ww, hh = L['ol_size']
    m = np.zeros((hh, ww), np.uint8)
    heads = []
    for c in L['contours']:
        n = len(c); k = int(n * min(1, prog))
        if k < 2:
            continue
        cv2.polylines(m, [c[:k].reshape(-1, 1, 2)], False, 255, L['th'], cv2.LINE_AA)
        if prog < 1:
            heads.append(c[k - 1])
    col = metal(L, t)
    core = cv2.erode(m, np.ones((max(1, L['th'] // 2),) * 2, np.uint8)).astype(np.float32) / 255
    col *= (0.62 + 0.38 * core)[..., None]
    gl = cv2.GaussianBlur(m, (0, 0), max(3, hh * 0.012)).astype(np.float32) / 255
    glow_l = np.zeros((hh, ww, 4), np.float32)
    glow_l[..., 0] = 255; glow_l[..., 1] = 18; glow_l[..., 2] = 28
    glow_l[..., 3] = np.clip(gl * (1.1 + 0.9 * glow_boost) * 255, 0, 255)
    ol = np.dstack([np.clip(col, 0, 255), m.astype(np.float32)])
    return glow_l, ol, heads

def slices(arr, amt, seed):
    if amt <= 0.01:
        return arr
    r = np.random.default_rng(seed); out = arr.copy(); h = arr.shape[0]
    for _ in range(int(4 + 10 * amt)):
        y = int(r.integers(0, h)); bh = int(r.integers(2, max(3, int(h * 0.18 * amt) + 3)))
        out[y:y + bh] = np.roll(arr[y:y + bh], int(r.normal(0, arr.shape[1] * 0.25 * amt)), axis=1)
    return out

def bar(cv, t, filled):
    w = FW * 0.5; h = FH * 0.009; cx, cy = FW / 2, FH * 0.783
    gap = w * 0.02; sw = (w - gap * 6) / 7
    shown = 0 if t < 3.0 else min(7, int((t - 3.0) / 0.1) + 1)
    lit = 0 if t < 3.0 else min(filled, int((t - 3.0) / 0.1) + 1)
    for i in range(shown):
        xa = cx - w / 2 + i * (sw + gap)
        p0 = (int(xa), int(cy - h / 2)); p1 = (int(xa + sw), int(cy + h / 2))
        if i < lit:
            cv2.rectangle(cv, p0, p1, (242, 239, 234), -1)
        else:
            cv2.rectangle(cv, p0, p1, (242, 239, 234), 2)

NOISE = [np.random.default_rng(i).normal(0, 6, (FH, FW)).astype(np.float32) for i in range(4)]

def frame(L, f):
    t = f / FPS
    cv = L['bg'].copy()
    # 0-1.0: power-up. Kalacious flickers on, the name glitches in, the head is scanned in top->bottom
    if t >= 0.15 and not (0.22 < t < 0.27 or 0.34 < t < 0.37):
        comp(cv, L['kal'].a, L['kal'].cx, L['kal'].cy, op=min(1, (t - 0.15) / 0.1))
    # 1.0 drop: the solid numeral slams in behind the head
    if t >= 1.0:
        comp(cv, L['num'].a, L['num'].cx, L['num'].cy, sc=slam(t, 1.0))
    if t >= 0.5:
        g = max(0, 1 - (t - 0.5) / 0.35)
        comp(cv, slices(L['name'].a, g, f), L['name'].cx, L['name'].cy, op=min(1, (t - 0.5) / 0.08))
    if t >= 0.1:
        scan = ease((t - 0.1) / 0.85)
        hl = L['head'].a.copy(); hh = hl.shape[0]
        lim = int(hh * scan)
        hl[lim:, :, 3] = 0
        halo = L['halo'].a
        comp(cv, halo, L['halo'].cx, L['halo'].cy, op=0.35 + 0.65 * scan + 0.3 * kick_env(t))
        comp(cv, hl, L['head'].cx, L['head'].cy)
        if scan < 1:
            y = int(L['head'].cy - hh / 2 + lim)
            if 0 <= y < FH:
                for w_, a_ in [(14, 0.18), (5, 0.45), (2, 1.0)]:
                    y0, y1 = max(0, y - w_), min(FH, y + w_)
                    cv[y0:y1] = cv[y0:y1] * (1 - a_) + np.array([255, 40, 45], np.float32) * a_
    # the eye ignites first, then pulses on every kick
    ex, ey = L['eye']
    if t >= 0.05:
        ig = min(1, (t - 0.05) / 0.25)
        add_glow(cv, ex, ey, 48 * (1 + L['p']) * (1 + 0.5 * kick_env(t)), (0.5 + 0.6 * L['p']) * ig + 0.9 * kick_env(t))
    # 1.05-2.2: the metallic outline draws itself over the head, then holds with a moving sheen
    if t >= 1.05:
        prog = ease((t - 1.05) / 1.1)
        gl_, ol, heads = outline_layer(L, prog, t, kick_env(t))
        comp(cv, gl_, *L['ol_c'])
        comp(cv, ol, *L['ol_c'])
        ow, oh = L['ol_size']
        for (hx, hy_) in heads:   # sparks at the drawing tips
            add_glow(cv, L['ol_c'][0] - ow / 2 + hx, L['ol_c'][1] - oh / 2 + hy_, 22, 1.4, (255, 200, 190))
    # 2.2: DAYS TO GO slams in under the numeral
    if 'lab' in L and t >= 2.2:
        comp(cv, slices(L['lab'].a, max(0, 1 - (t - 2.2) / 0.2), f), L['lab'].cx, L['lab'].cy, sc=slam(t, 2.2))
    # 3.0+: day counter fills, title assembles, date wipes, tickets pop, partners fade up
    bar(cv, t, L['filled'])
    if t >= 3.3:
        comp(cv, slices(L['title'].a, max(0, 1 - (t - 3.3) / 0.4), f + 7), L['title'].cx, L['title'].cy, op=min(1, (t - 3.3) / 0.1))
    if t >= 3.7:
        d = L['date'].a.copy(); w_ = d.shape[1]
        d[:, int(w_ * ease((t - 3.7) / 0.35)):, 3] = 0
        comp(cv, d, L['date'].cx, L['date'].cy)
    if t >= 4.0:
        comp(cv, L['url'].a, L['url'].cx, L['url'].cy, sc=slam(t, 4.0))
    if t >= 4.3:
        comp(cv, L['sp'].a, L['sp'].cx, L['sp'].cy, op=min(1, (t - 4.3) / 0.35))
    # camera: hit shake on kicks after the drop, slow push-in during the hold
    a = kick_env(t) if t >= 1.0 else 0.0
    z = 1.0 + 0.025 * ease((t - 4.5) / 3.5) + 0.02 * a
    r = np.random.default_rng(f)
    if a > 0 or z > 1.0005:
        M = cv2.getRotationMatrix2D((FW / 2, FH / 2), r.uniform(-0.4, 0.4) * a, z)
        M[0, 2] += r.uniform(-9, 9) * a; M[1, 2] += r.uniform(-9, 9) * a
        cv = cv2.warpAffine(cv, M, (FW, FH), borderMode=cv2.BORDER_REFLECT)
    if a > 0.4:   # RGB split on the hit
        d = int(8 * a); c2 = cv.copy(); c2[:, d:, 0] = cv[:, :-d, 0]; c2[:, :-d, 2] = cv[:, d:, 2]; cv = c2
    if 1.0 <= t < 1.0 + 1 / FPS:   # drop flash
        cv = cv * 0.25 + 255 * 0.75
    cv += NOISE[f % 4][:, :, None]
    return np.clip(cv, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    days_list = [int(x) for x in os.environ.get('DAYS', '7,3,0').split(',')]
    aud = os.environ['AUD']
    for d in days_list:
        t0 = _time.time()
        L = build(d)
        tag = 'EVENT-DAY' if d == 0 else f'{d}-DAY' + ('S' if d > 1 else '')
        fn = f'{OUT}/ROTM_COUNTDOWN_ANIM_{7 - d + 1:02d}_{tag}_4x5_1080x1350.mp4'
        if os.environ.get('STILLS'):
            for tt in [float(x) for x in os.environ['STILLS'].split(',')]:
                Image.fromarray(frame(L, int(tt * FPS))).save(f'{OUT}/still_{d}_{tt:04.1f}.jpg', quality=88)
            continue
        pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{FW}x{FH}', '-r', str(FPS),
                               '-i', '-', '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                               '-maxrate', '20M', '-bufsize', '40M', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '320k',
                               '-ar', '48000', '-shortest', '-movflags', '+faststart', fn], stdin=subprocess.PIPE)
        for f in range(NF):
            pr.stdin.write(frame(L, f).tobytes())
        pr.stdin.close(); pr.wait()
        print('saved', fn.split('/')[-1], round(_time.time() - t0, 1), 's')
