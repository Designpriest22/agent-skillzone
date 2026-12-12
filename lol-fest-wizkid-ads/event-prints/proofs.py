# python3 proofs.py <preview_dir> <out_dir>  -- proof sheets: all banners to one scale, and each box as a net (front | side | back | side)
import glob, sys
from PIL import Image, ImageDraw, ImageFont
P, O = sys.argv[1], sys.argv[2]
F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
BG, TXT = (28, 26, 24), (246, 217, 184)
ft = 40
items = [('BANNER_40x10_PANORAMA', '40 x 10 ft'), ('BANNER_30x10_A_SUNBURST', '30 x 10 ft  A'), ('BANNER_30x10_B_AFRO_PATTERN', '30 x 10 ft  B'),
         ('BANNER_30x10_C_STEP_AND_REPEAT', '30 x 10 ft  C'), ('BANNER_20x10_A_EQUALIZER', '20 x 10 ft  A'), ('BANNER_20x10_B_SOUNDWAVES', '20 x 10 ft  B')]
sh = Image.new('RGB', (40 * ft + 120, len(items) * (10 * ft + 80) + 60), BG); d = ImageDraw.Draw(sh); y = 40
for n, l in items:
    im = Image.open(f'{P}/{n}.png').convert('RGB'); im = im.resize((int(im.width / im.height * 10 * ft), 10 * ft), Image.LANCZOS)
    d.text((60, y), l, font=F(26), fill=TXT); sh.paste(im, (60, y + 40)); y += 10 * ft + 80
sh.save(f'{O}/00_PROOF_BANNERS.jpg', quality=88)
ft = 60; cw = 12 * ft + 5 * 6
sh = Image.new('RGB', (3 * cw + 4 * 60, 2 * (8 * ft + 110) + 40), BG); d = ImageDraw.Draw(sh)
for i in range(6):
    fp = glob.glob(f'{P}/BOX{i + 1}_*FRONT*.png')[0]
    f = Image.open(fp).convert('RGB').resize((4 * ft, 8 * ft), Image.LANCZOS)
    s = Image.open(glob.glob(f'{P}/BOX{i + 1}_*SIDE*.png')[0]).convert('RGB').resize((2 * ft, 8 * ft), Image.LANCZOS)
    x0, y0 = 60 + (i % 3) * (cw + 60), 40 + (i // 3) * (8 * ft + 110)
    d.text((x0, y0), fp.split('/')[-1].split('_FRONT')[0].replace('_', ' ') + '   (front | side | back | side)', font=F(22), fill=TXT)
    x = x0
    for im in (f, s, f, s): sh.paste(im, (x, y0 + 40)); x += im.width + 6
sh.save(f'{O}/00_PROOF_BOXES.jpg', quality=88)
