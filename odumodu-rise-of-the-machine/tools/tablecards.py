"""A6 table cards (105 x 148 mm, 3 mm bleed, 300 dpi) numbered 1..N, machine style.

usage: python3 tablecards.py <outdir> [numbers e.g. 1,7,40 | 1-40]  (SPONS env unused)
Writes one PNG per table plus ROTM_TABLE_CARDS_A6.pdf (all pages, bleed included).
"""
import os, sys
MM = 300 / 25.4; BLEED = 3
CW, CH = round((105 + 2 * BLEED) * MM), round((148 + 2 * BLEED) * MM)
os.environ.setdefault('TALENT_DIR', '/tmp')
OUTDIR = sys.argv[1]
spec = sys.argv[2] if len(sys.argv) > 2 else '1-40'
sys.argv = [sys.argv[0], str(CW), str(CH), OUTDIR]
D = os.path.dirname(os.path.abspath(__file__))
src = open(D + '/talent.py').read().split("if __name__ == '__main__':")[0]
exec(compile(src, D + '/talent.py', 'exec'))

if '-' in spec:
    a, b = spec.split('-'); NUMS = list(range(int(a), int(b) + 1))
else:
    NUMS = [int(x) for x in spec.split(',')]
os.makedirs(OUTDIR, exist_ok=True)


def chrome_text(m):
    """polished chrome fill for an L mask: bright top, dark horizon band, bright lower edge."""
    h, w = m.height, m.width
    y = np.linspace(0, 1, h)[:, None]
    v = np.interp(y, [0, .18, .44, .5, .56, .8, 1], [1.0, .92, .62, .22, .55, .9, .7])
    rgb = np.repeat(v, w, 1)[..., None] * np.array([238, 236, 240], np.float32)
    rgb[..., 0] += (y < 0.5)[..., 0][:, None] * 0 + 0
    a = np.array(m).astype(np.float32)
    # bevel: lighten the top edge of every stroke, darken the bottom edge
    sh = np.roll(a, max(2, h // 90), 0); hi = np.clip(a - sh, 0, 255) / 255
    rgb = rgb * (1 - 0.5 * np.clip(-(a - sh), 0, 255)[..., None] / 255) + 255 * 0.6 * hi[..., None]
    out = np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def number_block(n, maxw, maxh):
    t = str(n)
    m = fit(t, 'anton', int(maxw), int(maxh))
    pad = int(m.height * 0.12)
    big = Image.new('L', (m.width + 2 * pad, m.height + 2 * pad), 0); big.paste(m, (pad, pad))
    ol = outline(big, (20, 4, 6), max(4, int(m.height * 0.03)))
    ch = chrome_text(big)
    out = Image.new('RGBA', big.size, (0, 0, 0, 0))
    gl = np.zeros(big.size[::-1] + (4,), np.uint8)
    blur = cv2.GaussianBlur(np.array(big).astype(np.float32), (0, 0), m.height * 0.06)
    gl[..., 0] = 255; gl[..., 1] = 25; gl[..., 2] = 30; gl[..., 3] = np.clip(blur * 1.3, 0, 255).astype(np.uint8)
    out.alpha_composite(Image.fromarray(gl, 'RGBA'))
    out.alpha_composite(ol); out.alpha_composite(ch)
    return out


def card(n):
    cv = machine_bg(91 + n)
    put(cv, scaled(KAL, w=int(W * 0.3)), W / 2, H * 0.1)
    lab = solid(fit('TABLE', 'archivo', int(W * 0.46), int(H * 0.05), track=0.32), WHT)
    put(cv, boxed(lab, WHT, RED, int(lab.height * 0.5), int(lab.height * 0.32)), W / 2, H * 0.225)
    nb = number_block(n, W * 0.78, H * 0.4)
    put(cv, nb, W / 2, H * 0.5)
    put(cv, scaled(TITLE, w=int(W * 0.8)), W / 2, H * 0.83)
    grain(cv, 5)
    return cv.convert('RGB').resize((CW, CH), Image.LANCZOS)


pages = []
for n in NUMS:
    im = card(n)
    fn = f'{OUTDIR}/ROTM_TABLE_{n:02d}_A6.png'
    im.save(fn, dpi=(300, 300)); pages.append(fn); print('saved', fn)

if len(NUMS) > 3:
    import img2pdf
    lay = img2pdf.get_layout_fun((img2pdf.mm_to_pt(105 + 2 * BLEED), img2pdf.mm_to_pt(148 + 2 * BLEED)))
    jp = []
    for fn in pages:
        j = fn[:-4] + '.jpg'; Image.open(fn).save(j, quality=95, dpi=(300, 300)); jp.append(j)
    with open(f'{OUTDIR}/ROTM_TABLE_CARDS_A6_1-{NUMS[-1]}.pdf', 'wb') as f:
        f.write(img2pdf.convert(jp, layout_fun=lay))
    for j in jp: os.remove(j)
    print('pdf done')
