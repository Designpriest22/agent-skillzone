"""45 s LIVE OUT LOUD x WIZKID trailer: edit, finish and sound mix.

    python3 build_trailer.py <uploads dir> <out.mp4>

Structure follows the blockbuster-trailer study in TRAILER_STYLE_ANALYSIS.md:
cold open -> logo sting -> build + date card -> beat-cut montage with black-frame hits -> the breath ->
title slam -> human button -> dead silence -> end card on clock ticks.
Picture: 24 fps, 1920x1080 with 2.39 bars (the source watermark sits under the top bar after the push-in).
Sound: licensed library effects (Epidemic Sound) + the supplied song edit. No dialogue, no added words.
"""
import json, os, subprocess, sys
import numpy as np

UP, OUT = sys.argv[1], sys.argv[2]
ROOT = os.path.dirname(os.path.abspath(__file__))
REEL = os.environ.get('FMT') == 'reel'     # FMT=reel -> 1080x1920 vertical cut, full-height picture (no letterbox)
W, H, FPS, DUR = (1080, 1920, 24, 50.0) if REEL else (1920, 1080, 24, 50.0)   # 45 s trailer + 5 s sponsor close
BAR = 0 if REEL else 138                    # 2.39:1 inside 16:9
WORK = os.path.join(ROOT, 'out/_work/trailer_reel' if REEL else 'out/_work/trailer'); os.makedirs(WORK + '/shots', exist_ok=True)
# vertical reframe per shot (source, in-point) -> horizontal position of the 9:16 window; keeps the source watermark out of frame
FXR = {('wiz', 0.0): .47, ('hbo', 9.66): .5, ('hbo', 43.6): .72, ('img', 10.86): .7, ('hbo', 41.95): .43,
       ('abj', 1.4): .5, ('abj', 22.5): .5, ('hbo', 21.82): .22, ('img', 8.2): .3, ('img', 2.46): .5, ('hbo', 8.86): .43,
       ('hbo', 6.27): .5, ('hbo', 7.56): .26, ('hbo', 2.95): (.37, 1.35, 0.0), ('img', 0.05): .5, ('hbo', 4.3): (.5, 1.38, 0.0),
       ('hbo', 13.1): .36, ('hbo', 27.80): .43, ('hbo', 14.0): .43, ('hbo', 45.7): .43, ('hbo', 39.8): (.47, 1.47, 0.0),
       ('img', 5.8): .62, ('abj', 15.8): .5}   # value: fx, or (fx, zoom, fy) where a subtitle has to be pushed out of the taller frame
SFX = os.path.join(ROOT, 'footage/libs/sfx'); VFX = os.path.join(ROOT, 'footage/libs/vfx')
SONG = os.path.join(ROOT, 'out/DELIVERY/LOLFEST_WIZKID_CAMPAIGN/07-PROJECT-FILES-ASSETS/music/Final-Baba-Nla_edit_15s.wav')
def up(prefix): return os.path.join(UP, next(f for f in os.listdir(UP) if f.startswith(prefix)))
SRC = {'hbo': (up('5db0e112'), 1920, 1080), 'wiz': (up('e837ce4e'), 1920, 1080), 'abj': (up('7e1c91ab'), 1080, 1920)}   # abj: Abuja City Gate after dark
BEAT = 0.6315                         # Joro: the kick lands every 1.263 s (two beats at ~95 BPM)

GRADE = {   # warm intimacy -> cool build -> punchy performance
    'warm': 'eq=contrast=1.04:saturation=0.9:gamma=0.97,colorbalance=rm=0.03:bm=-0.02',
    'cool': 'eq=contrast=1.05:saturation=0.85:gamma=0.97,colorbalance=rs=-0.02:bs=0.04:rm=-0.02:bm=0.03',
    'punch': 'eq=contrast=1.06:saturation=1.04',
}

# ---------------- the edit (output start, duration, source, in, speed, zoom, focus-y, grade) ----------------
EDL = []
def shot(t, d, src, s_in, speed=1.0, zoom=1.12, fy=.5, grade='warm', fx=.5, bw=False):
    if REEL:
        v = FXR[(src, s_in)]
        if isinstance(v, tuple): fx, zoom, fy = v
        else: fx = v
    EDL.append(dict(t=t, d=d, src=src, s_in=s_in, speed=speed, zoom=zoom, fy=fy, fx=fx, grade=grade, bw=bw))
