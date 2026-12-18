"""30 s talent roll: every talent morphs into the next, machine style, with the name switching alongside.

Usage: SPONS=spons_nospade.png CUT_RAW=1 TALENT_DIR=<photos> CUT_DIR=<cutouts> \
       python3 talent_morph.py 1080 1350 <outdir> [seconds]
Layers are built once with talent.py's style_AI layout (2x) and animated at 1x.
"""
import os, sys, math, subprocess
D = os.path.dirname(os.path.abspath(__file__))
src = open(D + '/talent.py').read().split("if __name__ == '__main__':")[0]
exec(compile(src, D + '/talent.py', 'exec'))

DUR = float(sys.argv[4]) if len(sys.argv) > 4 else 30.0
FPS = 30; NF = int(round(DUR * FPS))
FW, FH = SW, SH
ORDER = ['RUGER', '6UFF', 'EESKAY', 'OctobersRich', 'Psycho_YP', 'REEPLAY', 'Suono_Sai', 'Straffitti', 'Fatboy_E', 'SMADA', 'Star_lhinz',
         'Dr_kells', 'JESUS_BOYS', 'TOBII_WTW', 'RHIA_BELLO', 'Monstarrboi', 'Qiqii', 'Kaartoon_k', 'JUNO', 'XL', 'FAZI', 'CHIPIOTHESPIRIT',
         'HUNCHOBABZ', 'SMILEY_SKINNY', 'NAPOLEON_TBFI', 'VICE_VERSA', 'SHAGBA',
         'DJ_MONO_P', 'Richmond_DJ', 'DJ_ROOMIE', 'PIIZII', 'DAVIDSON', 'KINGEORGE', 'DJ_MARSHALL_TPE', 'ZINO', 'DJ_MACQUEEN', 'FLOWKEY',
         'SOUND', 'GOODY', 'OBEY_THE_HYPEMAN', 'MOB', 'UNCLE_WALES', 'SWAGGER_P', 'Lamba']
ORDER = os.environ.get('ORDER', ','.join(ORDER)).split(',')

def to1x(im):
    return np.array(im.convert('RGBA').resize((FW, FH), Image.LANCZOS)).astype(np.float32) / 255

def clear():
    return Image.new('RGBA', (W, H), (0, 0, 0, 0))

# ---- static layers ---------------------------------------------------------
BG = to1x(machine_bg(91))[..., :3]
ft = clear(); footer(ft); FOOT = to1x(ft)

_pn = poster_name
NAMEBOX = (int(W * 0.88), int(H * 0.115))
def name_layer(text):
    cv = clear(); put(cv, _pn(text, *NAMEBOX), W / 2, H * 0.183); return to1x(cv)

def person_layer(key):
    g = globals()
    keep = (g['machine_bg'], g['footer'], g['poster_name'])
    g['machine_bg'] = lambda s=0: clear()
    g['footer'] = lambda cv, dark=False: None
    g['poster_name'] = lambda t, mw, mh: Image.new('RGBA', _pn(t, mw, mh).size, (0, 0, 0, 0))
    try:
        cv = style_AI(key)
    finally:
        g['machine_bg'], g['footer'], g['poster_name'] = keep
    return to1x(cv)

print('building layers'); sys.stdout.flush()
P = [person_layer(k) for k in ORDER]
N = [name_layer(NAMES[k]) for k in ORDER]
EDGE = []
for p in P:
    a8 = (p[..., 3] * 255).astype(np.uint8)
    g8 = (cv2.cvtColor((p[..., :3] * 255).astype(np.uint8), cv2.COLOR_RGB2GRAY) * (a8 > 60)).astype(np.uint8)
    e = cv2.Canny(g8, 60, 140).astype(np.float32) / 255
    EDGE.append(cv2.GaussianBlur(cv2.dilate(e, np.ones((2, 2), np.uint8)), (0, 0), 0.7))
GLYPHS = 'ABCDEFGHKMNORSTUVWXYZ0123456789#/<>'
_scr = {}
def scramble(i, step):
    k = (i, step)
    if k not in _scr:
        r = np.random.default_rng(i * 97 + step)
        t = ''.join(c if c in ' .' else GLYPHS[r.integers(len(GLYPHS))] for c in NAMES[ORDER[i]])
        _scr[k] = name_layer(t)
    return _scr[k]

