"""Event wristband tags v2, 9 x 1 in @ 300 dpi. Only the Kalacious logo + the ticket category.
  A: armour plate, category punched through the steel with molten colour glowing behind it
  B: circuit board, logo on a chip, glowing traces wired into chrome lettering
usage: python3 tools/tags2.py OUTDIR [A|B]"""
import sys, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

A_ = os.path.join(os.path.dirname(__file__), '..', 'assets') + '/'
DPI, OW, OH, S = 300, 2700, 300, 2
W, H = OW * S, OH * S
KAL = Image.open(A_ + 'kal.png').convert('RGBA'); KAL = KAL.crop(KAL.getbbox())
ANTON = A_ + 'fonts/Anton.ttf'

CATS = [  # name, accent, hot (core highlight)
    ('PRODUCTION', (20, 110, 255), (170, 225, 255)),
    ('STANDARD', (235, 25, 25), (255, 190, 150)),
    ('VIP', (160, 40, 255), (235, 190, 255)),
    ('TABLES - GOLD', (230, 160, 20), (255, 245, 190)),
    ('TABLES - PLATINUM', (175, 195, 215), (255, 255, 255)),
]

def f32(im): return np.asarray(im).astype(np.float32) / 255
def to_im(a): return Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8))
def blur(a, s): return cv2.GaussianBlur(a, (0, 0), s)

def text_mask(txt, max_w, max_h, track=0.05):
    size = 600; f = ImageFont.truetype(ANTON, size)
    ws = [f.getbbox(c)[2] for c in txt]; tw = sum(ws) + track * size * (len(txt) - 1)
    m = Image.new('L', (int(tw) + 60, size * 2)); d = ImageDraw.Draw(m); x = 30
    for c, w in zip(txt, ws): d.text((x, 30), c, font=f, fill=255); x += w + track * size
    m = m.crop(m.getbbox()); k = min(max_w / m.width, max_h / m.height)
    return np.asarray(m.resize((int(m.width * k), int(m.height * k)), Image.LANCZOS)).astype(np.float32) / 255

def place(mask, cx, cy):
    out = np.zeros((H, W), np.float32); h, w = mask.shape
    x0, y0 = int(cx - w / 2), int(cy - h / 2); out[y0:y0 + h, x0:x0 + w] = mask; return out

def logo(h):
    k = KAL.resize((int(KAL.width * h / KAL.height), int(h)), Image.LANCZOS); return k

def comp(base, col, a):
    """alpha-composite colour/array col with alpha a onto base (H,W,3)."""
    a = a[..., None]; return base * (1 - a) + np.asarray(col, np.float32) * a

