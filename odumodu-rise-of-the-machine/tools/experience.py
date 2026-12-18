#!/usr/bin/env python3
"""40 s sci-fi LED screen experience, 1920x1080 @30fps (silent preview; song/SFX added in the show system).
usage: WK=<banner workdir> CUT_DIR=<cutouts> python3 experience.py <outdir>
Beats (see SCRIPT):
  00.0-04.0  BOOT       black, one red scan line, heartbeat pulses, circuitry grows out from the centre
  04.0-10.0  THE CORE   reactor inside the spiked crown powers up, push in, white-out
  10.0-16.0  DIVE       accelerating fall down the circuit tunnel, chromatic tear, flash
  16.0-23.0  AWAKENING  the cyborg head assembles from sliced bands, the eye ignites
  23.0-31.0  ROSTER     the line-up fires through, one name per beat (132 bpm feel)
  31.0-35.0  BREACH     the armour wall tears, red light floods through, camera shake
  35.0-40.0  TAKEOVER   ODUMODUBLVCK and RISE OF THE MACHINE slam in and hold
"""
import sys, os
OUTD = sys.argv[1]; sys.argv = [sys.argv[0], OUTD + '/_stills', 'none']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import screens as S
from screenkit import *
import subprocess

FPS = 30; DUR = 40; NF = FPS * DUR
f32 = lambda im: np.array(im.convert('RGB')).astype(np.float32) / 255
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
RR = np.sqrt((xx - W / 2) ** 2 + (yy - H / 2) ** 2) / (W / 2)

def zoom(a, s, cx=W / 2, cy=H / 2, rot=0):
    M = cv2.getRotationMatrix2D((cx, cy), rot, s); return cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT)
def rgb_split(a, d):
    d = int(d)
    if d < 1: return a
    o = a.copy(); o[..., 0] = np.roll(a[..., 0], d, 1); o[..., 2] = np.roll(a[..., 2], -d, 1); return o
def slices(a, amp, seed, n=18):
    if amp < 1: return a
    r = np.random.default_rng(seed); o = a.copy()
    for _ in range(n):
        y = int(r.integers(0, H - 10)); h = int(r.integers(6, 60)); o[y:y + h] = np.roll(a[y:y + h], int(r.uniform(-amp, amp)), 1)
    return o
def shake(a, amp, f):
    if amp < 0.5: return a
    r = np.random.default_rng(f); M = np.float32([[1, 0, r.uniform(-amp, amp)], [0, 1, r.uniform(-amp, amp)]])
    return cv2.warpAffine(a, M, (W, H), borderMode=cv2.BORDER_REFLECT)
ease = lambda t: t * t * (3 - 2 * t)
cl = lambda v: min(1.0, max(0.0, v))
RED_ = np.array([1, 0.1, 0.1], np.float32)

print('building layers'); sys.stdout.flush()
CORE = f32(S.M2()); TUN = f32(S.M6()); HEADL = f32(S.M1()); BREACH = f32(S.M5())
CIRC = np.array(circuit_layer(77, 60)).astype(np.float32) / 255
# takeover: background and the two title layers apart so they can slam
tb = S.wall('wallB', 0.5); tb.alpha_composite(circuit_layer(11, 36))
for y in (H * 0.13, H * 0.87):
    hz = hazard(W, 46, 46); hz.putalpha(150); put(tb, hz, W / 2, y)
TBG = f32(vignette(tb, 0.6))
def layer(im, cx, cy):
    c = Image.new('RGBA', (W, H), (0, 0, 0, 0)); put(c, im, cx, cy); return np.array(c).astype(np.float32) / 255
ODU = layer(chrome(fit('ODUMODUBLVCK', 'anton', int(W * 0.62)), glow_r=0.12), W / 2, H * 0.34)
t = S.title(W * 0.86); TIT = layer(halo(t, op=0.55, spread=0.02), W / 2, H * 0.62); TIT2 = layer(t, W / 2, H * 0.62)
# roster: names from the bill, chrome, over a dark wall; cutouts flash behind every other name
ROSTER = [('RUGER', 'RUGER'), ('6UFF', '6UFF'), ('EESKAY', 'EESKAY'), ('OctobersRich', 'OCTOBERSRICH'), ('Psycho_YP', 'PSYCHO YP'),
          ('REEPLAY', 'REEPLAY'), ('JUNO', 'JUNO'), ('Suono_Sai', 'SUONO SAI'), ('Straffitti', 'STRAFFITI'), ('Fatboy_E', 'FATBOY E'),
          ('SMADA', 'SMADA'), ('XL', 'XL'), ('FAZI', 'FAZI'), ('Star_lhinz', 'STAR LHINZ'), ('Dr_kells', 'DR KELLS'),
          ('CHIPIOTHESPIRIT', 'CHIPIOTHESPIRIT'), ('Qiqii', 'QIIQII'), ('FLOWKEY', 'FLOWKEY'), ('HUNCHOBABZ', 'HUNCHOBABZ'),
          ('VICE_VERSA', 'VICE VERSA'), ('DJ_MONO_P', 'DJ MONO P'), ('DJ_MACQUEEN', 'DJ MACQUEEN'), ('OBEY_THE_HYPEMAN', 'OBEY'), ('SOUND', 'SOUND')]
RBG = f32(vignette(S.wall('wallD', 0.4), 0.7))
RN, RP = [], []
for k, n in ROSTER:
    RN.append(layer(chrome(fit(n, 'anton', int(W * 0.7), int(H * 0.26), 0.02)), W / 2, H * 0.5))
    try:
        p = bottom_fade(scaled(cut(k), h=int(H * 0.95)), 0.15); RP.append(layer(p, W / 2, H - p.height / 2))
    except Exception:
        RP.append(None)