def card(t, d, name): EDL.append(dict(t=t, d=d, card=name))
def black(t, d): EDL.append(dict(t=t, d=d, black=True))

# Every scene is used once. Wizkid's own words: "I make all types of music" (his clip, in sync), then from the HBO interview
# "You have a different connection to music. It's just a powerful tool, man, to survive." and
# "There was no blueprint for me. I had to build a structure for myself." (placed in mix_trailer.py)
# ACT 1: cold open, intimate
black(0.0, 1.0)
shot(1.0, 3.15, 'wiz', 0.0, 1.0, zoom=1.06, fy=.42)            # Wizkid speaks: picture and his voice in sync (close-up, then the stage)
shot(4.15, 1.8, 'hbo', 9.66, .68, fy=.45, bw=True)            # he steps out of the dark
shot(5.95, 1.65, 'hbo', 43.6, 1.0, fy=.5, bw=True)            # hands together
shot(7.6, 1.7, 'img', 10.86, .72, zoom=1.0, fy=.55, bw=True)  # the walk through smoke
shot(9.3, 1.7, 'hbo', 41.95, .65, fy=.55, bw=True)            # the studio, late: runs straight into Abuja (no black)
# ACT 2: Abuja, the build
shot(11.0, 2.3, 'abj', 1.4, 1.0, zoom=1.0, fy=.42, grade='cool')   # Abuja City Gate at night: the destination, on the braam
shot(13.3, 1.3, 'abj', 22.5, 1.0, zoom=1.0, fy=.45, grade='cool')  # the gate from above
shot(14.6, 1.3, 'hbo', 21.82, .75, fy=.5, grade='cool')     # BMX at dusk (ends before the source's burned-in subtitle)
shot(15.9, 1.0, 'img', 8.2, 1.0, zoom=1.0, fy=.45, grade='warm')   # profile, lit
shot(16.9, 1.4, 'img', 2.46, 1.0, zoom=1.0, fy=.5, grade='cool')   # the festival grounds from the air
shot(18.3, 1.3, 'hbo', 8.86, .55, fy=.5, grade='cool')     # the crowd, phone lights
shot(19.6, 1.6, 'hbo', 6.27, .75, fy=.45, grade='cool')    # walking up to the stage
shot(21.2, 1.8, 'abj', 15.8, 1.0, zoom=1.0, fy=.45, grade='cool')  # the gate again, far, traffic streaming: #FillUpEaglesquare / the date over it
# ACT 3: the montage, cut on the song (punch). Song bar starts at 23.0
M = 23.0; b = lambda n: M + n * BEAT
mont = [  # (beats, source, in, speed, zoom, fy, bw, fx) — beats of Joro (0.6315 s); zoom/fy keep burned-in subtitles out of frame
    (2, 'hbo', 7.56, .9, 1.12, .42, False, .5), (2, 'hbo', 2.95, .9, 1.2, 0.0, False, .15), (2, 'img', 0.05, 1.0, 1.0, .5, False, .5),
    (1, 'hbo', 4.3, 1.0, 1.22, 0.0, False, .2), ('B',),
    (1, 'hbo', 13.1, .88, 1.12, .5, True, .5), (1, 'hbo', 27.80, 1.0, 1.12, .5, True, .5), ('B',),
    (1, 'hbo', 14.0, 1.0, 1.12, .5, False, .5), (1, 'hbo', 45.7, 1.0, 1.12, .45, True, .5), ('B',),
]
BLACKS = []; n = 0.0
for m in mont:
    if m[0] == 'B':                          # a hit: a short exposure punch on the cut (no black frame)
        BLACKS.append(b(n)); continue
    beats, src, s_in, sp, z, fy, bw, fx = m
    shot(b(n), beats * BEAT, src, s_in, sp, z, fy, 'punch', fx=fx, bw=bw); n += beats
BREATH = b(n)                                # the song stops on a downbeat
shot(BREATH, 34.0 - BREATH, 'hbo', 39.8, .45, zoom=1.3, fy=0.0, fx=0.0, grade='warm', bw=True)   # Wizkid in the stadium, hands together, looking up
card(34.0, 3.6, 'title')
shot(37.6, 3.2, 'img', 5.8, .58, zoom=1.0, fy=.4, grade='warm')               # the button: he walks out to the show, straight into the end card
card(40.8, 4.2, 'end')
card(45.0, 5.0, 'sponsors')                          # the sponsors close the film

