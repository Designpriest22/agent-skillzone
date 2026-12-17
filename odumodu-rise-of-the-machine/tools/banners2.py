"""Large-format banners v2: painted key-art character inside custom machine environments.

usage: python3 banners2.py <workdir> <outdir> [names...]
<workdir> holds the cut_*.png assets made by banners.py and mach/*.png (machine element renders:
wallA-D, hole, spine, cables, reactor, torn, pistons, arm, gears).
No date / venue / sponsors on the banners; the 20x10 carries the sponsors and the head only.
Sizes: 30x10 ft 10800x3600 | 20x10 ft 7200x3600 | 8x4 ft 5760x2880 | flag 4x15 ft 2400x9000
"""
import os, sys, numpy as np, cv2
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
WK, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ONLY = sys.argv[3:]
D = os.path.dirname(os.path.abspath(__file__)); A = D + '/../assets/'
KAL = Image.open(A + 'kal.png').convert('RGBA')
SPONS = Image.open(A + 'spons_nospade.png').convert('RGBA')
HEAD2 = Image.open(A + 'head.png').convert('RGBA')
CHAR = Image.open(f'{WK}/cut_char.png').convert('RGBA')
TRED = Image.open(f'{WK}/cut_title_red5.png').convert('RGBA')
ODU = Image.open(f'{WK}/cut_odu_cream.png').convert('RGBA')
TBLK = Image.open(f'{WK}/cut_title_black5.png').convert('RGBA')
def M(n): return Image.open(f'{WK}/mach/{n}.png').convert('RGB')

# ------------------------------------------------------------------ basics
def up(im, w, h):
    im = im.resize((max(1, int(w)), max(1, int(h))), Image.LANCZOS)
    return im.filter(ImageFilter.UnsharpMask(radius=3, percent=70, threshold=2))

def fit(im, w=None, h=None, sharp=True):
    s = min(w / im.width if w else 1e9, h / im.height if h else 1e9)
    nw, nh = max(1, int(im.width * s)), max(1, int(im.height * s))
    return up(im, nw, nh) if sharp and s > 1.2 else im.resize((nw, nh), Image.LANCZOS)

def put(cv, im, cx, cy):
    cv.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def shadow(im, off, blur, op=0.8):
    a = im.getchannel('A').filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    s = Image.new('RGBA', (im.width + 4 * off, im.height + 4 * off), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 255)); sh.putalpha(a)
    s.alpha_composite(sh, (3 * off, 3 * off)); s.alpha_composite(im, (2 * off, 2 * off))
    return s

def glow_behind(im, blur, col=(255, 25, 15), op=0.9, grow=1.0):
    op *= 0.7
    """red light bloom behind a cut-out (separates dark figures from the dark machine)."""
    a = im.getchannel('A')
    pad = int(blur * 2.5)
    big = Image.new('L', (im.width + 2 * pad, im.height + 2 * pad), 0); big.paste(a, (pad, pad))
    if grow > 1: big = big.filter(ImageFilter.MaxFilter(int(grow) | 1))
    g = big.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(min(255, v * op)))
    out = Image.new('RGBA', big.size, col + (0,)); out.putalpha(g)
    out.alpha_composite(im, (pad, pad))
    return out

def key(name, lo=10, hi=55, rot=0, flip=False):
    """cut a machine element off its black studio background."""
    a = np.array(M(name)).astype(np.float32)
    mx = cv2.GaussianBlur(a.max(2), (0, 0), 1.5)
    al = np.clip((mx - lo) / (hi - lo), 0, 1)
    solid = cv2.GaussianBlur((cv2.dilate((mx > lo + 4).astype(np.uint8), np.ones((9, 9), np.uint8))).astype(np.float32), (0, 0), 4)
    al = np.maximum(al, solid * 0.92)
    im = Image.fromarray(np.dstack([a, al * 255]).astype(np.uint8), 'RGBA')
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    return im.crop(im.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())

