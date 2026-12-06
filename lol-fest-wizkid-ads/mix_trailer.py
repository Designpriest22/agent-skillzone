"""Sound mix for the 45 s trailer: licensed library SFX + the song edit, placed on the edit points from edl.json.

    python3 mix_trailer.py <out.wav>
Every clip gets short fades at both ends (no clicks); hard music stops land on downbeats; true silences are
exact digital silence; loudness is normalised to -14 LUFS / -1 dBTP afterwards with ffmpeg loudnorm (2-pass).
"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__)); SR = 48000; DUR = 45.0; N = int(SR * DUR)
SFX = os.path.join(ROOT, 'footage/libs/sfx'); WORK = os.path.join(ROOT, 'out/_work/trailer')
SONG = os.path.join(ROOT, 'out/DELIVERY/LOLFEST_WIZKID_CAMPAIGN/07-PROJECT-FILES-ASSETS/music/Final-Baba-Nla_edit_15s.wav')
edl = json.load(open(f'{WORK}/edl.json')); BLACKS = edl['blacks']; BREATH = edl['breath']; BEAT = 60 / 107.5

def load(path, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
def db(g): return 10 ** (g / 20)
mix = np.zeros((N, 2), np.float32)
def place(x, at, gain_db=0.0, src_in=0.0, length=None, fin=.004, fout=.004):
    a = int(src_in * SR); x = x[a: a + int(length * SR)] if length else x[a:]
    x = x.copy() * db(gain_db); n = len(x)
    fi, fo = max(1, int(fin * SR)), max(1, int(fout * SR))
    x[:fi] *= np.linspace(0, 1, fi)[:, None]; x[-fo:] *= np.linspace(1, 0, fo)[:, None]   # never start or stop on a non-zero sample
    i = int(at * SR)
    if i < 0: x = x[-i:]; i = 0
    j = min(N, i + len(x)); mix[i:j] += x[: j - i]

S = {k: load(f'{SFX}/{k}.mp3') for k in ['boom', 'lowhit', 'taiko', 'cassa', 'whoosh_impact', 'riser', 'revcymbal', 'braam', 'swell', 'crowd_ng']}
drone = load(f'{SFX}/drone.mp3'); drone_warm = load(f'{SFX}/drone.mp3', 'lowpass=f=900'); ticks = load(f'{SFX}/ticks.mp3')
crowd_far = load(f'{SFX}/crowd_stadium.mp3', 'lowpass=f=700,highpass=f=80'); crowd = load(f'{SFX}/crowd_stadium.mp3')
song = load(SONG)

# ACT 1 — the cold open
place(crowd_far, 0.0, -24, 3.0, 3.4, fin=.8, fout=1.6)            # a festival somewhere far off, before we see anything
place(drone_warm, 0.25, -21, 0.0, 10.2, fin=1.6, fout=.06)        # low room drone, cut clean into the silence
place(S['boom'], 1.0 - .01, -7)                                   # first image lands
place(S['cassa'], 5.6 - .28, -15)                                 # hands together
place(S['cassa'], 7.4 - .28, -17)                                 # the smoke walk
# 10.45-11.00: nothing at all
# ACT 2 — logo and the build
place(S['swell'], 11.0 - 1.29, -12, fin=.02, fout=1.2, length=4.0)
place(S['boom'], 11.0 - .01, -9)
place(drone, 11.3, -20, 20.0, 9.5, fin=.6, fout=.05)              # the cooler drone under the build, cut at the black
place(ticks, 12.8, -21, 0.0, 8.0, fin=.02, fout=.05)              # a clock under it all
place(S['riser'], 21.2 - 9.44, -13, fout=.03, length=9.44)       # tension into the date card
place(S['braam'], 21.2 - .02, -5)                                 # DECEMBER 13, 2026
place(S['revcymbal'], 23.0 - 3.01, -9, length=3.01, fout=.01)     # sucks into the drop
# ACT 3 — the montage on the song
song_end = BREATH - 23.0                                          # stop the song exactly on the downbeat
place(song, 23.0, -2, 0.0, song_end, fin=.003, fout=.012)
place(S['whoosh_impact'], 23.0 - 1.25, -11)
place(crowd, 23.0, -19, 8.0, song_end, fin=.3, fout=.02)          # a real crowd under the montage
place(S['crowd_ng'], 26.4, -15, 0.0, 5.4, fin=.2, fout=.02)       # a Nigerian crowd: cheers and shouts
for t in BLACKS: place(S['taiko'], t, -6)                         # a hit on every black frame
# the breath: everything out, one long reverse into the title
place(drone_warm, BREATH + .05, -27, 40.0, 34.0 - BREATH - .05, fin=.4, fout=.02)
place(S['revcymbal'], 34.0 - 3.01, -6, length=3.01, fout=.01)
# TITLE — the song comes back for the last bars
place(S['boom'], 34.0 - .01, -4); place(S['braam'], 34.0 - .02, -9)
resume = 20 * BEAT                                                # bar 6 of the edit
place(song, 34.0, -2, resume, 15.0 - resume, fin=.003, fout=.9)
# the button and the end
place(S['crowd_ng'], 37.9, -21, 6.0, 2.2, fin=.3, fout=.15)       # far-off cheer over the smile
place(drone_warm, 37.6, -30, 50.0, 2.65, fin=.25, fout=.05)        # a little room under the button so it never feels like a dropout
shutter = load(f'{SFX}/shutter.mp3')
for t, g in [(38.25, -11), (39.38, -13)]: place(shutter, t, g)     # the photographer's camera, as she shoots
# 40.30-40.80: dead silence
for k, t in enumerate([40.8, 41.6, 42.4, 43.0]): place(ticks, t - .03, -9 if k < 3 else -7, 0.0, .5, fout=.05)
place(S['lowhit'], 43.6 - .4 + .14, -6, fout=1.0)
mix[int(40.3 * SR): int(40.8 * SR)] = 0; mix[int(10.45 * SR): int(11.0 * SR) - int(1.29 * SR) + int(1.29 * SR) - 1] *= 1   # silences are kept as placed
mix[int(10.45 * SR): int(10.95 * SR)] = 0
fo = int(.35 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
raw = f'{WORK}/mix_raw.wav'
peak = np.abs(mix).max(); mix /= max(1.0, peak / .9)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_f32le', raw], input=mix.tobytes(), check=True)
# two-pass loudness normalisation
m = subprocess.run(['ffmpeg', '-i', raw, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=14:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
j = json.loads(m[m.rindex('{'): m.rindex('}') + 1])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=14:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
      f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample={SR}")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-af', af, '-ar', str(SR), '-c:a', 'pcm_s24le', sys.argv[1]], check=True)
print('mix written', sys.argv[1])