# ---------------- render each piece ----------------
def run(cmd): subprocess.run(cmd, check=True)
def match(src, s_in, need, bw):
    # colour-correct each shot toward one baseline: partial grey-world white balance + exposure to a common mid-grey
    inp, sw, sh = src_input(src, s_in, need)
    raw = subprocess.run(['ffmpeg', '-v', 'error', *inp, '-vf', f'fps=4,scale=96:54', '-frames:v', '6', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    px = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(float) / 255
    allpx = px; px = px[(px.max(1) > .04) & (px.max(1) < .97)]   # white balance from the mid-tones only
    if len(px) < 50: return 'null'
    m = px.mean(0); y = m.mean(); g = (y / np.maximum(m, 1e-3)) ** .65; g /= g.max() / min(1.0, g.max())
    luma = float((allpx @ [.2126, .7152, .0722]).mean()); target = .24 if not bw else .25   # exposure from the whole frame
    gamma = float(np.clip(np.log(max(luma, .02)) / np.log(target), .8, 1.9))   # ffmpeg eq: gamma > 1 lifts the picture
    f = f'colorchannelmixer=rr={g[0]:.3f}:gg={g[1]:.3f}:bb={g[2]:.3f},eq=gamma={gamma:.3f}'
    return f + (',hue=s=0,eq=contrast=1.12' if bw else '')
def src_input(src, s_in, need):
    if src in SRC: return ['-ss', f'{s_in:.3f}', '-t', f'{need + .3:.3f}', '-i', SRC[src][0]], SRC[src][1], SRC[src][2]
    if src == 'img':  # prepared 1440x1440 frames of IMG_1189 at 25 fps
        st = int(round(s_in * 25)); return ['-framerate', '25', '-start_number', str(st), '-i', os.path.join(ROOT, 'footage/rt/%04d.jpg')], 1440, 1440
    if src == 'arr':  # cleaned arrival frames (captions removed) at 30 fps
        st = int(round(s_in * 30)) + 1; return ['-framerate', '30', '-start_number', str(st), '-i', os.path.join(ROOT, 'footage/arrival/%05d.jpg')], 720, 1280
pieces = []
for i, e in enumerate(sorted(EDL, key=lambda e: e['t'])):
    fn = f'{WORK}/shots/{i:03d}.mp4'; nfr = round(e['d'] * FPS)
    if os.environ.get('REUSE') and 'src' in e and os.path.exists(fn): pass   # REUSE=1: keep already-rendered source shots (edit unchanged)
    elif e.get('black'):
        run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=black:s={W}x{H}:r={FPS}', '-frames:v', str(nfr), '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', fn])
    elif e.get('card'):
        run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/cards/{e["card"]}.mp4', '-vf', f'fps={FPS}', '-frames:v', str(nfr), '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', fn])
    else:
        need = e['d'] * e['speed']; inp, sw, sh = src_input(e['src'], e['s_in'], need)
        s = max(W / sw, H / sh) * e['zoom']; vw, vh = int(np.ceil(sw * s / 2) * 2), int(np.ceil(sh * s / 2) * 2)
        x, y = int((vw - W) * e['fx']), int((vh - H) * e['fy'])
        speed = f'setpts=PTS/{e["speed"]:.4f}'
        smooth = f',minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1' if e['speed'] < .8 else f',fps={FPS}'
        drift = f',crop={W}:{H}:{x}:{y}'
        vf = f'trim=duration={need + .2:.3f},{speed}{smooth},scale={vw}:{vh}:flags=lanczos{drift},{match(e["src"], e["s_in"], need, e["bw"])},tpad=stop_mode=clone:stop_duration=0.5,setsar=1'   # never run short at a clip's tail
        run(['ffmpeg', '-v', 'error', '-y', *inp, '-an', '-vf', vf, '-frames:v', str(nfr), '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', '-r', str(FPS), fn])
    got = int(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', fn], capture_output=True, text=True).stdout.strip())
    if got != nfr: raise SystemExit(f'piece {i} has {got} frames, expected {nfr} ({e})')
    pieces.append(fn)
with open(f'{WORK}/concat.txt', 'w') as f: f.write(''.join(f"file '{p}'\n" for p in pieces))
run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{WORK}/concat.txt', '-c', 'copy', f'{WORK}/cut.mp4'])

# ---------------- finishing: film overlays, black-frame hits, letterbox, grain ----------------
fb = f'{WORK}/cards/burn.mp4'; ll = f'{WORK}/cards/leak.mp4'; ab = f'{WORK}/cards/abj.mp4'; dt = f'{WORK}/cards/date.mp4'   # ab: ABJ CITY / STAND UP over the gate   # own light passes on black: no stock footage of people
pk = '+'.join(f'.22*exp(-(t-{t:.3f})/.05)*gte(t,{t:.3f})' for t in BLACKS)   # the hits flash the picture hot for a couple of frames
LOOK = ("curves=all='0/0.022 0.18/0.14 0.5/0.5 0.78/0.81 1/0.955',"            # filmic toe and shoulder
        "colorbalance=rs=-0.035:bs=0.045:rh=0.045:bh=-0.045,"   # one shared split-tone: cool shadows, warm highlights
        "eq=saturation=0.88,vignette=angle=PI/5.5")
fin = (f"[0:v]eq=brightness='{pk}':eval=frame,{LOOK},format=gbrp,split[g1][g2];"
       f"[g2]curves=all='0/0 0.72/0 1/1',gblur=sigma=28[bloom];[g1][bloom]blend=all_mode=screen:all_opacity=0.28[v0];"
       f"[1:v]trim=0:0.8,setpts=PTS-STARTPTS+22.75/TB,fps={FPS},format=gbrp,colorlevels=romax=0.85:gomax=0.85:bomax=0.85[fb1];"
       f"[1:v]trim=0:0.8,setpts=PTS-STARTPTS+33.6/TB,fps={FPS},format=gbrp,colorlevels=romax=0.85:gomax=0.85:bomax=0.85[fb2];"
       f"[2:v]trim=0:2.2,setpts=PTS-STARTPTS+10.9/TB,fps={FPS},format=gbrp,colorlevels=romax=0.6:gomax=0.6:bomax=0.6[ll1];"
       f"[v0][fb1]blend=all_mode=screen:shortest=0:repeatlast=0:eof_action=pass[v1];"
       f"[v1][fb2]blend=all_mode=screen:eof_action=pass[v2];"
       f"[v2][ll1]blend=all_mode=screen:eof_action=pass[v3a];"
       f"[3:v]trim=0:3.6,setpts=PTS-STARTPTS+11.0/TB,fps={FPS},format=gbrp,split[ab1][ab2];"   # soft shadow pressed into the picture, then the type
       f"[ab2]gblur=sigma=24,negate,colorlevels=romin=0.38:gomin=0.38:bomin=0.38[abs];"
       f"[v3a][abs]blend=all_mode=multiply:eof_action=pass[v3b];[v3b][ab1]blend=all_mode=screen:eof_action=pass[v3c];"
       f"[4:v]trim=0:1.8,setpts=PTS-STARTPTS+21.2/TB,fps={FPS},format=gbrp,split[dt1][dt2];"   # the hashtag and date over the gate, same treatment
       f"[dt2]gblur=sigma=18,negate,colorlevels=romin=0.3:gomin=0.3:bomin=0.3[dts];"
       f"[v3c][dts]blend=all_mode=multiply:eof_action=pass[v3d];[v3d][dt1]blend=all_mode=screen:eof_action=pass[v3];"
       f"[v3]noise=alls=5:allf=t" + (f",drawbox=x=0:y=0:w={W}:h={BAR}:color=black:t=fill,drawbox=x=0:y={H - BAR}:w={W}:h={BAR}:color=black:t=fill" if BAR else '') + ",format=yuv420p[v]")
run(['ffmpeg', '-v', 'error', '-y', '-i', f'{WORK}/cut.mp4', '-itsoffset', '0', '-i', fb, '-i', ll, '-i', ab, '-i', dt, '-filter_complex', fin, '-map', '[v]', '-t', str(DUR),
     '-c:v', 'libx264', '-preset', 'slow', '-crf', '15', '-r', str(FPS), f'{WORK}/picture.mp4'])
json.dump({'blacks': BLACKS, 'breath': BREATH, 'edl': EDL}, open(f'{WORK}/edl.json', 'w'), indent=1)
print('picture done; breath at', round(BREATH, 3), 'blacks', [round(x, 3) for x in BLACKS])
