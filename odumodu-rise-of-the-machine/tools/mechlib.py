"""Procedural hard-surface machine kit for Blender (bpy as a module, Cycles CPU).
Everything is modelled from primitives here: armour plates, greebles, pistons, gears, turbines, iris blades, cables.
Look: dark gunmetal + polished chrome, red energy, cool key light, red rim (blockbuster robot / endoskeleton feel).
"""
import bpy, math, random, os
from mathutils import Vector, Euler

def reset(fps=24, w=1920, h=1080, samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.transmission_bounces = 2
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.resolution_percentage = 100
    sc.render.fps = fps
    sc.render.image_settings.file_format = 'PNG'
    try:
        sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    except Exception: pass
    world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.006, 0.005, 0.007, 1); bg.inputs[1].default_value = 1.0
    random.seed(7)
    return sc

# ------------------------------------------------------------------ materials
_M = {}
def _bsdf(m):
    m.use_nodes = True; return m.node_tree.nodes['Principled BSDF']

def mat_metal(name, col, rough, rough_var=0.15, scale=6.0, scratches=True):
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); b = _bsdf(m); nt = m.node_tree
    b.inputs['Base Color'].default_value = col + (1,); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = rough
    # roughness breakup (smudges + fine anisotropic-looking scratches) so reflections read as real metal
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = max(0.02, rough - rough_var); mr.inputs['To Max'].default_value = rough + rough_var
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value'])
    if scratches:
        wv = nt.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 40; wv.inputs['Distortion'].default_value = 12
        wv.inputs['Detail'].default_value = 4
        nt.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'
        nt.links.new(wv.outputs['Fac'], mx.inputs[0]); mx.inputs[1].default_value = -0.08
        nt.links.new(mr.outputs['Result'], mx.inputs[2])
        nt.links.new(mx.outputs['Value'], b.inputs['Roughness'])
    else:
        nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.04
    nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    _M[name] = m; return m

def chrome(): return mat_metal('chrome', (0.92, 0.92, 0.95), 0.06, 0.04, 3.0, scratches=False)
def gunmetal(): return mat_metal('gunmetal', (0.20, 0.20, 0.22), 0.32, 0.12, 5.0)
def darksteel(): return mat_metal('darksteel', (0.09, 0.085, 0.09), 0.42, 0.15, 7.0)
def redmetal(): return mat_metal('redmetal', (0.45, 0.02, 0.025), 0.28, 0.1, 5.0)
def brass(): return mat_metal('brass', (0.55, 0.38, 0.18), 0.25, 0.1, 5.0)

def mat_paint(name, col, rough=0.45):
    """Clear-coated painted armour (car-paint style), for the hero plates."""
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); b = _bsdf(m)
    b.inputs['Base Color'].default_value = col + (1,); b.inputs['Metallic'].default_value = 0.6
    b.inputs['Roughness'].default_value = rough
    try: b.inputs['Coat Weight'].default_value = 0.8; b.inputs['Coat Roughness'].default_value = 0.08
    except Exception: pass
    _M[name] = m; return m

def emit(name='red_glow', col=(1.0, 0.05, 0.03), strength=30.0):
    if name in _M: return _M[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = col + (1,); e.inputs[1].default_value = strength
    o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs[0], o.inputs[0])
    _M[name] = m; return m

def rubber(): return mat_metal('rubber', (0.02, 0.02, 0.022), 0.6, 0.1, 9.0, scratches=False)

# ------------------------------------------------------------------ primitives
COL = None
def coll(name='MECH'):
    global COL
    COL = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(COL); return COL

def _link(o):
    (COL or bpy.context.scene.collection).objects.link(o); return o

