"""Event wristband tags, 9 x 1 in @ 300 dpi (2700 x 300 px). Only the Kalacious logo + the ticket category.
usage: python3 tools/tags.py OUTDIR [1|2]"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A = os.path.join(os.path.dirname(__file__), '..', 'assets') + '/'
DPI, W, H = 300, 2700, 300
KAL = Image.open(A + 'kal.png').convert('RGBA')
ANTON = A + 'fonts/Anton.ttf'

CATS = [  # name, accent, light (for metallic gradients)
    ('PRODUCTION', (30, 120, 255), (140, 200, 255)),
    ('STANDARD', (225, 30, 30), (255, 120, 110)),
    ('VIP', (150, 40, 230), (215, 150, 255)),
    ('TABLES - GOLD', (200, 150, 40), (255, 232, 150)),
    ('TABLES - PLATINUM', (165, 172, 182), (245, 248, 252)),
]
rng = np.random.default_rng(7)

def logo(h, col=None):
    k = KAL.crop(KAL.getbbox()); k = k.resize((int(k.width * h / k.height), h), Image.LANCZOS)
    if col:
        a = k.getchannel('A'); k = Image.new('RGBA', k.size, col + (255,)); k.putalpha(a)
    return k

def text_mask(txt, max_w, max_h, track=0.04):
    size = 400
    f = ImageFont.truetype(ANTON, size)
    chars = list(txt); ws = [f.getbbox(c)[2] for c in chars]
    tw = sum(ws) + track * size * (len(chars) - 1)
    m = Image.new('L', (int(tw) + 40, size * 2)); d = ImageDraw.Draw(m); x = 20
    for c, w in zip(chars, ws):
        d.text((x, 20), c, font=f, fill=255); x += w + track * size
    m = m.crop(m.getbbox())
    k = min(max_w / m.width, max_h / m.height)
    return m.resize((int(m.width * k), int(m.height * k)), Image.LANCZOS)

def grad_fill(m, top, bot, mid=None):
    h = m.height; y = np.linspace(0, 1, h)[:, None]
    t, b = np.array(top, np.float32), np.array(bot, np.float32)
    if mid is not None:
        md = np.array(mid, np.float32)
        col = np.where(y[..., None] < 0.5, t + (md - t) * (y[..., None] * 2), md + (b - md) * ((y[..., None] - 0.5) * 2))
    else:
        col = t + (b - t) * y[..., None]
    col = np.broadcast_to(col, (h, m.width, 3)).astype(np.uint8)
    im = Image.fromarray(col, 'RGB').convert('RGBA'); im.putalpha(m); return im

def solid(m, c):
    im = Image.new('RGBA', m.size, tuple(c) + (255,)); im.putalpha(m); return im

def grunge(base, amt=18):
    arr = np.array(base).astype(np.float32)
    n = rng.normal(0, amt, (H, W, 1)); arr[..., :3] += n
    blot = Image.fromarray((rng.random((H // 12, W // 12)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(6))
    arr[..., :3] *= (0.85 + 0.15 * np.array(blot, np.float32)[..., None] / 255)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')

def shadowed(cv, im, x, y, off=6, blur=5, alpha=180):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda v: v * alpha // 255))
    pad = blur * 3; big = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0)); big.alpha_composite(sh, (pad, pad))
    cv.alpha_composite(big.filter(ImageFilter.GaussianBlur(blur)), (x - pad + off, y - pad + off)); cv.alpha_composite(im, (x, y))

# ---- design 1: dark machine steel, colour-coded rails + end block ----------------------------------
def design1(name, acc, light):
    cv = Image.new('RGBA', (W, H), (16, 15, 17, 255))
    g = np.linspace(0, 1, H)[:, None]; arr = np.array(cv).astype(np.float32)
    arr[..., :3] *= (0.75 + 0.5 * np.sin(g * np.pi))[..., None]
    cv = grunge(Image.fromarray(arr.astype(np.uint8), 'RGBA'), 10)
    d = ImageDraw.Draw(cv)
    rail = 22
    d.rectangle([0, 0, W, rail], fill=acc + (255,)); d.rectangle([0, H - rail, W, H], fill=acc + (255,))
    d.line([(0, rail + 8), (W, rail + 8)], fill=(90, 90, 96, 255), width=2); d.line([(0, H - rail - 9), (W, H - rail - 9)], fill=(90, 90, 96, 255), width=2)
    # logo block (left) with angled cut
    bx = 520
    d.polygon([(0, rail), (bx, rail), (bx - 70, H - rail), (0, H - rail)], fill=(6, 6, 7, 255))
    d.line([(bx, rail), (bx - 70, H - rail)], fill=acc + (255,), width=8)
    lg = logo(150); cv.alpha_composite(lg, ((bx - 70 - lg.width) // 2 + 10, (H - lg.height) // 2))
    # right end block: solid accent with chevrons (no text)
    ex = W - 330
    d.polygon([(ex + 70, rail), (W, rail), (W, H - rail), (ex, H - rail)], fill=acc + (255,))
    for i in range(3):
        x0 = ex + 110 + i * 62
        d.polygon([(x0, 95), (x0 + 30, 95), (x0 + 70, 150), (x0 + 30, 205), (x0, 205), (x0 + 40, 150)], fill=(10, 10, 12, 255))
    # category
    m = text_mask(name, ex - bx - 140, 178, 0.05)
    im = grad_fill(m, (255, 255, 255), acc, light)
    cx = bx + (ex - bx) // 2 - m.width // 2; cy = (H - m.height) // 2
    shadowed(cv, im, cx, cy)
    return cv

# ---- design 2: full colour flood, giant category, black logo pill ------------------------------------
def design2(name, acc, light):
    y = np.linspace(0, 1, H)[:, None, None]; l, a = np.array(light, np.float32), np.array(acc, np.float32)
    col = np.broadcast_to(l + (a - l) * (y ** 0.8), (H, W, 3)).copy()
    x = np.linspace(0, 1, W)[None, :, None]; col *= (0.88 + 0.12 * np.cos((x - 0.5) * np.pi))
    cv = grunge(Image.fromarray(col.astype(np.uint8), 'RGB').convert('RGBA'), 8)
    d = ImageDraw.Draw(cv)
    # diagonal stripe texture
    st = Image.new('L', (W, H)); sd = ImageDraw.Draw(st)
    for x0 in range(-H, W, 46): sd.line([(x0, H), (x0 + H, 0)], fill=22, width=14)
    cv.alpha_composite(solid(st, (0, 0, 0)))
    # black logo pill on left
    d.rounded_rectangle([28, 28, 470, H - 28], radius=(H - 56) // 2, fill=(8, 8, 9, 255))
    lg = logo(160); cv.alpha_composite(lg, (28 + (442 - lg.width) // 2, (H - lg.height) // 2))
    # category, black, big, centred on the remaining band
    m = text_mask(name, W - 470 - 360, 200, 0.06)
    cx = 470 + (W - 470 - 150 - m.width) // 2; cy = (H - m.height) // 2
    cv.alpha_composite(solid(m.filter(ImageFilter.GaussianBlur(3)), tuple(int(c * 1.0) for c in light)), (cx - 3, cy - 3))
    cv.alpha_composite(solid(m, (10, 10, 12)), (cx, cy))
    # end hazard bars
    for side in (0, 1):
        x0 = W - 120 if side else 470 + 40
        if side:
            for i in range(3): d.rectangle([x0 + i * 30, 60, x0 + i * 30 + 14, H - 60], fill=(10, 10, 12, 255))
    return cv

if __name__ == '__main__':
    out = sys.argv[1]; which = sys.argv[2:] or ['1', '2']; os.makedirs(out, exist_ok=True)
    fn = {'1': design1, '2': design2}
    for v in which:
        pages = []
        for name, acc, light in CATS:
            im = fn[v](name, acc, light).convert('RGB')
            fname = f'ROTM_TAG_D{v}_{name.replace(" - ", "_").replace(" ", "_")}_9x1in.png'
            im.save(os.path.join(out, fname), dpi=(DPI, DPI)); pages.append(im); print('saved', fname)
        pages[0].save(os.path.join(out, f'ROTM_TAGS_D{v}_9x1in.pdf'), save_all=True, append_images=pages[1:], resolution=DPI)
