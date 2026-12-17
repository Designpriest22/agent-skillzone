"""Liquid-metal machine takeover for real-photo cutouts (no AI render available):
arms/hands/shoulders turn to polished chrome that follows the real folds, with a red molten edge.
Faces are restored pixel-for-pixel.   usage: python3 mech_liquid.py <cut_dir> <out_dir> [KEY ...]
SEEDS are ellipses (cx, cy, rx, ry) as fractions of the cutout; FACES are boxes (x0, y0, x1, y1)."""
import os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mech_photo import env, CFG

SEEDS = {
    'FLOWKEY': [(.30, .40, .13, .09), (.56, .80, .26, .09), (.88, .42, .13, .13)],
    'OBEY_THE_HYPEMAN': [(.58, .80, .21, .09), (.22, .78, .18, .09), (.88, .78, .13, .09), (.13, .47, .13, .13), (.90, .47, .11, .13)],
    'NAPOLEON_TBFI': [(.17, .38, .11, .14), (.10, .56, .12, .10), (.88, .58, .12, .22), (.86, .32, .12, .09)],
    'VICE_VERSA': [(.27, .66, .17, .07), (.12, .85, .12, .13), (.43, .84, .08, .13), (.76, .52, .17, .07), (.66, .36, .06, .11), (.93, .36, .05, .11)],
    'SMILEY_SKINNY': [(.28, .64, .17, .08), (.73, .63, .19, .07), (.05, .42, .06, .11), (.95, .40, .06, .11)],
}
RED = np.array([255, 28, 34], np.float32)

def fbm(H, W, seed, sc):
    r = np.random.default_rng(seed); out = np.zeros((H, W), np.float32); amp = 1
    for o in range(4):
        s = max(2, int(sc * 2 ** o)); n = r.random((s, int(s * W / H) + 1)).astype(np.float32)
        out += amp * cv2.resize(n, (W, H), interpolation=cv2.INTER_CUBIC); amp *= 0.5
    return (out - out.min()) / (out.max() - out.min())

def run(key, src, dst):
    im = Image.open(f'{src}/{key}.png').convert('RGBA'); arr = np.array(im).astype(np.float32)
    H, W = arr.shape[:2]; al = arr[..., 3] / 255
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    field = np.zeros((H, W), np.float32)
    for cx, cy, rx, ry in SEEDS[key]:
        d = ((xx / W - cx) / rx) ** 2 + ((yy / H - cy) / ry) ** 2
        field = np.maximum(field, np.exp(-d * 1.1))
    nz = fbm(H, W, abs(hash(key)) % 9999, 5)
    m = ((field + 0.45 * (nz - 0.5)) > 0.42).astype(np.float32) * (al > 0.5)
    fm = np.ones((H, W), np.float32)
    for x0, y0, x1, y1 in CFG[key]['faces']:
        b = np.zeros((H, W), np.float32); b[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 1
        fm = np.minimum(fm, 1 - cv2.GaussianBlur(cv2.dilate(b, np.ones((15, 15), np.uint8), iterations=max(1, W // 300)), (0, 0), W * 0.006))
    m = cv2.GaussianBlur(m, (0, 0), W * 0.0025) * fm
    rgb = arr[..., :3]
    L = (0.3 * rgb[..., 0] + 0.59 * rgb[..., 1] + 0.11 * rgb[..., 2]).astype(np.uint8)
    n = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(6, 6)).apply(L).astype(np.float32) / 255
    n = cv2.GaussianBlur(n, (0, 0), W * 0.0018)
    hp = n - cv2.GaussianBlur(n, (0, 0), W * 0.01)
    t = cv2.GaussianBlur(n, (0, 0), W * 0.004) * 0.9 + hp * 1.8
    v = env(t)
    col = np.stack([v * 222, v * 226, v * 236], -1)
    # red environment reflection in the darker grooves
    col = col + RED[None, None] * np.clip(0.35 - v, 0, 0.35)[..., None] * 0.9
    # molten red edge where metal meets fabric/skin
    edge = np.clip(m * (1 - m) * 4, 0, 1)
    eg = cv2.GaussianBlur(edge, (0, 0), W * 0.004)
    out = rgb * (1 - m[..., None]) + col * m[..., None]
    out = out * (1 - np.clip(eg * 1.3, 0, 1)[..., None]) + RED * np.clip(eg * 1.3, 0, 1)[..., None]
    out = out + np.array([255, 170, 150]) * np.clip(edge * 1.6 - 0.9, 0, 1)[..., None] * 0.8
    arr[..., :3] = np.clip(out, 0, 255)
    Image.fromarray(arr.astype(np.uint8), 'RGBA').save(f'{dst}/{key}.png'); print('saved', key)

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for k in (sys.argv[3:] or list(SEEDS)): run(k, src, dst)
