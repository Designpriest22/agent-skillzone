#!/usr/bin/env python3
"""40s sci-fi screen experience cut from the 3D element renders and talent templates (1920x1080, 24fps).
usage: python3 exp3d.py <screens_3d dir> <talent/interactive dir> <out.mp4>
No text other than the title (inside the 3D renders) and talent names (inside the templates)."""
import sys, subprocess, numpy as np, cv2
S3D, TAL, OUT = sys.argv[1:4]; W, H, FPS = 1920, 1080, 24
E = lambda n: f'{S3D}/ROTM_SCREEN_3D_{n}_10s_LOOP_1920x1080.mp4'
T = lambda n: f'{TAL}/ROTM_SCREEN_TALENT_{n}_1920x1080.mp4'
# (file, first frame, last frame exclusive, speed) -- 960 frames = 40 s; starts on the sealed eye, ends on the sealed wall so it loops
EDL = [
    (E('E2_THE_EYE'), 0, 90, 1),                 # 0.0-3.75   the eye wakes and opens on Odumodu
    (E('E1_TRANSFORMATION_WALL'), 30, 150, 1),   # 3.75-8.75  armour wall splits open, title rises over the core
    (E('E6_BLAST_DOORS'), 20, 140, 1),           # 8.75-13.75 blast doors unlock and slide apart
    (E('E4_HYDRAULIC_TUNNEL'), 0, 96, 1),        # 13.75-17.75 hydraulic tunnel
    (E('E5_GEAR_WALL'), 0, 96, 1),               # 17.75-21.75 gear wall spins up around the title
    (E('E3_REACTOR'), 0, 85, 1),                 # 21.75-25.3  reactor core ignites
    (T('T1_CHROME_SLAM_RUGER'), 0, 72, 1),
    (T('T2_FULL_BLEED_JUNO'), 6, 78, 1),
    (T('T3_ECHO_STACK_SHAGBA'), 0, 72, 1),
    (T('T4_SPLIT_DJ-MACQUEEN'), 0, 72, 1),       # 25.3-37.3  talent slams
    (E('E1_TRANSFORMATION_WALL'), 175, 240, 1),  # 37.3-40.0  the wall slams shut and locks -> loops back to the sealed eye
]
def frames(path, a, b):
    cap = cv2.VideoCapture(path); cap.set(cv2.CAP_PROP_POS_FRAMES, a); out = []
    for _ in range(b - a):
        ok, f = cap.read()
        if not ok: break
        out.append(f)
    return out
seq = []; cuts = []
for (p, a, b, sp) in EDL:
    fr = frames(p, a, b); cuts.append(len(seq)); seq += fr
total = 40 * FPS
if len(seq) < total:   # hold on black after the final close
    seq += [np.zeros((H, W, 3), np.uint8)] * (total - len(seq))
seq = seq[:total]
p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for i, f in enumerate(seq):
    f = f.astype(np.float32)
    for c in cuts + [total]:   # includes the loop point (last frame -> first frame)
        d = i - c
        if -1 <= d <= 2:   # flash + chromatic tear on every cut
            k = [0.5, 1.0, 0.6, 0.25][d + 1]
            f = f + 255 * 0.45 * k
            s = int(18 * k); f[..., 2] = np.roll(f[..., 2], s, 1); f[..., 0] = np.roll(f[..., 0], -s, 1)
    p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait(); print('saved', OUT, len(seq) / FPS, 's; cuts at', [round(c / FPS, 2) for c in cuts])