def mesh_obj(name, verts, faces, mat=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    o = bpy.data.objects.new(name, me); _link(o)
    if mat: o.data.materials.append(mat)
    return o

def box(name, sx, sy, sz, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, bevel=0.02, seg=2):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_obj(name, v, f, mat); o.location = loc; o.rotation_euler = rot
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = min(bevel, min(sx, sy, sz) * 0.45); b.segments = seg; b.limit_method = 'ANGLE'
        b.harden_normals = False
    for p in o.data.polygons: p.use_smooth = True
    return o

def cyl(name, r, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, n=32, bevel=0.0, r2=None):
    r2 = r if r2 is None else r2
    v = []; f = []
    for i in range(n):
        a = 2 * math.pi * i / n; v.append((math.cos(a) * r, math.sin(a) * r, -depth / 2))
    for i in range(n):
        a = 2 * math.pi * i / n; v.append((math.cos(a) * r2, math.sin(a) * r2, depth / 2))
    for i in range(n): f.append((i, (i + 1) % n, n + (i + 1) % n, n + i))
    f.append(tuple(range(n - 1, -1, -1))); f.append(tuple(range(n, 2 * n)))
    o = mesh_obj(name, v, f, mat); o.location = loc; o.rotation_euler = rot
    for i, p in enumerate(o.data.polygons): p.use_smooth = i < n
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    return o

def ring(name, r_out, r_in, depth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, n=96, a0=0.0, a1=2 * math.pi, bevel=0.01):
    """Washer / arc segment (a0..a1)."""
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    m = n if full else n + 1
    v = []
    for i in range(m):
        a = a0 + (a1 - a0) * i / n
        for (r, z) in ((r_in, -depth / 2), (r_out, -depth / 2), (r_out, depth / 2), (r_in, depth / 2)):
            v.append((math.cos(a) * r, math.sin(a) * r, z))
    f = []
    for i in range(n):
        j = (i + 1) % m if full else i + 1
        for k in range(4):
            f.append((i * 4 + k, i * 4 + (k + 1) % 4, j * 4 + (k + 1) % 4, j * 4 + k))
    if not full:
        f.append((3, 2, 1, 0)); e = n * 4; f.append((e, e + 1, e + 2, e + 3))
    o = mesh_obj(name, v, f, mat); o.location = loc; o.rotation_euler = rot
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'
    for p in o.data.polygons: p.use_smooth = True
    return o

def gear(name, r, depth, teeth, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, hole=0.35, tooth_h=None):
    """Spur gear: hub ring + trapezoid teeth + spoke cut-outs, one mesh."""
    th = tooth_h or r * 0.12
    v = []; f = []
    def add_quad_ring(r1, r2, a0, a1, z0, z1, segs):
        base = len(v)
        for i in range(segs + 1):
            a = a0 + (a1 - a0) * i / segs
            for (rr, z) in ((r1, z0), (r2, z0), (r2, z1), (r1, z1)):
                v.append((math.cos(a) * rr, math.sin(a) * rr, z))
        for i in range(segs):
            for k in range(4):
                f.append((base + i * 4 + k, base + i * 4 + (k + 1) % 4, base + (i + 1) * 4 + (k + 1) % 4, base + (i + 1) * 4 + k))
    add_quad_ring(r * hole, r, 0, 2 * math.pi, -depth / 2, depth / 2, teeth * 4)
    for t in range(teeth):
        a = 2 * math.pi * t / teeth; w0 = math.pi / teeth * 0.9; w1 = w0 * 0.55
        base = len(v); pts = []
        for (rr, w) in ((r * 0.98, w0), (r + th, w1)):
            pts.append((rr, -w / 2)); pts.append((rr, w / 2))
        quad = [pts[0], pts[1], pts[3], pts[2]]
        for z in (-depth / 2, depth / 2):
            for (rr, da) in quad: v.append((math.cos(a + da) * rr, math.sin(a + da) * rr, z))
        f += [(base, base + 1, base + 2, base + 3), (base + 7, base + 6, base + 5, base + 4)]
        for k in range(4): f.append((base + k, base + 4 + k, base + 4 + (k + 1) % 4, base + (k + 1) % 4))
    o = mesh_obj(name, v, f, mat); o.location = loc; o.rotation_euler = rot
    b = o.modifiers.new('bev', 'BEVEL'); b.width = depth * 0.06; b.segments = 2; b.limit_method = 'ANGLE'
    return o

def piston(name, length, r, loc, rot, ext=0.5, mats=None):
    """Hydraulic ram: barrel + chrome rod + end caps; returns (parent, rod) so the rod can be animated."""
    mats = mats or (darksteel(), chrome())
    root = bpy.data.objects.new(name, None); _link(root); root.location = loc; root.rotation_euler = rot
    bar = cyl(name + '_bar', r, length * 0.55, (0, 0, length * 0.275), mat=mats[0], bevel=r * 0.08); bar.parent = root
    cap = cyl(name + '_cap', r * 1.25, length * 0.06, (0, 0, length * 0.03), mat=mats[0], bevel=r * 0.1); cap.parent = root
    collar = cyl(name + '_col', r * 1.15, length * 0.05, (0, 0, length * 0.55), mat=chrome(), bevel=r * 0.1); collar.parent = root
    rod = cyl(name + '_rod', r * 0.45, length * 0.55, (0, 0, length * 0.55 + ext * length * 0.25), mat=mats[1]); rod.parent = root
    eye = cyl(name + '_eye', r * 0.7, r * 0.8, (0, 0, length * 0.55 / 2), (math.pi / 2, 0, 0), mat=mats[0], bevel=r * 0.1); eye.parent = rod
    eye.location = (0, 0, length * 0.29)
    return root, rod

def greeble_plate(name, sx, sy, sz, loc, rot, mat, detail_mat=None, seed=0, glow=True):
    """Armour plate with panel insets, bolts, vents and an optional red energy seam. Returns the root empty."""
    r = random.Random(seed)
    root = bpy.data.objects.new(name, None); _link(root); root.location = loc; root.rotation_euler = rot
    p = box(name + '_p', sx, sy, sz, mat=mat, bevel=min(sx, sy) * 0.06, seg=3); p.parent = root
    dm = detail_mat or darksteel()
    k = r.random()
    if k < 0.35:      # raised inner panel
        q = box(name + '_q', sx * r.uniform(0.5, 0.75), sy * r.uniform(0.5, 0.75), sz * 0.5, (sx * r.uniform(-0.08, 0.08), sy * r.uniform(-0.08, 0.08), sz * 0.55), mat=mat, bevel=0.015); q.parent = root
    elif k < 0.6:     # vent slots
        n = r.randint(3, 6)
        for i in range(n):
            s = box(name + f'_v{i}', sx * 0.6, sy * 0.05, sz * 0.4, (0, -sy * 0.3 + i * sy * 0.6 / max(1, n - 1), sz * 0.5), mat=dm, bevel=0.006); s.parent = root
    elif k < 0.8:     # round port
        c = cyl(name + '_c', min(sx, sy) * 0.22, sz * 0.5, (0, 0, sz * 0.55), mat=chrome(), bevel=0.01); c.parent = root
        c2 = cyl(name + '_c2', min(sx, sy) * 0.13, sz * 0.6, (0, 0, sz * 0.62), mat=dm); c2.parent = root
    for (bx, by) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):    # bolts
        if r.random() < 0.75:
            b = cyl(name + f'_b{bx}{by}', min(sx, sy) * 0.035, sz * 0.25, (bx * sx * 0.4, by * sy * 0.4, sz * 0.55), mat=chrome(), n=12); b.parent = root
    if glow and r.random() < 0.3:
        g = box(name + '_g', sx * 0.7 if r.random() < 0.5 else sx * 0.06, sy * 0.06 if r.random() < 0.5 else sy * 0.7, sz * 0.3, (0, 0, sz * 0.52), mat=emit(), bevel=0); g.parent = root
    return root

