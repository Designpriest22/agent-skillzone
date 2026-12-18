#!/usr/bin/env python3
"""Animated screen assets composited over the 3D machine renders (1920x1080 @24fps). No text except talent names and the title.
usage: WK=<banner workdir> CUT_DIR=<cutouts> FEED=<crowd still> python3 comp_screens.py <screens_3d dir> <outdir> <job> [job...]
jobs: T1 T2 T3 T4 (talent names; KEY=..., NAME=... env override), I1 I2 I3 I4 I5
"""
import sys, os, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from screenkit import *

S3D, OUT = sys.argv[1], sys.argv[2]; JOBS = sys.argv[3:]
os.makedirs(OUT, exist_ok=True)
FPS = 24
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

def clip(name):
    """All frames of a graded 3D render as float RGB [0,1]."""
    cap = cv2.VideoCapture(f'{S3D}/ROTM_SCREEN_3D_{name}_10s_LOOP_1920x1080.mp4'); fr = []
    while True:
        ok, f = cap.read()
        if not ok: break
        fr.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    return Clip(fr)

class Clip(list):
    def __getitem__(self, i): return list.__getitem__(self, i).astype(np.float32) / 255

def rgba_f(im):
    a = np.array(im.convert('RGBA')).astype(np.float32) / 255; return a

def place(layer_rgba, cx, cy, s=1.0, rot=0.0):
    """Affine-place an RGBA float image onto a transparent 1920x1080 float canvas."""
    h, w = layer_rgba.shape[:2]
    M = cv2.getRotationMatrix2D((w / 2, h / 2), rot, s); M[0, 2] += cx - w / 2; M[1, 2] += cy - h / 2
    return cv2.warpAffine(layer_rgba, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))

def over(img, lay, op=1.0):
    a = lay[..., 3:] * op; return img * (1 - a) + lay[..., :3] * a

def rgb_split(a, d):
    d = int(d)
    if d < 1: return a
    o = a.copy(); o[..., 0] = np.roll(a[..., 0], d, 1); o[..., 2] = np.roll(a[..., 2], -d, 1); return o

def slices(a, amp, seed, n=16):
    if amp < 1: return a
    r = np.random.default_rng(seed); o = a.copy()
    for _ in range(n):
        y = int(r.integers(0, H - 10)); h = int(r.integers(8, 70)); o[y:y + h] = np.roll(a[y:y + h], int(r.uniform(-amp, amp)), 1)
    return o

def shake(a, amp, f):
    if amp < 0.5: return a
    r = np.random.default_rng(f); M = np.float32([[1, 0, r.uniform(-amp, amp)], [0, 1, r.uniform(-amp, amp)]])
    return cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT)

ease = lambda t: t * t * (3 - 2 * t)
eout = lambda t: 1 - (1 - t) ** 3
cl = lambda v: min(1.0, max(0.0, v))
RED_ = np.array([1, 0.08, 0.06], np.float32)

def writer(name):
    path = f'{OUT}/{name}_1920x1080.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', path], stdin=subprocess.PIPE)
    return p, path

LOOPN = 240
def looped(n, fn, bg, out=14):
    def g(f):
        img = fn(f); k = cl((f - (n - out)) / out)
        if k <= 0: return img
        b = bg(f); m = img * (1 - k) + b * k
        return rgb_split(slices(m, 90 * math.sin(k * math.pi), f), 16 * math.sin(k * math.pi))
    return n, g

def run(name, n, fn):
    p, path = writer(name); mid = None
    for f in range(n):
        img = np.clip(fn(f), 0, 1); b = (img * 255).astype(np.uint8); p.stdin.write(b.tobytes())
        if f == int(n * 0.62): Image.fromarray(b).save(path.replace('.mp4', '_still.png'))
    p.stdin.close(); p.wait(); print('saved', path, flush=True)

def talent_layer(key, h):
    p = cut(key); p = bottom_fade(scaled(p, h=int(h)), 0.12); return p

def bold_name(name, maxw, maxh, style='chrome'):
    m = fit(name, 'anton', int(maxw), int(maxh), 0.02)
    return chrome(m, glow_r=0.06) if style == 'chrome' else solid(m, WHT)

