"""Shared helpers for the LED screen package (16:9). Art layers come from env paths; nothing here is talent art.
WK      banner work dir (cut_char.png, cut_title_red5.png, cut_odu_cream.png, mach/*.png)
CUT_DIR talent cutouts (<KEY>.png)
"""
import os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageFilter

D = os.path.dirname(os.path.abspath(__file__))
A = os.environ.get('ASSETS', D + '/../assets/')
WK = os.environ.get('WK', '')
CUT_DIR = os.environ.get('CUT_DIR', '')
W, H = 1920, 1080
RED = (227, 0, 15); WHT = (242, 239, 234)
F = {'anton': A + 'fonts/Anton.ttf', 'archivo': A + 'fonts/ArchivoBlack.ttf', 'bebas': A + 'fonts/Bebas.ttf',
     'inter_b': '/usr/share/fonts/opentype/inter/Inter-Bold.otf', 'inter_sb': '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf',
     'mono': '/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf'}

def rgba(p): return Image.open(p).convert('RGBA')
HEAD = rgba(A + 'head.png'); TITLE = rgba(A + 'title-chrome.png'); KAL = rgba(A + 'kal.png')
CROWN = rgba(A + 'machine_crown.png'); WINGS = rgba(A + 'machine_wings.png')
SPONS = rgba(A + 'spons_nospade.png')
def _crown_clean(c):
    """The crown's white smoke reads as a hole on dark screens: turn the soft (semi-transparent) smoke into red glow."""
    a = np.array(c).astype(np.float32); rgb = a[..., :3]; al = a[..., 3]
    l = rgb.mean(2); sat = rgb.max(2) - rgb.min(2)
    soft = np.clip((245 - al) / 60, 0, 1) * np.clip(1 - sat / 80, 0, 1) * np.clip((l - 90) / 80, 0, 1)
    red = np.dstack([l * 0.85, l * 0.08, l * 0.1])
    a[..., :3] = rgb * (1 - soft[..., None]) + red * soft[..., None]; a[..., 3] = al * (1 - 0.45 * soft)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')
CROWN = _crown_clean(CROWN)
def mach(n): return Image.open(f'{WK}/mach/{n}.png').convert('RGB')
def art(n): return rgba(f'{WK}/{n}.png')
def cut(key): return rgba(f'{CUT_DIR}/{key}.png')

def canvas(col=(6, 4, 5)): return Image.new('RGBA', (W, H), col + (255,))

def cover(im, w=W, h=H, cx=0.5, cy=0.5):
    s = max(w / im.width, h / im.height); im = im.resize((int(im.width * s + 1), int(im.height * s + 1)), Image.LANCZOS)
    x = int((im.width - w) * cx); y = int((im.height - h) * cy); return im.crop((x, y, x + w, y + h))

def scaled(im, w=None, h=None):
    s = w / im.width if w else h / im.height
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def put(cv, im, cx, cy):
    cv.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))) if im.mode == 'RGBA' else cv.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def screen_put(cv, im, cx, cy, op=1.0):
    """Screen-blend an RGB-on-black machine plate onto the canvas."""
    lay = Image.new('RGB', (W, H), 0); lay.paste(im.convert('RGB'), (int(cx - im.width / 2), int(cy - im.height / 2)))
    if op < 1: lay = Image.blend(Image.new('RGB', (W, H), 0), lay, op)
    base = cv.convert('RGB'); out = ImageChops.screen(base, lay); cv.paste(out.convert('RGBA'))

def tint(im, col=(255, 40, 40), amt=0.5):
    a = np.array(im.convert('RGB')).astype(np.float32); g = a.mean(2, keepdims=True)
    o = a * (1 - amt) + g * np.array(col, np.float32) / 255 * amt
    return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))

def darken(cv, amt):
    a = np.array(cv).astype(np.float32); a[..., :3] *= amt; return Image.fromarray(a.astype(np.uint8), 'RGBA')

def vignette(cv, s=0.75):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2)
    m = np.clip(1 - (d - 0.55) * s * 1.6, 0.15, 1)
    a = np.array(cv).astype(np.float32); a[..., :3] *= m[..., None]; return Image.fromarray(a.astype(np.uint8), 'RGBA')

