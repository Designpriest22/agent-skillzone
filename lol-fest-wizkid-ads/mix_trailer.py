"""Sound mix for the 45 s trailer: licensed library SFX + the song edit, placed on the edit points from edl.json.

    python3 mix_trailer.py <out.wav>
Every clip gets short fades at both ends (no clicks); hard music stops land on downbeats; true silences are
exact digital silence; loudness is normalised to -14 LUFS / -1 dBTP afterwards with ffmpeg loudnorm (2-pass).
"""
import json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.abspath(__file__)); SR = 48000; DUR = 50.0; N = int(SR * DUR)
SFX = os.path.join(ROOT, 'footage/libs/sfx'); WORK = os.path.join(ROOT, 'out/_work/trailer')
SONG = os.path.join(ROOT, 'out/DELIVERY/LOLFEST_WIZKID_CAMPAIGN/07-PROJECT-FILES-ASSETS/music/Final-Baba-Nla_edit_15s.wav')
edl = json.load(open(f'{WORK}/edl.json')); BLACKS = edl['blacks']; BREATH = edl['breath']; BEAT = 60 / 107.5

def load(path, af=None):
    cmd = ['ffmpeg', '-v', 'error', '-i', path] + (['-af', af] if af else []) + ['-ac', '2', '-ar', str(SR), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()
def db(g): return 10 ** (g / 20)
mix = np.zeros((N, 2), np.float32); mus = np.zeros((N, 2), np.float32); vox_bus = np.zeros((N, 2), np.float32)   # score ducks under his voice
def place(x, at, gain_db=0.0, src_in=0.0, length=None, fin=.004, fout=.004, bus=None):
    bus = mix if bus is None else bus
    a = int(src_in * SR); x = x[a: a + int(length * SR)] if length else x[a:]
    x = x.copy() * db(gain_db); n = len(x)
    fi, fo = max(1, int(fin * SR)), max(1, int(fout * SR))
    x[:fi] *= np.linspace(0, 1, fi)[:, None]; x[-fo:] *= np.linspace(1, 0, fo)[:, None]   # never start or stop on a non-zero sample
    i = int(at * SR)
    if i < 0: x = x[-i:]; i = 0
    j = min(N, i + len(x)); bus[i:j] += x[: j - i]

K = ['boom', 'lowhit', 'cassa', 'whoosh_impact', 'revcymbal', 'crowd_ng', 'choir_rise_hit', 'choir_riser_impact', 'horns_rise_impact',
     'metal_boom', 'metal_snap', 'big_hit', 'subdrop', 'braam_metal', 'heartbeat', 'orch_double', 'orch_braam_huge', 'shutter']
S = {k: load(f'{SFX}/{k}.mp3') for k in K}
U = {k: load(f'{SFX}/user/u_{k}.wav') for k in ['braams', 'atmos', 'whoosh_low', 'deep_hit', 'reverse_tension']}   # the client's own cinematic SFX pack
drone = load(f'{SFX}/drone.mp3'); drone_warm = load(f'{SFX}/drone.mp3', 'lowpass=f=900'); ticks = load(f'{SFX}/ticks.mp3')
crowd_far = load(f'{SFX}/crowd_stadium.mp3', 'lowpass=f=700,highpass=f=80'); crowd = load(f'{SFX}/crowd_stadium.mp3')
JORO = f'{ROOT}/footage/libs/music/joro.wav'                        # main score: Wizkid, "Joro"
joro = load(JORO); KICK = 1.263                                     # the groove's kick lands every 1.263 s from 21.39 s
jlp = {f: load(JORO, f'lowpass=f={f}') for f in (500, 900, 1600, 3000)}
off = 21.39 + 3 * KICK - 4.15                                       # a kick lands on the 4.15 s cut out of the cold open
UPL = '/root/.claude/uploads/76d7f60d-6310-5973-a302-627cd2010111'
wiz = next(f for f in os.listdir(UPL) if f.startswith('e837ce4e'))
# Wizkid's own words, cleaned like a trailer dialogue track: rumble cut, light denoise, presence, gentle compression, a touch of room
vo = load(f'{UPL}/{wiz}', 'highpass=f=90,afftdn=nf=-28,equalizer=f=3200:t=q:w=1.2:g=3,equalizer=f=250:t=q:w=1:g=-2,'
          'acompressor=threshold=-22dB:ratio=3:attack=8:release=120:makeup=4,aecho=0.8:0.5:45:0.12')
# his lines from the HBO interview, lifted off the documentary's music (vocal stem), then cleaned the same way
hbo_vo = load(f'{WORK}/hbo_dialogue_stem.wav', 'highpass=f=100,afftdn=nf=-30,agate=threshold=0.012:ratio=3:attack=5:release=150,'
              'equalizer=f=3000:t=q:w=1.2:g=3.5,equalizer=f=300:t=q:w=1:g=-2.5,equalizer=f=7500:t=q:w=1:g=-2,'
              'acompressor=threshold=-24dB:ratio=3.5:attack=6:release=140:makeup=5,aecho=0.8:0.45:55:0.14')

# ACT 1 — the cold open: his voice first
place(crowd_far, 0.0, -25, 3.0, 4.0, fin=.8, fout=1.8, bus=mus)             # a festival somewhere far off
place(U['atmos'], 0.2, -22, 2.5, 4.0, fin=1.0, fout=.4, bus=mus)            # sci-fi atmosphere, low under his voice
place(jlp[500], 0.0, -22, off, 4.15, fin=.8, fout=.05, bus=mus)            # Joro, muffled, as if from the next room
place(jlp[500], 4.15, -13, off + 4.15, 6.3, fin=.02, fout=.04, bus=mus)      # comes forward once he has spoken
place(vo, 1.0, 2, 0.0, 3.15, fin=.02, fout=.06, bus=vox_bus)       # WIZKID: "I make all types of music" (in sync with the picture)
place(hbo_vo, 5.3, 1, 22.9, 3.95, fin=.03, fout=.12, bus=vox_bus)  # "You have a different connection to music. It's just a powerful tool, man, to survive."
place(hbo_vo, 14.1, 1, 42.2, 3.45, fin=.03, fout=.15, bus=vox_bus) # "There was no blueprint for me. I had to build a structure for myself."
place(U['atmos'], 4.0, -18, 6.5, 6.45, fin=.15, fout=.04, bus=mus)          # the atmosphere opens up once he has spoken
DH = 7.9                                                            # the deep hit's crescendo peaks 7.9 s into the file
place(U['deep_hit'], 4.15 - (DH - 6.05), -10, 6.05, fin=.5, fout=1.5, length=4.0)   # swells in after "all types", lands on the cut
place(S['big_hit'], 4.15 - .1, -12)                                # (sweetener under the deep hit)
place(S['cassa'], 5.95 - .28, -18); place(S['cassa'], 7.6 - .28, -20)   # softer: they sit under his line
place(S['choir_riser_impact'], 11.0 - 4.05, -14, fout=.02)         # the choir climbs and lands on Abuja
place(U['reverse_tension'], 11.0 - 1.0, -3, length=1.0, fout=.003)   # sucks straight into the braam (no silence)
place(U['braams'], 11.0, -3, fout=.8)                               # the braam: Abuja City Gate, ABJ CITY
place(S['lowhit'], 11.05 + 0.6315 - .02, -9)                         # STAND UP slams in one Joro beat later
# ACT 2 — the build
place(S['braam_metal'], 12.8 - .09, -11)
place(U['atmos'], 11.3, -20, 8.0, 9.5, fin=.6, fout=.05, bus=mus)          # the atmosphere swells through the build
for (a, b, f, g) in [(11.0, 13.6, 500, -12), (13.3, 16.1, 900, -11), (15.8, 18.6, 1600, -10), (18.3, 21.45, 3000, -9)]:   # Joro opens up in steps
    place(jlp[f], a, g, off + a, b - a, fin=.3, fout=.3, bus=mus)
place(S['horns_rise_impact'], 21.2 - 2.2, -8)                      # DECEMBER 13, 2026
place(U['braams'], 21.2, -5, fout=.8)
place(S['revcymbal'], 23.0 - 3.01, -10, length=3.01, fout=.01)
# ACT 3 — the montage on the song
song_end = BREATH - 23.0
place(joro, 23.0, -1, 58.02, song_end, fin=.003, fout=.012, bus=mus)      # the drop: Joro's loudest section, on its downbeat
place(S['whoosh_impact'], 23.0 - 1.25, -15)
place(U['whoosh_low'], 23.0 - 3.1, -6, length=6.0, fout=.6)        # the low pass-by into the drop
place(crowd, 23.0, -20, 8.0, song_end, fin=.3, fout=.02)
place(S['crowd_ng'], 26.4, -16, 0.0, BREATH - 26.4, fin=.2, fout=.02)   # cut dead with the breath
for k, t in enumerate(BLACKS): place(S['metal_boom'] if k % 2 == 0 else S['metal_snap'], t - (.39 if k % 2 == 0 else 0), -5)
# the breath and the title
place(S['choir_rise_hit'], 34.0 - 5.8, -9, length=10.0, fout=1.5)  # choir rises out of the montage into the title
place(S['heartbeat'], BREATH + .1, -9, 0.0, 34.0 - BREATH - .1, fin=.02, fout=.05)
place(S['subdrop'], 34.0 - 1.7, -10)
place(U['reverse_tension'], BREATH - 1.0, -6, length=1.0, fout=.003)   # into the breath
place(U['reverse_tension'], 34.0 - 1.0, 0, length=1.0, fout=.003)      # into the title
place(U['braams'], 34.0, -1, fout=1.0)
place(S['orch_braam_huge'], 34.0, -7); place(S['big_hit'], 34.0 - .1, -8)
place(joro, 34.0, -2, 58.02 + 8 * KICK, 4.2, fin=.003, fout=.5, bus=mus)     # back on the downbeat for the title
place(jlp[900], 38.15, -10, 58.02 + 8 * KICK + 4.15, 2.95, fin=.06, fout=.4, bus=mus)   # under the button, softer
# the button
place(S['crowd_ng'], 37.7, -19, 6.0, 3.3, fin=1.2, fout=.5)    # he walks out: the crowd swells beyond the wall
place(drone_warm, 37.6, -30, 50.0, 3.6, fin=.25, fout=.5)
# end card and the sponsor close: a low bed keeps the clock ticks from sitting in silence
place(jlp[500], 40.5, -17, 58.02 + 8 * KICK + 6.5, 5.0, fin=.4, fout=.6, bus=mus)
place(drone_warm, 40.5, -27, 53.0, 5.0, fin=.4, fout=.6)
for k, t in enumerate([40.8, 41.6, 42.4, 43.0]): place(ticks, t - .03, -9 if k < 3 else -7, 0.0, .5, fout=.05)
place(U['deep_hit'], 43.3 - (DH - 6.4), -10, 6.4, fin=.1, fout=1.2, length=3.6)   # the last hit under the end card
place(S['orch_double'], 45.0 - (6.8 - 5.2), -9, 5.2, fout=1.2)   # the orchestra rises and lands as the sponsors appear
place(U['whoosh_low'], 45.0 - 3.1, -12, length=5.5, fout=.8)
place(joro, 45.0, -9, 243.0, 5.0, fin=.4, fout=1.6, bus=mus)                # the song's outro under the sponsors
# sidechain: the score dips ~10 dB under every word (fast attack, slow release), like a trailer dialogue mix
lev = np.abs(vox_bus).max(1); hop = int(.01 * SR); fr = np.array([lev[k:k + hop].max() for k in range(0, N, hop)])
on = (fr > db(-34)).astype(float); env = np.zeros_like(on); v = 0.0
for k, o in enumerate(on): v = v + (o - v) * (.5 if o > v else .035); env[k] = v
gain = db(-10) ** np.repeat(env, hop)[:N]
mix += mus * gain[:, None] + vox_bus
fo = int(.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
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
