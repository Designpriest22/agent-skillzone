#!/usr/bin/env python3
"""Full-lineup talent flyer concepts for ODUMODUBLVCK: Rise of the Machine.
usage: lineup.py <w> <h> <outdir> [A,B,C]   (reuses the talent.py helpers; SPONS env picks the sponsor strip)
"""
import sys, os
from PIL import ImageFilter
D = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('TALENT_DIR', '/nonexistent'); os.environ.setdefault('CUT_DIR', '/nonexistent')
src = open(D + '/talent.py').read().split("if __name__ == '__main__':")[0]
exec(compile(src, D + '/talent.py', 'exec'))

LINEUP = ['DAVIDSON', 'DJ MARSHALL TPE', 'DJ MONO P', 'DJ ROOMIE', 'DR KELLS', 'GOODY', 'JESUS BOYS', 'KINGEORGE',
          'LAMBA', 'MOB', 'MONSTARRBOI', 'OBEY THE HYPEMAN', 'OCTOBERSRICH', 'PIIZII', 'PSYCHO YP', 'QIQII',
          'RHIA BELLO', 'SOUND', 'STRAFFITTI', 'SUONO SAI', 'SWAGGER P', 'TOBII WTW', 'UNCLE WALES', 'ZINO']
GREY = (232, 228, 226)

def head_layer(w):
    hd = scaled(HEAD, w=int(w))
    halo, pad = head_halo(hd, op=0.65)
    return hd, halo

def headliner(maxw, maxh):
    return shadowed(fit('ODUMODUBLVCK', 'anton', int(maxw), int(maxh)), GREY, (40, 4, 6), max(2, int(maxh * 0.03)))