def glow(cv, x, y, r, inten=0.8, col=(255, 25, 25)):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (2 * r * r))) * inten
    a = np.array(cv).astype(np.float32); a[..., :3] = a[..., :3] + g[..., None] * np.array(col, np.float32) * (1 - a[..., :3] / 300)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def scanlines(cv, amt=0.08, step=3):
    a = np.array(cv).astype(np.float32); a[::step, :, :3] *= 1 - amt; return Image.fromarray(a.astype(np.uint8), 'RGBA')

def halo(im, col=(220, 10, 20), op=0.8, spread=0.05):
    al = np.array(im)[..., 3].astype(np.float32); pad = int(im.width * 0.15)
    al = np.pad(al, pad); b = cv2.GaussianBlur(al, (0, 0), im.width * spread)
    o = np.zeros(al.shape + (4,), np.uint8); o[..., :3] = col; o[..., 3] = np.clip(b * 1.5 * op, 0, 255)
    return Image.fromarray(o, 'RGBA')

# ---------------------------------------------------------------- type
_fc = {}
def font(n, px):
    if (n, px) not in _fc: _fc[(n, px)] = ImageFont.truetype(F[n], px)
    return _fc[(n, px)]

def tmask(txt, n, px, track=0.0):
    f = font(n, px); asc, desc = f.getmetrics()
    ws = [f.getlength(c) for c in txt]; tw = int(sum(ws) + track * px * (len(txt) - 1)) + 4
    m = Image.new('L', (tw, asc + desc + 4), 0); d = ImageDraw.Draw(m); x = 2
    for c, w in zip(txt, ws): d.text((x, 2), c, font=f, fill=255); x += w + track * px
    return m.crop(m.getbbox())

def fit(txt, n, tw, th=None, track=0.0):
    px = 400; m = tmask(txt, n, px, track)
    s = tw / m.width
    if th: s = min(s, th / m.height)
    return tmask(txt, n, max(6, int(px * s)), track)

def solid(m, col):
    o = Image.new('RGBA', m.size, col + (255,)); o.putalpha(m); return o

