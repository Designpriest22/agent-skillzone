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

def even_rows(names, n_rows):
    """Keep billing order; split into n_rows lines with name counts as even as possible (longer lines first)."""
    q, r = divmod(len(names), n_rows); out, i = [], 0
    for k in range(n_rows):
        c = q + (1 if k < r else 0); out.append(names[i:i + c]); i += c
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
# billing order exactly as supplied by the promoter
ARTISTS = ['RUGER', '6UFF', 'EESKAY', 'SUONO SAI', 'PSYCHO YP', 'STRAFFITI', 'LAIME', 'REEPLAY', 'OCTOBERSRICH', 'FATBOY E', 'SHAGBA',
           'JUNO', 'SMADA', 'STAR LHINZ', 'DR KELLS', 'JESUS BOYS', 'TWTTW', 'RHIA B', 'MONSTARR BOI', 'QIIQII']
DJS = ['DJ MONO P', 'RICHMOND DJ', 'DJ ROMIE', 'DJ PIZZI', 'DJ DAVIDSON', 'KING GEORGE']
HYPE = ['SOUND & GOODY', 'OBEY', 'MOB', 'UNCLE WALES', 'SWAGGER P']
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


# ---------------------------------------------------------------- bold machine bills (styles P, R, S)
# headliners: bigger, stacked as a balanced block on top of the artist list
HEADLINE = [['RUGER', '6UFF', 'EESKAY', 'REEPLAY'], ['PSYCHO YP', 'OCTOBERSRICH']]
if os.environ.get('HL_VER') == '5':   # alt version: OCTOBERSRICH in the normal-size list
    HEADLINE = [['RUGER', '6UFF', 'EESKAY'], ['PSYCHO YP', 'REEPLAY']]
HL_WIDE = 1.22
_HL = [n for r in HEADLINE for n in r]
GROUPS = [('ARTISTS', [n for n in ARTISTS if n not in _HL], 4), ('DJS', DJS, 2), ('HYPEMAN' if len(HYPE) == 1 else 'HYPEMEN', HYPE, 2)]

def bill_rows(px, name_fn, link_fn):
    """[(label, rows)]; the artist block opens with the headliner rows, all at one equal size."""
    rows_all = [(label, [chain(r, px, name_fn, link_fn) for r in even_rows(names, nr)]) for label, names, nr in GROUPS]
    w = max(r.width for _, rows in rows_all for r in rows)
    hl = [chain(r, px, name_fn, link_fn) for r in HEADLINE]
    w = w * HL_WIDE   # headliner block runs wider than the rest so it reads bigger
    k = w / max(im.width for im in hl)   # one scale for every headliner so the names are equally sized
    hl = [im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS) for im in hl]
    rows_all[0] = (rows_all[0][0], hl + rows_all[0][1])
    return rows_all