def row_image(names, px, sep_col=PRED, cols=(WHT, PINK)):
    """One line of names joined by red stars; colours alternate so neighbours separate."""
    ms = []
    for i, n in enumerate(names):
        if i:
            ms.append(star(int(px * 0.42), sep_col))
        ms.append(solid(mask(n, 'anton', px, 0.02), cols[i % 2]))
    gap = int(px * 0.28)
    hh = max(m.height for m in ms)
    out = Image.new('RGBA', (sum(m.width for m in ms) + gap * (len(ms) - 1), hh), (0, 0, 0, 0))
    x = 0
    for m in ms:
        out.alpha_composite(m, (x, (hh - m.height) // 2)); x += m.width + gap
    return out

def pack_rows(names, n_rows):
    """Greedy split into n_rows lines of similar character length."""
    total = sum(len(n) + 3 for n in names); target = total / n_rows
    rows, cur, ln = [], [], 0
    for n in names:
        if cur and ln + len(n) > target * 1.08 and len(rows) < n_rows - 1:
            rows.append(cur); cur, ln = [], 0
        cur.append(n); ln += len(n) + 3
    rows.append(cur)
    return rows

def name_block_rows(names, n_rows, maxw, maxh):
    rows = [row_image(r, 200) for r in pack_rows(names, n_rows)]
    px_scale = min(maxw / max(r.width for r in rows), maxh / (sum(r.height for r in rows) * 1.32))
    rows = [r.resize((int(r.width * px_scale), int(r.height * px_scale)), Image.LANCZOS) for r in rows]
    g = int(rows[0].height * 0.32)
    out = Image.new('RGBA', (int(maxw), sum(r.height for r in rows) + g * (len(rows) - 1)), (0, 0, 0, 0))
    y = 0
    for r in rows:
        out.alpha_composite(r, ((out.width - r.width) // 2, y)); y += r.height + g
    return out

def lower_footer(cv, top=0.735):
    """Same information as the single talent flyers, packed below the lineup."""
    put(cv, scaled(TITLE, w=int(W * 0.62)), W / 2, H * top)
    put(cv, poster_date(W * 0.5), W / 2, H * (top + 0.066))
    put(cv, solid(fit('GET TICKETS AT', 'inter_m', int(W * 0.22), track=0.06), GREY), W / 2, H * (top + 0.101))
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_sb', int(W * 0.56), track=0.06), WHT), W / 2, H * (top + 0.125))
    put(cv, solid(fit('OLD PARADE GROUND ABUJA', 'inter_sb', int(W * 0.48), track=0.03), PINK), W / 2, H * (top + 0.155))
    put(cv, sponsors(W * 0.62), W / 2, H * 0.955)

# ---------------------------------------------------------------- A: headliner + festival bill
def lineup_A():
    cv = red_bg(41)
    put(cv, scaled(KAL, w=int(W * 0.16)), W / 2, H * 0.05)
    hd, halo = head_layer(W * 0.48)
    hy = H * 0.265
    put(cv, halo, W / 2, hy); put(cv, hd, W / 2, hy)
    nm = headliner(W * 0.86, H * 0.095)
    put(cv, nm, W / 2, H * 0.405)
    put(cv, name_block_rows(LINEUP, 7, W * 0.88, H * 0.215), W / 2, H * 0.565)
    lower_footer(cv)
    return cv

# ---------------------------------------------------------------- B: head centre, names in two columns
def column(names, maxw, maxh, align):
    ms = [solid(fit(n, 'anton', int(maxw), int(maxh / len(names) * 0.62), 0.02), WHT if i % 2 == 0 else PINK) for i, n in enumerate(names)]
    hgt = max(m.height for m in ms)
    ms = [m if m.height >= hgt * 0.98 else m for m in ms]
    step = maxh / len(names)
    out = Image.new('RGBA', (int(maxw), int(maxh)), (0, 0, 0, 0))
    for i, m in enumerate(ms):
        h0 = int(step * 0.62)
        m = scaled(m, h=h0) if m.height > h0 else m
        if m.width > maxw: m = scaled(m, w=int(maxw))
        x = 0 if align == 'l' else int(maxw - m.width)
        out.alpha_composite(m, (x, int(i * step + (step - m.height) / 2)))
        # thin red rule under each name toward the head
        ry = int(i * step + step * 0.9)
        rl = Image.new('RGBA', (int(maxw * 0.18), max(2, int(step * 0.03))), PRED + (255,))
        out.alpha_composite(rl, (0 if align == 'l' else int(maxw - rl.width), ry))
    return out

def lineup_B():
    cv = red_bg(57)
    put(cv, scaled(KAL, w=int(W * 0.16)), W / 2, H * 0.05)
    put(cv, headliner(W * 0.86, H * 0.095), W / 2, H * 0.16)
    hd, halo = head_layer(W * 0.62)
    hy = H * 0.43
    put(cv, halo, W / 2, hy); put(cv, hd, W / 2, hy)
    half = len(LINEUP) // 2
    cw, ch = W * 0.3, H * 0.5
    ch = H * 0.48
    put(cv, column(LINEUP[:half], cw, ch, 'l'), W * 0.05 + cw / 2, H * 0.215 + ch / 2)
    put(cv, column(LINEUP[half:], cw, ch, 'r'), W * 0.95 - cw / 2, H * 0.215 + ch / 2)
    lower_footer(cv)
    return cv

# ---------------------------------------------------------------- C: typographic wall behind the head
def lineup_C():
    cv = red_bg(73)
    # the machine head fills the centre in deep red monochrome, names wall in front stays fully legible
    hd = scaled(HEAD, w=int(W * 1.0)).convert('RGBA')
    a = np.array(hd).astype(np.float32)
    lum = a[..., :3].mean(2, keepdims=True) / 255
    tint = np.concatenate([lum * 210 + 25, lum * 30, lum * 32, a[..., 3:] * 0.8], 2)
    put(cv, Image.fromarray(np.clip(tint, 0, 255).astype(np.uint8), 'RGBA'), W / 2, H * 0.4)
    put(cv, scaled(KAL, w=int(W * 0.16)), W / 2, H * 0.05)
    put(cv, headliner(W * 0.86, H * 0.095), W / 2, H * 0.16)
    rows = pack_rows(LINEUP, 9)
    top, bot = H * 0.225, H * 0.672
    ims = [row_image(r, 200, cols=(WHT, WHT) if i % 2 == 0 else (PINK, PINK)) for i, r in enumerate(rows)]
    tw = W * 0.88
    ims = [scaled(im, w=int(tw)) for im in ims]           # justified: every line spans the same width
    g = 0.012 * H
    tot = sum(im.height for im in ims) + g * (len(ims) - 1)
    k = min(1.0, (bot - top) / tot)
    ims = [im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS) for im in ims]
    y = top + ((bot - top) - (sum(im.height for im in ims) + g * k * (len(ims) - 1))) / 2
    for im in ims:
        put(cv, im, W / 2, y + im.height / 2); y += im.height + g * k
    lower_footer(cv)
    return cv

# ---------------------------------------------------------------- T: Terminator machine board, grouped by role
ARTISTS = ['DAVIDSON', 'DR KELLS', 'GOODY', 'JESUS BOYS', 'KINGEORGE', 'LAMBA', 'MOB', 'MONSTARRBOI', 'OCTOBERSRICH',
           'PSYCHO YP', 'QIQII', 'RHIA BELLO', 'SOUND', 'STRAFFITTI', 'SUONO SAI', 'SWAGGER P', 'TOBII WTW',
           'UNCLE WALES', 'ZINO']
DJS = ['DJ MARSHALL TPE', 'DJ MONO P', 'DJ ROOMIE', 'PIIZII']
HYPE = ['OBEY THE HYPEMAN']
GLOW = (255, 30, 30)

def chrome_fill(m, glow=True):
    """Polished chrome lettering: banded vertical gradient, dark keyline, red machine glow."""
    h = m.height
    stops = [(0, (255, 255, 255)), (0.38, (196, 200, 208)), (0.5, (92, 96, 106)), (0.56, (60, 62, 70)),
             (0.64, (176, 180, 190)), (0.85, (236, 238, 242)), (1, (140, 144, 152))]
    ys = np.linspace(0, 1, h)
    col = np.stack([np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], 1)
    pad = max(4, int(h * 0.5))
    a = np.pad(np.array(m), pad)
    rgb = np.zeros(a.shape + (3,), np.float32); rgb[pad:pad + h] = col[:, None, :]
    st = max(1, int(h * 0.05))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * st + 1, 2 * st + 1))
    stroke = cv2.dilate(a, k)
    out = Image.new('RGBA', (a.shape[1], a.shape[0]), (0, 0, 0, 0))
    if glow:
        g = cv2.GaussianBlur(stroke.astype(np.float32), (0, 0), h * 0.22)
        out.alpha_composite(solid(Image.fromarray(np.clip(g * 1.6, 0, 255).astype(np.uint8)), GLOW))
    out.alpha_composite(solid(Image.fromarray(stroke), (14, 12, 14)))
    fill = np.dstack([rgb, a.astype(np.float32)]).astype(np.uint8)
    out.alpha_composite(Image.fromarray(fill, 'RGBA'))
    return out

def chrome_text(txt, maxw, maxh, track=0.04, glow=True):
    return chrome_fill(fit(txt, 'anton', int(maxw), int(maxh), track), glow)

def plate(w, h, txt):
    """Riveted gunmetal name plate with chamfered corners, red status LED and chrome name."""
    w, h = int(w), int(h); c = int(h * 0.28)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    poly = [(c, 0), (w - 1, 0), (w - 1, h - 1 - c), (w - 1 - c, h - 1), (0, h - 1), (0, c)]
    msk = Image.new('L', (w, h), 0); ImageDraw.Draw(msk).polygon(poly, fill=255)
    g = np.linspace(0, 1, h)[:, None]
    base = (np.array([62, 64, 72]) * (1 - g[..., None]) + np.array([18, 18, 22]) * g[..., None]) * np.ones((1, w, 1))
    base[: max(2, h // 14)] += 40
    noise = np.random.default_rng(len(txt)).normal(0, 5, (h, w, 1))
    body = Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8), 'RGB').convert('RGBA'); body.putalpha(msk)
    im.alpha_composite(body)
    d = ImageDraw.Draw(im)
    d.line(poly + [poly[0]], fill=(150, 152, 160, 255), width=max(2, h // 22))
    inset = max(3, h // 9)
    d.line([(c + inset, h - inset), (w - c - inset * 2, h - inset)], fill=(200, 16, 26, 255), width=max(1, h // 30))
    r = max(2, h // 16)
    for (x, y) in [(c * 0.6 + r * 2, h * 0.5), (w - r * 3.4, h * 0.25)]:
        d.ellipse([x - r, y - r, x + r, y + r], fill=(120, 122, 130, 255), outline=(30, 30, 34, 255))
    lx, ly, lr = w - r * 3.4, h * 0.72, r * 1.2
    led = Image.new('L', (w, h), 0); ImageDraw.Draw(led).ellipse([lx - lr * 3, ly - lr * 3, lx + lr * 3, ly + lr * 3], fill=200)
    im.alpha_composite(solid(led.filter(ImageFilter.GaussianBlur(lr * 1.5)), GLOW))
    d.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(255, 60, 60, 255))
    t = chrome_text(txt, w * 0.74, h * 0.52, glow=False)
    im.alpha_composite(t, (int((w - t.width) / 2 - r), int((h - t.height) / 2)))
    return im

def section_tag(txt, h):
    """Red chamfered header tag: the machine's sub-system label."""
    h = int(h); m = fit(txt, 'anton', 2000, int(h * 0.6), 0.16)
    w = m.width + int(h * 1.6); c = int(h * 0.35)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    gl = Image.new('L', (w, h), 0)
    ImageDraw.Draw(gl).polygon([(c, 0), (w, 0), (w - c, h), (0, h)], fill=255)
    im.alpha_composite(solid(gl, (200, 12, 22)))
    ImageDraw.Draw(im).line([(c, 1), (w - 1, 1)], fill=(255, 120, 120, 255), width=max(1, h // 14))
    im.alpha_composite(solid(m, (12, 10, 12)), ((w - m.width) // 2, (h - m.height) // 2))
    return im

class Wires:
    """Glowing conduit layer drawn under the plates: dark cable, red core, nodes at joints."""
    def __init__(self):
        self.dark = np.zeros((H, W), np.uint8); self.core = np.zeros((H, W), np.uint8); self.nodes = []
    def line(self, p, q):
        p = tuple(int(v) for v in p); q = tuple(int(v) for v in q)
        cv2.line(self.dark, p, q, 255, max(3, int(10 * u)), cv2.LINE_AA)
        cv2.line(self.core, p, q, 255, max(1, int(2.4 * u)), cv2.LINE_AA)
    def path(self, pts):
        for a, b in zip(pts, pts[1:]): self.line(a, b)
    def node(self, p, r=None):
        self.nodes.append((p, r or 9 * u))
    def draw(self, cv):
        cv.alpha_composite(solid(Image.fromarray(self.dark), (16, 14, 16)))
        g = cv2.GaussianBlur(self.core.astype(np.float32), (0, 0), 6 * u)
        cv.alpha_composite(solid(Image.fromarray(np.clip(g * 2.2, 0, 255).astype(np.uint8)), GLOW))
        cv.alpha_composite(solid(Image.fromarray(self.core), (255, 70, 60)))
        d = ImageDraw.Draw(cv)
        for (x, y), r in self.nodes:
            d.ellipse([x - r, y - r, x + r, y + r], fill=(170, 174, 182, 255), outline=(20, 20, 24, 255), width=max(1, int(2 * u)))
            r2 = r * 0.45; d.ellipse([x - r2, y - r2, x + r2, y + r2], fill=(255, 50, 50, 255))

def grid_rows(names, cols):
    return [names[i:i + cols] for i in range(0, len(names), cols)]

def board(cv, wires, names, cols, x0, x1, y0, row_h, gap_x, gap_y, plates):
    """Lay plates on a grid, wire neighbours together and tie every row to a side bus."""
    pw = (x1 - x0 - gap_x * (cols - 1)) / cols
    centres = []
    rows = grid_rows(names, cols)
    for ri, r in enumerate(rows):
        y = y0 + ri * (row_h + gap_y) + row_h / 2
        rw = len(r) * pw + (len(r) - 1) * gap_x
        sx = (x0 + x1) / 2 - rw / 2
        cs = [(sx + i * (pw + gap_x) + pw / 2, y) for i in range(len(r))]
        wires.line((x0 - gap_x * 0.9, y), (x1 + gap_x * 0.9, y))           # row conduit through every plate
        wires.node((x0 - gap_x * 0.9, y)); wires.node((x1 + gap_x * 0.9, y))
        for i in range(len(cs) - 1):
            wires.node(((cs[i][0] + cs[i + 1][0]) / 2, y), 6 * u)
        centres.append(cs)
    ytop, ybot = centres[0][0][1], centres[-1][0][1]
    for x in (x0 - gap_x * 0.9, x1 + gap_x * 0.9):                          # vertical buses either side
        wires.line((x, ytop - row_h * 0.9), (x, ybot))
    for ri, cs in enumerate(centres):
        for (cx, cy), n in zip(cs, rows[ri]):
            plates.append((plate(pw, row_h, n), cx, cy))
    return pw

def lineup_T():
    cv = red_bg(91)
    # darken toward black so the chrome reads (endoskeleton mood)
    arr = np.array(cv).astype(np.float32); arr[..., :3] *= 0.72; cv = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    wires = Wires(); plates = []
    put(cv, scaled(KAL, w=int(W * 0.15)), W / 2, H * 0.045)
    hd, halo = head_layer(W * 0.3)
    hy = H * 0.192
    # spine cable from the head down into the board
    wires.line((W / 2, hy), (W / 2, H * 0.342)); wires.node((W / 2, H * 0.342), 11 * u)
    x0, x1 = W * 0.075, W * 0.925
    # ARTISTS
    ty = H * 0.342
    wires.path([(W / 2, ty), (x0 - W * 0.012 * 0.9 * 1.4, ty)]); wires.path([(W / 2, ty), (x1 + W * 0.012 * 1.26, ty)])
    tags = [(section_tag('ARTISTS', H * 0.03), W / 2, ty)]
    row_h, gy = H * 0.034, H * 0.0095
    board(cv, wires, ARTISTS, 4, x0, x1, H * 0.366, row_h, W * 0.017, gy, plates)
    # DJS | HYPEMAN band
    by = H * 0.6025
    mid = W * 0.64
    hyp = 'HYPEMAN' if len(HYPE) == 1 else 'HYPEMEN'
    wires.path([(W / 2, H * 0.366 + 5 * (row_h + gy)), (W / 2, by)])
    wires.line(((x0 + mid) / 2 - W * 0.04, by), (x1 - (x1 - mid) / 2 + W * 0.04, by)); wires.node((W / 2, by), 11 * u)
    tags.append((section_tag('DJS', H * 0.03), (x0 + mid - W * 0.03) / 2, by))
    tags.append((section_tag(hyp, H * 0.03), (mid + W * 0.03 + x1) / 2, by))
    board(cv, wires, DJS, 2, x0, mid - W * 0.03, by + H * 0.022, row_h, W * 0.017, gy, plates)
    board(cv, wires, HYPE, 1, mid + W * 0.03, x1, by + H * 0.022, row_h, W * 0.017, gy, plates)
    wires.draw(cv)
    put(cv, halo, W / 2, hy); put(cv, hd, W / 2, hy)
    put(cv, chrome_text('ODUMODUBLVCK', W * 0.78, H * 0.062, 0.03), W / 2, H * 0.282)
    for im, x, y in plates: put(cv, im, x, y)
    for im, x, y in tags: put(cv, im, x, y)
    lower_footer(cv, top=0.748)
    return cv


if __name__ == '__main__':
    which = (sys.argv[4] if len(sys.argv) > 4 else 'A,B,C').split(',')
    for s in which:
        cv = {'A': lineup_A, 'B': lineup_B, 'C': lineup_C, 'T': lineup_T}[s]()
        rgb = grain(grunge_over(cv, 88).convert('RGBA'), 5)
        fn = f'{OUT}/ROTM_LINEUP_{s}_4x5_{SW}x{SH}.png'
        rgb.resize((SW, SH), Image.LANCZOS).save(fn, optimize=True)
        print('saved', os.path.basename(fn))