def cable(name, pts, r, mat=None):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 4
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for bp, p in zip(sp.bezier_points, pts):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); _link(o); o.data.materials.append(mat or rubber()); return o

def text3d(name, txt, font_path, size, extrude, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), mat=None, bevel=0.01, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = txt; cu.font = bpy.data.fonts.load(font_path)
    cu.size = size; cu.extrude = extrude; cu.bevel_depth = bevel; cu.bevel_resolution = 3
    cu.align_x = align; cu.align_y = 'CENTER'
    o = bpy.data.objects.new(name, cu); _link(o); o.location = loc; o.rotation_euler = rot
    o.data.materials.append(mat or chrome()); return o

# ------------------------------------------------------------------ lights / camera
def area(name, loc, target, energy, size, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = energy; l.size = size; l.color = col
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); return o

def point(name, loc, energy, col=(1, 0.08, 0.05), radius=0.1):
    l = bpy.data.lights.new(name, 'POINT'); l.energy = energy; l.color = col; l.shadow_soft_size = radius
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc; return o

def studio(key=900, rim=1400, fill=60, scale=1.0):
    """Cool key top-left, two red rims, faint fill: the poster look in 3D."""
    s = scale
    area('key', (-6 * s, -8 * s, 8 * s), (0, 0, 0), key, 6 * s, (0.85, 0.9, 1.0))
    area('rimL', (-9 * s, 3 * s, 2 * s), (0, 0, 0), rim, 3 * s, (1, 0.08, 0.06))
    area('rimR', (9 * s, 3 * s, 2 * s), (0, 0, 0), rim, 3 * s, (1, 0.08, 0.06))
    area('fill', (0, -10 * s, -2 * s), (0, 0, 0), fill, 10 * s, (1, 0.6, 0.6))
    # long strip lights: give chrome the long specular streaks of the film look
    area('stripT', (0, -5 * s, 7 * s), (0, 0, 0), key * 0.6, 0.4 * s, (1, 1, 1)).data.shape = 'RECTANGLE'
    o = bpy.data.objects['stripT']; o.data.size = 14 * s; o.data.size_y = 0.3 * s

