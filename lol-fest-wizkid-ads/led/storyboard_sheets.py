"""Assemble keyframe stills into labelled storyboard sheets (one JPG per animation)."""
import sys, os, glob, re, json
from PIL import Image, ImageDraw, ImageFont
src, out = sys.argv[1], sys.argv[2]
TITLES = json.load(open(os.path.join(os.path.dirname(__file__), 'titles.json')))
FONT = os.path.join(os.path.dirname(__file__), '..', 'assets', 'fonts')
def font(sz):
    for f in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
F1, F2 = font(34), font(22)
groups = {}
for f in sorted(glob.glob(os.path.join(src, '*.jpg'))):
    m = re.match(r'(.+)_(\d+\.\d+)\.jpg$', os.path.basename(f)); groups.setdefault(m.group(1), []).append((float(m.group(2)), f))
for key, fr in groups.items():
    fr.sort(); W = 2496; ims = [Image.open(f).convert('RGB') for _, f in fr]; h = int(ims[0].height * W / ims[0].width)
    title = TITLES.get(key, key)
    S = Image.new('RGB', (W, 90 + len(ims) * (h + 44)), (18, 16, 15)); d = ImageDraw.Draw(S)
    d.text((24, 26), title, font=F1, fill=(246, 184, 119))
    labels = ['IMAG L', 'FINGER L', 'SIDE L', 'MID', 'SIDE R', 'FINGER R', 'IMAG R']; xs = [0, 1280, 1664, 3712, 6272, 8320, 8704, 9984]
    for i, ((t, _), im) in enumerate(zip(fr, ims)):
        y = 90 + i * (h + 44)
        d.text((24, y + 8), f'{t:05.2f} s', font=F2, fill=(255, 243, 226))
        for k, lab in enumerate(labels): d.text((int((xs[k] + xs[k + 1]) / 2 / 9984 * W) - 40, y + 10), lab, font=F2, fill=(150, 140, 130))
        S.paste(im.resize((W, h), Image.LANCZOS), (0, y + 40))
    S.save(os.path.join(out, f'STORYBOARD_{title.split(" ")[0]}.jpg'), quality=88)
print(len(groups), 'storyboards')
