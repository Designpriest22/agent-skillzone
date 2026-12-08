"""Final assembly: studio-style opening (4 s) + the 50 s trailer (with sponsor close) -> 54 s master.

    python3 assemble_trailer.py <out.mp4>
The opening gets the same 2.39 bars and grain as the film; its sound (page riffles accelerating into an orchestral
braam on the logo) is mixed here, then the whole programme is loudness-normalised together (-14 LUFS, -1.5 dBTP).
"""
import json, os, subprocess, sys
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__)); SFX = f'{ROOT}/footage/libs/sfx'
REEL = os.environ.get('FMT') == 'reel'   # the vertical cut shares the 16:9 sound mix (identical timeline)
WORK = f'{ROOT}/out/_work/trailer_reel' if REEL else f'{ROOT}/out/_work/trailer'; MIXW = f'{ROOT}/out/_work/trailer'
SR, ID = 48000, 5.0; W, H, BAR = (1080, 1920, 0) if REEL else (1920, 1080, 138)
def run(c): subprocess.run(c, check=True)
def load(p, af=None):
    c = ['ffmpeg', '-v', 'error', '-i', p] + (['-af', af] if af else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(c, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
db = lambda g: 10 ** (g / 20)

# ---- opening picture: bars + grain to match the film ----
run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/cards/ident.mp4', '-vf',
     'fps=24,noise=alls=5:allf=t' + (f',drawbox=x=0:y=0:w={W}:h={BAR}:color=black:t=fill,drawbox=x=0:y={H - BAR}:w={W}:h={BAR}:color=black:t=fill' if BAR else '') + ',format=yuv420p',
     '-frames:v', str(int(ID * 24)), '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', f'{WORK}/ident_final.mp4'])
with open(f'{WORK}/final_concat.txt', 'w') as f: f.write(f"file '{WORK}/ident_final.mp4'\nfile '{WORK}/picture.mp4'\n")
run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{WORK}/final_concat.txt', '-c', 'copy', f'{WORK}/picture_full.mp4'])

# ---- opening sound ----
N = int(SR * ID); a = np.zeros((N, 2), np.float32)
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
place(load(f'{SFX}/user/u_whoosh_low.wav'), 3.05, -10, 2.85, length=1.2, fin=.2, fout=.4)   # the words fly apart and restack (peaks ~3.6 s)
place(load(f'{SFX}/user/u_reverse_tension.wav'), 4.4 - 1.0, -9, length=1.0, fout=.003)      # the hot edge sweeps across, sucking into the lock
place(load(f'{SFX}/lowhit.mp3'), 4.38, -8, fout=.35, length=.9)                              # the logo locks in
fo = int(.5 * SR); a[-fo:] *= np.linspace(1, 0, fo)[:, None]

# ---- join with the trailer mix and normalise the whole programme ----
trailer = load(f'{MIXW}/mix.wav'); full = np.concatenate([a, trailer]); full /= max(1.0, np.abs(full).max() / .9)
raw = f'{WORK}/mix_full_raw.wav'
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', raw], input=full.tobytes(), check=True)
m = subprocess.run(['ffmpeg', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=16:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex('{'): m.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=16:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample={SR}")
run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), '-c:a', 'pcm_s24le', f'{WORK}/mix_full.wav'])
run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/picture_full.mp4', '-i', f'{WORK}/mix_full.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
     '-c:a', 'aac', '-b:a', '320k', '-ar', str(SR), '-movflags', '+faststart', '-t', str(ID + 50), sys.argv[1]])   # 55 s: 5 s opening + 50 s film
print('final', sys.argv[1])