# ---- helpers ---------------------------------------------------------------
yy, xx = np.mgrid[0:FH, 0:FW].astype(np.float32)
RNG = np.random.default_rng(7)
def noise_field(seed, sc):
    r = np.random.default_rng(seed)
    n = r.standard_normal((FH // sc + 2, FW // sc + 2)).astype(np.float32)
    return cv2.resize(n, (FW, FH), interpolation=cv2.INTER_CUBIC)
NX = [noise_field(s, 90) for s in range(6)]; NY = [noise_field(s + 50, 90) for s in range(6)]

def over(base, lay):
    a = lay[..., 3:4]; return base * (1 - a) + lay[..., :3] * a

def zoom(lay, s, cy=0.45):
    if abs(s - 1) < 1e-4: return lay
    M = np.float32([[s, 0, FW / 2 * (1 - s)], [0, s, FH * cy * (1 - s)]])
    return cv2.warpAffine(lay, M, (FW, FH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def warp(lay, amt, k):
    if amt < 0.5: return lay
    mx = xx + NX[k % 6] * amt; my = yy + NY[k % 6] * amt * 0.6
    return cv2.remap(lay, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

def slices(img, amt, seed):
    """Horizontal glitch slices: bands shifted sideways."""
    if amt < 0.5: return img
    r = np.random.default_rng(seed); out = img.copy()
    for _ in range(9):
        y0 = int(r.uniform(0, FH)); h = int(r.uniform(6, 60)); dx = int(r.normal(0, 1) * amt)
        out[y0:y0 + h] = np.roll(img[y0:y0 + h], dx, axis=1)
    return out

def mosaic(lay, b):
    s = cv2.resize(lay, (FW // b, FH // b), interpolation=cv2.INTER_AREA)
    return cv2.resize(s, (FW, FH), interpolation=cv2.INTER_NEAREST)

def rgb_split(img, d):
    d = int(d)
    if d < 1: return img
    o = img.copy(); o[..., 0] = np.roll(img[..., 0], d, axis=1); o[..., 2] = np.roll(img[..., 2], -d, axis=1); return o

ease = lambda t: t * t * (3 - 2 * t)
SLOT = DUR / len(ORDER); TM = min(0.34, SLOT * 0.4)   # morph length
Y0, Y1 = 0.11 * FH, 0.78 * FH                          # scan travels over the talent area
RED_ = np.array([1.0, 0.12, 0.12], np.float32)

def frame(f):
    t = f / FPS
    i = min(len(ORDER) - 1, int(t / SLOT)); tl = t - i * SLOT
    # background: slow push and breathing core glow
    bg = zoom(np.dstack([BG, np.ones((FH, FW, 1), np.float32)]), 1 + 0.035 * t / DUR, 0.45)[..., :3]
    pulse = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.6)
    g = np.exp(-(((xx - FW / 2) / (FW * 0.42)) ** 2 + ((yy - FH * 0.42) / (FH * 0.3)) ** 2))
    img = bg + (g * (0.05 + 0.05 * pulse))[..., None] * RED_
    # which state: hold on i, or morph i -> i+1 in the last TM of the slot; the first talent boots in from nothing
    if i == 0 and tl < TM:
        a_i, b_i, p = None, 0, tl / TM
    elif tl > SLOT - TM and i < len(ORDER) - 1:
        a_i, b_i, p = i, i + 1, (tl - (SLOT - TM)) / TM
    else:
        a_i, b_i, p = None, i, None
    hold_s = lambda k, tt: 1 + 0.03 * min(1, tt / SLOT)
    if p is None:
        lay = zoom(P[b_i], hold_s(b_i, tl), 0.45)
        img = over(img, lay); img = over(img, N[b_i])
        # occasional micro-glitch flicker during the hold
        if int(t * FPS) % 23 == 0: img = slices(img, 14, f)
    else:
        e = ease(p); s = math.sin(math.pi * p)
        ys = Y0 + (Y1 - Y0) * e
        band = 0.07 * FH
        mB = np.clip((ys - yy) / band + 0.5, 0, 1)[..., None]        # above the scan front: new talent
        A = warp(zoom(P[a_i], hold_s(a_i, SLOT), 0.45), 26 * s, f) if a_i is not None else np.zeros((FH, FW, 4), np.float32)
        B = warp(P[b_i], 26 * s, f + 3)
        lay = A * (1 - mB) + B * mB
        inband = np.exp(-((yy - ys) / (band * 0.6)) ** 2)[..., None]
        blk = mosaic(lay, 18)
        lay = lay * (1 - inband * 0.85) + blk * inband * 0.85
        img = over(img, lay)
        # wireframe reconstruction: edges of both talents glow in the band
        ed = (EDGE[b_i] + (EDGE[a_i] if a_i is not None else 0)) * np.exp(-((yy - ys) / (band * 1.6)) ** 2)
        img = img + ed[..., None] * RED_ * 1.4
        # scan line
        sl = np.exp(-((yy - ys) / 3.0) ** 2) + 0.35 * np.exp(-((yy - ys) / 22.0) ** 2)
        img = img + sl[..., None] * np.array([1.0, 0.25, 0.22], np.float32) * (0.9 * (1 - abs(2 * p - 1)) + 0.25)
        # name: old one glitches out, new one decodes in
        if p < 0.5 and a_i is not None:
            nl = N[a_i].copy(); nl[..., 3] *= 1 - p * 1.6
        elif p < 0.82:
            nl = scramble(b_i, int(p * 12))
        else:
            nl = N[b_i]
        img = over(img, nl)
        img = slices(img, 48 * s, f)
        img = rgb_split(img, 9 * s)
        if 0.45 < p < 0.6: img = img * 1.18
    img = over(img, FOOT)
    # fine scanlines + grain to sit in the machine look
    img = img * (0.965 + 0.035 * (np.arange(FH) % 3 == 0)[:, None, None])
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)

out = f'{OUT}/ROTM_TALENT_MORPH_{int(DUR)}s_4x5_{FW}x{FH}.mp4'
cmd = ['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{FW}x{FH}', '-r', str(FPS), '-i', '-']
song = os.environ.get('SONG')
if song:
    cmd += ['-ss', os.environ.get('SONG_OFF', '0'), '-t', str(DUR), '-i', song, '-map', '0:v', '-map', '1:a', '-c:a', 'aac', '-b:a', '256k',
            '-af', f'afade=t=out:st={DUR - 1.2}:d=1.2']
cmd += ['-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-t', str(DUR), out]
pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for f in range(NF):
    pr.stdin.write(frame(f).tobytes())
    if f % 90 == 0: print('frame', f); sys.stdout.flush()
pr.stdin.close(); pr.wait()
print('saved', out)
