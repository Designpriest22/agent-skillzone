"""Main-screen scenes E3-E6 (4 s @24fps each).
usage: ART=<banner workdir> python3 scene_more.py <scene> <outdir> <w> <h> <samples> <f0> <f1> [step]
scene: reactor | tunnel | gears | doors
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mechlib import *

SCN, OUT, RW, RH, SPP, F0, F1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), int(sys.argv[7])
STEP = int(sys.argv[8]) if len(sys.argv) > 8 else 1
sc = reset(24, RW, RH, SPP); sc.frame_start, sc.frame_end = 1, 96
coll(SCN); rnd = random.Random(11)
UP = (math.pi / 2, 0, 0)

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; e.rotation_euler = rot
    if parent: e.parent = parent
    return e

def spin(o, turns, axis=2):
    o['linear'] = 1; r0 = o.rotation_euler.copy(); r1 = r0.copy(); r1[axis] += 2 * math.pi * turns
    key(o, 'rotation_euler', 1, r0); key(o, 'rotation_euler', 97, r1)

def title_slide(y, z_in, z_out, h=1.0, f_in=(24, 34), f_out=(84, 92), src='title-chrome.png', base=ASSETS):
    ti, em = img_plane('title_' + src, base + src, h, (0, y, z_out), strength=1.15)
    for f, z in ((1, z_out), (f_in[0], z_out), (f_in[1], z_in), (f_out[0], z_in), (f_out[1], z_out), (97, z_out)):
        key(ti, 'location', f, Vector((0, y, z)))
    return ti

def back_wall(y=6, w=40, h=26):
    box('backwall', w, 0.5, h, (0, y, 0), mat=darksteel(), bevel=0.05)
    for i in range(-int(w / 2), int(w / 2) + 1, 3):
        box(f'bw{i}', 0.3, 0.6, h, (i, y - 0.4, 0), mat=gunmetal(), bevel=0.04)

# =================================================================== E3 REACTOR
def reactor():
    back_wall(14)
    stages = []
    for s_i in range(6):                               # turbine stages receding into the machine
        y = 1.5 + s_i * 2.2; R = 4.2 - s_i * 0.25
        st = empty(f'stage{s_i}', (0, y, 0), UP)
        ring(f'st_ring{s_i}', R + 0.5, R, 0.5, mat=chrome() if s_i % 2 == 0 else gunmetal(), n=128).parent = st
        ring(f'st_ring2{s_i}', R + 1.6, R + 0.55, 0.3, mat=darksteel(), n=128).parent = st
        for k in range(24):
            a = 2 * math.pi * k / 24
            cyl(f'sb{s_i}_{k}', 0.07, 0.2, (math.cos(a) * (R + 1.05), math.sin(a) * (R + 1.05), -0.25), mat=chrome(), n=10).parent = st
        rot = empty(f'rot{s_i}', parent=st)
        nb = 22 + s_i * 2
        for k in range(nb):
            a = 2 * math.pi * k / nb
            box(f'bl{s_i}_{k}', 0.4, R * 0.78, 0.05, (math.cos(a) * R * 0.55, math.sin(a) * R * 0.55, 0), (0.6 * (1 if s_i % 2 else -1), 0, a - math.pi / 2),
                mat=chrome() if k % 2 else gunmetal(), bevel=0.015).parent = rot
        cyl(f'hub{s_i}', R * 0.18, 0.6, mat=chrome(), bevel=0.04).parent = rot
        spin(rot, (2.5 - s_i * 0.3) * (1 if s_i % 2 else -1))
        stages.append(st)
    cyl('deepcore', 3.6, 0.2, (0, 13.5, 0), UP, mat=emit('deep', (1, 0.05, 0.02), 14), n=96)
    point('reactorL', (0, 10, 0), 6000, radius=2)
    for i, (x, z) in enumerate([(-7.5, 4.5), (7.5, 4.5), (-7.5, -4.5), (7.5, -4.5)]):
        root, rod = piston(f'rp{i}', 3.2, 0.3, (x, 0.5, z), (math.pi / 2, 0, math.atan2(x, -z) * 0.0))
        z0 = rod.location.z
        for f, e in ((1, 0), (20 + i * 3, 0.6), (44 + i * 3, 0.1), (68 + i * 3, 0.6), (97, 0)):
            key(rod, 'location', f, Vector((0, 0, z0 + e)))
    for i in range(16):
        a = rnd.uniform(0, 2 * math.pi)
        cable(f'cab{i}', [(math.cos(a) * 5.5, 0.4, math.sin(a) * 5.5), (math.cos(a) * 8, 3, math.sin(a) * 7), (math.cos(a) * 12, 6, math.sin(a) * 10)], rnd.uniform(0.08, 0.15))
    hd, hem = img_plane('odu_head', ASSETS + 'head.png', 4.9, (0, -0.4, 0.45))
    fade_strength(hem, [(1, 0.0), (8, 0.0), (20, 1.05), (97, 1.05)])
    key(hd, 'location', 1, Vector((0, 1.2, 0.45))); key(hd, 'location', 20, Vector((0, -0.4, 0.45))); key(hd, 'location', 97, Vector((0, -0.9, 0.45)))
    title_slide(-5.5, -2.1, -5.5, h=0.8)
    studio(key=600, rim=2600, fill=15, scale=1.4); reflectors(1.3, 2.6)
    cam = camera((0, -17, 0), (0, 0, 0), lens=35)
    key(cam, 'location', 1, Vector((0.6, -17.5, 0.4))); key(cam, 'location', 97, Vector((0, -14.5, 0)))
    key(cam, 'rotation_euler', 1, Euler((math.pi / 2, 0, math.radians(-2)))); key(cam, 'rotation_euler', 97, Euler((math.pi / 2, 0, 0)))

# =================================================================== E4 HYDRAULIC TUNNEL
def tunnel():
    L = 44
    for i in range(23):                                    # octagonal ribs every 2 m
        y = i * 2.0
        rb = empty(f'rib{i}', (0, y, 0), UP)
        ring(f'r_out{i}', 7.2, 6.2, 0.6, mat=gunmetal() if i % 2 else darksteel(), n=8).parent = rb
        ring(f'r_in{i}', 6.25, 5.95, 0.25, mat=chrome(), n=8).parent = rb
        rb.rotation_euler = Euler((math.pi / 2, math.pi / 8, 0))
        for k in range(8):
            a = 2 * math.pi * k / 8 + math.pi / 8
            if i % 2 == 0:
                cyl(f'rb{i}_{k}', 0.12, 0.3, (math.cos(a) * 6.7, y - 0.35, math.sin(a) * 6.7), UP, mat=chrome(), n=12)
        if i % 3 == 0:
            box(f'strip{i}a', 0.1, 1.6, 0.1, (5.5, y + 1, -3.4), mat=emit(), bevel=0)
            box(f'strip{i}b', 0.1, 1.6, 0.1, (-5.5, y + 1, -3.4), mat=emit(), bevel=0)
    for side in (-1, 1):                                  # wall plating + pumping pistons
        for i in range(22):
            y = i * 2.0 + 1
            greeble_plate(f'wp{side}_{i}', 1.9, 3.2, 0.3, (side * 5.9, y, 1.2), (0, side * math.pi / 2, 0), gunmetal() if i % 3 else redmetal(), seed=i * 7 + side, glow=True)
            if i % 2 == 0:
                root, rod = piston(f'tp{side}_{i}', 2.4, 0.22, (side * 5.3, y + 0.5, -2.8), (0, side * 0.55, 0))
                z0 = rod.location.z; ph = (i * 5) % 24
                for f in range(1, 98, 12):
                    e = 0.55 if ((f + ph) // 12) % 2 else 0.0
                    key(rod, 'location', f, Vector((0, 0, z0 + e)))
    box('floor', 9, L + 6, 0.3, (0, L / 2, -5.2), mat=darksteel(), bevel=0.02)
    for i in range(int(L)):
        box(f'grate{i}', 8.5, 0.12, 0.12, (0, i * 1.0, -5.0), mat=gunmetal(), bevel=0.01)
    box('ceiling_spine', 1.2, L + 6, 0.6, (0, L / 2, 5.6), mat=gunmetal(), bevel=0.05)
    for i in range(12):
        cable(f'ccab{i}', [(rnd.uniform(-1, 1), 0, 5.2), (rnd.uniform(-2, 2), L / 2, 4.6 + rnd.uniform(-0.6, 0.3)), (rnd.uniform(-1, 1), L, 5.2)], 0.09)
    # destination: red chamber with Odumodu and the title
    box('endwall', 16, 0.4, 14, (0, L - 1, 0), mat=emit('endglow', (1, 0.03, 0.02), 3.0), bevel=0)
    ring('endring', 6.6, 5.4, 0.6, (0, L - 2.5, 0), UP, mat=chrome(), n=96)
    ch, _ = img_plane('odu_char', ART + '/cut_char.png', 9.5, (0, L - 3.2, -0.6))
    ti, _ = img_plane('title_end', ASSETS + 'title-chrome.png', 1.15, (0, L - 6.5, -3.9), strength=1.2)
    point('endL', (0, L - 6, 2), 9000, radius=3)
    for i in range(0, 44, 6): point(f'tl{i}', (0, i, 3), 400, radius=0.5)
    studio(key=200, rim=600, fill=10, scale=1.0); reflectors(1.0, 1.6)
    cam = camera((0, -4, -0.6), (0, 30, -0.6), lens=24)
    key(cam, 'location', 1, Vector((0, -4, -0.6))); key(cam, 'location', 97, Vector((0, 21, -0.6)))
    for fc_o in (cam,): fc_o['linear'] = 0

# =================================================================== E5 GEAR WALL
def gears():
    back_wall(4.5, 44, 28)
    rnd2 = random.Random(5); placed = []
    def ok(x, z, r):
        return all(math.hypot(x - px, z - pz) > r + pr + 0.12 for px, pz, pr, _ in placed) and abs(z) < 7 and abs(x) < 12.5 and not (abs(x) < 2.8 and 2.0 < z < 7.5)
    # chain of meshed gears spiralling round the centre (keep a clear window for the title)
    seeds = [(-5.2, 3.6, 1.9, 1), (5.2, 3.6, 1.9, -1), (-5.0, -3.4, 1.6, -1), (5.0, -3.4, 1.6, 1)]
    for x, z, r, d in seeds: placed.append((x, z, r, d))
    tries = 0
    while len(placed) < 44 and tries < 20000:
        tries += 1
        px, pz, pr, pd = placed[rnd2.randrange(len(placed))]
        r = rnd2.uniform(0.6, 2.0); a = rnd2.uniform(0, 2 * math.pi)
        x, z = px + math.cos(a) * (pr + r + 0.18), pz + math.sin(a) * (pr + r + 0.18)
        if abs(z) < 1.7 and abs(x) < 6.2: continue                # title window
        if ok(x, z, r): placed.append((x, z, r, -pd * pr / r))
    for i, (x, z, r, sp) in enumerate(placed):
        depth = rnd2.uniform(0.3, 0.6); yy = 2.5 + (i % 3) * 0.55
        m = [gunmetal(), chrome(), darksteel(), brass(), redmetal()][i % 5 if i % 7 else 1]
        g = gear(f'g{i}', r, depth, max(10, int(r * 12)), (x, yy, z), UP, mat=m)
        g['linear'] = 1; key(g, 'rotation_euler', 1, Euler(UP)); key(g, 'rotation_euler', 97, Euler((math.pi / 2, sp * 0.35 * 2 * math.pi / 3, 0)))
        cyl(f'ax{i}', r * 0.3, depth + 0.3, (x, yy - 0.05, z), UP, mat=chrome(), bevel=0.03)
        if r > 1.6: cyl(f'axg{i}', r * 0.12, depth + 0.4, (x, yy - 0.1, z), UP, mat=emit())
    # title plate in the window: chrome bezel + glow backing
    box('tplate', 13.2, 0.3, 3.0, (0, 2.0, 0.0), mat=darksteel(), bevel=0.08)
    box('tglow', 12.6, 0.05, 2.5, (0, 1.82, 0.0), mat=emit('tglow', (1, 0.02, 0.02), 0.25), bevel=0)
    ring('tframe', 1, 0.9, 0.1, mat=chrome())  # placeholder to keep material order stable
    bpy.data.objects['tframe'].hide_render = True
    for sx in (-1, 1):
        box(f'tbar{sx}', 13.6, 0.4, 0.18, (0, 1.8, sx * 1.55), mat=chrome(), bevel=0.04)
    ti, em = img_plane('title', ASSETS + 'title-chrome.png', 1.55, (0, 1.6, 0.0), strength=1.2)
    fade_strength(em, [(1, 0.0), (10, 0.0), (13, 1.6), (15, 0.4), (17, 1.3), (20, 1.15), (97, 1.15)])
    hd, _ = img_plane('odu_head', ASSETS + 'head.png', 4.4, (0, 1.75, 4.15))
    point('gL', (0, -1, 0), 1500, radius=2)
    studio(key=700, rim=2600, fill=15, scale=1.4); reflectors(1.3, 2.6)
    cam = camera((0, -16, 0.6), (0, 0, 0.6), lens=35)
    key(cam, 'location', 1, Vector((-1.2, -17, 0.9))); key(cam, 'location', 97, Vector((1.0, -15.2, 0.6)))

# =================================================================== E6 BLAST DOORS
def doors():
    # chamber behind: red light, banner title + Odumodu key art
    box('chamber', 30, 0.4, 20, (0, 7, 0), mat=emit('chglow', (1, 0.02, 0.015), 0.06), bevel=0)
    for i in range(-14, 15, 2): box(f'cr{i}', 0.25, 0.5, 20, (i, 6.6, 0), mat=gunmetal(), bevel=0.02)
    for i in range(-14, 15, 4): box(f'crg{i}', 0.06, 0.1, 20, (i + 1, 6.75, 0), mat=emit(), bevel=0)
    ch, _ = img_plane('odu_char', ART + '/cut_char.png', 10.0, (3.2, 4.5, -0.9))
    tr, _ = img_plane('title_red', ART + '/cut_title_red5.png', 7.4, (-4.6, 4.2, 0.2))
    od, _ = img_plane('odu_name', ART + '/cut_odu_cream.png', 1.2, (-4.6, 4.0, 4.6))
    point('chL', (0, 2, 3), 350, radius=3)
    # frame
    for sx in (-1, 1):
        box(f'jamb{sx}', 2.2, 1.6, 16, (sx * 10.2, 0.6, 0), mat=gunmetal(), bevel=0.1)
        for k in range(7): box(f'jb{sx}{k}', 2.4, 1.7, 0.3, (sx * 10.2, 0.5, -6 + k * 2), mat=chrome(), bevel=0.04)
    box('lintel', 23, 1.6, 2.4, (0, 0.6, 7.0), mat=gunmetal(), bevel=0.1); box('sill', 23, 1.6, 2.0, (0, 0.6, -7.0), mat=gunmetal(), bevel=0.1)
    hz = box('hz_l', 22, 0.2, 0.5, (0, -0.25, 5.65), mat=redmetal(), bevel=0.02)
    # two massive door leaves, each built from layered plates, locking bars and a centre gear lock
    leaves = []
    for sx in (-1, 1):
        lv = empty(f'leaf{sx}', (sx * 4.6, 0, 0))
        box(f'lv_base{sx}', 9.2, 1.0, 12.4, (0, 0, 0), mat=mat_paint('doorpaint', (0.04, 0.04, 0.045), 0.32), bevel=0.12).parent = lv
        for k in range(6):
            p = greeble_plate(f'lvp{sx}{k}', 3.9, 3.6, 0.35, (sx * (-2.3 + (k % 2) * 4.3) * -1, -0.6, -4.0 + (k // 2) * 4.0), UP,
                              gunmetal() if k % 3 else redmetal(), seed=k * 13 + (sx + 1), glow=True)
            p.parent = lv; p.location = (((k % 2) * 4.3 - 2.15), -0.6, -4.0 + (k // 2) * 4.0)
        for k in range(3):
            b = box(f'lbar{sx}{k}', 2.6, 0.5, 0.55, (-sx * 3.9, -0.7, -3.5 + k * 3.5), mat=chrome(), bevel=0.08); b.parent = lv
            key(b, 'location', 1, Vector((-sx * 3.9, -0.7, -3.5 + k * 3.5))); key(b, 'location', 12 + k * 2, Vector((-sx * 3.9, -0.7, -3.5 + k * 3.5)))
            key(b, 'location', 20 + k * 2, Vector((-sx * 2.6, -0.7, -3.5 + k * 3.5)))
            key(b, 'location', 78, Vector((-sx * 2.6, -0.7, -3.5 + k * 3.5))); key(b, 'location', 92, Vector((-sx * 3.9, -0.7, -3.5 + k * 3.5)))
        hl = ring(f'halflock{sx}', 2.4, 1.1, 0.6, (-sx * 4.6, -0.75, 0), UP, mat=chrome(), a0=math.pi / 2 if sx < 0 else -math.pi / 2,
                  a1=3 * math.pi / 2 if sx < 0 else math.pi / 2, n=48)
        hl.parent = lv
        leaves.append((lv, sx))
    lockg = gear('lockgear', 1.1, 0.5, 14, (0, -1.0, 0), UP, mat=redmetal())
    key(lockg, 'rotation_euler', 1, Euler(UP)); key(lockg, 'rotation_euler', 18, Euler((math.pi / 2, math.pi * 0.75, 0)))
    key(lockg, 'location', 18, Vector((0, -1.0, 0))); key(lockg, 'location', 24, Vector((0, -1.0, -9)))
    key(lockg, 'location', 80, Vector((0, -1.0, -9))); key(lockg, 'location', 90, Vector((0, -1.0, 0)))
    key(lockg, 'rotation_euler', 90, Euler((math.pi / 2, math.pi * 0.75, 0))); key(lockg, 'rotation_euler', 96, Euler(UP))
    for lv, sx in leaves:
        x0 = sx * 4.6
        for f, x, y in ((1, x0, 0), (22, x0, 0), (26, x0, -0.35), (30, x0 + sx * 0.4, -0.35), (48, x0 + sx * 9.8, -0.35), (74, x0 + sx * 9.8, -0.35),
                        (90, x0 + sx * 0.3, -0.35), (93, x0, 0), (97, x0, 0)):
            key(lv, 'location', f, Vector((x, y, 0)))
    studio(key=700, rim=2400, fill=20, scale=1.4); reflectors(1.3, 2.6)
    cam = camera((0, -19, -0.3), (0, 0, 0), lens=32)
    key(cam, 'location', 1, Vector((0, -19, -0.6))); key(cam, 'location', 97, Vector((0, -16.5, -0.2)))

{'reactor': reactor, 'tunnel': tunnel, 'gears': gears, 'doors': doors}[SCN]()
linear_all(); motion_blur(True, 0.5)
render_frames(OUT, F0, F1, STEP)