def hcat(ims, gap=0, overlap=None):
    """Join images side by side, vertically centred; overlap[i] pulls item i+1 left (to eat glow padding)."""
    overlap = overlap or [0] * len(ims)
    w = sum(i.width for i in ims) + gap * (len(ims) - 1) - sum(overlap[:-1]) if len(ims) > 1 else ims[0].width
    h = max(i.height for i in ims)
    out = Image.new('RGBA', (int(w), h), (0, 0, 0, 0)); x = 0
    for k, im in enumerate(ims):
        out.alpha_composite(im, (int(x), (h - im.height) // 2)); x += im.width + gap - overlap[k]
    return out

def vcat(ims, gap=0):
    w = max(i.width for i in ims); h = sum(i.height for i in ims) + gap * (len(ims) - 1)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0)); y = 0
    for im in ims:
        out.alpha_composite(im, ((w - im.width) // 2, y)); y += im.height + gap
    return out

def chain(names, px, name_fn, link_fn):
    """NAME -link- NAME -link- NAME; glow padding around names is overlapped so links touch the glyphs."""
    parts = []
    for i, n in enumerate(names):
        if i: parts.append(link_fn(px))
        parts.append(name_fn(n, px)[0])
    ov = [getattr(parts[k], '_pad', 0) + getattr(parts[k + 1], '_pad', 0) for k in range(len(parts) - 1)] + [0]
    return hcat(parts, 0, ov)

def tagged(im, pad):
    im._pad = pad; return im

def fit_into(im, maxw, maxh):
    k = min(maxw / im.width, maxh / im.height)
    return im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)

def cable_img(length, px, core=GLOW, dark=(14, 12, 14), node=True, thick=0.16):
    L, h = int(length), int(px)
    a_dark = np.zeros((h, L), np.uint8); a_core = np.zeros((h, L), np.uint8)
    cv2.line(a_dark, (0, h // 2), (L, h // 2), 255, max(3, int(px * thick)), cv2.LINE_AA)
    cv2.line(a_core, (0, h // 2), (L, h // 2), 255, max(1, int(px * thick * 0.3)), cv2.LINE_AA)
    out = Image.new('RGBA', (L, h), (0, 0, 0, 0))
    out.alpha_composite(solid(Image.fromarray(a_dark), dark))
    g = cv2.GaussianBlur(a_core.astype(np.float32), (0, 0), px * 0.06)
    out.alpha_composite(solid(Image.fromarray(np.clip(g * 2.4, 0, 255).astype(np.uint8)), core))
    out.alpha_composite(solid(Image.fromarray(a_core), (255, 90, 80)))
    if node:
        d = ImageDraw.Draw(out); r = px * 0.17; x, y = L / 2, h / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=(178, 182, 190, 255), outline=(16, 16, 20, 255), width=max(2, int(px * 0.03)))
        r2 = r * 0.5; d.ellipse([x - r2, y - r2, x + r2, y + r2], fill=(255, 40, 40, 255))
    return out

def compact_footer(cv):
    put(cv, scaled(TITLE, w=int(W * 0.56)), W / 2, H * 0.763)
    put(cv, poster_date(W * 0.46), W / 2, H * 0.822)
    put(cv, solid(fit('GET TICKETS AT', 'inter_m', int(W * 0.2), track=0.06), GREY), W / 2, H * 0.853)
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_sb', int(W * 0.52), track=0.06), WHT), W / 2, H * 0.875)
    put(cv, solid(fit('OLD PARADE GROUND ABUJA', 'inter_sb', int(W * 0.44), track=0.03), PINK), W / 2, H * 0.903)
    put(cv, sponsors(W * 0.58), W / 2, H * 0.955)

def shade_band(cv, y0, y1, k):
    """Darken a horizontal band (soft edges) so the lineup reads over the artwork."""
    arr = np.array(cv).astype(np.float32); yy = np.linspace(0, 1, H)
    m = np.clip(np.minimum((yy - y0) / 0.05, (y1 - yy) / 0.05), 0, 1)
    arr[..., :3] *= (1 - k * m)[:, None, None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')

BILL_Y0, BILL_Y1 = 0.178, 0.718

# --- P: chrome chain ---------------------------------------------------------------------------
def p_name(n, px):
    m = mask(n, 'anton', px, 0.03); pad = max(4, int(m.height * 0.5))
    return tagged(chrome_fill(m), pad), pad

def p_link(px):
    return tagged(cable_img(px * 0.85, px, thick=0.2), 0)

def p_header(txt, w, px):
    tag = section_tag(txt, int(px * 0.95))
    side = int((w - tag.width) / 2)
    if side < px: return tag
    l = cable_img(side, tag.height, node=False, thick=0.2)
    return hcat([l, tag, l.transpose(Image.FLIP_LEFT_RIGHT)])

def bill(name_fn, link_fn, header_fn, px=200, gap=0.22):
    blocks = []
    rows_all = bill_rows(px, name_fn, link_fn)
    w = max(r.width for _, rows in rows_all for r in rows)
    for gi, (label, rows) in enumerate(rows_all):
        blocks.append(header_fn(label, w, px))
        blocks += rows
        if gi < len(rows_all) - 1:
            blocks.append(Image.new('RGBA', (1, int(px * 0.35)), (0, 0, 0, 0)))
    return vcat(blocks, int(px * gap))

def lineup_P():
    cv = red_bg(17)
    arr = np.array(cv).astype(np.float32); arr[..., :3] *= 0.55; cv = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    hd, halo = head_layer(W * 1.0)
    put(cv, halo, W / 2, H * 0.43); put(cv, hd, W / 2, H * 0.43)
    cv = shade_band(cv, BILL_Y0 + 0.02, BILL_Y1, 0.42)
    put(cv, scaled(KAL, w=int(W * 0.12)), W / 2, H * 0.033)
    put(cv, chrome_text('ODUMODUBLVCK', W * 0.92, H * 0.08, 0.02), W / 2, H * 0.122)
    b = fit_into(bill(p_name, p_link, p_header), W * 0.94, H * (BILL_Y1 - BILL_Y0))
    put(cv, b, W / 2, H * (BILL_Y0 + BILL_Y1) / 2)
    compact_footer(cv)
    return cv

# --- R: red vision ------------------------------------------------------------------------------
def r_name(n, px):
    m = mask(n, 'anton', px, 0.02)
    return tagged(bold_text(m, WHT, 0.05, 0.07), 0), 0

def r_link(px):
    L, h = int(px * 0.7), int(px)
    im = Image.new('RGBA', (L, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    t = max(2, int(px * 0.035)); y = h * 0.5
    d.line([(0, y - px * 0.07), (L, y - px * 0.07)], fill=(255, 255, 255, 230), width=t)
    d.line([(0, y + px * 0.07), (L, y + px * 0.07)], fill=(255, 255, 255, 230), width=t)
    s = px * 0.15; x = L / 2
    d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
    return tagged(im, 0)

def r_header(txt, w, px):
    m = fit(txt, 'anton', 4000, int(px * 0.6), 0.2)
    ph, pw = int(px * 0.88), m.width + int(px * 0.9)
    box = Image.new('RGBA', (pw, ph), (8, 6, 6, 255)); ImageDraw.Draw(box).rectangle([0, 0, pw - 1, ph - 1], outline=(255, 255, 255, 255), width=max(2, int(px * 0.03)))
    box.alpha_composite(solid(m, WHT), ((pw - m.width) // 2, (ph - m.height) // 2))
    side = int((w - pw) / 2)
    if side < px: return box
    s = Image.new('RGBA', (side, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(s); t = max(2, int(px * 0.03))
    d.line([(px * 0.1, ph / 2), (side, ph / 2)], fill=(255, 255, 255, 255), width=t)
    d.line([(px * 0.1, ph * 0.15), (px * 0.1, ph * 0.85)], fill=(255, 255, 255, 255), width=t * 2)
    return hcat([s, box, s.transpose(Image.FLIP_LEFT_RIGHT)])

def red_vision(img):
    a = np.array(img).astype(np.float32)
    lum = (a[..., 0] * 0.35 + a[..., 1] * 0.45 + a[..., 2] * 0.2)[..., None] / 255
    lum = np.clip((lum - 0.05) * 1.35, 0, 1) ** 0.85
    rgb = np.concatenate([lum * 255, lum ** 1.8 * 120, lum ** 1.8 * 110], 2)
    return Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), a[..., 3:]], 2).astype(np.uint8), 'RGBA')

def brackets(cv, x0, y0, x1, y1, L, t, col=(255, 255, 255, 255)):
    d = ImageDraw.Draw(cv)
    for (x, y, sx, sy) in [(x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)]:
        d.line([(x, y), (x + sx * L, y)], fill=col, width=t); d.line([(x, y), (x, y + sy * L)], fill=col, width=t)

def lineup_R():
    yy = np.linspace(0, 1, H)[:, None, None]
    base = np.array([150, 8, 10]) * (1 - yy) + np.array([40, 0, 2]) * yy
    base = np.broadcast_to(base, (H, W, 3)).copy()
    cv = Image.fromarray(grunge_bg(np.clip(base, 0, 255).astype(np.uint8), 23)).convert('RGBA')
    hd = red_vision(scaled(HEAD, w=int(W * 1.1)))
    put(cv, hd, W / 2, H * 0.42)
    cv = shade_band(cv, BILL_Y0 + 0.02, BILL_Y1, 0.25)
    put(cv, scaled(KAL, w=int(W * 0.12)), W / 2, H * 0.033)
    put(cv, bold_text(fit('ODUMODUBLVCK', 'anton', int(W * 0.92), int(H * 0.085), 0.01), WHT, 0.04, 0.06), W / 2, H * 0.122)
    b = fit_into(bill(r_name, r_link, r_header), W * 0.88, H * (BILL_Y1 - BILL_Y0 - 0.02))
    put(cv, b, W / 2, H * (BILL_Y0 + BILL_Y1) / 2 + H * 0.005)
    compact_footer(cv)
    arr = np.array(cv).astype(np.float32)
    sl = (np.arange(H) // max(2, int(3 * u)) % 2 == 0)[:, None, None]
    arr[..., :3] *= np.where(sl, 0.9, 1.0)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')

# --- S: steel slabs -----------------------------------------------------------------------------
def s_name(n, px):
    m = mask(n, 'anton', px, 0.03); a = np.array(m)
    o = max(2, int(px * 0.03)); pad = o * 3
    a = np.pad(a, pad)
    out = Image.new('RGBA', (a.shape[1], a.shape[0]), (0, 0, 0, 0))
    g = cv2.GaussianBlur(a.astype(np.float32), (0, 0), px * 0.12)
    out.alpha_composite(solid(Image.fromarray(np.clip(g * 1.3, 0, 255).astype(np.uint8)), GLOW))
    out.alpha_composite(solid(Image.fromarray(np.roll(a, o, 0)), (210, 212, 218)))     # lower lip highlight
    out.alpha_composite(solid(Image.fromarray(np.roll(a, -o, 0)), (6, 6, 8)))          # upper cut shadow
    ys = np.linspace(0, 1, a.shape[0])[:, None]
    fill = np.dstack([np.full(a.shape, 255.0), 40 + 60 * ys * np.ones(a.shape), 40 + 40 * ys * np.ones(a.shape), a]).astype(np.uint8)
    out.alpha_composite(Image.fromarray(fill, 'RGBA'))
    return tagged(out, pad), pad

def s_link(px):
    L, h = int(px * 0.75), int(px)
    im = Image.new('RGBA', (L, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = px * 0.16; x, y = L / 2, h / 2
    pts = [(x + r * math.cos(math.pi / 3 * k), y + r * math.sin(math.pi / 3 * k)) for k in range(6)]
    d.polygon(pts, fill=(150, 152, 160, 255), outline=(20, 20, 24, 255))
    d.line([(x - r * 0.6, y), (x + r * 0.6, y)], fill=(30, 30, 34, 255), width=max(2, int(px * 0.04)))
    return tagged(im, 0)

def steel(w, h, seed):
    r = np.random.default_rng(seed)
    n = r.normal(0, 1, (h, max(2, w // 40))).astype(np.float32)
    n = cv2.resize(n, (w, h), interpolation=cv2.INTER_LINEAR)
    ys = np.linspace(0, 1, h)[:, None]
    base = 92 - 46 * ys + 9 * n + r.normal(0, 3, (h, w))
    arr = np.dstack([base * 1.0, base * 1.01, base * 1.08])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')

def s_header(txt, w, px):
    return section_tag(txt, int(px * 0.62))

def slab(label, rows, w, px, seed):
    inner = vcat(rows, int(px * 0.18))
    pw, ph = int(w + px * 0.9), int(inner.height + px * 1.0)
    c = int(px * 0.35)
    msk = Image.new('L', (pw, ph), 0)
    ImageDraw.Draw(msk).polygon([(c, 0), (pw - c, 0), (pw, c), (pw, ph - c), (pw - c, ph), (c, ph), (0, ph - c), (0, c)], fill=255)
    sl = steel(pw, ph, seed); sl.putalpha(msk)
    out = Image.new('RGBA', (pw, ph + int(px * 0.4)), (0, 0, 0, 0))
    sh = cv2.GaussianBlur(np.array(msk).astype(np.float32), (0, 0), px * 0.12)
    out.alpha_composite(solid(Image.fromarray(np.clip(sh * 0.8, 0, 255).astype(np.uint8)), (0, 0, 0)), (0, int(px * 0.12)))
    out.alpha_composite(sl, (0, int(px * 0.3)))
    d = ImageDraw.Draw(out); oy = int(px * 0.3)
    d.line([(c, oy + 2), (pw - c, oy + 2)], fill=(200, 202, 210, 255), width=max(2, int(px * 0.03)))
    d.line([(c, oy + ph - 3), (pw - c, oy + ph - 3)], fill=(200, 16, 26, 255), width=max(2, int(px * 0.04)))
    br = px * 0.09
    for (x, y) in [(c * 0.9, oy + c * 0.9), (pw - c * 0.9, oy + c * 0.9), (c * 0.9, oy + ph - c * 0.9), (pw - c * 0.9, oy + ph - c * 0.9)]:
        d.ellipse([x - br, y - br, x + br, y + br], fill=(170, 172, 180, 255), outline=(20, 20, 24, 255), width=2)
    out.alpha_composite(inner, ((pw - inner.width) // 2, oy + int(px * 0.55)))
    tag = section_tag(label, int(px * 0.85))
    out.alpha_composite(tag, ((pw - tag.width) // 2, 0))
    return out

def piston(h, px):
    w = int(px * 0.32); h = int(h)
    xs = np.linspace(-1, 1, w)[None, :]
    shade = 70 + 150 * np.clip(1 - xs ** 2, 0, 1) ** 0.6 - 40 * (xs > 0.3)
    arr = np.dstack([shade, shade * 1.01, shade * 1.06, np.full(shade.shape, 255.0)]) * np.ones((h, 1, 1))
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
    ImageDraw.Draw(im).line([(w / 2, 0), (w / 2, h)], fill=(255, 40, 40, 255), width=max(1, int(px * 0.03)))
    return im

def lineup_S():
    cv = red_bg(33)
    arr = np.array(cv).astype(np.float32); arr[..., :3] *= 0.5; cv = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    put(cv, scaled(WINGS, w=int(W * 1.15)), W / 2, H * 0.36)
    hd, halo = head_layer(W * 0.92)
    put(cv, halo, W / 2, H * 0.4); put(cv, hd, W / 2, H * 0.4)
    cv = shade_band(cv, BILL_Y0 + 0.03, BILL_Y1, 0.35)
    put(cv, scaled(KAL, w=int(W * 0.12)), W / 2, H * 0.033)
    put(cv, chrome_text('ODUMODUBLVCK', W * 0.92, H * 0.08, 0.02), W / 2, H * 0.122)
    px = 200
    groups = [(label, [chain(r, px, s_name, s_link) for r in even_rows(names, nrows)]) for label, names, nrows in GROUPS]
    w = max(r.width for _, rows in groups for r in rows)
    slabs = [slab(l, rows, w, px, i + 5) for i, (l, rows) in enumerate(groups)]
    gap = int(px * 0.5)
    stack = vcat(slabs, gap)
    full = Image.new('RGBA', stack.size, (0, 0, 0, 0)); y = 0
    for s_ in slabs[:-1]:
        y += s_.height
        for fx in (0.2, 0.8):
            p = piston(gap + px * 0.9, px)
            full.alpha_composite(p, (int(stack.width * fx - p.width / 2), int(y - px * 0.4)))
        y += gap
    full.alpha_composite(stack)
    b = fit_into(full, W * 0.94, H * (BILL_Y1 - BILL_Y0 + 0.01))
    put(cv, b, W / 2, H * (BILL_Y0 + BILL_Y1) / 2 + H * 0.005)
    compact_footer(cv)
    return cv

if __name__ == '__main__':
    which = (sys.argv[4] if len(sys.argv) > 4 else 'A,B,C').split(',')
    for s in which:
        cv = {'A': lineup_A, 'B': lineup_B, 'C': lineup_C, 'T': lineup_T, 'P': lineup_P, 'R': lineup_R, 'S': lineup_S}[s]()
        rgb = grain(grunge_over(cv, 88).convert('RGBA'), 5)
        fn = f'{OUT}/ROTM_LINEUP_{s}_4x5_{SW}x{SH}.png'
        rgb.resize((SW, SH), Image.LANCZOS).save(fn, optimize=True)
        print('saved', os.path.basename(fn))
