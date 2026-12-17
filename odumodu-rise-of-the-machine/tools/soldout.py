"""SOLD OUT flyer for a ticket tier, three styles, in the talent-flyer look.

usage: TIER='STANDARD' WAVE='WAVE 1' SPONS=spons_nospade.png python3 soldout.py <w> <h> <outdir> [A,B,C]
"""
import os, sys
os.environ.setdefault('TALENT_DIR', '/tmp')
D = os.path.dirname(os.path.abspath(__file__))
src = open(D + '/talent.py').read().split("if __name__ == '__main__':")[0]
exec(compile(src, D + '/talent.py', 'exec'))

TIER = os.environ.get('TIER', 'STANDARD'); WAVE = os.environ.get('WAVE', 'WAVE 1')
OUT = sys.argv[3]; os.makedirs(OUT, exist_ok=True)
STY = (sys.argv[4] if len(sys.argv) > 4 else 'A,B,C').split(',')


def rot(im, deg):
    return im.rotate(deg, resample=Image.BICUBIC, expand=True)


def grit(im, seed, amt=0.45):
    """eat holes into a layer's alpha like a worn rubber stamp."""
    a = np.array(im).astype(np.float32)
    r = np.random.default_rng(seed)
    h, w = a.shape[:2]
    n = cv2.resize(r.random((h // 6 + 1, w // 6 + 1)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    f = cv2.resize(r.random((h // 2 + 1, w // 2 + 1)).astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)
    k = np.clip((n * 0.6 + f * 0.4 - amt) * 6, 0, 1)
    a[..., 3] *= 0.25 + 0.75 * k
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def stamp(w, seed, col=(244, 240, 234, 255), plate=True):
    """double-border rubber stamp reading SOLD OUT."""
    t = fit('SOLD OUT', 'anton', int(w * 0.84), track=0.02)
    pad = int(t.height * 0.32); b = max(6, int(t.height * 0.09)); g = int(b * 0.9)
    bw, bh = t.width + 2 * (pad + 2 * b + g), t.height + 2 * (pad + 2 * b + g)
    st = Image.new('RGBA', (bw, bh), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    if plate: d.rectangle([0, 0, bw - 1, bh - 1], fill=(14, 6, 8, 215))
    d.rectangle([0, 0, bw - 1, bh - 1], outline=col, width=b)
    d.rectangle([b + g, b + g, bw - 1 - b - g, bh - 1 - b - g], outline=col, width=max(3, b // 2))
    st.alpha_composite(solid(t, col[:3]), ((bw - t.width) // 2, (bh - t.height) // 2))
    return grit(st, seed)


def tier_block(maxw, maxh, col=WHT):
    a = fit(TIER, 'anton', maxw, int(maxh * 0.62))
    bx = boxed(fit(WAVE, 'archivo', int(maxw * 0.5), int(maxh * 0.26), track=0.12), WHT, RED, int(maxh * 0.06), int(maxh * 0.035))
    g = int(maxh * 0.05)
    out = Image.new('RGBA', (max(a.width, bx.width), a.height + g + bx.height), (0, 0, 0, 0))
    out.alpha_composite(shadowed(a, col, (40, 4, 6), max(2, int(a.height * 0.025))), ((out.width - a.width) // 2, 0))
    out.alpha_composite(bx, ((out.width - bx.width) // 2, a.height + g))
    return out


def head_layer(w, dim=1.0):
    hd = scaled(HEAD, w=int(w))
    if dim < 1:
        a = np.array(hd).astype(np.float32); a[..., :3] *= dim; hd = Image.fromarray(a.astype(np.uint8), 'RGBA')
    return hd


def style_A():   # stamp: cyborg head centre, tier on top, rubber stamp slammed across
    cv = machine_bg(91)
    tb = tier_block(int(W * 0.84), int(H * 0.2))
    put(cv, tb, W / 2, H * 0.105 + tb.height / 2 + H * 0.02)
    hd = head_layer(W * 0.74)
    cy = H * 0.505
    halo, _ = head_halo(hd, op=0.6); put(cv, halo, W / 2, cy); put(cv, hd, W / 2, cy)
    put(cv, rot(stamp(int(W * 0.7), 5), 9), W / 2, H * 0.53)
    footer(cv)
    return cv


def style_B():   # shutdown: head powered down behind, giant glitched SOLD OUT with hazard bars
    cv = machine_bg(17)
    hd = head_layer(W * 0.98, dim=0.45)
    put(cv, hd, W / 2, H * 0.43)
    tb = tier_block(int(W * 0.7), int(H * 0.16))
    put(cv, tb, W / 2, H * 0.115 + tb.height / 2 + H * 0.015)
    # hazard band
    bh = int(H * 0.2); band = Image.new('RGBA', (int(W * 1.3), bh), (12, 10, 10, 235)); d = ImageDraw.Draw(band)
    s = int(bh * 0.16)
    for x in range(-bh, band.width + bh, s * 2):
        d.polygon([(x, 0), (x + s, 0), (x + s - s * 0.9, s * 0.55), (x - s * 0.9, s * 0.55)], fill=RED)
        d.polygon([(x, bh), (x + s, bh), (x + s + s * 0.9, bh - s * 0.55), (x + s * 0.9, bh - s * 0.55)], fill=RED)
    t = fit('SOLD OUT', 'anton', int(W * 0.86), int(bh * 0.62), track=0.02)
    tt = solid(t, WHT)
    # rgb split + slices
    arr = np.array(tt).astype(np.float32); sh = max(4, int(W * 0.006))
    r_ = np.roll(arr, -sh, 1); c_ = np.roll(arr, sh, 1)
    comp = np.zeros_like(arr)
    comp[..., 0] = np.maximum(arr[..., 0] * arr[..., 3] / 255, r_[..., 3] * 0.95)
    comp[..., 1] = arr[..., 1] * arr[..., 3] / 255
    comp[..., 2] = np.maximum(arr[..., 2] * arr[..., 3] / 255, c_[..., 3] * 0.35)
    comp[..., 3] = np.maximum(arr[..., 3], np.maximum(r_[..., 3], c_[..., 3]) * 0.9)
    rng = np.random.default_rng(3)
    for _ in range(5):
        y0 = int(rng.uniform(0.1, 0.85) * comp.shape[0]); hh = int(rng.uniform(0.03, 0.08) * comp.shape[0])
        comp[y0:y0 + hh] = np.roll(comp[y0:y0 + hh], int(rng.uniform(-0.03, 0.03) * W), 1)
    tt = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8), 'RGBA')
    band.alpha_composite(tt, ((band.width - tt.width) // 2, (bh - tt.height) // 2))
    put(cv, rot(band, 7), W / 2, H * 0.5)
    glow(cv, int(W * 0.5), int(H * 0.5), int(W * 0.5), 0.25)
    footer(cv)
    return cv


def style_C():   # echo: SOLD OUT repeated in outline rows behind the head, tier ticket struck through
    cv = machine_bg(53)
    row = fit('SOLD OUT', 'anton', int(W * 0.96), int(H * 0.095), track=0.02)
    ol = outline(row, (235, 60, 64), max(2, int(row.height * 0.02)))
    n = 6; y0 = H * 0.3; gap = row.height * 1.02
    for i in range(n):
        y = y0 + i * gap
        lay = ol if i != 0 else solid(row, (225, 14, 26))
        a = np.array(lay).astype(np.float32); a[..., 3] *= (1.0 if i == 0 else 0.55); lay = Image.fromarray(a.astype(np.uint8), 'RGBA')
        put(cv, lay, W / 2, y)
    hd = head_layer(W * 0.52)
    cy = H * 0.545
    halo, _ = head_halo(hd, op=0.6); put(cv, halo, W / 2, cy); put(cv, hd, W / 2, cy)
    # ticket card
    tb = tier_block(int(W * 0.46), int(H * 0.1))
    pw, ph = tb.width + int(W * 0.09), tb.height + int(H * 0.035)
    card = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(card)
    nr = int(ph * 0.14)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], radius=int(ph * 0.08), fill=(14, 10, 10, 240), outline=WHT, width=max(3, int(ph * 0.025)))
    for x in (0, pw):
        d.ellipse([x - nr, ph / 2 - nr, x + nr, ph / 2 + nr], fill=(0, 0, 0, 0))
    card.alpha_composite(tb, ((pw - tb.width) // 2, (ph - tb.height) // 2))
    d = ImageDraw.Draw(card)
    d.line([(int(pw * 0.03), int(ph * 0.78)), (int(pw * 0.97), int(ph * 0.22))], fill=(232, 12, 24, 255), width=max(6, int(ph * 0.07)))
    put(cv, rot(card, -4), W / 2, H * 0.125 + ph / 2)
    footer(cv)
    return cv


for s in STY:
    cv = {'A': style_A, 'B': style_B, 'C': style_C}[s]()
    grain(cv, 5)
    fn = f'{OUT}/ROTM_SOLDOUT_{TIER.replace(" ", "-")}_{WAVE.replace(" ", "-")}_{s}_4x5_{SW}x{SH}.png'
    cv.convert('RGB').resize((SW, SH), Image.LANCZOS).save(fn)
    print('saved', fn)
