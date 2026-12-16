"""Event wristband tags, African pattern set, 9 x 1 in @ 300 dpi. Only the Kalacious logo + the ticket category.
  K: kente weave   N: ndebele geometric   M: mudcloth (bogolan)   A: adire (indigo resist)
usage: python3 tools/tags_afro.py OUTDIR [K N M A]"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

AS = os.path.join(os.path.dirname(__file__), '..', 'assets') + '/'
DPI, OW, OH, S = 300, 2700, 300, 2
W, H = OW * S, OH * S
KAL = Image.open(AS + 'kal.png').convert('RGBA'); KAL = KAL.crop(KAL.getbbox())
ANTON = AS + 'fonts/Anton.ttf'
CATS = [('PRODUCTION', (25, 105, 230)), ('STANDARD', (215, 30, 35)), ('VIP', (130, 45, 200)),
        ('TABLES - GOLD', (225, 160, 25)), ('TABLES - PLATINUM', (185, 192, 200))]
GOLD, GREEN, BLACK, CREAM, BROWN = (232, 172, 30), (18, 120, 62), (14, 12, 10), (240, 228, 205), (52, 32, 20)

def P(v): return int(v * S)

def text_mask(txt, max_w, max_h, track=0.05):
    size = 600; f = ImageFont.truetype(ANTON, size)
    ws = [f.getbbox(c)[2] for c in txt]; tw = sum(ws) + track * size * (len(txt) - 1)
    m = Image.new('L', (int(tw) + 60, size * 2)); d = ImageDraw.Draw(m); x = 30
    for c, w in zip(txt, ws): d.text((x, 30), c, font=f, fill=255); x += w + track * size
    m = m.crop(m.getbbox()); k = min(max_w / m.width, max_h / m.height)
    return m.resize((int(m.width * k), int(m.height * k)), Image.LANCZOS)

def logo(h, col=None):
    k = KAL.resize((int(KAL.width * h / KAL.height), int(h)), Image.LANCZOS)
    if col: a = k.getchannel('A'); k = Image.new('RGBA', k.size, col + (255,)); k.putalpha(a)
    return k

def solid(m, c): im = Image.new('RGBA', m.size, tuple(c) + (255,)); im.putalpha(m); return im
def shade(c, k): return tuple(int(max(0, min(255, v * k))) for v in c)
def mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))

def texture(im, amt=10, seed=1, fibre=True):
    rng = np.random.default_rng(seed); a = np.asarray(im.convert('RGB')).astype(np.float32)
    a += rng.normal(0, amt, (H, W, 1))
    if fibre:  # woven/cloth fibre
        f = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), sigmaX=6, sigmaY=0.5)
        a += (f / (np.abs(f).max() + 1e-6) * amt * 1.6)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGBA')

# ---------------------------------------------------------------- pattern fills
def kente(acc):
    im = Image.new('RGB', (W, H), BLACK); d = ImageDraw.Draw(im)
    alt = GREEN if acc != GREEN else (200, 40, 30)
    pal = [acc, GOLD, BLACK, alt]
    x, k = 0, 0
    while x < W:
        bw = P([150, 110, 170, 120][k % 4]); t = k % 4
        if t == 0:   # warp stripes
            for i, xx in enumerate(range(x, x + bw, P(10))): d.rectangle([xx, 0, xx + P(10), H], fill=pal[i % 3 if i % 3 != 2 else 1])
        elif t == 1:  # checker
            s = P(25)
            for yy in range(0, H, s):
                for xx in range(x, x + bw, s):
                    d.rectangle([xx, yy, xx + s, yy + s], fill=acc if ((xx - x) // s + yy // s) % 2 else GOLD)
        elif t == 2:  # weft bands with zigzag
            band = P(30)
            for i, yy in enumerate(range(0, H, band)): d.rectangle([x, yy, x + bw, yy + band], fill=[GOLD, acc, alt, acc][i % 4])
            pts = [(x + i * P(17), P(150) + (P(-40) if i % 2 else P(40))) for i in range(bw // P(17) + 2)]
            d.line(pts, fill=BLACK, width=P(10))
        else:  # solid with ladder
            d.rectangle([x, 0, x + bw, H], fill=alt)
            for yy in range(P(12), H, P(36)): d.rectangle([x + P(14), yy, x + bw - P(14), yy + P(14)], fill=GOLD)
            d.rectangle([x + bw // 2 - P(8), 0, x + bw // 2 + P(8), H], fill=acc)
        d.rectangle([x + bw - P(5), 0, x + bw, H], fill=BLACK)
        x += bw; k += 1
    for y in (0, H - P(14)): d.rectangle([0, y, W, y + P(14)], fill=GOLD)
    return texture(im, 9, 2)

def ndebele(acc, mono=False):
    if mono:  # whole tag toned in the category colour: tint field, deep/dark/bright motifs
        bg = mix(acc, (255, 255, 255), 0.32) if sum(acc) < 500 else shade(acc, 0.78)
        im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im)
        lw = P(9); tw = P(200); c2 = shade(acc, 0.55); c3 = mix(acc, (255, 255, 255), 0.75)
        if sum(acc) > 500: c2 = shade(acc, 0.5)
    else:
        im = Image.new('RGB', (W, H), (246, 242, 232)); d = ImageDraw.Draw(im)
        lw = P(9); tw = P(200); c2 = GOLD if acc != GOLD else (25, 105, 230); c3 = GREEN
    for i, x in enumerate(range(0, W, tw)):
        t = i % 3
        if t == 0:   # stepped pyramids up/down
            for j in range(4):
                st = P(22) * j
                d.rectangle([x + st, P(150) - P(110) + st, x + tw - st, P(150)], fill=[acc, c2, BLACK, acc][j], outline=BLACK, width=lw)
                d.rectangle([x + st, P(150), x + tw - st, P(150) + P(110) - st], fill=[c3, acc, c2, BLACK][j], outline=BLACK, width=lw)
        elif t == 1:  # big diamond with inner diamond
            cx, cy = x + tw // 2, H // 2
            d.polygon([(cx, P(18)), (x + tw - P(12), cy), (cx, H - P(18)), (x + P(12), cy)], fill=acc, outline=BLACK, width=lw)
            d.polygon([(cx, P(80)), (x + tw - P(60), cy), (cx, H - P(80)), (x + P(60), cy)], fill=c2, outline=BLACK, width=lw)
            d.polygon([(cx, P(125)), (cx + P(25), cy), (cx, H - P(125)), (cx - P(25), cy)], fill=BLACK)
        else:  # chevrons
            for j, y in enumerate(range(P(20), H - P(40), P(55))):
                d.polygon([(x + P(15), y), (x + tw // 2, y + P(40)), (x + tw - P(15), y), (x + tw - P(15), y + P(25)), (x + tw // 2, y + P(65)), (x + P(15), y + P(25))],
                          fill=[acc, c3, c2, acc][j % 4], outline=BLACK, width=lw)
        d.line([(x, 0), (x, H)], fill=BLACK, width=P(14))
    d.rectangle([0, 0, W, P(10)], fill=BLACK); d.rectangle([0, H - P(10), W, H], fill=BLACK)
    return texture(im, 5, 3, fibre=False)

def mudcloth(acc):
    bg = mix(BROWN, acc, 0.35); im = Image.new('RGB', (W, H), bg); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(4); ink = CREAM; cw = P(110)
    def j(v): return v + int(rng.normal(0, P(1.5)))
    for i, x in enumerate(range(0, W, cw)):
        t = i % 4; cx = x + cw // 2
        if t == 0:
            for y in range(P(20), H, P(28)): r = P(6); d.ellipse([j(cx) - r, j(y) - r, cx + r, y + r], fill=ink)
        elif t == 1:
            for y in range(P(10), H, P(48)):
                d.line([(j(x + P(18)), j(y)), (j(x + cw - P(18)), j(y + P(40)))], fill=ink, width=P(6))
                d.line([(j(x + cw - P(18)), j(y)), (j(x + P(18)), j(y + P(40)))], fill=ink, width=P(6))
        elif t == 2:
            pts = [(j(x + P(20) if k % 2 else x + cw - P(20)), y) for k, y in enumerate(range(0, H + P(30), P(30)))]
            d.line(pts, fill=ink, width=P(6))
        else:
            for y in range(P(40), H, P(90)):
                for r in (P(34), P(20)):
                    d.polygon([(cx, y - r), (cx + r, y), (cx, y + r), (cx - r, y)], outline=ink, width=P(5))
                d.ellipse([cx - P(5), y - P(5), cx + P(5), y + P(5)], fill=ink)
        for off in (0, P(12)): d.line([(j(x + off), 0), (j(x + off), H)], fill=ink, width=P(4))
    return texture(im, 12, 5)

def adire(acc):
    base = mix((22, 30, 80), acc, 0.55); base = shade(base, 0.6)
    im = Image.new('RGB', (W, H), base); d = ImageDraw.Draw(im)
    rng = np.random.default_rng(6); ink = mix(acc, (235, 240, 250), 0.6); s = P(150)
    for i, x in enumerate(range(0, W, s)):
        for jy, y in enumerate(range(0, H, s)):
            cx, cy = x + s // 2, y + s // 2; t = (i + jy) % 3
            d.rectangle([x + P(4), y + P(4), x + s - P(4), y + s - P(4)], outline=ink, width=P(4))
            if t == 0:
                for r in (P(55), P(38), P(20)): d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink, width=P(6))
                d.ellipse([cx - P(6), cy - P(6), cx + P(6), cy + P(6)], fill=ink)
            elif t == 1:
                for a in range(0, 360, 30):
                    r = P(48); px, py = cx + r * np.cos(np.radians(a)), cy + r * np.sin(np.radians(a))
                    d.ellipse([px - P(7), py - P(7), px + P(7), py + P(7)], fill=ink)
                for a in (0, 90, 180, 270):
                    px, py = cx + P(24) * np.cos(np.radians(a)), cy + P(24) * np.sin(np.radians(a))
                    d.ellipse([px - P(14), py - P(9) if a % 180 else py - P(14), px + P(14), py + P(9) if a % 180 else py + P(14)], fill=ink)
            else:
                for k in range(-3, 4):
                    o = k * P(18); d.line([(x + P(12), cy + o), (x + s - P(12), cy + o)], fill=ink, width=P(4))
                d.line([(x + P(12), y + P(12)), (x + s - P(12), y + s - P(12))], fill=base, width=P(14))
    # resist-dye bleed: soften + blotch
    im = im.filter(ImageFilter.GaussianBlur(P(1.2)))
    a = np.asarray(im).astype(np.float32)
    blot = cv2.GaussianBlur(rng.random((H, W)).astype(np.float32), (0, 0), P(25)); blot = (blot - blot.min()) / (np.ptp(blot) + 1e-6)
    a *= (0.8 + 0.35 * blot)[..., None]
    return texture(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)), 7, 7)

# ---------------------------------------------------------------- layout
STYLE = {  # pattern, panel fill, panel border, text colour, logo panel
    'K': (kente, BLACK, GOLD, None, BLACK),
    'N': (ndebele, (250, 248, 242), BLACK, BLACK, BLACK),
    'NC': (lambda acc: ndebele(acc, True), None, BLACK, BLACK, BLACK),
    'M': (mudcloth, CREAM, BROWN, BROWN, BROWN),
    'A': (adire, None, None, (250, 250, 252), None),
}

def tag(v, name, acc):
    pat, pfill, pborder, tcol, lfill = STYLE[v]
    cv = pat(acc)
    d = ImageDraw.Draw(cv)
    tm = text_mask(name, W - P(1100), P(150), 0.06)
    pw, ph = tm.width + P(110), P(196)
    lw_ = P(420); gap = P(60)
    # logo panel (left) + category panel (centre of the remaining space)
    lp = (P(40), (H - ph) // 2, P(40) + lw_, (H + ph) // 2)
    cx = (lp[2] + W) // 2; tp = (cx - pw // 2, (H - ph) // 2, cx + pw // 2, (H + ph) // 2)
    if v == 'A':
        darker = shade(mix((22, 30, 80), acc, 0.55), 0.32); pfill = lfill = darker; pborder = mix(acc, (235, 240, 250), 0.6)
    if v == 'NC': pfill = mix(acc, (255, 255, 255), 0.8) if sum(acc) < 500 else mix(acc, (255, 255, 255), 0.3)
    tc = tcol or (acc if sum(acc) < 600 else (230, 235, 242))
    if v == 'K': tc = mix(acc, (255, 255, 255), 0.25) if acc != GOLD else GOLD
    for box, fill in ((lp, lfill), (tp, pfill)):
        sh = Image.new('L', (W, H)); ImageDraw.Draw(sh).rectangle([box[0] + P(8), box[1] + P(8), box[2] + P(8), box[3] + P(8)], fill=150)
        cv.alpha_composite(solid(sh.filter(ImageFilter.GaussianBlur(P(6))), (0, 0, 0)))
        d.rectangle(box, fill=fill, outline=pborder, width=P(7))
        d.rectangle([box[0] + P(14), box[1] + P(14), box[2] - P(14), box[3] - P(14)], outline=pborder, width=P(2))
    lg = logo(P(120)); cv.alpha_composite(lg, ((lp[0] + lp[2] - lg.width) // 2, (H - lg.height) // 2))
    ty = (H - tm.height) // 2; tx = cx - tm.width // 2
    if v in ('N', 'NC'):  # colour offset shadow (Ndebele colour block)
        cv.alpha_composite(solid(tm, acc if v == 'N' else shade(acc, 0.75)), (tx + P(7), ty + P(7)))
    cv.alpha_composite(solid(tm, tc), (tx, ty))
    return cv.convert('RGB').resize((OW, OH), Image.LANCZOS)

if __name__ == '__main__':
    out = sys.argv[1]; which = sys.argv[2:] or list('KNMA'); os.makedirs(out, exist_ok=True)
    for v in which:
        pages = []
        for name, acc in CATS:
            im = tag(v, name, acc)
            fname = f'ROTM_TAG_{v}_{name.replace(" - ", "_").replace(" ", "_")}_9x1in.png'
            im.save(os.path.join(out, fname), dpi=(DPI, DPI)); pages.append(im)
        pages[0].save(os.path.join(out, f'ROTM_TAGS_{v}_9x1in.pdf'), save_all=True, append_images=pages[1:], resolution=DPI)
        sh = Image.new('RGB', (OW + 80, 5 * OH + 6 * 40), (225, 225, 225))
        for i, im in enumerate(pages): sh.paste(im, (40, 40 + i * (OH + 40)))
        sh.resize((sh.width // 2, sh.height // 2), Image.LANCZOS).save(os.path.join(out, f'PREVIEW_{v}.png')); print('done', v, flush=True)