def loop_bg(fr, f, hold=None, dark=0.55):
    i = f % len(fr) if hold is None else hold
    return fr[i] * dark

# ================================================================== TALENT SCREENS (talent full screen, bold name)
def T1(key, name, bgclip='E1_TRANSFORMATION_WALL'):
    """CHROME SLAM: talent fills the right of the screen (full height), giant chrome name slams in on the left."""
    fr = clip(bgclip); n = LOOPN
    p = rgba_f(talent_layer(key, H * 1.18)); nm = rgba_f(bold_name(name, W * 0.5, H * 0.34))
    hl = rgba_f(halo(talent_layer(key, H * 1.18), op=0.55))
    slash = np.zeros((H, W, 4), np.float32); pts = np.array([[0, H * 0.70], [W * 0.62, H * 0.30], [W * 0.66, H * 0.42], [0, H * 0.86]], np.int32)
    cv2.fillPoly(slash, [pts], (1, 0.02, 0.03, 0.92))
    def fn(f):
        img = loop_bg(fr, f, hold=min(85, 55 + f // 6), dark=0.45)
        sp = eout(cl(f / 10)); m = slash.copy(); m[..., 3] *= (xx < W * 0.7 * sp + 1)
        img = over(img, m)
        ps = 1.06 - 0.06 * eout(cl(f / 14)) + 0.02 * math.sin(f / n * math.pi); px = W * 0.70 + (1 - eout(cl(f / 12))) * W * 0.25
        img = over(img, place(hl, px, H - p.shape[0] * ps / 2 + H * 0.08, ps), 0.9)
        img = over(img, place(p, px, H - p.shape[0] * ps / 2 + H * 0.08, ps))
        ns = 1.0 + 0.6 * (1 - eout(cl((f - 8) / 6))); na = cl((f - 8) / 3)
        img = over(img, place(nm, W * 0.3, H * 0.5, ns), na)
        hit = math.exp(-((f - 14) / 1.6) ** 2); img = shake(img + hit * 0.35, 14 * hit, f)
        if f < 8: img = rgb_split(slices(img, 60, f), 10)
        return img
    return looped(n, fn, lambda f: loop_bg(fr, f, hold=55, dark=0.45))

def T2(key, name, bgclip='E2_THE_EYE'):
    """FULL BLEED: the talent fills the screen top to bottom over a giant blurred red echo of themselves, name across the bottom."""
    fr = clip(bgclip); n = LOOPN
    src = cut(key); bb = src.getbbox(); src = src.crop(bb)
    big = scaled(src, h=int(H * 1.16)); p = rgba_f(big)
    echo = rgba_f(cover(src.convert('RGBA'), W, H, 0.5, 0.3))
    echo[..., :3] = cv2.GaussianBlur(echo[..., :3], (0, 0), 18) * np.array([1.0, 0.25, 0.22]); echo[..., 3] = cv2.GaussianBlur(echo[..., 3], (0, 0), 18) * 0.75
    nm = rgba_f(bold_name(name, W * 0.86, H * 0.3))
    ol = rgba_f(outline_text(fit(name, 'anton', int(W * 0.86), int(H * 0.3), 0.02), WHT, 4))
    def fn(f):
        img = loop_bg(fr, f, dark=0.45)
        img = over(img, place(echo, W / 2, H / 2, 1.08 + 0.001 * f), cl(f / 8))
        z = 1.06 - 0.06 * eout(cl(f / 24)) + 0.025 * math.sin(f / n * math.pi)
        img = over(img, place(p, W / 2, H * 0.02 + p.shape[0] * z / 2 + (1 - eout(cl(f / 12))) * H * 0.3, z))
        g = np.clip((yy - H * 0.55) / (H * 0.45), 0, 1)[..., None] ** 1.4; img = img * (1 - 0.85 * g) + g * 0.85 * np.array([0.08, 0, 0])
        k = eout(cl((f - 10) / 8)); y = H * 0.82 + (1 - k) * H * 0.3
        img = over(img, place(nm, W / 2, y, 1.0), cl((f - 10) / 3)); img = over(img, place(ol, W / 2, y - 6, 1.02), cl((f - 12) / 3) * 0.6)
        hit = math.exp(-((f - 18) / 1.6) ** 2); img = shake(img + hit * 0.3, 12 * hit, f)
        if f < 10: img = rgb_split(slices(img, 80 * (1 - f / 10), f), 14 * (1 - f / 10)) * (0.3 + 0.07 * f)
        return img
    return looped(n, fn, lambda f: loop_bg(fr, f, dark=0.45) * 0.3)

def T3(key, name, bgclip='E5_GEAR_WALL'):
    """ECHO STACK: the name runs in outline bands behind, solid in the centre; talent full height in front."""
    fr = clip(bgclip); n = LOOPN
    unit = tmask(name + '   ', 'anton', int(H / 5 * 0.85)); rows = 5
    line = Image.new('L', (W * 3 + unit.width * 2, unit.height), 0)
    for k in range(line.width // unit.width + 1): line.paste(unit, (k * unit.width, 0))
    olin = rgba_f(outline_text(line, (255, 110, 110), 3))
    cen = rgba_f(solid(fit(name, 'anton', int(W * 0.84), int(H * 0.32), 0.02), WHT))
    cen_ol = rgba_f(outline_text(fit(name, 'anton', int(W * 0.84), int(H * 0.32), 0.02), WHT, 4))
    p = rgba_f(talent_layer(key, H * 1.08))
    def fn(f):
        img = loop_bg(fr, f, dark=0.35)
        img = img * 0.55 + np.array([0.25, 0.0, 0.02]) * 0.45
        for i in range(rows):
            if i == rows // 2: continue
            y = H * (i + 0.5) / rows; dirn = 1 if i % 2 else -1
            off = (f * 9 * dirn + i * 300) % unit.width
            band = olin[:, int(off):int(off) + W]
            lay = np.zeros((H, W, 4), np.float32); y0 = int(y - band.shape[0] / 2)
            ys, ye = max(0, y0), min(H, y0 + band.shape[0]); lay[ys:ye] = band[ys - y0:ye - y0]
            img = over(img, lay, 0.85 - abs(i - 2) * 0.2)
        k = eout(cl((f - 4) / 8))
        img = over(img, place(cen, W / 2, H * 0.5, 1.25 - 0.25 * k), cl((f - 4) / 3))
        ps = 1.0 + 0.02 * math.sin(f / n * math.pi); img = over(img, place(p, W / 2, H - p.shape[0] * ps / 2 + H * 0.03 + (1 - eout(cl(f / 10))) * H * 0.4, ps))
        img = over(img, place(cen_ol, W / 2, H * 0.5, 1.25 - 0.25 * k), cl((f - 4) / 3))
        hit = math.exp(-((f - 12) / 1.6) ** 2); img = shake(img + hit * 0.3, 12 * hit, f)
        return img
    return looped(n, fn, lambda f: loop_bg(fr, f, dark=0.35) * 0.55 + np.array([0.25, 0.0, 0.02]) * 0.45)

def T4(key, name, bgclip='E6_BLAST_DOORS'):
    """SPLIT: talent huge on the left half under a red diagonal, the name stacked big on the right."""
    fr = clip(bgclip); n = LOOPN
    words = name.split(); maxh = H * (0.62 / max(1, len(words)))
    hh = min(maxh, min(fit(w_, 'anton', int(W * 0.42), int(maxh), 0.02).height for w_ in words)); ms = [rgba_f(bold_name(w_, W * 0.42, hh)) for w_ in words]
    p = rgba_f(talent_layer(key, H * 1.2)); hl = rgba_f(halo(talent_layer(key, H * 1.2), op=0.5))
    base = fr[12] * 0.6   # sealed blast doors (no artwork or title behind the name)
    def doors_bg(f):
        z = 1.0 + 0.035 * math.sin(f / n * math.pi); M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        return cv2.warpAffine(base, M, (W, H), borderMode=cv2.BORDER_REFLECT)
    panel = np.zeros((H, W, 4), np.float32); cv2.fillPoly(panel, [np.array([[W * 0.5, 0], [W, 0], [W, H], [W * 0.38, H]], np.int32)], (0.06, 0.0, 0.01, 0.82))
    edge = np.zeros((H, W, 4), np.float32); cv2.line(edge, (int(W * 0.5), 0), (int(W * 0.38), H), (1, 0.05, 0.04, 1), 10, cv2.LINE_AA)
    edge = cv2.GaussianBlur(edge, (0, 0), 2)
    def fn(f):
        img = doors_bg(f)
        k = eout(cl(f / 10)); pan = place(panel, W / 2 + (1 - k) * W * 0.6, H / 2); img = over(img, pan)
        img = over(img, place(edge, W / 2 + (1 - k) * W * 0.6, H / 2))
        ps = 1.04 - 0.04 * eout(cl(f / 14)); px = W * 0.27 - (1 - eout(cl(f / 12))) * W * 0.2
        img = over(img, place(hl, px, H - p.shape[0] * ps / 2 + H * 0.1, ps), 0.8)
        img = over(img, place(p, px, H - p.shape[0] * ps / 2 + H * 0.1, ps))
        tot = sum(m.shape[0] for m in ms) * 0.8; y = H / 2 - tot / 2
        for i, m in enumerate(ms):
            kk = eout(cl((f - 10 - i * 4) / 7))
            img = over(img, place(m, W * 0.73 + (1 - kk) * W * 0.3, y + m.shape[0] * 0.46, 1.0), cl((f - 10 - i * 4) / 3))
            y += m.shape[0] * 0.8
        hit = math.exp(-((f - 17) / 1.6) ** 2); img = shake(img + hit * 0.3, 12 * hit, f)
        return img
    return looped(n, fn, doors_bg)

# ================================================================== INTERACTIVE (text-free)
def I1():
    """CROWD CAM: live-feed frame. Machine corner housings, scanning band, target locks, title tag."""
    feed = cover(Image.open(os.environ['FEED']).convert('RGB')); fd = np.array(feed).astype(np.float32) / 255
    fd = fd * 0.8 + fd.mean(2, keepdims=True) * np.array([0.35, 0.05, 0.05]) * 0.5
    t = rgba_f(scaled(TITLE, w=int(W * 0.26)))
    br = np.zeros((H, W, 4), np.float32)
    for (x, y, sx, sy) in [(40, 40, 1, 1), (W - 40, 40, -1, 1), (40, H - 40, 1, -1), (W - 40, H - 40, -1, -1)]:
        pts = np.array([[x, y + sy * 220], [x, y], [x + sx * 320, y], [x + sx * 290, y + sy * 26], [x + sx * 26, y + sy * 26], [x + sx * 26, y + sy * 190]], np.int32)
        cv2.fillPoly(br, [pts], (0.75, 0.75, 0.78, 1)); cv2.polylines(br, [pts], True, (1, 0.05, 0.04, 1), 3, cv2.LINE_AA)
        cv2.circle(br, (int(x + sx * 60), int(y + sy * 60)), 10, (1, 0.05, 0.04, 1), -1, cv2.LINE_AA)
    n = LOOPN
    def fn(f):
        img = fd.copy() * (0.97 + 0.03 * math.sin(f * 2 * math.pi * 34 / n)); fm = f % 120
        ys = fm / 120 * (H + 200) - 100
        band = np.exp(-((yy - ys) / 4) ** 2) + 0.25 * np.exp(-((yy - ys) / 70) ** 2)
        img = img + band[..., None] * RED_ * 0.9
        for i, (x, y, s) in enumerate([(0.32, 0.45, 150), (0.62, 0.5, 120), (0.8, 0.38, 90)]):
            lk = cl((fm - 12 - i * 10) / 6) * (1 - cl((fm - 104 + i * 2) / 8)); ss = s * (1.8 - 0.8 * eout(lk))
            lay = np.zeros((H, W, 4), np.float32); X, Y = W * x, H * y
            for (sx, sy) in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
                c = (int(X - sx * ss), int(Y - sy * ss)); L = int(ss * 0.35)
                cv2.line(lay, c, (c[0] + sx * L, c[1]), (1, 0.05, 0.04, 1), 4, cv2.LINE_AA); cv2.line(lay, c, (c[0], c[1] + sy * L), (1, 0.05, 0.04, 1), 4, cv2.LINE_AA)
            img = over(img, lay, lk)
        img = over(img, br); img = over(img, place(t, W - 70 - t.shape[1] / 2, H - 92))
        return img * (0.94 + 0.06 * (np.arange(H) % 3 != 0))[:, None, None]
    return n, fn

def I2():
    """NOISE METER: segmented power ring around the reactor; the level is driven live by crowd volume (simulated here)."""
    fr = clip('E3_REACTOR'); n = LOOPN; cx, cy = W / 2, H * 0.46; R = H * 0.43; N = 56
    def fn(f):
        img = loop_bg(fr, f, dark=0.75)
        base = 0.25 + 0.75 * (f / 190) ** 1.3 if f < 190 else 1 - 0.75 * ease(cl((f - 190) / 46))
        lvl = cl(base + 0.07 * math.sin(f * 2 * math.pi * 32 / n) + 0.05 * math.sin(f * 2 * math.pi * 92 / n))
        lay = np.zeros((H, W, 4), np.float32)
        for k in range(N):
            a0 = 135 + k * 270 / N; on = k / N < lvl
            col = (1, 0.05, 0.04, 1) if on else (0.25, 0.04, 0.04, 0.9)
            if on and k / N > 0.75: col = (1, 0.55, 0.3, 1)
            cv2.ellipse(lay, (int(cx), int(cy)), (int(R), int(R)), 0, a0, a0 + 270 / N * 0.66, col, 34, cv2.LINE_AA)
        g = cv2.GaussianBlur(lay, (0, 0), 14); img = over(img, g, 0.8); img = over(img, lay)
        if lvl > 0.97: img = shake(img + 0.25, 10, f)
        return img
    return n, fn

def I3():
    """COUNTDOWN: chrome numerals 10-1 slam in over the sealed eye, then the iris opens (12 s loop)."""
    fr = clip('E2_THE_EYE'); n = 12 * FPS
    nums = [rgba_f(chrome(fit(str(d), 'anton', int(W * (0.5 if d == 10 else 0.3)), int(H * 0.62)), glow_r=0.1)) for d in range(10, 0, -1)]
    def fn(f):
        sec = f // FPS; lf = f % FPS
        if sec < 10:
            img = fr[25] * 0.6
            k = eout(cl(lf / 5)); img = over(img, place(nums[sec], W / 2, H * 0.47, 1.5 - 0.5 * k), cl(lf / 2))
            hit = math.exp(-((lf - 5) / 1.4) ** 2); img = shake(img + hit * 0.25, 10 * hit, f)
            if lf > 20: img = rgb_split(slices(img, 50, f), 8)
        else:
            img = fr[min(len(fr) - 1, 35 + (f - 240) * 2)]
            img = img * (1 - cl((f - 276) / 12)) + fr[25] * 0.6 * cl((f - 276) / 12)
        return img
    return n, fn

def phone_back(w=300, h=600):
    """Back of a handset: rounded chrome-rimmed body, gunmetal glass, triple camera island with the torch."""
    S = 3; im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w * S - 1, h * S - 1), radius=52 * S, fill=(205, 205, 212, 255))
    d.rounded_rectangle((7 * S, 7 * S, w * S - 7 * S, h * S - 7 * S), radius=46 * S, fill=(22, 22, 26, 255))
    g = np.array(im).astype(np.float32); hh, ww = g.shape[:2]
    sheen = np.clip(1 - np.abs((np.arange(ww)[None, :] - np.arange(hh)[:, None] * 0.35) - ww * 0.55) / (ww * 0.18), 0, 1) * 38
    m = g[..., 3] > 0; g[..., :3] += (sheen[..., None] * m[..., None]); im = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((22 * S, 22 * S, 150 * S, 160 * S), radius=30 * S, fill=(40, 40, 46, 255), outline=(150, 150, 160, 255), width=2 * S)
    for (cx, cy) in ((58, 60), (58, 124), (116, 92)):
        d.ellipse(((cx - 26) * S, (cy - 26) * S, (cx + 26) * S, (cy + 26) * S), fill=(12, 12, 14, 255), outline=(170, 170, 180, 255), width=3 * S)
        d.ellipse(((cx - 12) * S, (cy - 12) * S, (cx + 12) * S, (cy + 12) * S), fill=(30, 10, 14, 255))
    d.ellipse((126 * S, 36 * S, 142 * S, 52 * S), fill=(255, 250, 235, 255))   # torch
    return im.resize((w, h), Image.LANCZOS)

def I4():
    """LIGHTS UP: phone-torch cue without words. A chrome handset lifts, its torch fires and the crowd lights up."""
    fr = clip('E4_HYDRAULIC_TUNNEL'); n = LOOPN; r = np.random.default_rng(5)
    dots = [(r.uniform(0, W), r.uniform(H * 0.58, H), r.uniform(0, 1)) for _ in range(1100)]
    ph = rgba_f(phone_back())
    def fn(f):
        img = loop_bg(fr, f, dark=0.3)
        out = 1 - ease(cl((f - 200) / 32))
        up = eout(cl(f / 18)) * out; cx, cy = W / 2, H * 0.48 + (1 - up) * H * 0.6
        on = cl((f - 22) / 4) * cl((196 - f) / 6); pulse = 0.75 + 0.25 * math.sin(f * 2 * math.pi * 19 / n)
        beam = np.zeros((H, W), np.float32)
        tx, ty = cx - 16, cy - 256
        cv2.fillPoly(beam, [np.array([[tx - 20, ty], [tx + 20, ty], [tx + 520, -60], [tx - 520, -60]], np.int32)], 1.0)
        beam = cv2.GaussianBlur(beam, (0, 0), 40) * 0.55 * on * pulse
        img = img + beam[..., None] * np.array([1, 0.92, 0.88])
        lay = np.zeros((H, W), np.float32)
        for (x, y, th) in dots:
            if th < cl((f - 30) / 70) * out:
                s = 1 + (y - H * 0.58) / (H * 0.42) * 5; cv2.circle(lay, (int(x), int(y)), int(s), 0.6 + 0.4 * math.sin(f * 0.3 + x), -1, cv2.LINE_AA)
        img = img + (np.clip(lay + cv2.GaussianBlur(lay, (0, 0), 6) * 2, 0, 1))[..., None] * np.array([1, 0.93, 0.88])
        img = over(img, place(ph, cx, cy))
        img = img + np.exp(-(((xx - tx) ** 2 + (yy - ty) ** 2) / (2 * 26 ** 2)))[..., None] * on * 1.3
        return img
    return n, fn

def I5(key='RUGER', name='RUGER'):
    """WALK-ON STINGER: the armour wall slams shut over the screen, locks, then splits open on the talent."""
    fr = clip('E1_TRANSFORMATION_WALL'); n0, tf = T1(key, name)
    seq = list(range(175, 240)) + list(range(0, 20))     # wall closing, locked
    n = len(seq) + n0
    def fn(f):
        if f < len(seq):
            img = fr[seq[f]]
            if seq[f] in (220, 221, 222, 223, 224): img = shake(img + 0.2, 16, f)
            return img
        return tf(f - len(seq))
    return n, fn

TAL = {'T1': ('RUGER', 'RUGER'), 'T2': ('JUNO', 'JUNO'), 'T3': ('SHAGBA', 'SHAGBA'), 'T4': ('DJ_MACQUEEN', 'DJ MACQUEEN')}
NM = {'T1': 'CHROME_SLAM', 'T2': 'FULL_BLEED', 'T3': 'ECHO_STACK', 'T4': 'SPLIT',
      'I1': 'CROWD_CAM', 'I2': 'NOISE_METER', 'I3': 'COUNTDOWN', 'I4': 'LIGHTS_UP', 'I5': 'WALK_ON_STINGER'}
for j in JOBS:
    if j.startswith('T'):
        k, nme = TAL[j]; k = os.environ.get('KEY', k); nme = os.environ.get('NAME', nme)
        n, fn = globals()[j](k, nme); run(f'ROTM_SCREEN_TALENT_{j}_{NM[j]}_{nme.replace(" ", "-")}', n, fn)
    else:
        n, fn = globals()[j](); run(f'ROTM_SCREEN_INTERACTIVE_{j}_{NM[j]}', n, fn)
