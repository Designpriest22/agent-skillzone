#!/usr/bin/env python3
"""40s sci-fi screen experience cut from the 3D element renders and talent templates (1920x1080, 24fps).
usage: python3 exp3d.py <screens_3d dir> <talent/interactive dir> <out.mp4>
No text other than the title (inside the 3D renders) and talent names (inside the templates)."""
import sys, subprocess, numpy as np, cv2
S3D, TAL, OUT = sys.argv[1:4]; W, H, FPS = 1920, 1080, 24
E = lambda n: f'{S3D}/ROTM_SCREEN_3D_{n}_1920x1080.mp4'
# (file, first frame, last frame exclusive, speed)
EDL = [
    (E('E2_THE_EYE'), 0, 60, 1),                 # 0.0-2.5  the eye wakes and opens
    (E('E1_TRANSFORMATION_WALL'), 0, 68, 1),     # 2.5-5.3  armour wall splits open, title rises over the core
    (E('E6_BLAST_DOORS'), 6, 60, 1),             # 5.3-7.6  blast doors unlock and slide apart onto Odumodu
    (E('E4_HYDRAULIC_TUNNEL'), 0, 96, 1),        # 7.6-11.6 dolly through the hydraulic tunnel
    (E('E5_GEAR_WALL'), 0, 96, 1),               # 11.6-14.6 gear wall spins up around the title
    (E('E3_REACTOR'), 0, 96, 1),                 # 14.6-18.6 reactor core ignites
    (f'{TAL}/ROTM_SCREEN_TALENT_T1_CHROME_SLAM_RUGER_1920x1080.mp4', 0, 96, 1),
    (f'{TAL}/ROTM_SCREEN_TALENT_T2_FULL_BLEED_JUNO_1920x1080.mp4', 6, 96, 1),
    (f'{TAL}/ROTM_SCREEN_TALENT_T3_ECHO_STACK_SHAGBA_1920x1080.mp4', 0, 96, 1),
    (f'{TAL}/ROTM_SCREEN_TALENT_T4_SPLIT_DJ-MACQUEEN_1920x1080.mp4', 0, 96, 1),   # 18.6-30.6 talent slams
    (E('E1_TRANSFORMATION_WALL'), 68, 96, 1),    # wall slams shut
    (E('E2_THE_EYE'), 24, 96, 1),                # the eye holds on Odumodu, blinks and closes to black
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
    for c in cuts[1:]:
        d = i - c
        if -1 <= d <= 2:   # flash + chromatic tear on every cut
            k = [0.5, 1.0, 0.6, 0.25][d + 1]
            f = f + 255 * 0.45 * k
            s = int(18 * k); f[..., 2] = np.roll(f[..., 2], s, 1); f[..., 0] = np.roll(f[..., 0], -s, 1)
    p.stdin.write(np.clip(f, 0, 255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait(); print('saved', OUT, len(seq) / FPS, 's; cuts at', [round(c / FPS, 2) for c in cuts])