def chrome(m, edge=(30, 30, 34), glowcol=RED, glow_r=0.08):
    """Polished chrome fill for a text/shape mask, with dark edge and a red glow behind."""
    h = m.height; y = np.linspace(0, 1, h)[:, None]
    g = (0.92 - 0.35 * y + 0.55 * np.exp(-((y - 0.52) / 0.035) ** 2) - 0.45 * np.exp(-((y - 0.6) / 0.08) ** 2)
         + 0.08 * np.sin(y * 40))
    g = np.clip(g, 0.05, 1.0)
    rgb = np.dstack([g * 236, g * 238, g * 245]) * np.ones((1, m.width, 1))
    a = np.array(m).astype(np.float32)
    er = cv2.erode(a, np.ones((3, 3), np.uint8), iterations=max(1, h // 90))
    rim = np.clip(a - er, 0, 255)[..., None] / 255
    rgb = rgb * (1 - rim) + np.array(edge, np.float32) * rim
    pad = int(h * 0.5)
    out = np.zeros((h + 2 * pad, m.width + 2 * pad, 4), np.float32)
    ab = cv2.GaussianBlur(np.pad(a, pad), (0, 0), h * glow_r)
    out[..., :3] = glowcol; out[..., 3] = np.clip(ab * 1.3, 0, 255)
    sh = cv2.GaussianBlur(np.pad(a, pad), (0, 0), h * 0.02)
    out[..., :3] *= (1 - sh[..., None] / 255 * 0.8); out[..., 3] = np.maximum(out[..., 3], sh * 0.8)
    t = np.zeros_like(out); t[pad:pad + h, pad:pad + m.width, :3] = rgb; t[pad:pad + h, pad:pad + m.width, 3] = a
    al = t[..., 3:] / 255
    out[..., :3] = t[..., :3] * al + out[..., :3] * (1 - al); out[..., 3] = np.maximum(out[..., 3], t[..., 3])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')

def outline_text(m, col, th):
    a = np.array(m); d = cv2.dilate(a, np.ones((2 * th + 1, 2 * th + 1), np.uint8))
    o = np.zeros(a.shape + (4,), np.uint8); o[..., :3] = col; o[..., 3] = np.clip(d.astype(int) - a, 0, 255)
    return Image.fromarray(o, 'RGBA')

def bracket(cv, x0, y0, x1, y1, col=RED, L=40, th=5):
    d = ImageDraw.Draw(cv)
    for (x, y, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(x, y + sy * L), (x, y), (x + sx * L, y)], fill=col + (255,), width=th)

def chamfer_box(w, h, c, col, op=255):
    m = Image.new('L', (w, h), 0); ImageDraw.Draw(m).polygon([(c, 0), (w, 0), (w, h - c), (w - c, h), (0, h), (0, c)], fill=op)
    return solid(m, col)

def hazard(w, h, k=None, col=RED, bg=(12, 10, 10)):
    k = k or h; im = Image.new('RGBA', (w, h), bg + (255,)); d = ImageDraw.Draw(im)
    for x in range(-h, w + h, 2 * k): d.polygon([(x, h), (x + k, h), (x + k + h, 0), (x + h, 0)], fill=col + (255,))
    return im

def ring(cv, cx, cy, R, col=RED, th=4, ticks=96, arcs=True):
    lay = np.zeros((H, W), np.float32); c = (int(cx), int(cy))
    for rr, t in [(R, th), (int(R * 0.94), 1), (int(R * 0.8), th)]: cv2.circle(lay, c, rr, 1.0, max(1, t), cv2.LINE_AA)
    for k in range(ticks):
        a = 2 * math.pi * k / ticks; l = 0.07 if k % 8 == 0 else 0.035
        cv2.line(lay, (int(cx + math.cos(a) * R * 0.8), int(cy + math.sin(a) * R * 0.8)),
                 (int(cx + math.cos(a) * R * (0.8 + l)), int(cy + math.sin(a) * R * (0.8 + l))), 0.8, 2, cv2.LINE_AA)
    if arcs:
        for k in range(4): cv2.ellipse(lay, c, (int(R * 0.88), int(R * 0.88)), 0, k * 90 + 10, k * 90 + 60, 1.0, th * 2, cv2.LINE_AA)
    g = cv2.GaussianBlur(lay, (0, 0), 6); al = np.clip(lay + g * 1.2, 0, 1)
    a = np.array(cv).astype(np.float32); a[..., :3] = a[..., :3] * (1 - al[..., None]) + np.array(col, np.float32) * al[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def circuit_layer(seed, n=40, th=3, col=(255, 40, 40)):
    r = np.random.default_rng(seed); lay = np.zeros((H, W), np.float32)
    for _ in range(n):
        side = -1 if r.random() < 0.5 else 1
        x = W / 2 + side * r.uniform(0.18, 0.5) * W; y = r.uniform(0.03, 0.97) * H; pts = [(x, y)]
        for _s in range(int(r.integers(2, 6))):
            if r.random() < 0.55: x += side * r.uniform(0.03, 0.12) * W
            else: dd = r.uniform(0.02, 0.07) * W; x += side * dd; y += dd * (1 if r.random() < 0.5 else -1)
            pts.append((x, y))
        pp = np.array(pts, np.int32); cv2.polylines(lay, [pp.reshape(-1, 1, 2)], False, 1.0, th, cv2.LINE_AA)
        cv2.circle(lay, tuple(int(v) for v in pp[-1]), 7, 1.0, 2, cv2.LINE_AA)
    g = cv2.GaussianBlur(lay, (0, 0), 8); al = np.clip(lay * 0.8 + g * 1.2, 0, 1)
    o = np.zeros((H, W, 4), np.uint8); o[..., :3] = col; o[..., 3] = (al * 255).astype(np.uint8)
    return Image.fromarray(o, 'RGBA')

def red_eye(cv, x, y, r=60):
    cv = glow(cv, x, y, r * 2.2, 0.9); return glow(cv, x, y, r * 0.5, 1.0, (255, 210, 200))

def grade_cut(p, red=0.0):
    """Talent cutout: keep the AI render, optional red push."""
    if red <= 0: return p
    a = np.array(p).astype(np.float32); a[..., :3] = a[..., :3] * (1 - red) + a[..., :3] * np.array([1.15, 0.6, 0.6]) * red
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')

def bottom_fade(p, frac=0.18):
    a = np.array(p).astype(np.float32); y = np.linspace(0, 1, p.height)
    a[..., 3] *= np.clip((1 - y) / frac, 0, 1)[:, None]; return Image.fromarray(a.astype(np.uint8), 'RGBA')

def head_eye(head_w, cx, cy):
    """Screen position of the cyborg eye for a HEAD placed at (cx, cy) with width head_w (eye at 678,696 of 1640x1500)."""
    s = head_w / HEAD.width; return cx + (678 - HEAD.width / 2) * s, cy + (696 - HEAD.height / 2) * s
