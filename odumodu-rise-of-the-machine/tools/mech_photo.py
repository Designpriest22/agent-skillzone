"""Machine upgrade for a real-photo cutout (no AI render): chrome robotic hands/forearms,
chrome shoulder plates and red-lit chest panels, painted onto the photo. Faces are never touched.

usage: python3 mech_photo.py <cut_dir> <out_dir> [KEY ...]   (DEBUG=1 also writes the skin masks)
Coordinates in CFG are fractions of the cutout (x0, y0, x1, y1) / (cx, cy).
"""
import os, sys
import numpy as np, cv2
from PIL import Image

CFG = {
    'FLOWKEY': dict(faces=[(.27, 0, .68, .31)], hands=[(.18, .31, .42, .47), (.38, .69, .82, .90)],
                    shoulders=[(.86, .33, 1)], panels=[(.56, .43, .76, .60)]),
    'OBEY_THE_HYPEMAN': dict(faces=[(.38, 0, .72, .34)], hands=[(.38, .70, .78, .90)],
                             shoulders=[(.17, .37, 1), (.84, .37, -1)], panels=[(.22, .42, .40, .60), (.64, .42, .82, .60)]),
    'NAPOLEON_TBFI': dict(faces=[(.12, 0, .52, .245)], hands=[(.08, .17, .34, .40), (0, .38, .24, .64), (.74, .40, 1, .82)],
                          shoulders=[(.80, .29, -1)], panels=[(.36, .36, .62, .58)]),
    'VICE_VERSA': dict(faces=[(.17, .41, .33, .575), (.72, 0, .87, .17)],
                       hands=[(.13, .565, .44, .72), (.02, .62, .50, .98), (.60, .33, .97, .62)],
                       shoulders=[(.08, .69, 1), (.36, .69, -1), (.66, .23, 1), (.93, .25, -1)], panels=[(.73, .28, .87, .44)]),
    'SMILEY_SKINNY': dict(faces=[(.13, 0, .31, .28), (.59, .03, .78, .26)],
                          hands=[(.15, .55, .41, .73), (.57, .54, .71, .64), (.75, .65, .90, .74)],
                          shoulders=[(.07, .34, 1), (.38, .34, -1), (.54, .33, 1), (.92, .33, -1)],
                          panels=[(.24, .41, .37, .54), (.71, .37, .88, .51)]),
}
RED = np.array([255, 30, 36], np.float32)


def box(b, W, H):
    return int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H)


def env(t):
    """chrome reflection ramp: sharp bright/dark bands like polished steel."""
    t = np.clip(t, 0, 1)
    v = 0.12 + 0.55 * (0.5 + 0.5 * np.cos(2 * np.pi * (t * 1.35 + 0.55))) ** 1.6 + 0.55 * np.clip((t - 0.72) / 0.28, 0, 1) ** 2
    return np.clip(v, 0, 1.1)


def chrome_colour(v):
    steel = np.stack([v * 225, v * 230, v * 240], -1)
    return steel