def reflectors(scale=1.0, strength=6.0):
    """Big soft-box cards outside the frame: invisible to the camera, but give chrome its long bright reflections."""
    s = scale
    for i, (loc, rot, w, h, st) in enumerate([((0, -18 * s, 9 * s), (math.radians(60), 0, 0), 30 * s, 3 * s, 1.0),
                                              ((-14 * s, -10 * s, 2 * s), (math.radians(90), 0, math.radians(-60)), 4 * s, 16 * s, 0.6),
                                              ((14 * s, -10 * s, 2 * s), (math.radians(90), 0, math.radians(60)), 4 * s, 16 * s, 0.6),
                                              ((0, -16 * s, -8 * s), (math.radians(120), 0, 0), 30 * s, 2 * s, 0.35)]):
        o = box(f'refl{i}', w, h, 0.01, loc, rot, mat=emit(f'refl_m{i}', (1, 0.97, 0.95), strength * st), bevel=0)
        o.visible_camera = False; o.visible_shadow = False

def camera(loc, target, lens=35, dof=None, fstop=2.8):
    c = bpy.data.cameras.new('CAM'); c.lens = lens; c.sensor_width = 36
    o = bpy.data.objects.new('CAM', c); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.camera = o
    if dof:
        c.dof.use_dof = True; c.dof.focus_distance = dof; c.dof.aperture_fstop = fstop
    return o

def look_at(o, target):
    d = Vector(target) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

def key(o, path, frame, value=None, interp=None):
    if value is not None: setattr(o, path, value)
    o.keyframe_insert(path, frame=frame)
    if interp:
        ad = o.animation_data
        try:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points: kp.interpolation = interp
        except Exception:
            pass

def linear_all():
    """Set every keyframe to linear (for constant spins / loops). Blender 5 uses layered actions; handle both."""
    for o in bpy.data.objects:
        ad = o.animation_data
        if not ad or not ad.action: continue
        fcs = []
        try: fcs = list(ad.action.fcurves)
        except Exception: pass
        if not fcs:
            try:
                for layer in ad.action.layers:
                    for strip in layer.strips:
                        for cb in strip.channelbags: fcs += list(cb.fcurves)
            except Exception: pass
        for fc in fcs:
            if fc.data_path.startswith('rotation') and getattr(o, '_spin', False): pass
            for kp in fc.keyframe_points:
                if o.get('linear'): kp.interpolation = 'LINEAR'

def motion_blur(on=True, shutter=0.5):
    sc = bpy.context.scene; sc.render.use_motion_blur = on; sc.render.motion_blur_shutter = shutter

def render_frames(outdir, f0, f1, step=1):
    sc = bpy.context.scene; os.makedirs(outdir, exist_ok=True)
    tm = os.environ.get('TMAP')   # e.g. '96:240' stretches the 96-frame choreography over 240 frames (10 s loop)
    if tm:
        a, b = map(int, tm.split(':')); sc.render.frame_map_old, sc.render.frame_map_new = a, b
    for f in range(f0, f1 + 1, step):
        if os.path.exists(f'{outdir}/f{f:04d}.png'): continue   # resume-safe
        sc.frame_set(f); sc.render.filepath = f'{outdir}/f{f:04d}.png'
        bpy.ops.render.render(write_still=True); print('frame', f, flush=True)

def img_plane(name, path, height, loc, rot=(math.pi / 2, 0, 0), strength=1.0, mat_name=None):
    """Artwork card (PNG with alpha) placed in the scene: unlit so the art keeps its colours; machinery can occlude it."""
    img = bpy.data.images.load(path); w, h = img.size; wd = height * w / h
    o = box(name, wd, height, 0.0001, loc, rot, bevel=0)
    m = bpy.data.materials.new(mat_name or name + '_m'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = img; tx.extension = 'CLIP'
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / wd, 1 / height, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector'])
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    nt.links.new(tx.outputs['Color'], em.inputs['Color'])
    tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(tx.outputs['Alpha'], mx.inputs['Fac']); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(mx.outputs[0], out.inputs[0])
    o.data.materials.clear(); o.data.materials.append(m)
    o.visible_shadow = False
    return o, em

ART = os.environ.get('ART', '')          # banner work dir: cut_char.png, cut_title_red5.png, cut_odu_cream.png
ASSETS = os.environ.get('ASSETS', os.path.dirname(os.path.abspath(__file__)) + '/../assets/')

def fade_strength(em, keys):
    """keys: [(frame, strength)] on an emission node (reveal / flicker the artwork)."""
    for f, s in keys:
        em.inputs['Strength'].default_value = s; em.inputs['Strength'].keyframe_insert('default_value', frame=f)