def wall(W, H, name, x0=0.0, x1=1.0, tone=1.0):
    """tile a machine wall render horizontally (mirrored so seams vanish) to W x H."""
    src = M(name); src = src.crop((int(src.width * x0), 0, int(src.width * x1), src.height))
    t = up(src, src.width * H / src.height, H)
    cv = Image.new('RGB', (W, H)); x = 0; i = 0
    tiles = [t, t.transpose(Image.FLIP_LEFT_RIGHT)]
    start = (W - t.width) // 2 % t.width - t.width
    x = start; i = 0
    while x < W:
        cv.paste(tiles[i % 2], (x, 0)); x += t.width; i += 1
    if tone != 1.0:
        cv = Image.fromarray(np.clip(np.array(cv).astype(np.float32) * tone, 0, 255).astype(np.uint8))
    return cv.convert('RGBA')

def light(cv, cx, cy, rx, ry, inten, col=(255, 30, 20)):
    w, h = cv.size; s = 8
    yy, xx = np.mgrid[0:h // s, 0:w // s].astype(np.float32)
    g = np.exp(-(((xx * s - cx) / rx) ** 2 + ((yy * s - cy) / ry) ** 2))
    g = cv2.resize(g, (w, h))[..., None]
    a = np.array(cv.convert('RGB')).astype(np.float32)
    a = a + g * inten * np.array(col, np.float32)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

def shade(cv, k=0.5, cx=0.5, cy=0.5, floor=0.3):
    w, h = cv.size; s = 8
    yy, xx = np.mgrid[0:h // s, 0:w // s].astype(np.float32)
    d = np.sqrt(((xx * s / w - cx)) ** 2 + ((yy * s / h - cy) * h / w * 1.6) ** 2)
    v = cv2.resize(np.clip(1 - k * d ** 1.5, floor, 1), (w, h))[..., None]
    a = np.array(cv.convert('RGB')).astype(np.float32) * v
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

def finish(cv, grain=5, seed=0):
    """unify the AI machine renders with the painted character: slight red grade + fine grain."""
    a = np.array(cv.convert('RGB')).astype(np.float32)
    a[..., 0] *= 1.04; a[..., 2] *= 0.95
    r = np.random.default_rng(seed)
    n = r.normal(0, grain, a.shape[:2]).astype(np.float32)[..., None]
    a = a + n
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def hole_geom():
    a = np.array(M('hole').convert('L'))
    m = (cv2.GaussianBlur(a, (0, 0), 3) < 10).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m, 8)
    i = 1 + int(np.argmax(st[1:, 4]))
    x, y, w, h, _ = st[i]
    return (x + w / 2) / a.shape[1], (y + h / 2) / a.shape[0], w / a.shape[1], h / a.shape[0]
HX, HY, HW, HH = hole_geom()

def hole_bg(W, H, scale_h=1.0, cx=None, dy=0):
    """the torn-hole wall, extended sideways with mirrored strips of its own plating."""
    src = M('hole'); h = int(H * scale_h); w = int(src.width * h / src.height)
    t = up(src, w, h)
    side = t.crop((0, 0, int(w * 0.22), h))
    cv = Image.new('RGB', (W, H)); cx = W / 2 if cx is None else cx
    x0 = int(cx - HX * w); y0 = int(H / 2 - HY * h) + dy
    # fill with mirrored side strips
    tiles = [side, side.transpose(Image.FLIP_LEFT_RIGHT)]
    x = x0 % side.width - side.width; i = 0
    while x < W:
        cv.paste(tiles[i % 2], (x, y0)); cv.paste(tiles[i % 2].transpose(Image.FLIP_TOP_BOTTOM), (x, y0 + h)); i += 1; x += side.width
    # feathered paste of the hole panel
    m = np.ones((h, w), np.float32); f = int(w * 0.08)
    ramp = np.linspace(0, 1, f) ** 1.2
    m[:, :f] *= ramp; m[:, -f:] *= ramp[::-1]
    t = t.convert('RGBA'); t.putalpha(Image.fromarray((m * 255).astype(np.uint8)))
    cv = cv.convert('RGBA'); cv.alpha_composite(t, (x0, y0))
    return cv, (x0 + HX * w, y0 + HY * h, HW * w / 2, HH * h / 2)

def char(h=None, w=None, fade=0.0):
    c = fit(CHAR, w=w, h=h)
    if fade:
        a = np.array(c).astype(np.float32); hh = a.shape[0]
        yy = np.linspace(0, 1, hh)[:, None]
        a[..., 3] *= np.clip((1 - yy) / fade, 0, 1) ** 1.4
        c = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return c

def head_painted():
    """head + turban + beard from the key-art figure, gun barrel removed, soft lower edge."""
    c = CHAR.crop((860, 40, 1900, 1440)); a = np.array(c).astype(np.float32)
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # gun barrel on the shoulder (right of the ear)
    a[..., 3][(xx > 1650 - 860) & (yy > 560) & (yy < 1150)] = 0
    a[..., 3][(xx > 1720 - 860) & (yy > 380)] = 0
    # left hand-side jacket / gun bits low down
    e = ((xx - w * 0.5) / (w * 0.5)) ** 2 + ((yy - h * 0.42) / (h * 0.6)) ** 2
    a[..., 3] *= np.clip((1.05 - e) / 0.25, 0, 1)
    out = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return out.crop(out.getchannel('A').point(lambda v: 255 if v > 20 else 0).getbbox())

def kal(w): return fit(KAL, w=w)
def spons(w): return fit(SPONS, w=w)

def save(cv, name, dpi=30):
    cv = cv.convert('RGB')
    cv.save(f'{OUT}/{name}.jpg', quality=93, dpi=(dpi, dpi))
    pv = cv.copy(); pv.thumbnail((2400, 2400)); pv.save(f'{OUT}/preview_{name}.jpg', quality=85)
    print('saved', name, cv.size); sys.stdout.flush()

def want(n): return not ONLY or n in ONLY

# ================================================================== 30 x 10 ft
BW, BH = 10800, 3600

def d1():   # BREACH: he bursts through a torn hole in the machine wall
    cv, (hx, hy, rx, ry) = hole_bg(BW, BH, 1.0)
    cv = light(cv, hx, hy, rx * 0.8, ry * 0.8, 0.55)
    cab = key('cables'); cab = fit(cab, w=int(BW * 0.42))
    cv.alpha_composite(cab, (-int(cab.width * 0.1), BH - int(cab.height * 0.8)))
    cab2 = cab.transpose(Image.FLIP_LEFT_RIGHT); cv.alpha_composite(cab2, (BW - int(cab2.width * 0.9), BH - int(cab2.height * 0.8)))
    cv = shade(cv, 0.45)
    c = char(h=int(BH * 0.97)); c = glow_behind(c, 90, op=0.55)
    cv.alpha_composite(c, (int(hx - c.width / 2), BH - c.height + 90))
    put(cv, glow_behind(fit(ODU, w=int(BW * 0.27)), 40, op=0.35), BW * 0.16, BH * 0.42)
    put(cv, shadow(fit(TRED, h=int(BH * 0.7)), 14, 26), BW * 0.84, BH * 0.47)
    put(cv, kal(int(BW * 0.075)), BW * 0.16, BH * 0.14)
    return finish(cv, seed=1)

def d2():   # REACTOR: giant reactor core as a halo behind him
    cv = wall(BW, BH, 'wallC', tone=0.9)
    r = key('reactor', lo=14); r = fit(r, h=int(BH * 1.25))
    cx = BW * 0.36
    cv = light(cv, cx, BH * 0.42, BW * 0.16, BH * 0.6, 0.35)
    cv.alpha_composite(r, (int(cx - r.width / 2), int(BH * 0.42 - r.height / 2)))
    g = key('gears'); g1 = fit(g, h=int(BH * 0.6)); cv.alpha_composite(g1, (BW - int(g1.width * 0.75), -int(g1.height * 0.25)))
    g2 = fit(g.transpose(Image.FLIP_LEFT_RIGHT), h=int(BH * 0.55)); cv.alpha_composite(g2, (-int(g2.width * 0.35), BH - int(g2.height * 0.7)))
    cv = shade(cv, 0.4, 0.4)
    c = char(h=int(BH * 0.95)); c = glow_behind(c, 70, op=0.45)
    cv.alpha_composite(c, (int(cx - c.width / 2), BH - c.height + 70))
    tx = BW * 0.75
    put(cv, glow_behind(fit(ODU, w=int(BW * 0.36)), 40, op=0.3), tx, BH * 0.2)
    put(cv, shadow(fit(TRED, h=int(BH * 0.62)), 14, 26), tx, BH * 0.6)
    put(cv, kal(int(BW * 0.07)), BW * 0.06, BH * 0.1)
    return finish(cv, seed=2)

def d3():   # ASSEMBLY: robotic arms reach in from both ends, he stands in the light at centre
    cv = wall(BW, BH, 'wallD', tone=0.95)
    cv = light(cv, BW / 2, BH * 0.45, BW * 0.14, BH * 0.7, 0.45)
    arm = key('arm')
    a1 = fit(arm, h=int(BH * 1.05)); cv.alpha_composite(a1, (int(BW * 0.25) - a1.width // 2, BH - a1.height + 60))
    a2 = a1.transpose(Image.FLIP_LEFT_RIGHT); cv.alpha_composite(a2, (int(BW * 0.75) - a2.width // 2, BH - a2.height + 60))
    p = key('pistons'); p1 = fit(p, h=int(BH * 0.9))
    cv.alpha_composite(p1, (-int(p1.width * 0.2), BH - p1.height))
    cv.alpha_composite(p1.transpose(Image.FLIP_LEFT_RIGHT), (BW - int(p1.width * 0.8), BH - p1.height))
    cv = shade(cv, 0.5)
    c = char(h=int(BH * 0.98)); c = glow_behind(c, 90, op=0.55)
    cv.alpha_composite(c, (int(BW / 2 - c.width / 2), BH - c.height + 60))
    put(cv, shadow(glow_behind(fit(ODU, w=int(BW * 0.25)), 40, op=0.4), 10, 18), BW * 0.2, BH * 0.22)
    put(cv, shadow(fit(TRED, w=int(BW * 0.25)), 14, 26), BW * 0.8, BH * 0.3)
    put(cv, kal(int(BW * 0.06)), BW * 0.2, BH * 0.07)
    return finish(cv, seed=3)

def d4():   # BACKBONE: a mechanical spine runs the whole width; name huge across the top
    cv = wall(BW, BH, 'wallA', tone=0.85)
    sp = key('spine', rot=90); sp = fit(sp, w=int(BW * 0.62))
    cv = light(cv, BW * 0.5, BH * 0.62, BW * 0.5, BH * 0.18, 0.3)
    cv.alpha_composite(sp, (-int(sp.width * 0.05), int(BH * 0.62 - sp.height / 2)))
    sp2 = sp.transpose(Image.FLIP_LEFT_RIGHT); cv.alpha_composite(sp2, (BW - int(sp2.width * 0.95), int(BH * 0.62 - sp2.height / 2)))
    cab = fit(key('cables'), w=int(BW * 0.5)); cv.alpha_composite(cab, (int(BW * 0.25), BH - int(cab.height * 0.55)))
    cv = shade(cv, 0.4)
    c = char(h=int(BH * 0.92)); c = glow_behind(c, 80, op=0.5)
    cv.alpha_composite(c, (int(BW * 0.7 - c.width / 2), BH - c.height + 60))
    put(cv, glow_behind(fit(ODU, w=int(BW * 0.4)), 50, op=0.35), BW * 0.27, BH * 0.22)
    put(cv, shadow(fit(TRED, h=int(BH * 0.52)), 14, 26), BW * 0.27, BH * 0.64)
    put(cv, kal(int(BW * 0.065)), BW * 0.94, BH * 0.09)
    return finish(cv, seed=4)

def d5():   # CORE ROOM: torn armour plate + reactor on the left, figure right, title centre
    cv = wall(BW, BH, 'wallB', tone=0.85)
    r = fit(key('reactor', lo=14), h=int(BH * 0.85))
    cv = light(cv, BW * 0.12, BH * 0.5, BW * 0.12, BH * 0.4, 0.4)
    cv.alpha_composite(r, (int(BW * 0.12 - r.width / 2), int(BH * 0.5 - r.height / 2)))
    g = fit(key('gears'), h=int(BH * 0.5)); cv.alpha_composite(g, (int(BW * 0.2), BH - int(g.height * 0.75)))
    p = fit(key('pistons'), h=int(BH * 0.75)).transpose(Image.FLIP_LEFT_RIGHT)
    cv.alpha_composite(p, (BW - int(p.width * 0.7), -int(p.height * 0.15)))
    cv = shade(cv, 0.4, 0.55)
    c = char(h=int(BH * 0.97)); c = glow_behind(c, 80, op=0.5)
    cv.alpha_composite(c, (int(BW * 0.75 - c.width / 2), BH - c.height + 60))
    put(cv, glow_behind(fit(ODU, w=int(BW * 0.3)), 40, op=0.35), BW * 0.42, BH * 0.18)
    put(cv, shadow(fit(TRED, h=int(BH * 0.62)), 14, 26), BW * 0.42, BH * 0.6)
    put(cv, kal(int(BW * 0.065)), BW * 0.06, BH * 0.08)
    return finish(cv, seed=5)

# ================================================================== 20 x 10 ft: head + sponsors
TW, TH = 7200, 3600
def t_head(head):
    cv, (hx, hy, rx, ry) = hole_bg(TW, TH, 0.86, dy=-int(TH * 0.13))
    cv = light(cv, hx, hy, rx * 0.9, ry * 0.9, 0.6)
    cab = fit(key('cables'), w=int(TW * 0.45))
    cv.alpha_composite(cab, (-int(cab.width * 0.15), TH - int(cab.height * 0.7)))
    cv.alpha_composite(cab.transpose(Image.FLIP_LEFT_RIGHT), (TW - int(cab.width * 0.85), TH - int(cab.height * 0.7)))
    cv = shade(cv, 0.4)
    h = fit(head, h=int(TH * 0.6)); h = glow_behind(h, 70, op=0.35)
    put(cv, h, hx, hy)
    # sponsor strip on a dark steel plinth
    s = spons(int(TW * 0.56))
    band = Image.new('RGBA', (TW, int(s.height * 1.7)), (0, 0, 0, 0))
    ba = np.zeros((band.height, TW), np.float32); ba[:] = 0.8
    f = int(band.height * 0.3); ba[:f] *= np.linspace(0, 1, f)[:, None]
    band.putalpha(Image.fromarray((ba * 255).astype(np.uint8)))
    cv.alpha_composite(band, (0, TH - band.height))
    put(cv, s, TW / 2, TH - band.height * 0.48)
    return finish(cv, seed=7)

# ================================================================== 8 x 4 ft
SW_, SH_ = 5760, 2880
def s1():
    cv = wall(SW_, SH_, 'wallC', tone=0.9)
    cv = light(cv, SW_ * 0.3, SH_ * 0.45, SW_ * 0.2, SH_ * 0.6, 0.4)
    arm = fit(key('arm'), h=int(SH_ * 0.95)).transpose(Image.FLIP_LEFT_RIGHT)
    cv.alpha_composite(arm, (SW_ - int(arm.width * 0.85), SH_ - arm.height))
    cv = shade(cv, 0.45, 0.4)
    c = char(h=SH_); c = glow_behind(c, 60, op=0.5)
    cv.alpha_composite(c, (int(SW_ * 0.3 - c.width / 2), 40))
    put(cv, glow_behind(fit(ODU, w=int(SW_ * 0.4)), 30, op=0.35), SW_ * 0.74, SH_ * 0.2)
    put(cv, shadow(fit(TRED, h=int(SH_ * 0.56)), 12, 20), SW_ * 0.74, SH_ * 0.6)
    put(cv, kal(int(SW_ * 0.08)), SW_ * 0.74, SH_ * 0.06)
    return finish(cv, seed=11)

def s2():
    cv, (hx, hy, rx, ry) = hole_bg(SW_, SH_, 1.0, cx=SW_ * 0.68)
    cv = light(cv, hx, hy, rx * 0.8, ry * 0.8, 0.55)
    g = fit(key('gears'), h=int(SH_ * 0.55)); cv.alpha_composite(g, (-int(g.width * 0.3), SH_ - int(g.height * 0.7)))
    cv = shade(cv, 0.45, 0.6)
    c = char(h=int(SH_ * 0.97)); c = glow_behind(c, 60, op=0.5)
    cv.alpha_composite(c, (int(hx - c.width / 2), SH_ - c.height + 60))
    put(cv, glow_behind(fit(ODU, w=int(SW_ * 0.36)), 30, op=0.35), SW_ * 0.22, SH_ * 0.2)
    put(cv, shadow(fit(TRED, h=int(SH_ * 0.55)), 12, 20), SW_ * 0.22, SH_ * 0.6)
    put(cv, kal(int(SW_ * 0.075)), SW_ * 0.22, SH_ * 0.06)
    return finish(cv, seed=12)

# ================================================================== stage flag 4 x 15 ft (vertical)
FW_, FH_ = 2400, 9000
def f1():
    cv = wall(FW_, FH_, 'wallD', 0.0, 0.5, tone=0.85)
    sp = fit(key('spine'), h=int(FH_ * 0.95))
    cv = light(cv, FW_ / 2, FH_ * 0.5, FW_ * 0.5, FH_ * 0.45, 0.25)
    cv.alpha_composite(sp, (int(FW_ / 2 - sp.width / 2), int(FH_ * 0.03)))
    r = fit(key('reactor', lo=14), w=int(FW_ * 1.05))
    cv.alpha_composite(r, (int(FW_ / 2 - r.width / 2), int(FH_ * 0.79)))
    cv = shade(cv, 0.3)
    put(cv, kal(int(FW_ * 0.36)), FW_ / 2, FH_ * 0.04)
    put(cv, glow_behind(fit(ODU, w=int(FW_ * 0.9)), 25, op=0.35), FW_ / 2, FH_ * 0.11)
    c = char(w=int(FW_ * 1.2), fade=0.2); c = glow_behind(c, 50, op=0.45)
    cv.alpha_composite(c, (int(FW_ / 2 - c.width / 2), int(FH_ * 0.15)))
    put(cv, shadow(fit(TRED, w=int(FW_ * 0.92)), 12, 20), FW_ / 2, FH_ * 0.6)
    return finish(cv, seed=21)

JOBS = [('ROTM_BANNER_30x10ft_D1', d1, 30), ('ROTM_BANNER_30x10ft_D2', d2, 30), ('ROTM_BANNER_30x10ft_D3', d3, 30),
        ('ROTM_BANNER_30x10ft_D4', d4, 30), ('ROTM_BANNER_30x10ft_D5', d5, 30),
        ('ROTM_BANNER_20x10ft_SPONSORS_A', lambda: t_head(head_painted()), 30),
        ('ROTM_BANNER_20x10ft_SPONSORS_B', lambda: t_head(HEAD2), 30),
        ('ROTM_BANNER_8x4ft_A', s1, 60), ('ROTM_BANNER_8x4ft_B', s2, 60), ('ROTM_FLAG_4x15ft_STAGE', f1, 50)]
for n, fn, dpi in JOBS:
    if want(n): save(fn(), n, dpi)
