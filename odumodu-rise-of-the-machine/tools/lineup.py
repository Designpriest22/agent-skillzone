#!/usr/bin/env python3
"""Full-lineup talent flyer concepts for ODUMODUBLVCK: Rise of the Machine.
usage: lineup.py <w> <h> <outdir> [A,B,C]   (reuses the talent.py helpers; SPONS env picks the sponsor strip)
"""
import sys, os
D = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault('TALENT_DIR', '/nonexistent'); os.environ.setdefault('CUT_DIR', '/nonexistent')
src = open(D + '/talent.py').read().split("if __name__ == '__main__':")[0]
exec(compile(src, D + '/talent.py', 'exec'))

LINEUP = ['DAVIDSON', 'DJ MARSHALL TPE', 'DJ MONO P', 'DJ ROOMIE', 'DR KELLS', 'GOODY', 'JESUS BOYS', 'KINGEORGE',
          'LAMBA', 'MOB', 'MONSTARRBOI', 'OBEY THE HYPEMAN', 'OCTOBERSRICH', 'PIIZII', 'PSYCHO YP', 'QIQII',
          'RHIA BELLO', 'SOUND', 'STRAFFITTI', 'SUONO SAI', 'SWAGGER P', 'TOBII WTW', 'UNCLE WALES', 'ZINO']
GREY = (232, 228, 226)

def head_layer(w):
    hd = scaled(HEAD, w=int(w))
    halo, pad = head_halo(hd, op=0.65)
    return hd, halo

def headliner(maxw, maxh):
    return shadowed(fit('ODUMODUBLVCK', 'anton', int(maxw), int(maxh)), GREY, (40, 4, 6), max(2, int(maxh * 0.03)))

