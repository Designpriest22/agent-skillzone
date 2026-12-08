"""Final assembly: the 6 s opening (LIVE OUT LOUD glitches into the LOL logo) + the film from 1.0 s -> 55 s master.

    python3 assemble_trailer.py <out.mp4>
The opening gets the same 2.39 bars and grain as the film; its sound (page riffles accelerating into an orchestral
braam on the logo) is mixed here, then the whole programme is loudness-normalised together (-14 LUFS, -1.5 dBTP).
"""
import json, os, subprocess, sys
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__)); SFX = f'{ROOT}/footage/libs/sfx'
REEL = os.environ.get('FMT') == 'reel'   # the vertical cut shares the 16:9 sound mix (identical timeline)
WORK = f'{ROOT}/out/_work/trailer_reel' if REEL else f'{ROOT}/out/_work/trailer'; MIXW = f'{ROOT}/out/_work/trailer'
SR, ID, CUT = 48000, 6.0, 1.0;   # CUT: the film's first second (black) is dropped: the opening's light burn cuts straight to Wizkid
W, H, BAR = (1080, 1920, 0) if REEL else (1920, 1080, 138)
def run(c): subprocess.run(c, check=True)
def load(p, af=None):
    c = ['ffmpeg', '-v', 'error', '-i', p] + (['-af', af] if af else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
db = lambda g: 10 ** (g / 20)

# ---- opening picture: bars + grain to match the film ----
run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/cards/ident.mp4', '-vf',
     'fps=24,noise=alls=5:allf=t' + (f',drawbox=x=0:y=0:w={W}:h={BAR}:color=black:t=fill,drawbox=x=0:y={H - BAR}:w={W}:h={BAR}:color=black:t=fill' if BAR else '') + ',format=yuv420p',
     '-frames:v', str(int(ID * 24)), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', f'{WORK}/ident_final.mp4'])
run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/ident_final.mp4', '-ss', str(CUT), '-i', f'{WORK}/picture.mp4', '-filter_complex',
     '[0:v]setsar=1[a];[1:v]setpts=PTS-STARTPTS,setsar=1[b];[a][b]concat=n=2:v=1:a=0,format=yuv420p[v]', '-map', '[v]',
     '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-r', '24', f'{WORK}/picture_full.mp4'])

# ---- opening sound ----
N = int(SR * (ID + 2.0)); a = np.zeros((N, 2), np.float32)   # the opening's tail rings on under the film's first seconds
def place(x, at, g=0.0, src=0.0, length=None, fin=.004, fout=.004):
    s0 = int(src * SR); x = (x[s0: s0 + int(length * SR)] if length else x[s0:]).copy() * db(g)
    fi, fo = max(1, int(fin * SR)), max(1, int(fout * SR)); x[:fi] *= np.linspace(0, 1, fi)[:, None]; x[-fo:] *= np.linspace(1, 0, fo)[:, None]
    i = int(at * SR)
    if i < 0: x = x[-i:]; i = 0
    j = min(N, i + len(x)); a[i:j] += x[: j - i]
rt, rf = load(f'{SFX}/riffle_thick.mp3'), load(f'{SFX}/riffle_fast.mp3')
t, k = 0.05, 0
while t < 2.6:                                   # the pages riffle faster as the camera pulls back
    place(rt if k % 2 == 0 else rf, t, -9 + min(4, k * .6), .15, .9, fin=.01, fout=.05); t += max(.32, .9 - k * .09); k += 1
place(load(f'{SFX}/orch_riser_climax.mp3'), 2.72 - 4.4, -6, fout=.02, length=4.4)      # strings and brass climb to the logo
place(load(f'{SFX}/orch_braam_huge.mp3'), 2.75, -2, fout=.6, length=1.25)             # the logo lands
place(load(f'{SFX}/big_hit.mp3'), 2.75 - .1, -6, fout=.6, length=1.35)
place(load(f'{SFX}/user/u_braams.wav'), 2.75, -4, fout=.6, length=1.25)        # the client's braam on the logo
place(load(f'{SFX}/user/u_reverse_tension.wav'), 2.75 - 1.0, -6, length=1.0, fout=.003)
# the glitch (option B, "block"): the type breaks into compression blocks and comes back as the logo. Bursts match trailer_cards.html
BURSTS, GEND = [[3.05, 3.14, .2], [3.32, 3.45, .45], [3.58, 3.96, 1]], 3.96
rs = np.random.default_rng(7)
for b0, b1, m in BURSTS:
    t = b0
    while t < b1:   # one grain per picture frame: crushed sample-and-hold noise, now and then a low digital thump
        k = (t - b0) / (b1 - b0); I = np.sin(np.pi * k) * .8 + .2 if m < 1 else .55 + .45 * np.sin(np.pi * min(1, k * 1.2))
        n = int(SR / 24 * rs.uniform(.6, 1.0)); tt = np.arange(n) / SR; hold = rs.integers(8, 60)
        g = np.repeat(rs.uniform(-1, 1, n // hold + 1), hold)[:n] * .7
        if rs.random() < .35: g += np.sin(2 * np.pi * rs.uniform(45, 90) * tt) * np.exp(-tt * 40) * 1.2
        g = np.round(g * 6) / 6; g *= np.minimum(1, np.minimum(tt / .002, (tt[-1] - tt + 1e-4) / .004)) * I * .55 * db(-3)
        pan = rs.uniform(-.6, .6); i = int(t * SR); a[i:i + n] += np.stack([g * (1 - pan), g * (1 + pan)], 1).astype(np.float32); t += 1 / 24
place(load(f'{SFX}/lowhit.mp3'), GEND - .02, -4, fout=.4)                       # the logo locks
place(load(f'{SFX}/big_hit.mp3'), GEND - .02, -8, fout=.8)
place(load(f'{SFX}/user/u_braams.wav'), GEND - .02, -9, fout=1.2, length=2.2)
place(load(f'{SFX}/ticks.mp3'), GEND + .1, -16, 0.0, .5, fout=.05)                # MUSIC FESTIVAL wipes up, the zigzag draws on
place(load(f'{SFX}/user/u_whoosh_low.wav'), 5.25, -6, 2.85, length=1.2, fin=.2, fout=.4)   # the push into the light
place(load(f'{SFX}/user/u_reverse_tension.wav'), ID - 1.0, -10, length=1.0, fout=.003)       # sucks into the cut to Wizkid

# ---- join with the trailer mix and normalise the whole programme ----
trailer = load(f'{MIXW}/mix.wav')[int(CUT * SR):]; fi = int(.03 * SR); trailer[:fi] *= np.linspace(0, 1, fi)[:, None]
full = np.zeros((int(ID * SR) + len(trailer), 2), np.float32); full[int(ID * SR):] += trailer; full[:N] += a[:len(full)]; full /= max(1.0, np.abs(full).max() / .9)
raw = f'{WORK}/mix_full_raw.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', raw], input=full.tobytes(), check=True)
m = subprocess.run(['ffmpeg', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=16:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex('{'): m.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=16:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample={SR}")
run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), '-c:a', 'pcm_s24le', f'{WORK}/mix_full.wav'])
run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/picture_full.mp4', '-i', f'{WORK}/mix_full.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
     '-c:a', 'aac', '-b:a', '320k', '-ar', str(SR), '-movflags', '+faststart', '-t', str(ID + 50 - CUT), sys.argv[1]])   # 55 s: 6 s opening + 49 s film
print('final', sys.argv[1])
