#!/usr/bin/env python3
"""Red Vision lineup flyer with talent photos (4:5, 1080x1350).
usage: PHOTO_DIR=<folder of talent photos> lineup_photo.py <outdir> [sheet]
Photos are not kept in the repo. 'sheet' writes a crop check sheet instead of the flyer.
"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
OUTDIR = sys.argv[1]; MODE = sys.argv[2] if len(sys.argv) > 2 else 'flyer'
sys.argv = [sys.argv[0], '1080', '1350', OUTDIR]
src = open(D + '/lineup.py').read().split("\nif __name__ == '__main__':")[0]
ns = {'__file__': D + '/lineup.py', '__name__': 'lineup_photo'}
exec(compile(src, D + '/lineup.py', 'exec'), ns)
globals().update({k: v for k, v in ns.items() if not k.startswith('__')})
from PIL import ImageOps, ImageDraw, ImageFilter
import pillow_heif; pillow_heif.register_heif_opener()
import pillow_jxl  # noqa: F401  (registers .jxl)

PD = os.environ.get('PHOTO_DIR', '/nonexistent') + '/'
# name on flyer -> (file, crop centre x, crop centre y, crop height)  fractions of the source image
PH = {
    'EESKAY': ('EESKAY.png', .46, .30, .50), 'OCTOBERSRICH': ('OctobersRich.png', .40, .44, .85),
    'PSYCHO YP': ('Psycho YP.jpg', .50, .33, .50), 'REEPLAY': ('REEPLAY.jpg', .50, .31, .50),
    'SUONO SAI': ('Suono Sai.jpg', .50, .25, .45), 'STRAFFITI': ('Straffitti.jpg', .48, .29, .38),
    'FATBOY E': ('Fatboy E.jpg', .50, .42, .70), 'SMADA': ('SMADA.png', .48, .37, .60),
    'STAR LHINZ': ('Star_lhinz.jpg', .42, .32, .50), 'DR KELLS': ('Dr kells .jpg', .50, .33, .55),
    'JESUS BOYS': ('JESUS BOYS', .50, .50, .55), 'TOBII WTW': ('TOBII WTW.png', .38, .45, .70),
    'RHIA B': ('RHIA BELLO.jpg', .57, .42, .45), 'MONSTARR BOI': ('Monstarrboi .jpg', .49, .40, .50),
    'QIIQII': ('Qiqii.jpg', .57, .33, .45), 'KAARTOON.K': ('Kaartoon.k.png', .62, .50, .38),
    'DJ MONO P': ('DJ MONO P.jxl', .52, .40, .75), 'RICHMOND DJ': ('Richmond DJ', .48, .35, .55),
    'DJ ROOMIE': ('DJ ROOMIE.jpg', .52, .38, .55), 'PIIZII': ('PIIZII.JPG.jpg', .50, .42, .55),
    'DJ DAVIDSON': ('DAVIDSON.heic', .50, .35, .50), 'KING GEORGE': ('KINGEORGE .jpg', .40, .32, .50),
    'DJ MARSHALL TPE': ('DJ MARSHALL TPE.png', .50, .38, .50), 'ZINO': ('ZINO.jpg', .50, .30, .50),
    'SOUND': ('SOUND.jpg', .47, .32, .50), 'GOODY': ('GOODY.jpg', .42, .30, .35),
    'OBEY': ('OBEY THE HYPEMAN .jpg', .56, .37, .50), 'MOB': ('MOB .jpg', .35, .30, .40),
    'UNCLE WALES': ('UNCLE WALES.jpg', .55, .30, .40), 'SWAGGER P': ('SWAGGER P__sos.jpg', .50, .25, .40),
    'LAMBA': ('Lamba .heic', .49, .35, .35),
    'HUNCHOBABZ': ('HUNCHOBABZ.jpg', .66, .31, .36), 'SMILEY & SKINNY': ('SmileySkinny_.jpg', .47, .40, .80),
    'NAPOLEON TBFI': ('Napoleon_TBFI.jpg', .40, .31, .40), 'VICE VERSA': ('Vice_Versa_.jpg', .50, .33, .62),
    'FLOWKEY': ('FLOWKEY.jpg', .55, .33, .50),
    'RUGER': ('RUGER.jpg', .45, .30, .56), '6UFF': ('6UFF.jpg', .50, .30, .50), 'JUNO': ('JUNO.jpg', .50, .30, .50),
    'XL': ('XL.jpg', .51, .60, .40), 'FAZI': ('FAZI.jpg', .46, .54, .40), 'CHIPIOTHESPIRIT': ('CHIPIOTHESPIRIT.jpg', .47, .44, .48),
    'DJ MACQUEEN': ('DJ_MACQUEEN.jpg', .50, .30, .50), 'SHAGBA': ('SHAGBA.jpg', .44, .24, .40),
}
NEW_ARTISTS = ['JUNO', 'XL', 'FAZI', 'CHIPIOTHESPIRIT', 'HUNCHOBABZ', 'SMILEY & SKINNY', 'NAPOLEON TBFI', 'VICE VERSA', 'SHAGBA']
ARTISTS = ['RUGER', '6UFF'] + ARTISTS + [n for n in NEW_ARTISTS if n not in ARTISTS]
HEADLINE = [['RUGER', '6UFF', 'EESKAY'], ['OCTOBERSRICH', 'PSYCHO YP', 'REEPLAY']]
NEW_DJS = ['DJ MACQUEEN', 'FLOWKEY']
DJS = DJS + [n for n in NEW_DJS if n not in DJS]
ASPECT = 0.8  # tile photo w/h

def load_crop(name, w):
    f, cx, cy, ch = PH[name]
    im = ImageOps.exif_transpose(Image.open(PD + f)).convert('RGB')
    h = im.height * ch; cw = h * ASPECT
    x0 = min(max(0, im.width * cx - cw / 2), im.width - cw); y0 = min(max(0, im.height * cy - h / 2), im.height - h)
    return im.crop((int(x0), int(y0), int(x0 + cw), int(y0 + h))).resize((int(w), int(w / ASPECT)), Image.LANCZOS)

def grade(im):
    """Red vision duotone (black -> deep red -> red -> white) with a little natural colour kept."""
    a = np.asarray(im).astype(np.float32) / 255
    lum = a[..., 0] * 0.3 + a[..., 1] * 0.55 + a[..., 2] * 0.15
    lo, hi = np.percentile(lum, 2), np.percentile(lum, 99.5)   # per-photo levels so dark shots read
    lum = np.clip((lum - lo) / max(hi - lo, 0.2), 0, 1)
    med = np.median(lum); g = np.clip(np.log(0.45) / np.log(max(med, 0.05)), 0.45, 1.1)
    lum = lum ** g
    stops = np.array([[0.02, 0.0, 0.0], [0.38, 0.02, 0.03], [0.92, 0.16, 0.12], [1.0, 0.93, 0.88]])
    pos = np.array([0.0, 0.35, 0.7, 1.0])
    out = np.stack([np.interp(lum, pos, stops[:, c]) for c in range(3)], -1)
    out = out * 0.85 + a * 0.15
    return Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))

def chamfer_mask(w, h, c):
    m = Image.new('L', (w, h), 0)
    ImageDraw.Draw(m).polygon([(c, 0), (w, 0), (w, h - c), (w - c, h), (0, h), (0, c)], fill=255)
    return m

def tile(name, w, big=False):
    w = int(w); ph_h = int(w / ASPECT); lab = int(w * (0.24 if big else 0.27)); c = int(w * 0.12)
    hgt = ph_h + lab
    out = Image.new('RGBA', (w, hgt), (0, 0, 0, 0))
    photo = grade(load_crop(name, w)).convert('RGBA')
    # scanlines + bottom fade into the label
    arr = np.asarray(photo).astype(np.float32)
    sl = (np.arange(ph_h) // max(2, w // 90) % 2 == 0)[:, None, None]; arr[..., :3] *= np.where(sl, 0.9, 1.0)
    fade = np.clip((np.arange(ph_h) / ph_h - 0.72) / 0.28, 0, 1)[:, None, None]; arr[..., :3] *= (1 - 0.65 * fade)
    photo = Image.fromarray(arr.astype(np.uint8), 'RGBA')
    card = Image.new('RGBA', (w, hgt), (10, 6, 6, 255)); card.alpha_composite(photo, (0, 0))
    # name label
    tm = fit(name, 'anton', int(w * 0.8), int(lab * 0.66), 0.02)
    card.alpha_composite(solid(tm, WHT), ((w - tm.width) // 2, ph_h + (lab - tm.height) // 2 - int(lab * 0.04)))
    m = chamfer_mask(w, hgt, c)
    out.paste(card, (0, 0), m)
    # frame: white keyline, red for headliners
    d = ImageDraw.Draw(out); t = max(2, int(w * (0.022 if big else 0.012)))
    col = (255, 40, 40, 255) if big else (255, 255, 255, 230)
    d.line([(c, 0), (w - 1, 0), (w - 1, hgt - c), (w - c, hgt - 1), (0, hgt - 1), (0, c), (c, 0)], fill=col, width=t, joint='curve')
    d.line([(0, ph_h), (w, ph_h)], fill=col, width=max(1, t // 2))
    if big:
        g = out.getchannel('A').filter(ImageFilter.GaussianBlur(w * 0.05))
        glow = solid(g.point(lambda v: v * 0.55), (255, 20, 20)); pad = int(w * 0.12)
        big_im = Image.new('RGBA', (w + pad * 2, hgt + pad * 2), (0, 0, 0, 0))
        gl = Image.new('RGBA', big_im.size, (0, 0, 0, 0)); gl.alpha_composite(glow, (pad, pad))
        big_im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(w * 0.04))); big_im.alpha_composite(out, (pad, pad))
        big_im._pad = pad; return big_im
    out._pad = 0; return out

def row(names, w, gap, big=False):
    ts = [tile(n, w, big) for n in names]
    pad = ts[0]._pad
    return hcat(ts, gap, [2 * pad] * len(ts))

def photo_bill(px=200):
    TW = 2400   # working width of the bill block
    gap = int(TW * 0.012)
    hl = [n for r in HEADLINE for n in r]
    rest = [n for n in ARTISTS if n not in hl]
    blocks = []
    blocks.append(r_header('ARTISTS', TW, int(px * 0.62)))
    nh = len(hl); blocks.append(row(hl, (TW - (nh - 1) * gap * 1.6) / nh * 0.98, int(gap * 1.6), big=True))
    for r in even_rows(rest, 3 if len(rest) > 14 else 2): blocks.append(row(r, (TW - (len(r) - 1) * gap) / len(r), gap))
    for label, names in (('DJS', DJS), ('HYPEMEN', HYPE)):
        blocks.append(Image.new('RGBA', (1, int(px * 0.2)), (0, 0, 0, 0)))
        blocks.append(r_header(label, TW, int(px * 0.62)))
        n = max(8, len(names)); blocks.append(row(names, (TW - (n - 1) * gap) / n, gap))
    return vcat(blocks, int(px * 0.16))

def lineup_photo():
    yy = np.linspace(0, 1, H)[:, None, None]
    base = np.array([150, 8, 10]) * (1 - yy) + np.array([40, 0, 2]) * yy
    base = np.broadcast_to(base, (H, W, 3)).copy()
    cv = Image.fromarray(grunge_bg(np.clip(base, 0, 255).astype(np.uint8), 23)).convert('RGBA')
    hd = red_vision(scaled(HEAD, w=int(W * 1.1)))
    put(cv, hd, W / 2, H * 0.42)
    cv = shade_band(cv, 0.16, 0.74, 0.45)
    put(cv, scaled(KAL, w=int(W * 0.1)), W / 2, H * 0.028)
    put(cv, bold_text(fit('ODUMODUBLVCK', 'anton', int(W * 0.84), int(H * 0.07), 0.01), WHT, 0.04, 0.06), W / 2, H * 0.1)
    b = fit_into(photo_bill(), W * 0.96, H * 0.645)
    put(cv, b, W / 2, H * 0.142 + b.height / 2)
    # tighter footer than the names flyer, same items
    put(cv, scaled(TITLE, w=int(W * 0.44)), W / 2, H * 0.818)
    put(cv, poster_date(W * 0.36), W / 2, H * 0.862)
    put(cv, solid(fit('GET TICKETS AT', 'inter_m', int(W * 0.16), track=0.06), GREY), W / 2, H * 0.886)
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_sb', int(W * 0.44), track=0.06), WHT), W / 2, H * 0.904)
    put(cv, solid(fit('OLD PARADE GROUND ABUJA', 'inter_sb', int(W * 0.36), track=0.03), PINK), W / 2, H * 0.927)
    put(cv, sponsors(W * 0.5), W / 2, H * 0.965)
    arr = np.array(cv).astype(np.float32)
    sl = (np.arange(H) // max(2, int(3 * u)) % 2 == 0)[:, None, None]
    arr[..., :3] *= np.where(sl, 0.93, 1.0)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    os.makedirs(OUTDIR, exist_ok=True)
    if MODE == 'sheet':
        names = list(PH); ts = [tile(n, 300) for n in names]
        cols = 8; rows_ = [ts[i:i + cols] for i in range(0, len(ts), cols)]
        vcat([hcat(r, 12) for r in rows_], 12).save(os.path.join(OUTDIR, 'crop_sheet.png')); print('sheet'); sys.exit()
    im = lineup_photo().convert('RGB').resize((1080, 1350), Image.LANCZOS)
    p = os.path.join(OUTDIR, 'ROTM_LINEUP_PHOTO_4x5_1080x1350.png'); im.save(p); print('saved', p)
