#!/usr/bin/env python3
"""Grade rendered frames into a film-look clip: deep blacks, red bloom, vignette, grain, edge chromatic aberration.
usage: python3 post.py <frames_dir> <out.mp4> [fps] [outW outH]"""
import sys, glob, subprocess, numpy as np, cv2
src, out = sys.argv[1], sys.argv[2]; fps = int(sys.argv[3]) if len(sys.argv) > 3 else 24
OW, OH = (int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (1920, 1080)
fs = sorted(glob.glob(src + '/f*.png'))
import os
LOOP = int(os.environ.get('LOOP', '0')); XF = int(os.environ.get('XF', '12'))   # seamless loop: LOOP output frames, tail crossfaded into head
def load(i):
    if LOOP and i < XF and LOOP + i < len(fs):
        t = (i + 1) / (XF + 1); return cv2.addWeighted(cv2.imread(fs[LOOP + i]), 1 - t, cv2.imread(fs[i]), t, 0)
    return cv2.imread(fs[i])
N = LOOP or len(fs)
def grade(img, i):
    a = img.astype(np.float32) / 255
    a = cv2.resize(a, (OW, OH), interpolation=cv2.INTER_CUBIC)
    a = np.clip((a - 0.035) / 0.965, 0, 1) ** 1.18                          # deeper blacks
    lum = a.mean(2, keepdims=True); a = lum + (a - lum) * 1.12               # a touch more colour
    hot = np.clip(a - 0.55, 0, 1); hot[..., 1:] *= 0.35                       # bloom mostly from the reds
    b = cv2.GaussianBlur(hot, (0, 0), OW * 0.006) * 0.9 + cv2.GaussianBlur(hot, (0, 0), OW * 0.025) * 0.7
    a = a + b
    h, w = a.shape[:2]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a *= np.clip(1.12 - 0.42 * d ** 2, 0.3, 1)[..., None]
    s = 1.0025                                                                # chromatic aberration at the edges
    M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, s); a[..., 2] = cv2.warpAffine(a[..., 2], M, (w, h), borderMode=cv2.BORDER_REFLECT)  # BGR: red
    a += np.random.default_rng(i).normal(0, 0.012, a.shape[:2])[..., None].astype(np.float32)
    return (np.clip(a, 0, 1) * 255).astype(np.uint8)
p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{OW}x{OH}', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
for i in range(N):
    g = grade(load(i), i); p.stdin.write(g.tobytes())
    if i == N // 2: cv2.imwrite(out.replace('.mp4', '_still.png'), g)
p.stdin.close(); p.wait(); print('saved', out, N)