def skin_mask(rgb, alpha, faces, hands):
    H, W = alpha.shape
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    h, s, v = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    ycc = cv2.cvtColor(rgb, cv2.COLOR_RGB2YCrCb).astype(np.float32)
    cr, cb = ycc[..., 1], ycc[..., 2]
    hue_ok = (h < 32) | (h > 345)
    sk = hue_ok & (s > 0.18) & (s < 0.78) & (v > 0.05) & (v < 0.80) & (cr > 133) & (cr < 175) & (cb > 85) & (cb < 128)
    zone = np.zeros_like(sk)
    for b in hands:
        x0, y0, x1, y1 = box(b, W, H); zone[y0:y1, x0:x1] = True
    for b in faces:
        x0, y0, x1, y1 = box(b, W, H); zone[y0:y1, x0:x1] = False
    m = (sk & zone & (alpha > 128)).astype(np.uint8) * 255
    k = max(3, W // 300)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((k * 4, k * 4), np.uint8))
    # drop specks
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > (W * H) * 0.0012: keep[lab == i] = 255
    m = keep
    for b in faces:   # never touch faces, even after closing
        x0, y0, x1, y1 = box(b, W, H); m[y0:y1, x0:x1] = 0
    return m.astype(np.float32) / 255


def chrome_hands(arr, m, seed):
    rgb = arr[..., :3]
    L = (0.3 * rgb[..., 0] + 0.59 * rgb[..., 1] + 0.11 * rgb[..., 2])
    sel = m > 0.5
    if sel.sum() < 50: return arr
    lo, hi = np.percentile(L[sel], 4), np.percentile(L[sel], 97)
    n = np.clip((L - lo) / max(hi - lo, 1), 0, 1)
    W = m.shape[1]
    blur = cv2.GaussianBlur(n, (0, 0), W * 0.004)
    hp = n - cv2.GaussianBlur(n, (0, 0), W * 0.012)
    t = blur * 0.85 + hp * 1.6 + 0.05
    v = env(t)
    col = chrome_colour(v)
    # red reflection on edges facing out + dark edge outline
    mm = (m * 255).astype(np.uint8)
    edge = cv2.GaussianBlur(np.clip(m - cv2.erode(m, np.ones((5, 5), np.uint8), iterations=max(1, W // 250)), 0, 1), (0, 0), W * 0.003)
    col = col * (1 - 0.55 * edge[..., None]) + RED * 0.55 * edge[..., None]
    # panel seams: thin dark lines across the forearm/hand, following the skin creases (strong high-pass)
    seams = np.clip((-hp - 0.12) * 4, 0, 1) * 0.55
    col = col * (1 - seams[..., None])
    # red-lit joints
    rng = np.random.default_rng(seed)
    er = cv2.erode(mm, np.ones((9, 9), np.uint8), iterations=max(1, W // 160))
    ys, xs = np.nonzero(er)
    glow = np.zeros_like(m)
    if len(xs):
        n_n, lab, st, cen = cv2.connectedComponentsWithStats(er)
        for i in range(1, n_n):
            a = st[i, cv2.CC_STAT_AREA]
            for _ in range(int(np.clip(a / (W * W * 0.0025), 1, 4))):
                yy, xx = np.nonzero(lab == i)
                j = rng.integers(len(xx)); r = W * 0.007
                cv2.circle(glow, (int(xx[j]), int(yy[j])), int(r), 1.0, -1, cv2.LINE_AA)
    g = cv2.GaussianBlur(glow, (0, 0), W * 0.006)
    core = cv2.GaussianBlur(glow, (0, 0), W * 0.0015)
    col = col * (1 - np.clip(g * 1.6, 0, 1)[..., None]) + RED * np.clip(g * 1.6, 0, 1)[..., None]
    col = col + np.array([255, 190, 180]) * np.clip(core - 0.5, 0, 1)[..., None]
    mf = cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]
    arr[..., :3] = rgb * (1 - mf) + np.clip(col, 0, 255) * mf
    return arr


def plate(arr, cx, cy, side, W, H, scale=1.0):
    """chrome shoulder plate (pauldron): layered curved segments + red strip + rivets."""
    R = int(W * 0.115 * scale)
    if 'DUO' in os.environ: R = int(R * 0.8)
    S = 2 * R + 4
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    dx, dy = (xx - S / 2) / R, (yy - S / 2) / (R * 0.78)
    rot = 0.35 * side
    rx = dx * np.cos(rot) - dy * np.sin(rot); ry = dx * np.sin(rot) + dy * np.cos(rot)
    d = rx ** 2 + ry ** 2
    a = np.clip((1 - d) * R * 0.6, 0, 1) * (ry < 0.55)
    z = np.sqrt(np.clip(1 - d, 0, 1))
    lx, ly = -0.45 * side, -0.7
    shade = np.clip(rx * lx + ry * ly + z * 0.55, 0, 1)
    band = np.floor((ry + 1) * 2.2)               # stacked segments
    t = shade * 0.8 + 0.1 * (band % 2)
    v = env(t)
    col = chrome_colour(v)
    segline = np.abs(((ry + 1) * 2.2) % 1 - 0.0) < 0.06
    col[segline] *= 0.25
    rim = np.clip((d - 0.86) / 0.14, 0, 1)
    col = col * (1 - 0.7 * rim[..., None]) + RED * 0.35 * rim[..., None]
    strip = (np.abs(ry - 0.18) < 0.05) & (np.abs(rx) < 0.75)
    sg = cv2.GaussianBlur(strip.astype(np.float32), (0, 0), R * 0.05)
    col = col * (1 - np.clip(sg * 1.5, 0, 1)[..., None]) + RED * np.clip(sg * 1.5, 0, 1)[..., None]
    for k in (-0.5, 0, 0.5):
        cv2.circle(col, (int(S / 2 + k * R * 0.9), int(S / 2 - R * 0.45 + abs(k) * R * 0.3)), max(2, R // 22), (40, 40, 45), -1, cv2.LINE_AA)
    x0, y0 = int(cx - S / 2), int(cy - S / 2)
    blend(arr, col, a, x0, y0)


def panel(arr, b, W, H):
    x0, y0, x1, y1 = box(b, W, H); w, h = x1 - x0, y1 - y0
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u, v = xx / w, yy / h
    rr = min(w, h) * 0.18
    a = np.ones((h, w), np.float32)
    # chamfered corners
    for cxp, cyp in ((rr, rr), (w - rr, rr), (rr, h - rr), (w - rr, h - rr)):
        pass
    a *= ((xx + yy) > rr) & ((w - xx + yy) > rr) & ((xx + h - yy) > rr) & ((w - xx + h - yy) > rr)
    base = env(0.25 + 0.5 * (1 - v) * 0.6 + 0.25 * u) * 0.75
    col = np.stack([base * 70, base * 72, base * 78], -1) + 15
    edge = np.clip(1 - np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v)) * 22, 0, 1)
    col = col + edge[..., None] * np.array([150, 155, 165]) * 0.8
    glow = np.zeros((h, w), np.float32)
    for i in range(3):
        cy = int(h * (0.28 + i * 0.22))
        cv2.rectangle(glow, (int(w * 0.18), cy - max(2, h // 30)), (int(w * 0.82), cy + max(2, h // 30)), 1.0, -1)
    g = cv2.GaussianBlur(glow, (0, 0), max(2, h * 0.04))
    col = col * (1 - np.clip(g * 1.4, 0, 1)[..., None]) + RED * np.clip(g * 1.4, 0, 1)[..., None]
    col = col + np.array([255, 160, 150]) * np.clip(glow - 0.5, 0, 1)[..., None] * 0.5
    blend(arr, col, a.astype(np.float32) * 0.96, x0, y0)


def blend(arr, col, a, x0, y0):
    H, W = arr.shape[:2]; h, w = a.shape
    sx0, sy0 = max(0, -x0), max(0, -y0); ex, ey = min(w, W - x0), min(h, H - y0)
    if ex <= sx0 or ey <= sy0: return
    A = cv2.GaussianBlur(a, (0, 0), 0.8)[sy0:ey, sx0:ex, None]
    reg = arr[y0 + sy0:y0 + ey, x0 + sx0:x0 + ex]
    reg[..., :3] = reg[..., :3] * (1 - A) + col[sy0:ey, sx0:ex] * A
    reg[..., 3:] = np.maximum(reg[..., 3:], A * 255)


def upgrade(key, src, dst):
    c = CFG[key]
    im = Image.open(f'{src}/{key}.png').convert('RGBA')
    arr = np.array(im).astype(np.float32); H, W = arr.shape[:2]
    rgb8 = arr[..., :3].astype(np.uint8)
    m = skin_mask(rgb8, arr[..., 3], c['faces'], c['hands'])
    if os.environ.get('DEBUG'):
        Image.fromarray((m * 255).astype(np.uint8)).save(f'{dst}/{key}_mask.png')
    face_keep = arr.copy()
    for b in c.get('panels', []): panel(arr, b, W, H)
    for cx, cy, side in c.get('shoulders', []): plate(arr, cx * W, cy * H, side, W, H)
    arr = chrome_hands(arr, m, hash(key) % 999)
    for b in c['faces']:            # restore the faces pixel-for-pixel
        x0, y0, x1, y1 = box(b, W, H); arr[y0:y1, x0:x1] = face_keep[y0:y1, x0:x1]
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA').save(f'{dst}/{key}.png')
    print('saved', key)


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for k in (sys.argv[3:] or list(CFG)): upgrade(k, src, dst)
