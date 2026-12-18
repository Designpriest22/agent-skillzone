"""E2 THE EYE: a giant machine optic. Iris blades snap open, the red lens ignites, focus rings counter-rotate,
radial hydraulics pump, then a focus 'blink'. 4 s loop @24fps.
usage: python3 scene_eye.py <outdir> <w> <h> <samples> <f0> <f1> [step]
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mechlib import *

OUT, RW, RH, SPP, F0, F1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
STEP = int(sys.argv[7]) if len(sys.argv) > 7 else 1
sc = reset(24, RW, RH, SPP); sc.frame_start, sc.frame_end = 1, 96
coll('eye'); rnd = random.Random(5)
R = 3.0     # iris radius
up = (math.pi / 2, 0, 0)   # discs face the camera (-Y)

def spin(o, turns, axis=2):
    o['linear'] = 1; r0 = o.rotation_euler.copy(); r1 = r0.copy(); r1[axis] += 2 * math.pi * turns
    key(o, 'rotation_euler', 1, r0); key(o, 'rotation_euler', 97, r1)

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; e.rotation_euler = rot
    if parent: e.parent = parent
    return e

root = empty('root', rot=up)
# lens (behind the iris)
lens = cyl('lens', R * 0.98, 0.2, (0, 0, -0.9), mat=emit('lens', (1, 0.02, 0.015), 2.5), n=96); lens.parent = root
head, hem = img_plane('odu_head', ASSETS + 'head.png', 2 * R * 0.97, (0, 0.55, -0.15))
fade_strength(hem, [(1, 0.15), (16, 0.15), (26, 1.05), (60, 1.05), (64, 0.7), (70, 1.05), (88, 1.05), (93, 0.15), (97, 0.15)])
foc = empty('focus', parent=root)
for k in range(0):                    # focus-ring segments and reticle spokes (dark against the glow)
    a0 = k * math.pi / 3 + 0.12
    s = ring(f'fseg{k}', R * 0.62, R * 0.55, 0.1, (0, 0, -0.3), mat=gunmetal(), a0=a0, a1=a0 + math.pi / 3 - 0.24, n=24); s.parent = foc
    sp = box(f'spoke{k}', 0.05, R * 0.45, 0.06, (math.cos(a0) * R * 0.75, math.sin(a0) * R * 0.75, -0.3), (0, 0, a0 - math.pi / 2), mat=darksteel(), bevel=0)
    sp.parent = foc
spin(foc, -0.6)
# iris: wedge shutters that meet in the centre and retract outward into the housing
NB = 12; PIV = []
for k in range(NB):
    a0 = 2 * math.pi * k / NB; a1 = a0 + 2 * math.pi / NB; mid_a = (a0 + a1) / 2
    pv = empty(f'piv{k}', (0, 0, -0.08 - (k % 2) * 0.05), (0, 0, 0), root)
    wd = ring(f'wedge_i{k}', R + 0.6, 0.002, 0.06, mat=chrome() if k % 2 else gunmetal(), a0=a0 - 0.02, a1=a1 + 0.02, n=12, bevel=0.012)
    wd.parent = pv
    seam = box(f'iseam{k}', R * 0.9, 0.03, 0.08, (math.cos(a0) * R * 0.5, math.sin(a0) * R * 0.5, 0.02), (0, 0, a0), mat=emit(), bevel=0); seam.parent = pv
    PIV.append((pv, mid_a))
for pv, ma in PIV:
    d = Vector((math.cos(ma), math.sin(ma), 0))
    for f, e, rz in ((1, 0, 0), (16, 0, 0), (21, 0.25, 0.05), (26, 1.02, 0.18), (60, 1.02, 0.18), (64, 0.55, 0.1), (70, 1.02, 0.18), (86, 1.02, 0.18), (93, 0, 0), (97, 0, 0)):
        key(pv, 'location', f, Vector((d.x * R * e, d.y * R * e, pv.location.z))); key(pv, 'rotation_euler', f, (0, 0, rz))
# housing: stacked rings, bolts, armour wedges, radial pistons
for i, (ro, ri, dz, m) in enumerate([(R + 0.5, R - 0.02, 0.1, chrome()), (R + 1.4, R + 0.45, 0.25, darksteel()), (R + 2.2, R + 1.35, 0.15, darksteel()),
                                     (R + 3.4, R + 2.15, 0.4, mat_paint('armour', (0.03, 0.03, 0.035), 0.3))]):
    rg = ring(f'h{i}', ro, ri, 0.35 + i * 0.1, (0, 0, dz), mat=m, n=128); rg.parent = root
for k in range(48):
    a = 2 * math.pi * k / 48
    b = cyl(f'hb{k}', 0.07, 0.25, (math.cos(a) * (R + 0.95), math.sin(a) * (R + 0.95), 0.45), mat=chrome(), n=10); b.parent = root
outer = empty('outer', parent=root)
for k in range(12):
    a0 = 2 * math.pi * k / 12
    w = ring(f'wedge{k}', R + 4.6, R + 2.3, 0.5, (0, 0, 0.35), mat=gunmetal() if k % 3 else redmetal(), a0=a0 + 0.04, a1=a0 + 2 * math.pi / 12 - 0.04, n=16); w.parent = outer
    g = box(f'wg{k}', 0.06, 0.9, 0.1, (math.cos(a0 + 0.26) * (R + 3.3), math.sin(a0 + 0.26) * (R + 3.3), 0.62), (0, 0, a0 + 0.26), mat=emit(), bevel=0); g.parent = outer
spin(outer, 0.08)
mid = empty('mid', parent=root)
for k in range(24):
    a = 2 * math.pi * k / 24
    t = box(f'tick{k}', 0.12, 0.5 if k % 4 else 0.8, 0.1, (math.cos(a) * (R + 1.8), math.sin(a) * (R + 1.8), 0.35), (0, 0, a + math.pi / 2), mat=chrome(), bevel=0.01); t.parent = mid
spin(mid, -0.15)
RODS = []
for k in range(8):
    a = 2 * math.pi * k / 8 + math.pi / 8
    pr, rod = piston(f'rp{k}', 2.2, 0.2, (math.cos(a) * (R + 7.2), math.sin(a) * (R + 7.2), 0.3), (0, 0, 0))
    pr.parent = root; pr.rotation_euler = Euler((0, -math.pi / 2, 0)); pr.rotation_euler.rotate(Euler((0, 0, a + math.pi)))
    RODS.append((rod, k))
for rod, k in RODS:
    z0 = rod.location.z
    for f, e in ((1, 0), (14 + k, 0), (24 + k, 0.5), (60, 0.5), (66, 0.25), (72, 0.5), (86, 0.5), (94, 0), (97, 0)):
        key(rod, 'location', f, Vector((0, 0, z0 + e)))
back = box('backplate', 40, 0.5, 24, (0, 2.0, 0), mat=darksteel(), bevel=0.05)
for i in range(-18, 19, 3):
    box(f'bp{i}', 0.3, 0.5, 24, (i, 1.6, 0), mat=gunmetal(), bevel=0.04)
for i in range(14):
    a = rnd.uniform(0, 2 * math.pi); r0 = R + 4.8
    cable(f'cab{i}', [(math.cos(a) * r0, 0.6, math.sin(a) * r0), (math.cos(a) * (r0 + 3), 1.2, math.sin(a) * (r0 + 3) + rnd.uniform(-2, 2)),
                       (math.cos(a) * (r0 + 9), 1.4, math.sin(a) * (r0 + 9))], rnd.uniform(0.08, 0.16))
# light: lens intensity follows the iris
lp = point('lensL', (0, -1.5, 0), 0, radius=1.5); lp.visible_camera = False; lp.visible_glossy = False
for f, e in ((1, 50), (16, 50), (24, 2500), (30, 1500), (60, 1500), (64, 700), (70, 1600), (84, 1600), (92, 50), (97, 50)):
    lp.data.energy = e; lp.data.keyframe_insert('energy', frame=f)
studio(key=650, rim=2400, fill=15, scale=1.3); reflectors(1.2, 2.6)
ti, _ = img_plane('title', ASSETS + 'title-chrome.png', 0.85, (0, -6.0, -6.0), strength=1.15)
for f, z in ((1, -6.0), (28, -6.0), (36, -2.2), (86, -2.2), (94, -6.0), (97, -6.0)):
    key(ti, 'location', f, Vector((0, -6.0, z)))
cam = camera((0, -21, 0), (0, 0, 0), lens=35, dof=21.0, fstop=8)
key(cam, 'location', 1, Vector((0.25, -16.5, 0.15))); key(cam, 'location', 97, Vector((0, -14.8, 0)))
linear_all(); motion_blur(True, 0.5)
render_frames(OUT, F0, F1, STEP)