def over(img, lay, op=1.0):
    a = lay[..., 3:] * op; return img * (1 - a) + lay[..., :3] * a

def frame(f):
    t = f / FPS
    if t < 4:                                            # BOOT
        img = np.zeros((H, W, 3), np.float32) + 0.012
        ys = H * 0.5; sw = ease(cl(t / 1.0))
        line = np.exp(-((yy - ys) / 2.0) ** 2) * (np.abs(xx - W / 2) < sw * W / 2)
        beat = sum(np.exp(-((t - b) / 0.06) ** 2) for b in (1.2, 1.45, 2.4, 2.65, 3.4, 3.6))
        grow = cl((t - 1.0) / 2.8) * 1.15
        m = (RR < grow).astype(np.float32) * np.clip((grow - RR) / 0.08, 0, 1)
        img = img + CIRC[..., :3] * (CIRC[..., 3:] * m[..., None]) * (0.6 + 0.6 * beat)
        img = img + line[..., None] * RED_ * (1.2 + beat) + np.exp(-RR * 3)[..., None] * RED_ * 0.25 * beat
        if t > 3.75: img = img + (t - 3.75) / 0.25 * 0.6
        return img
    if t < 10:                                           # THE CORE
        p = (t - 4) / 6; img = zoom(CORE, 1.0 + 0.22 * ease(p), rot=-6 * p)
        img = img * (0.25 + 0.75 * cl(p * 4)) + np.exp(-RR * 6)[..., None] * RED_ * 0.5 * (0.5 + 0.5 * np.sin(t * 14))
        if p > 0.85: img = img + ((p - 0.85) / 0.15) ** 2 * 1.2
        return rgb_split(img, 6 * p)
    if t < 16:                                           # DIVE
        p = (t - 10) / 6; s = 1 + 2.4 * p ** 2.2
        img = zoom(TUN, s, rot=40 * p ** 2); img = rgb_split(img, 4 + 26 * p ** 2)
        if t < 10.4: img = img + (10.4 - t) / 0.4
        if p > 0.9: img = img + ((p - 0.9) / 0.1) ** 2 * 1.5
        return slices(img, 120 * p ** 3, f)
    if t < 23:                                           # AWAKENING
        p = (t - 16) / 7; asm = 1 - ease(cl(p / 0.45))
        img = zoom(HEADL, 1.0 + 0.06 * p)
        if asm > 0:
            o = img.copy(); n = 14
            for i in range(n):
                y0, y1 = int(H * i / n), int(H * (i + 1) / n); o[y0:y1] = np.roll(img[y0:y1], int((1 if i % 2 else -1) * asm * W * 0.6), 1)
            img = o * (1 - asm * 0.4)
        ex, ey = head_eye(int(H * 0.86) * HEAD.width / HEAD.height, W / 2, H * 0.54)
        ig = cl((p - 0.5) / 0.15); fl = 1 + 0.25 * np.sin(t * 30) * (ig > 0)
        img = img + np.exp(-(((xx - ex) ** 2 + (yy - ey) ** 2) / (2 * 120 ** 2)))[..., None] * np.array([1, 0.2, 0.15]) * 1.4 * ig * fl
        if t < 16.3: img = img + (16.3 - t) / 0.3 * 0.8
        return rgb_split(img, 14 * asm)
    if t < 31:                                           # ROSTER
        p = (t - 23) / 8; i = min(len(ROSTER) - 1, int(p * len(ROSTER))); lp = p * len(ROSTER) - i
        img = RBG.copy()
        if RP[i] is not None and i % 2 == 0: img = over(img, RP[i], 0.85)
        nl = zoom(RN[i], 1.12 - 0.12 * ease(cl(lp / 0.35)))
        img = over(img, nl)
        if lp < 0.12: img = rgb_split(slices(img, 80, f), 18) + (0.12 - lp) * 3
        return img
    if t < 35:                                           # BREACH
        p = (t - 31) / 4
        img = zoom(BREACH, 1.12 - 0.1 * ease(p))
        img = img + np.exp(-RR * (6 - 4 * p))[..., None] * RED_ * 0.9 * ease(cl(p * 1.5))
        img = shake(img, 18 * (1 - p), f)
        if p > 0.88: img = img + ((p - 0.88) / 0.12) ** 2 * 1.6
        return rgb_split(img, 10 * (1 - p))
    p = (t - 35) / 5                                     # TAKEOVER
    img = TBG.copy()
    a = ease(cl(p / 0.12)); b = ease(cl((p - 0.14) / 0.12))
    img = over(img, zoom(ODU, 1.5 - 0.5 * a), a)
    img = over(img, zoom(TIT, 1.6 - 0.6 * b), b); img = over(img, zoom(TIT2, 1.6 - 0.6 * b), b)
    hit = max(np.exp(-((p - 0.12) / 0.02) ** 2), np.exp(-((p - 0.26) / 0.02) ** 2))
    img = shake(img + hit * 0.5, 22 * hit, f)
    img = img + 0.08 * np.exp(-RR * 3)[..., None] * RED_ * (0.5 + 0.5 * np.sin(t * 6))
    return img

os.makedirs(OUTD, exist_ok=True)
out = f'{OUTD}/ROTM_SCREEN_EXPERIENCE_40s_1920x1080.mp4'
proc = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                         '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
SL = (0.94 + 0.06 * (np.arange(H) % 3 != 0))[:, None, None].astype(np.float32)
for f in range(NF):
    img = np.clip(frame(f) * SL, 0, 1)
    proc.stdin.write((img * 255).astype(np.uint8).tobytes())
    if f % 120 == 0: print('frame', f); sys.stdout.flush()
proc.stdin.close(); proc.wait(); print('saved', out)
