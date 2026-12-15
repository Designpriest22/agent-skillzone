#!/usr/bin/env python3
"""15 s animated version of the Red Vision lineup flyer (4:5, 1080x1350, 30 fps).
usage: lineup_anim.py <outdir>     (SPONS env picks the sponsor strip, as for lineup.py)
The last seconds hold on a frame that matches the still flyer.
"""
import sys, os, subprocess, math
D = os.path.dirname(os.path.abspath(__file__))
OUTDIR = sys.argv[1]
sys.argv = [sys.argv[0], '1080', '1350', OUTDIR]
src = open(D + '/lineup.py').read().split("\nif __name__ == '__main__':")[0]
ns = {'__file__': D + '/lineup.py', '__name__': 'lineup_anim'}
exec(compile(src, D + '/lineup.py', 'exec'), ns)
np, cv2, Image = ns['np'], ns['cv2'], ns['Image']
W2, H2 = ns['W'], ns['H']                 # supersampled canvas of the still renderer
OW, OH, FPS, DUR = 1080, 1350, 30, 15.0
S = OW / W2

# ------------------------------------------------------------------ layers (same construction as lineup_R)
yy = np.linspace(0, 1, H2)[:, None, None]
base = np.array([150, 8, 10]) * (1 - yy) + np.array([40, 0, 2]) * yy
base = np.broadcast_to(base, (H2, W2, 3)).copy()
BG = Image.fromarray(ns['grunge_bg'](np.clip(base, 0, 255).astype(np.uint8), 23)).convert('RGB').resize((OW, OH), Image.LANCZOS)
HEADI = ns['red_vision'](ns['scaled'](ns['HEAD'], w=int(W2 * 1.1)))
HEADI = HEADI.resize((int(HEADI.width * S), int(HEADI.height * S)), Image.LANCZOS)
HEAD_C = (OW / 2, OH * 0.42)
y0, y1 = ns['BILL_Y0'] + 0.02, ns['BILL_Y1']
g = np.linspace(0, 1, OH)
SHADE = (1 - 0.25 * np.clip(np.minimum((g - y0) / 0.05, (y1 - g) / 0.05), 0, 1))[:, None, None].astype(np.float32)

def small(im):
    return im.resize((max(1, int(im.width * S)), max(1, int(im.height * S))), Image.LANCZOS)

items = []   # dicts: im, cx, cy, kind, t0
def add(im, cx, cy, kind, t0):
    items.append(dict(im=small(im), cx=cx * S, cy=cy * S, kind=kind, t0=t0))

add(ns['scaled'](ns['KAL'], w=int(W2 * 0.12)), W2 / 2, H2 * 0.033, 'fade', 0.7)
add(ns['bold_text'](ns['fit']('ODUMODUBLVCK', 'anton', int(W2 * 0.92), int(H2 * 0.085), 0.01), ns['WHT'], 0.04, 0.06),
    W2 / 2, H2 * 0.122, 'slam', 1.05)

# the bill, block by block, placed exactly where fit_into() puts it in the still
px = 200
rows_all = [(label, [ns['chain'](r, px, ns['r_name'], ns['r_link']) for r in ns['even_rows'](names, nr)])
            for label, names, nr in ns['GROUPS']]
wmax = max(r.width for _, rows in rows_all for r in rows)
blocks = []
for gi, (label, rows) in enumerate(rows_all):
    blocks.append(('header', ns['r_header'](label, wmax, px)))
    blocks += [('row', r) for r in rows]
    if gi < len(rows_all) - 1:
        blocks.append(('space', Image.new('RGBA', (1, int(px * 0.35)), (0, 0, 0, 0))))
gap = int(px * 0.22)
bw = max(b.width for _, b in blocks); bh = sum(b.height for _, b in blocks) + gap * (len(blocks) - 1)
k = min(W2 * 0.88 / bw, H2 * (ns['BILL_Y1'] - ns['BILL_Y0'] - 0.02) / bh)
bcx, bcy = W2 / 2, H2 * (ns['BILL_Y0'] + ns['BILL_Y1']) / 2 + H2 * 0.005
top = bcy - bh * k / 2; yc = 0; t = 1.9
for kind, b in blocks:
    if kind != 'space':
        im = b.resize((max(1, int(b.width * k)), max(1, int(b.height * k))), Image.LANCZOS)
        add(im, bcx, top + (yc + b.height / 2) * k, 'wipe_c' if kind == 'header' else 'wipe_l', t)
        t += 0.32 if kind == 'header' else 0.24
    yc += b.height + gap

# footer: record compact_footer's put() calls
rec = []
_put = ns['put']
ns['put'] = lambda cv, im, cx, cy, anchor='c': rec.append((im, cx, cy))
ns['compact_footer'](None)
ns['put'] = _put
for i, (im, cx, cy) in enumerate(rec):
    add(im, cx, cy, 'slam' if i == 0 else 'rise', t + 0.25 + (0 if i == 0 else 0.45 + 0.16 * i))
T_SETTLED = items[-1]['t0'] + 0.6

