"""E1 TRANSFORMATION WALL: armour plates split / swing / slide back in a wave from the centre, revealing the
machine core (turbine, gears, pistons, cables), then lock shut. 4 s loop @24fps.
usage: python3 scene_transform.py <outdir> <w> <h> <samples> <f0> <f1> [step]
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mechlib import *

OUT, RW, RH, SPP, F0, F1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
STEP = int(sys.argv[7]) if len(sys.argv) > 7 else 1
sc = reset(24, RW, RH, SPP); sc.frame_start, sc.frame_end = 1, 96
coll('wall'); rnd = random.Random(3)

# ---------------------------------------------------------------- inner machine (behind the wall)
back = box('back', 26, 0.4, 16, (0, 4.2, 0), mat=darksteel(), bevel=0.05)
for i in range(-12, 13, 2):
    box(f'rib{i}', 0.35, 0.8, 16, (i, 3.7, 0), mat=gunmetal(), bevel=0.04)
# turbine core
TR = 3.0
core = bpy.data.objects.new('core', None); bpy.context.scene.collection.objects.link(core); core.location = (0, 2.4, 0.2)
core.rotation_euler = (math.pi / 2, 0, 0)
ring('stator', TR + 0.45, TR, 0.6, mat=chrome(), n=128).parent = core
ring('stator2', TR + 0.9, TR + 0.5, 0.3, mat=gunmetal(), n=128).parent = core
for k in range(36):
    a = 2 * math.pi * k / 36
    b = cyl(f'sbolt{k}', 0.06, 0.2, (math.cos(a) * (TR + 0.7), math.sin(a) * (TR + 0.7), -0.2), mat=chrome(), n=10); b.parent = core
rotor = bpy.data.objects.new('rotor', None); bpy.context.scene.collection.objects.link(rotor); rotor.parent = core
for k in range(28):
    a = 2 * math.pi * k / 28
    bl = box(f'blade{k}', 0.32, TR * 0.86, 0.06, (math.cos(a) * TR * 0.5, math.sin(a) * TR * 0.5, 0),
             (0.55, 0, a - math.pi / 2), mat=chrome() if k % 2 else gunmetal(), bevel=0.02)
    bl.parent = rotor
hub = cyl('hub', 0.75, 0.9, (0, 0, -0.1), mat=chrome(), bevel=0.06); hub.parent = rotor
eye = cyl('eye', 0.42, 0.95, (0, 0, -0.2), mat=emit('core_glow', (1, 0.18, 0.08), 25)); eye.parent = rotor
glowdisc = cyl('glowdisc', TR * 0.98, 0.05, (0, 0, 0.35), mat=emit('back_glow', (1, 0.015, 0.01), 1.2)); glowdisc.parent = core
rotor['linear'] = 1
key(rotor, 'rotation_euler', 1, (0, 0, 0)); key(rotor, 'rotation_euler', 97, (0, 0, -4 * math.pi))
# gears either side, meshed pairs
GE = []
for side in (-1, 1):
    g1 = gear(f'gA{side}', 1.6, 0.35, 24, (side * 6.2, 2.6, 2.4), (math.pi / 2, 0, 0), mat=gunmetal()); GE.append((g1, 1))
    g2 = gear(f'gB{side}', 1.05, 0.35, 16, (side * 6.2 + side * 2.62, 2.6, 2.4 - 0.2), (math.pi / 2, 0, 0), mat=chrome()); GE.append((g2, -1.5))
    g3 = gear(f'gC{side}', 2.0, 0.4, 30, (side * 7.0, 2.8, -2.6), (math.pi / 2, 0, 0), mat=darksteel()); GE.append((g3, -0.8))
    cyl(f'ax{side}', 0.3, 0.8, (side * 6.2, 2.4, 2.4), (math.pi / 2, 0, 0), mat=chrome())
for g, sp in GE:
    g['linear'] = 1
    key(g, 'rotation_euler', 1, (math.pi / 2, 0, 0)); key(g, 'rotation_euler', 97, (math.pi / 2, 2 * math.pi * sp * 0.25, 0))
# pistons (pump when the wall opens)
PIS = []
for i, (x, z, ang) in enumerate([(-4.2, -3.2, 0.6), (4.2, -3.2, -0.6), (-4.4, 3.4, 2.5), (4.4, 3.4, -2.5), (-9.5, 0.4, 1.57), (9.5, 0.4, -1.57)]):
    root, rod = piston(f'pis{i}', 2.6, 0.22, (x, 2.0, z), (0, ang, 0)); PIS.append(rod)
# cables
for i in range(10):
    x0 = rnd.uniform(-11, 11)
    cable(f'cab{i}', [(x0, 3.3, -8), (x0 + rnd.uniform(-2, 2), 2.6, rnd.uniform(-3, 3)), (x0 + rnd.uniform(-3, 3), 3.2, 8)], rnd.uniform(0.05, 0.12))
# red light strips on the back
for i in range(-11, 12, 4):
    box(f'ls{i}', 0.08, 0.1, 14, (i + 1, 3.45, 0), mat=emit(), bevel=0)
point('coreL', (0, 1.0, 0.2), 900, radius=0.8)
# Odumodu key art inside the core + the title under him (revealed when the wall opens)
ch, _ = img_plane('odu_char', ART + '/cut_char.png', 8.6, (0, 1.15, -0.9))
ti, _ = img_plane('title', ASSETS + 'title-chrome.png', 1.15, (0, -3.0, -7.5), strength=1.15)
for f, z in ((1, -7.5), (36, -7.5), (44, -2.75), (68, -2.75), (76, -7.5), (97, -7.5)):
    key(ti, 'location', f, Vector((0, -3.0, z)))

# ---------------------------------------------------------------- armour wall (irregular layered plates)
rects = []
def split(x0, z0, x1, z1, d):
    w, h = x1 - x0, z1 - z0
    if d > 4 or (w < 3.2 and h < 2.6) or (d > 2 and rnd.random() < 0.15):
        rects.append((x0, z0, x1, z1)); return
    if w / 16 > h / 9:
        m = x0 + w * rnd.uniform(0.35, 0.65); split(x0, z0, m, z1, d + 1); split(m, z0, x1, z1, d + 1)
    else:
        m = z0 + h * rnd.uniform(0.35, 0.65); split(x0, z0, x1, m, d + 1); split(x0, m, x1, z1, d + 1)
split(-9.5, -5.5, 9.5, 5.5, 0)
paint = mat_paint('armour', (0.05, 0.05, 0.055), 0.35)
PL = []
for i, (x0, z0, x1, z1) in enumerate(rects):
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; w, h = x1 - x0 - 0.1, z1 - z0 - 0.1
    m = [paint, gunmetal(), darksteel(), redmetal()][0 if rnd.random() < 0.5 else (1 if rnd.random() < 0.6 else (2 if rnd.random() < 0.7 else 3))]
    dep = rnd.uniform(0.3, 0.6)
    pl = greeble_plate(f'pl{i}', w, h, dep, (cx, rnd.uniform(-0.25, 0.2), cz), (math.pi / 2 + rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), 0), m, seed=i)
    if rnd.random() < 0.45:   # glowing seam along one edge
        horiz = rnd.random() < 0.5
        sm = box(f'pl{i}_seam', w * 0.9 if horiz else 0.05, 0.05 if horiz else h * 0.9, dep * 0.4,
                 (0, (h / 2 - 0.08) * (1 if rnd.random() < 0.5 else -1) if horiz else 0, dep * 0.45), mat=emit(), bevel=0)
        if not horiz: sm.location.x = (w / 2 - 0.08) * (1 if rnd.random() < 0.5 else -1)
        sm.parent = pl
    # layered secondary plate on some
    if rnd.random() < 0.4 and w > 1.2 and h > 1.0:
        s = box(f'pl{i}_top', w * 0.55, h * 0.4, 0.16, (rnd.uniform(-w, w) * 0.15, rnd.uniform(-h, h) * 0.15, 0.32), mat=chrome() if rnd.random() < 0.4 else gunmetal(), bevel=0.03)
        s.parent = pl
    PL.append((pl, cx, cz, w, h))

# choreography: distance-delayed open; each plate picks a move (swing on hinge / slide out / retract & rotate)
OPEN0, OPEN_LEN, CLOSE0 = 10, 16, 70
for pl, cx, cz, w, h in PL:
    d = math.hypot(cx / 1.6, cz)
    t0 = OPEN0 + d * 2.2 + rnd.uniform(0, 2); t1 = t0 + OPEN_LEN * rnd.uniform(0.8, 1.2)
    c0 = CLOSE0 - d * 1.2 + rnd.uniform(0, 2); c1 = c0 + 12
    L0 = pl.location.copy(); R0 = pl.rotation_euler.copy()
    mv = rnd.random(); sx = 1 if cx >= 0 else -1; sz = 1 if cz >= 0 else -1
    if mv < 0.4:     # pop toward camera then swing out sideways like a door
        Lm = L0 + Vector((sx * w * 0.2, -0.8, 0)); L1 = L0 + Vector((sx * (w * 0.9 + 1.2), -1.4, 0))
        Rm = R0.copy(); R1 = Euler((R0.x, R0.y, R0.z + sx * math.radians(rnd.uniform(70, 110))))
    elif mv < 0.75:  # retract back and slide away from centre
        Lm = L0 + Vector((0, 0.5, 0)); L1 = L0 + Vector((sx * (abs(cx) * 0.35 + 2.5), 0.9, sz * (abs(cz) * 0.25 + 0.8)))
        Rm = R0.copy(); R1 = Euler((R0.x + sz * math.radians(rnd.uniform(15, 30)), R0.y, R0.z))
    else:            # flip over its horizontal axis and fold up/down
        Lm = L0 + Vector((0, -0.6, 0)); L1 = L0 + Vector((sx * 0.6, -1.0, sz * (h * 0.8 + 1.2)))
        Rm = Euler((R0.x - sz * math.radians(40), R0.y, R0.z)); R1 = Euler((R0.x - sz * math.radians(rnd.uniform(140, 180)), R0.y, R0.z))
    tm = (t0 + t1) / 2
    for f, L, R in ((1, L0, R0), (t0, L0, R0), (tm, Lm, Rm), (t1, L1, R1), (c0, L1, R1), (c0 + 6, Lm, Rm), (c1, L0, R0), (97, L0, R0)):
        key(pl, 'location', int(f), L); key(pl, 'rotation_euler', int(f), R)
for i, rod in enumerate(PIS):
    z0 = rod.location.z
    for f, e in ((1, 0), (22 + i * 2, 0), (34 + i * 2, 0.55), (46 + i * 2, 0.15), (56 + i * 2, 0.6), (70, 0.6), (84, 0), (97, 0)):
        key(rod, 'location', f, Vector((0, 0, z0 + e)))

# ---------------------------------------------------------------- light + camera
studio(key=1000, rim=2600, fill=20, scale=1.4); reflectors(1.2, 3.2)
cam = camera((0, -16.5, -1.2), (0, 0, 0.2), lens=32, dof=16.0, fstop=5.6)
key(cam, 'location', 1, Vector((0, -16.5, -1.2))); key(cam, 'location', 97, Vector((0, -14.2, -0.7)))
linear_all(); motion_blur(True, 0.5)
render_frames(OUT, F0, F1, STEP)