def row_image(names, px, sep_col=PRED, cols=(WHT, PINK)):
    """One line of names joined by red stars; colours alternate so neighbours separate."""
    ms = []
    for i, n in enumerate(names):
        if i:
            ms.append(star(int(px * 0.42), sep_col))
        ms.append(solid(mask(n, 'anton', px, 0.02), cols[i % 2]))
    gap = int(px * 0.28)
    hh = max(m.height for m in ms)
    out = Image.new('RGBA', (sum(m.width for m in ms) + gap * (len(ms) - 1), hh), (0, 0, 0, 0))
    x = 0
    for m in ms:
        out.alpha_composite(m, (x, (hh - m.height) // 2)); x += m.width + gap
    return out

def pack_rows(names, n_rows):
    """Greedy split into n_rows lines of similar character length."""
    total = sum(len(n) + 3 for n in names); target = total / n_rows
    rows, cur, ln = [], [], 0
    for n in names:
        if cur and ln + len(n) > target * 1.08 and len(rows) < n_rows - 1:
            rows.append(cur); cur, ln = [], 0
        cur.append(n); ln += len(n) + 3
    rows.append(cur)
    return rows

def name_block_rows(names, n_rows, maxw, maxh):
    rows = [row_image(r, 200) for r in pack_rows(names, n_rows)]
    px_scale = min(maxw / max(r.width for r in rows), maxh / (sum(r.height for r in rows) * 1.32))
    rows = [r.resize((int(r.width * px_scale), int(r.height * px_scale)), Image.LANCZOS) for r in rows]
    g = int(rows[0].height * 0.32)
    out = Image.new('RGBA', (int(maxw), sum(r.height for r in rows) + g * (len(rows) - 1)), (0, 0, 0, 0))
    y = 0
    for r in rows:
        out.alpha_composite(r, ((out.width - r.width) // 2, y)); y += r.height + g
    return out

def lower_footer(cv, top=0.735):
    """Same information as the single talent flyers, packed below the lineup."""
    put(cv, scaled(TITLE, w=int(W * 0.62)), W / 2, H * top)
    put(cv, poster_date(W * 0.5), W / 2, H * (top + 0.066))
    put(cv, solid(fit('GET TICKETS AT', 'inter_m', int(W * 0.22), track=0.06), GREY), W / 2, H * (top + 0.101))
    put(cv, solid(fit('ODUMODUBLVCK.MYFLEXTICKETS.COM', 'inter_sb', int(W * 0.56), track=0.06), WHT), W / 2, H * (top + 0.125))
    put(cv, solid(fit('OLD PARADE GROUND ABUJA', 'inter_sb', int(W * 0.48), track=0.03), PINK), W / 2, H * (top + 0.155))
    put(cv, sponsors(W * 0.62), W / 2, H * 0.955)

# ---------------------------------------------------------------- A: headliner + festival bill
def lineup_A():
    cv = red_bg(41)
    put(cv, scaled(KAL, w=int(W * 0.16)), W / 2, H * 0.05)
    hd, halo = head_layer(W * 0.48)
    hy = H * 0.265
    put(cv, halo, W / 2, hy); put(cv, hd, W / 2, hy)
    nm = headliner(W * 0.86, H * 0.095)
    put(cv, nm, W / 2, H * 0.405)
    put(cv, name_block_rows(LINEUP, 7, W * 0.88, H * 0.215), W / 2, H * 0.565)
    lower_footer(cv)
    return cv

# ---------------------------------------------------------------- B: head centre, names in two columns
def column(names, maxw, maxh, align):
    ms = [solid(fit(n, 'anton', int(maxw), int(maxh / len(names) * 0.62), 0.02), WHT if i % 2 == 0 else PINK) for i, n in enumerate(names)]
    hgt = max(m.height for m in ms)
    ms = [m if m.height >= hgt * 0.98 else m for m in ms]
    step = maxh / len(names)
    out = Image.new('RGBA', (int(maxw), int(maxh)), (0, 0, 0, 0))
    for i, m in enumerate(ms):
        h0 = int(step * 0.62)
        m = scaled(m, h=h0) if m.height > h0 else m
        if m.width > maxw: m = scaled(m, w=int(maxw))
        x = 0 if align == 'l' else int(maxw - m.width)
        out.alpha_composite(m, (x, int(i * step + (step - m.height) / 2)))
        # thin red rule under each name toward the head
        ry = int(i * step + step * 0.9)
        rl = Image.new('RGBA', (int(maxw * 0.18), max(2, int(step * 0.03))), PRED + (255,))
        out.alpha_composite(rl, (0 if align == 'l' else int(maxw - rl.width), ry))
    return out

def lineup_B():
    cv = red_bg(57)
    put(cv, scaled(KAL, w=int(W * 0.16)), W / 2, H * 0.05)
    put(cv, headliner(W * 0.86, H * 0.095), W / 2, H * 0.16)
    hd, halo = head_layer(W * 0.62)
    hy = H * 0.43
    put(cv, halo, W / 2, hy); put(cv, hd, W / 2, hy)
    half = len(LINEUP) // 2
    cw, ch = W * 0.3, H * 0.5
    ch = H * 0.48
    put(cv, column(LINEUP[:half], cw, ch, 'l'), W * 0.05 + cw / 2, H * 0.215 + ch / 2)
    put(cv, column(LINEUP[half:], cw, ch, 'r'), W * 0.95 - cw / 2, H * 0.215 + ch / 2)
    lower_footer(cv)
    return cv

# ---------------------------------------------------------------- C: typographic wall behind the head
def lineup_C():
    cv = red_bg(73)
    # the machine head fills the centre in deep red monochrome, names wall in front stays fully legible
    hd = scaled(HEAD, w=int(W * 1.0)).convert('RGBA')
    a = np.array(hd).astype(np.float32)
    lum = a[..., :3].mean(2, keepdims=True) / 255
    tint = np.concatenate([lum * 210 + 25, lum * 30, lum * 32, a[..., 3:] * 0.8], 2)
    put(cv, Image.fromarray(np.clip(tint, 0, 255).astype(np.uint8), 'RGBA'), W / 2, H * 0.4)
    put(cv, scaled(KAL, w=int(W * 0.16)), W / 2, H * 0.05)
    put(cv, headliner(W * 0.86, H * 0.095), W / 2, H * 0.16)
    rows = pack_rows(LINEUP, 9)
    top, bot = H * 0.225, H * 0.672
    ims = [row_image(r, 200, cols=(WHT, WHT) if i % 2 == 0 else (PINK, PINK)) for i, r in enumerate(rows)]
    tw = W * 0.88
    ims = [scaled(im, w=int(tw)) for im in ims]           # justified: every line spans the same width
    g = 0.012 * H
    tot = sum(im.height for im in ims) + g * (len(ims) - 1)
    k = min(1.0, (bot - top) / tot)
    ims = [im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS) for im in ims]
    y = top + ((bot - top) - (sum(im.height for im in ims) + g * k * (len(ims) - 1))) / 2
    for im in ims:
        put(cv, im, W / 2, y + im.height / 2); y += im.height + g * k
    lower_footer(cv)
    return cv

if __name__ == '__main__':
    which = (sys.argv[4] if len(sys.argv) > 4 else 'A,B,C').split(',')
    for s in which:
        cv = {'A': lineup_A, 'B': lineup_B, 'C': lineup_C}[s]()
        rgb = grain(grunge_over(cv, 88).convert('RGBA'), 5)
        fn = f'{OUT}/ROTM_LINEUP_{s}_4x5_{SW}x{SH}.png'
        rgb.resize((SW, SH), Image.LANCZOS).save(fn, optimize=True)
        print('saved', os.path.basename(fn))