# static print texture (matches the still's speckle + grain)
rng = np.random.default_rng(88)
SPK = cv2.resize(rng.random((OH // 2 + 1, OW // 2 + 1)).astype(np.float32), (OW, OH), interpolation=cv2.INTER_NEAREST)
SCAN = np.where((np.arange(OH) // 2 % 2 == 0), 0.9, 1.0).astype(np.float32)[:, None, None]

def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_back(x):
    x = min(max(x, 0), 1); c = 1.6; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

def with_alpha(im, a):
    if a >= 0.999: return im
    r = im.copy(); al = np.array(r.getchannel('A')).astype(np.float32) * a
    r.putalpha(Image.fromarray(al.astype(np.uint8))); return r

def tint(im, col, a):
    t_ = Image.new('RGBA', im.size, col + (0,)); al = np.array(im.getchannel('A')).astype(np.float32) * a
    t_.putalpha(Image.fromarray(al.astype(np.uint8))); return t_

def paste(fr, im, cx, cy):
    fr.alpha_composite(im, (int(round(cx - im.width / 2)), int(round(cy - im.height / 2))))

def rgb_split(fr, im, cx, cy, d, a=1.0):
    paste(fr, tint(im, (255, 20, 30), 0.8 * a), cx + d, cy)
    paste(fr, tint(im, (40, 240, 255), 0.6 * a), cx - d, cy)
    paste(fr, with_alpha(im, a), cx, cy)

def glitch_hit(t):
    """Short whole-frame glitch bursts in the hold section."""
    for t0 in (8.6, 11.9):
        if t0 <= t < t0 + 0.17: return int(4 + 6 * math.sin((t - t0) * 90) ** 2)
    return 0

def frame(t):
    # background + head: slow push-in, boot flicker
    fr = BG.copy().convert('RGBA')
    z = 1.12 - 0.12 * ease_out(t / 3.0) + 0.03 * max(0, (t - 3) / 12)
    hd = HEADI.resize((int(HEADI.width * z), int(HEADI.height * z)), Image.BILINEAR)
    ha = min(1, t / 1.2) * (0.55 + 0.45 * (math.sin(t * 47) > -0.3) if t < 1.4 else 1)
    paste(fr, with_alpha(hd, ha), *HEAD_C)
    arr = np.array(fr).astype(np.float32); arr[..., :3] *= SHADE
    fr = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    for it in items:
        p = (t - it['t0'])
        if p <= 0: continue
        im, cx, cy = it['im'], it['cx'], it['cy']
        if it['kind'] == 'fade':
            paste(fr, with_alpha(im, ease_out(p / 0.5)), cx, cy)
        elif it['kind'] == 'slam':
            q = p / 0.45; sc = 1 + 0.35 * (1 - ease_back(q))
            im2 = im if sc == 1 else im.resize((int(im.width * sc), int(im.height * sc)), Image.BILINEAR)
            d = int(14 * max(0, 1 - q * 1.5))
            rgb_split(fr, im2, cx, cy, d, min(1, q * 3))
        elif it['kind'] in ('wipe_l', 'wipe_c'):
            q = ease_out(p / 0.38)
            if q < 1:
                w = max(1, int(im.width * q))
                x0 = 0 if it['kind'] == 'wipe_l' else (im.width - w) // 2
                part = im.crop((x0, 0, x0 + w, im.height))
                ox = cx - im.width / 2 + x0 + w / 2
                jit = int(6 * (1 - q) * math.sin(p * 120))
                rgb_split(fr, part, ox + jit, cy, int(8 * (1 - q)))
                # scanning red cursor at the wipe edge
                ex = cx - im.width / 2 + x0 + (w if it['kind'] == 'wipe_l' else 0)
                bar = Image.new('RGBA', (3, int(im.height * 1.2)), (255, 50, 50, 230))
                paste(fr, bar, ex, cy)
                if it['kind'] == 'wipe_c': paste(fr, bar, cx + w / 2, cy)
            else:
                paste(fr, im, cx, cy)
        elif it['kind'] == 'rise':
            q = ease_out(p / 0.5)
            paste(fr, with_alpha(im, q), cx, cy + (1 - q) * 24)
    arr = np.array(fr.convert('RGB')).astype(np.float32)
    # red scan sweep: boot pass, then two passes in the hold
    for s0, s1 in ((0.2, 1.7), (7.4, 8.6), (12.6, 13.8)):
        if s0 <= t < s1:
            ys = (t - s0) / (s1 - s0) * OH * 1.1
            band = np.exp(-((np.arange(OH) - ys) / 14.0) ** 2)[:, None] * 0.9
            trail = np.clip(1 - (ys - np.arange(OH)) / 140.0, 0, 1)[:, None] * (np.arange(OH) < ys)[:, None] * 0.18
            arr[..., 0] += (band + trail) * 255; arr[..., 1] += band * 60; arr[..., 2] += band * 50
    d = glitch_hit(t)
    if d:
        arr[:, :, 0] = np.roll(arr[:, :, 0], d, 1); arr[:, :, 2] = np.roll(arr[:, :, 2], -d, 1)
        sl = np.random.default_rng(int(t * 100)).integers(0, OH - 60)
        arr[sl:sl + 50] = np.roll(arr[sl:sl + 50], d * 3, 1)
    arr[SPK < 0.035] *= 0.6
    arr[SPK > 0.98] = arr[SPK > 0.98] * 0.7 + 255 * 0.3
    arr *= SCAN
    arr += np.random.default_rng(int(t * FPS)).normal(0, 4, (OH // 2, OW // 2, 1)).repeat(2, 0).repeat(2, 1)[:OH, :OW]
    if t < 0.5: arr *= t / 0.5
    return np.clip(arr, 0, 255).astype(np.uint8)

if __name__ == '__main__':
    os.makedirs(OUTDIR, exist_ok=True)
    out = f'{OUTDIR}/ROTM_LINEUP_ANIM_4x5_1080x1350.mp4'
    if os.environ.get('PREVIEW'):
        for tt in [float(x) for x in os.environ['PREVIEW'].split(',')]:
            Image.fromarray(frame(tt)).save(f'{OUTDIR}/frame_{tt:05.2f}.jpg', quality=85)
        print('settled at', round(T_SETTLED, 2)); sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}',
                          '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16',
                          '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        p.stdin.write(frame(i / FPS).tobytes())
    p.stdin.close(); p.wait()
    print('saved', out, 'settled at', round(T_SETTLED, 2))