def brushed(rng, tone, tint):
    n = rng.normal(0, 1, (H, W // 8)).astype(np.float32)
    n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR); n = cv2.GaussianBlur(n, (0, 0), sigmaX=40, sigmaY=0.6)
    n = n / (np.abs(n).max() + 1e-6)
    g = np.linspace(0, 1, H)[:, None]
    sheen = 0.75 + 0.35 * np.exp(-((g - 0.3) / 0.25) ** 2)
    base = (tone + 0.05 * n) * sheen
    rgb = base[..., None] * (np.array([1, 1, 1], np.float32) * 0.85 + np.array(tint, np.float32) / 255 * 0.15)
    fine = rng.normal(0, 0.025, (H, W, 1)).astype(np.float32)
    return np.clip(rgb + fine, 0, 1)

def scratches(rng, n, alpha):
    m = np.zeros((H, W), np.float32)
    for _ in range(n):
        x, y = rng.uniform(0, W), rng.uniform(0, H); L = rng.uniform(40, 400); a = rng.uniform(-0.5, 0.5)
        cv2.line(m, (int(x), int(y)), (int(x + L * np.cos(a)), int(y + L * np.sin(a))), float(rng.uniform(0.3, 1)), 1, cv2.LINE_AA)
    return m * alpha

def rivet(base, x, y, r):
    yy, xx = np.mgrid[-r * 2:r * 2, -r * 2:r * 2].astype(np.float32)
    d = np.sqrt(xx ** 2 + yy ** 2); disk = np.clip(r - d, 0, 1)
    shade = np.clip(0.55 - (xx + yy) / (r * 3), 0.1, 1.0)
    spec = np.exp(-(((xx + r * 0.35) ** 2 + (yy + r * 0.35) ** 2) / (r * 0.35) ** 2))
    sh = np.clip((r + 3 - np.sqrt((xx - 4) ** 2 + (yy - 5) ** 2)) / 4, 0, 1) * 0.7
    y0, x0 = int(y - r * 2), int(x - r * 2); sl = (slice(y0, y0 + r * 4), slice(x0, x0 + r * 4))
    base[sl] = comp(base[sl], (0, 0, 0), sh)
    col = np.clip(shade[..., None] * 0.75 + spec[..., None] * 0.6, 0, 1) * np.ones(3)
    base[sl] = base[sl] * (1 - disk[..., None]) + col * disk[..., None]

def seam(base, x0, y0, x1, y1, w=3):
    a = np.zeros((H, W), np.float32); b = np.zeros((H, W), np.float32)
    cv2.line(a, (x0, y0), (x1, y1), 1.0, w * S, cv2.LINE_AA)
    cv2.line(b, (x0 + 2 * S, y0), (x1 + 2 * S, y1), 1.0, max(1, S), cv2.LINE_AA)
    base[:] = comp(base, (0.02, 0.02, 0.02), a * 0.95); base[:] = comp(base, (0.55, 0.55, 0.58), b * 0.6)

# ======================================================================= A: armour plate cut-out
def design_A(name, acc, hot, seed=3):
    rng = np.random.default_rng(seed)
    accf, hotf = np.array(acc, np.float32) / 255, np.array(hot, np.float32) / 255
    base = brushed(rng, 0.30, acc)
    base = comp(base, (0.85, 0.85, 0.9), scratches(rng, 260, 0.18))
    # bevel at band edges
    g = np.linspace(0, 1, H)
    edge = np.clip(1 - np.minimum(g, 1 - g) / 0.06, 0, 1)
    base *= (1 - 0.45 * edge)[:, None, None]
    lip = np.exp(-((g - 0.065) / 0.008) ** 2) * 0.35; base += lip[:, None, None]
    # plates: logo plate | main | end plate (angled seams)
    lx = int(560 * S); ex = int(W - 300 * S); sk = int(40 * S)
    seam(base, lx + sk, 0, lx - sk, H); seam(base, ex - sk, 0, ex + sk, H)
    # logo plate darker, logo engraved (dark cut + light lower lip)
    lp = np.zeros((H, W), np.float32)
    cv2.fillPoly(lp, [np.array([[0, 0], [lx + sk, 0], [lx - sk, H], [0, H]], np.int32)], 1.0)
    base = base * (1 - 0.45 * lp[..., None])
    lg = logo(150 * S); la = np.zeros((H, W), np.float32)
    lxc = (lx - lg.width) // 2; lyc = (H - lg.height) // 2
    la[lyc:lyc + lg.height, lxc:lxc + lg.width] = f32(lg.getchannel('A'))
    base = comp(base, (0.75, 0.76, 0.8), np.roll(np.roll(la, 3 * S, 0), 2 * S, 1) * 0.5)
    base = comp(base, (0.93, 0.93, 0.95), la)
    # end plate: worn hazard stripes in accent
    hz = np.zeros((H, W), np.float32)
    for x in range(ex - H, W + H, int(46 * S)):
        cv2.fillPoly(hz, [np.array([[x, H], [x + int(22 * S), H], [x + int(22 * S) + H, 0], [x + H, 0]], np.int32)], 1.0)
    ep = np.zeros((H, W), np.float32)
    cv2.fillPoly(ep, [np.array([[ex - sk + 30, int(28 * S)], [W - int(26 * S), int(28 * S)], [W - int(26 * S), H - int(28 * S)], [ex + sk + 30 - int(16 * S), H - int(28 * S)]], np.int32)], 1.0)
    wear = (blur(rng.random((H, W)).astype(np.float32), 6 * S) > 0.47).astype(np.float32)
    base = comp(base, accf * 0.95, hz * ep * (0.35 + 0.65 * wear))
    base = comp(base, (0.02, 0.02, 0.02), (1 - hz) * ep * 0.55)
    for (x, y) in [(int(34 * S), int(40 * S)), (int(34 * S), H - int(40 * S)), (lx - int(80 * S), int(40 * S)), (lx - int(110 * S), H - int(40 * S)),
                   (ex + int(60 * S), int(40 * S)), (ex + int(40 * S), H - int(40 * S)), (lx + int(70 * S), int(40 * S)), (lx + int(40 * S), H - int(40 * S)),
                   (ex - int(60 * S), int(40 * S)), (ex - int(90 * S), H - int(40 * S))]:
        rivet(base, x, y, int(10 * S))
    # category cut out of the steel; molten colour behind, light bleeding out
    tm = text_mask(name, (ex - lx) - 260 * S, 170 * S, 0.06)
    m = place(tm, (lx + ex) / 2, H / 2)
    glow = blur(m, 22 * S); glow2 = blur(m, 6 * S)
    base = base + accf * glow[..., None] * 1.3 + accf * glow2[..., None] * 0.5
    # inside the hole: depth shadow at top, hot core
    inner = np.clip(m - np.roll(blur(m, 4 * S), 6 * S, 0) * 0.0, 0, 1)
    yy = np.linspace(0, 1, H)[:, None]
    shadow_top = np.clip(m - np.roll(m, 10 * S, 0), 0, 1)
    core = (hotf * 0.8 + accf * 0.2) * np.ones((H, W, 3), np.float32)
    flick = blur(rng.random((H, W)).astype(np.float32), 10 * S); core *= (0.85 + 0.4 * (flick - 0.5))[..., None]
    core = core * (0.75 + 0.35 * np.exp(-((yy - 0.55) / 0.25) ** 2))[..., None]
    core = comp(core, accf * 0.25, blur(shadow_top, 3 * S) * 0.85)
    base = base * (1 - inner[..., None]) + core * inner[..., None]
    # cut rim: dark lip around + bright lower edge bevel
    rim = np.clip(cv2.dilate(m, np.ones((5 * S, 5 * S), np.uint8)) - m, 0, 1)
    base = comp(base, (0.02, 0.02, 0.02), rim * 0.9)
    lowlip = np.clip(np.roll(m, -3 * S, 0) - m, 0, 1) * 0 + np.clip(np.roll(rim, -2 * S, 0) * (1 - m), 0, 1)
    base = comp(base, (0.75, 0.75, 0.78), np.clip(lowlip - rim, 0, 1) * 0.5)
    vign = np.exp(-((np.linspace(-1, 1, W)[None, :]) ** 2) * 0.5)
    base *= (0.85 + 0.15 * vign)[..., None]
    return to_im(np.clip(base, 0, 1)).resize((OW, OH), Image.LANCZOS)

# ======================================================================= B: circuit board
def design_B(name, acc, hot, seed=11):
    rng = np.random.default_rng(seed)
    accf, hotf = np.array(acc, np.float32) / 255, np.array(hot, np.float32) / 255
    base = np.ones((H, W, 3), np.float32) * np.array([0.035, 0.04, 0.045], np.float32)
    base += (accf * 0.05)[None, None]
    # substrate weave + fine grid
    yy, xx = np.mgrid[0:H, 0:W]
    grid = (((xx % (18 * S)) < 1 * S) | ((yy % (18 * S)) < 1 * S)).astype(np.float32)
    base = comp(base, accf * 0.25, grid * 0.10)
    base += rng.normal(0, 0.012, (H, W, 1)).astype(np.float32)
    # chip with logo
    cx0, cx1, cy0, cy1 = int(70 * S), int(470 * S), int(55 * S), H - int(55 * S)
    tr = np.zeros((H, W), np.float32); vias = []
    pins = np.zeros((H, W), np.float32)
    for x in range(cx0 + int(24 * S), cx1 - int(16 * S), int(28 * S)):
        cv2.rectangle(pins, (x, cy0 - int(16 * S)), (x + int(12 * S), cy0), 1.0, -1)
        cv2.rectangle(pins, (x, cy1), (x + int(12 * S), cy1 + int(16 * S)), 1.0, -1)
    # traces: lanes above and below the text, 45 degree jogs, ending in vias
    lanes_top = [int(v * S) for v in (22, 40, 58)]; lanes_bot = [H - v for v in lanes_top]
    tm = text_mask(name, W - int(860 * S), int(150 * S), 0.07)
    tx_c = (cx1 + W - int(130 * S)) / 2
    m = place(tm, tx_c, H / 2)
    tx0 = int(tx_c - tm.shape[1] / 2); tx1 = int(tx_c + tm.shape[1] / 2)
    ty0 = int(H / 2 - tm.shape[0] / 2); ty1 = int(H / 2 + tm.shape[0] / 2)
    lw = max(2, int(3.2 * S))
    for lanes, sgn in ((lanes_top, -1), (lanes_bot, 1)):
        for i, ly in enumerate(lanes):
            x = cx1 + int(rng.uniform(-30, 10) * S); y = ly
            pts = [(cx0 + int(60 * S) + i * int(90 * S), cy0 if sgn < 0 else cy1)]
            pts.append((pts[0][0], y)); x = pts[0][0]
            while x < W - int(190 * S):
                seg = int(rng.uniform(140, 420) * S); x2 = min(W - int(190 * S), x + seg); pts.append((x2, y)); x = x2
                if rng.random() < 0.5 and x < W - int(200 * S):
                    ny = lanes[int(rng.integers(0, 3))]
                    if ny != y: pts.append((x + abs(ny - y), ny)); x += abs(ny - y); y = ny
                if i == 0 and rng.random() < 0.25: break
            for a, b in zip(pts[:-1], pts[1:]): cv2.line(tr, a, b, 1.0, lw, cv2.LINE_AA)
            vias.append(pts[-1])
    # drops: traces that plug straight into the letters
    for k in range(7):
        x = int(rng.uniform(tx0 + 40 * S, tx1 - 40 * S))
        if m[ty0 + int(10 * S):ty1 - int(10 * S), x].max() < 0.5: continue
        top = rng.random() < 0.5
        y_l = lanes_top[-1] if top else lanes_bot[-1]
        y_t = ty0 + int(6 * S) if top else ty1 - int(6 * S)
        cv2.line(tr, (x, y_l), (x, y_t), 1.0, lw, cv2.LINE_AA); vias.append((x, y_l))
    vm = np.zeros((H, W), np.float32); vh = np.zeros((H, W), np.float32)
    for (x, y) in vias:
        cv2.circle(vm, (int(x), int(y)), int(9 * S), 1.0, -1, cv2.LINE_AA); cv2.circle(vh, (int(x), int(y)), int(4 * S), 1.0, -1, cv2.LINE_AA)
    tr = np.clip(tr + vm, 0, 1) * (1 - vh)
    # keep traces off the chip body and out of the lettering
    body = np.zeros((H, W), np.float32); cv2.rectangle(body, (cx0, cy0), (cx1, cy1), 1.0, -1)
    keep = 1 - np.clip(cv2.dilate(m, np.ones((9 * S, 9 * S), np.uint8)) + body, 0, 1)
    tr *= keep
    # glow traces
    base = base + accf * blur(tr, 10 * S)[..., None] * 1.2 + accf * blur(tr, 3 * S)[..., None] * 0.5
    base = comp(base, accf * 0.6 + hotf * 0.4, tr)
    base = comp(base, (0.75, 0.75, 0.78), pins)
    # right end: edge-connector fingers in the category colour
    fx0 = W - int(170 * S); fg = np.zeros((H, W), np.float32)
    cv2.rectangle(base, (fx0 - int(12 * S), int(20 * S)), (W - int(20 * S), H - int(20 * S)), (0.07, 0.07, 0.08), -1)
    for y in range(int(34 * S), H - int(40 * S), int(30 * S)):
        cv2.rectangle(fg, (fx0, y), (W - int(34 * S), y + int(16 * S)), 1.0, -1)
    fgr = np.linspace(1.0, 0.65, W)[None, :, None]
    base = base + accf * blur(fg, 6 * S)[..., None] * 0.5
    base = comp(base, (accf * 0.7 + hotf * 0.3) * fgr, fg)
    for lanes in (lanes_top, lanes_bot):
        for ly in lanes: pass
    # chip body: dark with bevel, logo
    ch = base[cy0:cy1, cx0:cx1]; h_, w_ = ch.shape[:2]
    cg = np.linspace(0.13, 0.06, h_)[:, None, None] * np.ones((1, w_, 3), np.float32)
    cg += rng.normal(0, 0.01, cg.shape).astype(np.float32)
    bd = int(5 * S); cg[:bd] += 0.12; cg[-bd:] -= 0.04; cg[:, :bd] += 0.06
    base[cy0:cy1, cx0:cx1] = cg
    cv2.circle(base, (cx0 + int(22 * S), cy0 + int(22 * S)), int(6 * S), (0.3, 0.3, 0.32), -1, cv2.LINE_AA)
    lg = logo(int(150 * S)); la = f32(lg.getchannel('A'))
    lx = cx0 + (w_ - lg.width) // 2; ly = cy0 + (h_ - lg.height) // 2
    base[ly:ly + lg.height, lx:lx + lg.width] = comp(base[ly:ly + lg.height, lx:lx + lg.width], (0.95, 0.95, 0.97), la)
    # chrome lettering with dark keyline and accent glow
    base = base + accf * blur(m, 18 * S)[..., None] * 0.8
    key = np.clip(cv2.dilate(m, np.ones((7 * S, 7 * S), np.uint8)), 0, 1)
    base = comp(base, (0.01, 0.01, 0.01), key)
    g = np.linspace(0, 1, H)[:, None]
    band = np.where(g < 0.5, 1.0 - 0.35 * (g / 0.5), 0.45 + 0.4 * ((g - 0.5) / 0.5) ** 1.5)
    chrome = band[..., None] * np.ones(3) * 0.85 + (hotf * 0.15)
    chrome = np.where((g > 0.47) & (g < 0.53), 0.25, 1.0)[..., None] * chrome + np.where((g > 0.47) & (g < 0.53), 1, 0)[..., None] * accf * 0.9
    chrome = chrome * np.ones((H, W, 3), np.float32)
    base = comp(base, chrome, m)
    # light sweep
    sweep = np.exp(-(((xx - yy * 0.6) - W * 0.62) / (90 * S)) ** 2).astype(np.float32)
    base = base + (sweep * m)[..., None] * 0.25
    return to_im(np.clip(base, 0, 1)).resize((OW, OH), Image.LANCZOS)

# ======================================================================= C: machine-vision HUD, glitch
def design_C(name, acc, hot, seed=5):
    rng = np.random.default_rng(seed)
    accf, hotf = np.array(acc, np.float32) / 255, np.array(hot, np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    base = np.ones((H, W, 3), np.float32) * 0.02
    base += accf * 0.10 * np.exp(-((xx - W * 0.55) / (W * 0.45)) ** 2)[..., None]
    # targeting reticle round the logo
    cx, cy = int(250 * S), H // 2; ret = np.zeros((H, W), np.float32)
    for r, t in ((int(128 * S), 2), (int(112 * S), 5), (int(96 * S), 1)):
        cv2.circle(ret, (cx, cy), r, 1.0, t * S, cv2.LINE_AA)
    for a in range(0, 360, 10):
        L = 14 if a % 90 == 0 else 6
        r0, r1 = int(128 * S), int((128 + L) * S); c, s_ = np.cos(np.radians(a)), np.sin(np.radians(a))
        cv2.line(ret, (int(cx + r0 * c), int(cy + r0 * s_)), (int(cx + r1 * c), int(cy + r1 * s_)), 1.0, 2 * S, cv2.LINE_AA)
    arc = np.zeros((H, W), np.float32)
    cv2.ellipse(arc, (cx, cy), (int(104 * S), int(104 * S)), 0, 200, 320, 1.0, 9 * S, cv2.LINE_AA)
    cv2.ellipse(arc, (cx, cy), (int(104 * S), int(104 * S)), 0, 20, 140, 1.0, 9 * S, cv2.LINE_AA)
    for x0, x1 in ((cx - int(200 * S), cx - int(140 * S)), (cx + int(140 * S), cx + int(200 * S))):
        cv2.line(ret, (x0, cy), (x1, cy), 1.0, 2 * S, cv2.LINE_AA)
    base = base + accf * blur(ret + arc, 6 * S)[..., None] * 0.8
    base = comp(base, accf * 0.8 + hotf * 0.2, np.clip(ret * 0.85 + arc, 0, 1))
    lg = logo(int(96 * S)); la = f32(lg.getchannel('A'))
    lx, ly = cx - lg.width // 2, cy - lg.height // 2
    base[ly:ly + lg.height, lx:lx + lg.width] = comp(base[ly:ly + lg.height, lx:lx + lg.width], (0.97, 0.97, 0.98), la)
    # frame brackets + data ticks along the edges
    fr = np.zeros((H, W), np.float32); x0, x1 = int(520 * S), W - int(40 * S); y0, y1 = int(26 * S), H - int(26 * S); L = int(60 * S)
    for (px, py, dx, dy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        cv2.line(fr, (px, py), (px + dx * L, py), 1.0, 4 * S); cv2.line(fr, (px, py), (px, py + dy * int(L * 0.6)), 1.0, 4 * S)
    for x in range(x0 + int(90 * S), x1 - int(90 * S), int(24 * S)):
        h_ = int((10 if (x // int(24 * S)) % 5 == 0 else 5) * S)
        cv2.line(fr, (x, y0), (x, y0 + h_), 1.0, max(1, S)); cv2.line(fr, (x, y1), (x, y1 - h_), 1.0, max(1, S))
    base = comp(base, accf * 0.7 + 0.3, fr * 0.8)
    # category: RGB-split, sliced glitch
    tm = text_mask(name, (x1 - x0) - int(200 * S), int(170 * S), 0.06)
    m = place(tm, (x0 + x1) / 2, H / 2)
    sl = np.zeros_like(m); y = 0
    while y < H:
        hh = int(rng.uniform(8, 40) * S); sh = int(rng.choice([0, 0, 0, rng.uniform(-30, 30)]) * S)
        sl[y:y + hh] = np.roll(m[y:y + hh], sh, 1); y += hh
    r_ = np.roll(sl, -6 * S, 1); b_ = np.roll(sl, 6 * S, 1)
    base = base + accf * blur(sl, 16 * S)[..., None] * 0.9
    base[..., 0] = np.maximum(base[..., 0], r_ * 0.9); base[..., 2] = np.maximum(base[..., 2], b_ * 0.9)
    face = np.clip(hotf * 0.55 + 0.45, 0, 1)
    base = comp(base, face, sl)
    # scanlines + sweep bar
    scan = ((yy // (3 * S)) % 2 == 0).astype(np.float32)
    base *= (1 - 0.22 * scan)[..., None]
    sweep = np.exp(-((xx - W * 0.7) / (40 * S)) ** 2) * 0.25
    base += (accf * sweep[..., None])
    base += rng.normal(0, 0.02, (H, W, 1)).astype(np.float32)
    return to_im(np.clip(base, 0, 1)).resize((OW, OH), Image.LANCZOS)

# ======================================================================= D: liquid chrome slab + LED strip
def design_D(name, acc, hot, seed=9):
    rng = np.random.default_rng(seed)
    accf, hotf = np.array(acc, np.float32) / 255, np.array(hot, np.float32) / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); g = yy / H
    # chrome: horizon reflection bands, slight warp
    warp = blur(rng.normal(0, 1, (H, W)).astype(np.float32), 60 * S) * 900
    gg = np.clip(g + warp * 0.0 + 0.04 * np.sin(xx / (W / 3.0)), 0, 1)
    sky = 0.95 - 0.55 * (gg / 0.48); ground = 0.12 + 0.75 * ((gg - 0.52) / 0.48) ** 1.6
    ch = np.where(gg < 0.48, sky, np.where(gg < 0.52, 0.05, ground))
    base = ch[..., None] * np.ones(3) * 0.9 + (accf * 0.12)[None, None]
    base = base * (0.92 + 0.08 * np.cos((xx / W - 0.5) * np.pi))[..., None]
    base = comp(base, (1, 1, 1), np.clip(np.exp(-((xx - yy * 1.5 - W * 0.2) / (70 * S)) ** 2) * 0.25, 0, 1))
    base = comp(base, (1, 1, 1), np.clip(np.exp(-((xx - yy * 1.5 - W * 0.78) / (35 * S)) ** 2) * 0.2, 0, 1))
    # LED rails top + bottom, recessed
    for y0, y1 in ((0, int(30 * S)), (H - int(30 * S), H)):
        base[y0:y1] = 0.03
        led = np.zeros((H, W), np.float32); cy = (y0 + y1) // 2
        cv2.line(led, (0, cy), (W, cy), 1.0, 6 * S)
        base = base + accf * blur(led, 8 * S)[..., None] * 0.9
        base = comp(base, accf * 0.5 + hotf * 0.5, led)
    # black logo slot (angled)
    sl = np.zeros((H, W), np.float32); lx = int(500 * S)
    cv2.fillPoly(sl, [np.array([[0, int(30 * S)], [lx, int(30 * S)], [lx - int(90 * S), H - int(30 * S)], [0, H - int(30 * S)]], np.int32)], 1.0)
    base = comp(base, (0, 0, 0), blur(sl, 6 * S) * 0.6); base = comp(base, (0.02, 0.02, 0.025), sl)
    edge = np.zeros((H, W), np.float32)
    cv2.line(edge, (lx, int(30 * S)), (lx - int(90 * S), H - int(30 * S)), 1.0, 8 * S, cv2.LINE_AA)
    base = base + accf * blur(edge, 8 * S)[..., None] * 0.8; base = comp(base, accf * 0.5 + hotf * 0.5, edge)
    lg = logo(int(150 * S)); la = f32(lg.getchannel('A'))
    lxx, ly = (lx - int(90 * S) - lg.width) // 2 + int(10 * S), (H - lg.height) // 2
    base[ly:ly + lg.height, lxx:lxx + lg.width] = comp(base[ly:ly + lg.height, lxx:lxx + lg.width], (0.97, 0.97, 0.98), la)
    # category engraved deep into the chrome, colour-lit floor
    tm = text_mask(name, W - lx - int(240 * S), int(190 * S), 0.06)
    m = place(tm, (lx + W) / 2 - int(20 * S), H / 2)
    hi = np.clip(np.roll(m, -4 * S, 0) - m, 0, 1); lo = np.clip(np.roll(m, 4 * S, 0) - m, 0, 1)
    base = comp(base, (0.0, 0.0, 0.0), np.clip(lo * 1.0 + blur(lo, 3 * S) * 0.5, 0, 1))
    base = comp(base, (1, 1, 1), hi * 0.8)
    inner = np.clip(m, 0, 1)
    depth = np.clip(blur(1 - m, 7 * S) * m * 2.2, 0, 1)
    floor = (accf * 0.85 + hotf * 0.15) * (1 - 0.75 * depth[..., None]) * (0.75 + 0.35 * (1 - g))[..., None]
    if sum(acc) > 500: floor = floor * 0.55
    base = base * (1 - inner[..., None]) + floor * inner[..., None]
    base += rng.normal(0, 0.012, (H, W, 1)).astype(np.float32)
    return to_im(np.clip(base, 0, 1)).resize((OW, OH), Image.LANCZOS)

if __name__ == '__main__':
    out = sys.argv[1]; which = sys.argv[2:] or ['A', 'B']; os.makedirs(out, exist_ok=True)
    fn = {'A': design_A, 'B': design_B, 'C': design_C, 'D': design_D}
    for v in which:
        pages = []
        for name, acc, hot in CATS:
            im = fn[v](name, acc, hot).convert('RGB')
            fname = f'ROTM_TAG_{v}_{name.replace(" - ", "_").replace(" ", "_")}_9x1in.png'
            im.save(os.path.join(out, fname), dpi=(DPI, DPI)); pages.append(im); print('saved', fname, flush=True)
        pages[0].save(os.path.join(out, f'ROTM_TAGS_{v}_9x1in.pdf'), save_all=True, append_images=pages[1:], resolution=DPI)
        sh = Image.new('RGB', (OW + 80, 5 * OH + 6 * 40), (225, 225, 225))
        for i, im in enumerate(pages): sh.paste(im, (40, 40 + i * (OH + 40)))
        sh.resize((sh.width // 2, sh.height // 2), Image.LANCZOS).save(os.path.join(out, f'PREVIEW_{v}.png'))
