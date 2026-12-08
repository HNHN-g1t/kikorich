"""Look-dev still: cute dwarf woodcutter, flat-ish cute 3D (pastel, soft light, thin outlines).

python3 scripts/dwarf_lookdev.py [pct=50] [spp=32] [pose=raise|hit]
-> blender/dwarf.blend, render/lookdev/dwarf_<pose>.png
"""
import os, sys, math
import bpy
import bmesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# works both as `python3 dwarf_lookdev.py 50 32 hit` (bpy module) and
# `blender -b -P dwarf_lookdev.py -- 50 32 hit` (Blender app, e.g. on Windows)
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
pct = int(ARGV[0]) if len(ARGV) > 0 else 50
spp = int(ARGV[1]) if len(ARGV) > 1 else 32
pose = ARGV[2] if len(ARGV) > 2 else 'raise'

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
R = math.radians


def hexc(h, a=1.0):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)


MATS = {}


def mat(name, color, rough=0.85, spec=0.15, sss=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = hexc(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.3, 0.12, 0.08)
        b.inputs['Subsurface Scale'].default_value = 0.05
    clay(m, b)
    MATS[name] = m
    return m


def clay(m, b, strength=0.35):
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    tc = N.new('ShaderNodeTexCoord')
    lump = N.new('ShaderNodeTexNoise'); lump.inputs['Scale'].default_value = 9.0
    lump.inputs['Detail'].default_value = 2.0; lump.inputs['Roughness'].default_value = 0.5
    smudge = N.new('ShaderNodeTexVoronoi'); smudge.inputs['Scale'].default_value = 34.0
    prints = N.new('ShaderNodeTexWave'); prints.wave_type = 'RINGS'
    prints.inputs['Scale'].default_value = 22.0; prints.inputs['Distortion'].default_value = 6.0
    prints.inputs['Detail'].default_value = 1.0
    for t in (lump, smudge, prints):
        L.new(tc.outputs['Object'], t.inputs['Vector'])
    m1 = N.new('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'
    L.new(smudge.outputs['Distance'], m1.inputs[0]); m1.inputs[1].default_value = 0.6
    L.new(lump.outputs['Fac'], m1.inputs[2])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY_ADD'
    L.new(prints.outputs['Fac'], m2.inputs[0]); m2.inputs[1].default_value = 0.12
    L.new(m1.outputs[0], m2.inputs[2])
    bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = 0.004
    L.new(m2.outputs[0], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], b.inputs['Normal'])
    # tone wobble +-5 % (hand-mixed clay is never perfectly even)
    col = b.inputs['Base Color'].default_value[:]
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.93; mr.inputs['To Max'].default_value = 1.05
    L.new(lump.outputs['Fac'], mr.inputs['Value'])
    mix.inputs['Factor'].default_value = 1.0
    mix.inputs['A'].default_value = col
    L.new(mr.outputs['Result'], mix.inputs['B'])
    L.new(mix.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = min(b.inputs['Roughness'].default_value, 0.7)
    b.inputs['Specular IOR Level'].default_value = max(b.inputs['Specular IOR Level'].default_value, 0.25)


LOWPOLY = os.environ.get('LOWPOLY', '1') != '0'   # faceted flat-shaded clay (LOWPOLY=0 -> smooth)


def put(o, m=None, sub=2, parent=None, smooth=True):
    if m:
        o.data.materials.append(m)
    if LOWPOLY:
        sub, smooth = min(sub, 1), False
    if sub:
        md = o.modifiers.new('sub', 'SUBSURF')
        md.levels = md.render_levels = sub
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def sphere(name, loc, scale, m, parent=None, sub=2, rot=(0, 0, 0), ico=False):
    if ico:      # scenery canopies: big low-poly facets like the reference forest
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, location=loc, rotation=rot)
        sub = 0
    elif LOWPOLY:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    return put(o, m, sub, parent)


def cyl(name, loc, r, d, m, parent=None, rot=(0, 0, 0), sub=1, v=24, r2=None):
    if LOWPOLY:
        v = min(v, 14)
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=v, radius1=r, radius2=r2, depth=d, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    if sub:
        bv = o.modifiers.new('bev', 'BEVEL')
        bv.width = min(r, d) * 0.18
        bv.segments = 3
    return put(o, m, 0, parent)


def half_log(name, loc, r, h, rot, parent=None, seg=16):
    """half-cylinder split piece: bark on the round side, pale wood on the split face and ends"""
    bm = bmesh.new()
    ring = [(r * math.cos(math.pi * i / seg), r * math.sin(math.pi * i / seg)) for i in range(seg + 1)]
    bot = [bm.verts.new((x, y, -h / 2)) for x, y in ring]
    top = [bm.verts.new((x, y, h / 2)) for x, y in ring]
    for i in range(seg):
        bm.faces.new((bot[i], bot[i + 1], top[i + 1], top[i])).material_index = 0
    bm.faces.new((bot[-1], bot[0], top[0], top[-1])).material_index = 1      # split face
    bm.faces.new(list(reversed(bot))).material_index = 1
    bm.faces.new(top).material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    o = bpy.data.objects.new(name, me)
    sc.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    me.materials.append(BARK)
    me.materials.append(WOOD)
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.012; bv.segments = 2
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    sc.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if parent:
        o.parent = parent
    return o


def box(name, loc, size, m, parent=None, bev=0.3, rot=(0, 0, 0), sub=1):
    """rounded clay block: size = full (x, y, z); bev = fraction of the smallest side rounded off"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bv = o.modifiers.new('bev', 'BEVEL')
    bv.width = min(size) * bev
    bv.segments = 3
    return put(o, m, sub, parent)


# ---------------------------------------------------------------- palette (warm storybook pastel)
SKIN = mat('skin', '#F2BE9C', 0.7, 0.25, sss=0.15)
NOSE = mat('nose', '#EFA287', 0.6, 0.3, sss=0.15)
CHEEK = mat('cheek', '#F2A08E', 0.9, 0.1)
BEARD = mat('beard', '#EEE6D4', 0.95, 0.05)
HAT = mat('hat', '#D8513B', 0.9, 0.1)
TUNIC = mat('tunic', '#4E8A4F', 0.9, 0.1)
BELT = mat('belt', '#7A4A2B', 0.6, 0.2)
GOLD = mat('gold', '#F2C14E', 0.35, 0.5)
BOOT = mat('boot', '#5C3A23', 0.6, 0.2)
PANTS = mat('pants', '#E4D7BC', 0.9, 0.1)
EYE = mat('eye', '#211816', 0.2, 0.6)
WHITE = mat('white', '#FFFFFF', 0.2, 0.5)
HANDLE = mat('handle', '#7C4C2C', 0.7, 0.15)
STEEL = mat('steel', '#BDBAB3', 0.55, 0.3)
MOUTH = mat('mouth', '#9C7A64', 0.9, 0.1)
BARK = mat('bark', '#8C5E3C', 0.9, 0.1)
WOOD = mat('wood', '#F0D3A0', 0.9, 0.1)
RING = mat('ring', '#E2B97F', 0.9, 0.1)
GRASS = mat('grass', '#A9D18E', 0.95, 0.05)
LEAF = mat('leaf', '#7FBF7A', 0.95, 0.05)
LEAF2 = mat('leaf2', '#94CC86', 0.95, 0.05)
TRUNK = mat('trunk', '#9C6B48', 0.95, 0.05)
PATH = mat('path', '#E8D3A8', 0.95, 0.05)

# ---------------------------------------------------------------- dwarf (about 2.4 heads tall, ~1.0 m)
from mathutils import Vector, Matrix


def hull(name, pts, m, parent=None, loc=(0, 0, 0), sub=1, bev=0.0):
    """convex hull of points -> soft-faceted clay solid (beard, axe head)"""
    bm = bmesh.new()
    for p in pts:
        bm.verts.new(p)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    o.location = loc
    if bev:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = bev; bv.segments = 2
    return put(o, m, sub, parent)


root = empty('dwarf', (0, 0, 0))
# stubby blocky boots + short cream trouser legs
for s in (-1, 1):
    box(f'boot{s}', (s * 0.088, -0.03, 0.045), (0.13, 0.2, 0.09), BOOT, root, bev=0.35)
    cyl(f'bootcuff{s}', (s * 0.088, 0.0, 0.095), 0.068, 0.04, BOOT, root)
    cyl(f'leg{s}', (s * 0.088, 0.0, 0.15), 0.066, 0.12, PANTS, root)
# tunic: boxy chest, belt band, skirt flaring to mid-thigh
box('body', (0, 0.0, 0.42), (0.37, 0.29, 0.27), TUNIC, root, bev=0.32)
cyl('skirt', (0, 0.0, 0.235), 0.205, 0.15, TUNIC, root, r2=0.18).scale = (1, 0.82, 1)
cyl('belt', (0, 0.0, 0.305), 0.192, 0.058, BELT, root).scale = (1, 0.82, 1)
# head group (tilts with the swing)
head = empty('head', (0, 0, 0.70), parent=root)
sphere('face', (0, 0, 0), (0.17, 0.165, 0.17), SKIN, head)
sphere('nose', (0, -0.172, -0.068), (0.048, 0.045, 0.043), NOSE, head)
for s in (-1, 1):
    sphere(f'cheek{s}', (s * 0.09, -0.14, -0.06), (0.022, 0.01, 0.014), CHEEK, head)
    sphere(f'eye{s}', (s * 0.06, -0.155, -0.03), (0.018, 0.012, 0.024), EYE, head)
    sphere(f'glint{s}', (s * 0.06 + 0.006, -0.165, -0.02), (0.0055, 0.003, 0.0065), WHITE, head, sub=1)
    # thick cream brows right under the hat cuff, inner ends pulled down (grumpy)
    box(f'brow{s}', (s * 0.064, -0.155, 0.008), (0.08, 0.045, 0.032), BEARD, head, bev=0.45,
        rot=(R(-10), R(-s * 16), R(s * 8)))
# beard: one long faceted V from the cheeks down over the chest (hull of stacked front arcs)
BR = [  # z, half-width, front y, back y
    (0.03, 0.182, -0.115, 0.06), (-0.06, 0.19, -0.195, 0.05), (-0.16, 0.18, -0.24, 0.0),
    (-0.26, 0.14, -0.25, -0.06), (-0.34, 0.078, -0.235, -0.11), (-0.41, 0.012, -0.205, -0.155)]
pts = []
for z, w, yf, yb in BR:
    for i in range(7):
        a = math.pi * (i / 6 - 0.5)
        pts.append((w * math.sin(a), yb + (yf - yb) * math.cos(a) ** 0.35, z))
    pts += [(-w, yb + 0.05, z), (w, yb + 0.05, z)]
hull('beard', pts, BEARD, head, sub=1)
sphere('hair', (0, 0.05, -0.045), (0.178, 0.14, 0.12), BEARD, head)       # cream hair under the cuff at the back
box('mouth', (0, -0.229, -0.14), (0.05, 0.01, 0.008), MOUTH, head, bev=0.45, sub=1)
# knit beanie: ribbed dome, thick rolled cuff, big pompom; whole hat leans back a touch
hat = empty('hat', (0, 0.0, 0.0), (R(-8), 0, 0), head)
CUFF = mat('cuff', '#CF4A35', 0.95, 0.05)
sphere('cap', (0, 0.01, 0.075), (0.192, 0.187, 0.16), HAT, hat)
cyl('cuffband', (0, 0.0, 0.055), 0.2, 0.095, CUFF, hat)
sphere('pom', (0, 0.02, 0.27), (0.058, 0.058, 0.055), HAT, hat)

# arms: shoulder -> elbow -> hand, driven by 2-bone IK onto two grips on the axe haft.
L1, L2 = 0.17, 0.17                      # upper arm, forearm (to hand centre)
sh = empty('shoulders', (0, 0, 0.50), (0, 0, 0), root)
head.parent = sh
head.location = (0, 0, 0.20)
arms, elbows = [], []
for s_ in (-1, 1):
    a = empty(f'arm{s_}', (s_ * 0.215, 0, 0), parent=sh)
    sphere(f'shoulder{s_}', (0, 0, -0.01), (0.085, 0.08, 0.085), TUNIC, a)     # puffy shoulder pad
    cyl(f'upper{s_}', (0, 0, -L1 / 2), 0.066, L1 * 0.8, TUNIC, a)
    e = empty(f'elbow{s_}', (0, 0, -L1), parent=a)
    sphere(f'elb{s_}', (0, 0, 0), (0.066, 0.066, 0.066), TUNIC, e)
    cyl(f'fore{s_}', (0, 0, -(L2 - 0.05) / 2), 0.064, L2 - 0.05, TUNIC, e, r2=0.06)
    sphere(f'hand{s_}', (0, 0, -L2 + 0.035), (0.04, 0.04, 0.04), SKIN, e)        # wrist (fist built later)
    arms.append(a); elbows.append(e)
axe = empty('axe', parent=sh)
# oversized axe (haft x1.2, head x1.3) so it still reads as mighty next to thick logs
HAFT_K, HEAD_K = 1.2, 1.3
HAFT = 0.72 * HAFT_K
AXE_Z = 0.19 - 0.69 * HAFT_K                             # head seat on the haft (butt stays at +0.19)
cyl('haft', (0, 0, 0.19 - HAFT / 2), 0.027, HAFT, HANDLE, axe)   # spans +0.19 .. -0.674 (grip at 0)
# head: matte wedge, flat cheeks, slightly convex flaring edge (0.39 m out from the haft)
prof = [(0.05, -0.04), (0.05, 0.04), (-0.03, 0.045), (-0.275, 0.12), (-0.295, 0.05), (-0.3, -0.02),
        (-0.29, -0.09), (-0.27, -0.13), (-0.03, -0.045)]
pts = []
for y, z in prof:
    t = 0.036 if y > -0.05 else 0.008
    pts += [(-t * HEAD_K, y * HEAD_K, z * HEAD_K), (t * HEAD_K, y * HEAD_K, z * HEAD_K)]
hd = hull('axehead', pts, STEEL, axe, loc=(0, 0, AXE_Z), sub=0, bev=0.007)
hd.modifiers.new('w', 'WEIGHTED_NORMAL')
edge = empty('edge', (0, -0.3 * HEAD_K, AXE_Z), parent=axe)   # cutting edge point
GRIP_L = 0.13                                            # front (left) hand this far up the haft


def frame(pos, zdir, ydir):
    z = (-zdir).normalized()
    x = ydir.cross(z).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4()
    m.translation = pos
    return m


def ik(k, target):
    a, e = arms[k], elbows[k]
    S = a.matrix_world.translation.copy()
    d = target - S
    L = min(d.length, L1 + L2 - 1e-4)
    over = d.length - L
    dn = d.normalized()
    sx = -1 if k == 0 else 1
    pole = Vector((sx, 0.15, -0.55)).normalized()        # elbows out and down
    pole = (pole - dn * pole.dot(dn)).normalized()
    ca = (L1 * L1 + L * L - L2 * L2) / (2 * L1 * L)
    ang = math.acos(max(-1, min(1, ca)))
    E = S + (dn * math.cos(ang) + pole * math.sin(ang)) * L1
    H = S + dn * L
    a.matrix_world = frame(S, E - S, pole)
    bpy.context.view_layer.update()
    e.matrix_world = frame(E, H - E, pole)
    return over


def set_pose(P):
    """P: body, head (rad); g = right-hand grip (x,y,z in shoulder space); phi = haft elevation from forward
    (rad, 0 = pointing forward, 90 = up); yaw (rad)"""
    sh.rotation_euler = (P['body'], 0, 0)
    head.rotation_euler = (P['head'], 0, 0)
    bpy.context.view_layer.update()
    phi, yaw = P['phi'], P['yaw']
    D = Vector((math.sin(yaw), -math.cos(phi) * math.cos(yaw), math.sin(phi) * math.cos(yaw))).normalized()
    B = Vector((0, -math.sin(phi), -math.cos(phi)))
    B = (B - D * B.dot(D)).normalized()
    G = sh.matrix_world @ Vector(P['g'])
    axe.matrix_world = frame(G, D, -B)
    bpy.context.view_layer.update()
    over = ik(1, G) + ik(0, G + D * P.get('gl', GRIP_L))
    bpy.context.view_layer.update()
    return over


def clearance():
    """smallest gap (m) between any arm part and the head (face + cap ~0.2 m)"""
    hc = bpy.data.objects['face'].matrix_world.translation
    gap = 9
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name.startswith(('upper', 'fore', 'elb', 'hand')):
            half = 0.08 if o.name.startswith(('upper', 'fore')) else 0.0
            for z in (-half, 0, half):
                p = o.matrix_world @ Vector((0, 0, z))
                gap = min(gap, (p - hc).length - 0.2 - 0.066)
    return gap


POSES = {'raise': dict(body=R(-5.3), head=R(7.1), g=(0.142, 0.147, 0.100), phi=R(121.1), yaw=R(12.7), gl=-0.160),
         'hit':   dict(body=R(16.0), head=R(-8.0), g=(0.050, -0.050, -0.292), phi=R(52.1), yaw=R(-4.6), gl=0.153)}
T_HIT = Vector((0.0, -0.66, 0.46))

if os.environ.get('SOLVE'):
    import random
    rnd = random.Random(int(os.environ.get('SEED', 3)))
    face = bpy.data.objects['face']

    def cost(P, kind):
        over = set_pose(P)
        c = 60 * over + 30 * max(0, 0.04 - clearance())
        e = edge.matrix_world.translation
        hc = face.matrix_world.translation
        if kind == 'raise':
            c += 8 * max(0, hc.z + 0.28 - e.z)          # blade high above the head
            c += 8 * max(0, 0.0 - e.y)                  # cocked back behind the head
            c += 3 * abs(e.x)
        else:
            c += 40 * (e - T_HIT).length
        return c

    LIM = {'raise': {'body': (-12, -2), 'head': (2, 12), 'phi': (95, 175), 'yaw': (-20, 20)},
           'hit': {'body': (6, 16), 'head': (-22, -8), 'phi': (-40, 60), 'yaw': (-20, 20)}}
    GLIM = {'raise': ((-0.1, 0.45), (-0.45, 0.15), (0.1, 0.5)), 'hit': ((-0.15, 0.15), (-0.5, -0.05), (-0.3, 0.2))}
    for kind in ('raise', 'hit'):
        lim = LIM[kind]
        best = dict(POSES[kind]); bc = cost(best, kind)
        for it in range(3000):
            sg = 0.5 if it < 1000 else (0.2 if it < 2000 else 0.06)
            P = {k: (tuple(v + rnd.gauss(0, sg * 0.3) for v in best[k]) if k == 'g' else best[k] + rnd.gauss(0, sg))
                 for k in best}
            for k, (lo, hi) in lim.items():
                P[k] = max(R(lo), min(R(hi), P[k]))
            if 'gl' in P:
                P['gl'] = max(-0.16, min(0.16, P['gl']))
                P['gl'] = math.copysign(max(0.12, abs(P['gl'])), P['gl'])   # two fists need room
            P['g'] = tuple(max(lo, min(hi, v)) for v, (lo, hi) in zip(P['g'], GLIM[kind]))
            c = cost(P, kind)
            if c < bc:
                best, bc = P, c
        over = set_pose(best)
        print('SOLVED', kind, f'cost {bc:.3f} reach_over {over:.3f} clear {clearance():.3f}',
              'edge', tuple(round(v, 3) for v in edge.matrix_world.translation))
        print(f"    '{kind}': dict(body=R({math.degrees(best['body']):.1f}), head=R({math.degrees(best['head']):.1f}), "
              f"g=({best['g'][0]:.3f}, {best['g'][1]:.3f}, {best['g'][2]:.3f}), phi=R({math.degrees(best['phi']):.1f}), "
              f"yaw=R({math.degrees(best['yaw']):.1f}), gl={best.get('gl', GRIP_L):.3f}),")
    raise SystemExit

set_pose(POSES['hit'])
HIT = edge.matrix_world.translation.copy()      # where the edge meets the log -> place the block there
print('edge at hit', tuple(round(v, 3) for v in HIT))
if pose in POSES:
    set_pose(POSES[pose])
    print('arm-head clearance (m):', round(clearance(), 3))
else:   # 'stand': model-sheet pose, arms hanging, no axe
    sh.rotation_euler = head.rotation_euler = (0, 0, 0)
    for k, s_ in enumerate((-1, 1)):
        arms[k].location = (s_ * 0.215, 0, 0)
        arms[k].rotation_euler = (R(-4), R(-s_ * 9), 0)
        elbows[k].location = (0, 0, -L1)
        elbows[k].rotation_euler = (R(-14), 0, 0)
    for o in [axe] + list(axe.children_recursive):
        o.hide_render = o.hide_viewport = True
    bpy.context.view_layer.update()


def fist(name, grip, a, b):
    """chunky mitten fist around point `grip`: a = haft axis, b = towards the wrist"""
    a = a.normalized()
    b = (b - a * b.dot(a)).normalized()
    c = a.cross(b)

    def part(nm, off, sz):
        o = sphere(nm, (0, 0, 0), (1, 1, 1), SKIN)
        o.matrix_world = Matrix.Translation(grip + a * off[0] + b * off[1] + c * off[2]) @ \
            Matrix((c * sz[2], b * sz[1], a * sz[0])).transposed().to_4x4()
    part(name + '_palm', (0, 0.028, 0.0), (0.058, 0.05, 0.056))
    for i, t in enumerate((-0.036, -0.012, 0.012, 0.036)):
        part(name + f'_f{i}', (t, -0.012, 0.04), (0.0155, 0.03, 0.024))
    part(name + '_thumb', (0.03, 0.0, -0.045), (0.034, 0.024, 0.02))


for k in range(2):
    H = elbows[k].matrix_world @ Vector((0, 0, -L2))
    E = elbows[k].matrix_world.translation
    if pose in POSES:
        ax = -axe.matrix_world.to_3x3().col[2]
        fist(f'fist{k}', H, ax, E - H)
    else:
        fist(f'fist{k}', H, Vector((0, 1 if k == 0 else -1, 0)), E - H)

# ---------------------------------------------------------------- chopping block + log + split pieces
LOGH = 0.2
BH = max(0.12, HIT.z - LOGH)
BLK = (HIT.x, HIT.y, 0)
cyl('block', (BLK[0], BLK[1], BH / 2), 0.27, BH, BARK, None)
cyl('block_top', (BLK[0], BLK[1], BH + 0.002), 0.255, 0.01, RING, None, sub=0)
if pose == 'raise':
    cyl('log', (BLK[0], BLK[1], BH + LOGH / 2), 0.14, LOGH, BARK, None)
    cyl('log_top', (BLK[0], BLK[1], BH + LOGH + 0.002), 0.13, 0.01, WOOD, None, sub=0)
else:
    for s in (-1, 1):   # the two halves just after the split, tipping apart
        half_log(f'half{s}', (BLK[0] + s * 0.075, BLK[1], BH + LOGH / 2 + 0.015), 0.135, LOGH,
                 (0, R(s * 22), R(-90 if s < 0 else 90)))
# split firewood that already flew off the block
for i, (x, y, rz) in enumerate([(0.55, -0.45, 20), (0.62, -0.72, 70), (-0.58, -0.5, -30), (-0.45, -0.95, 10)]):
    half_log(f'piece{i}', (x, y, 0.07), 0.12, 0.2, (R(90), 0, R(rz)))


def round_log(name, loc, r, h, upright, rz):
    """short bucked round: bark sides, pale end grain + a ring"""
    rot = (0, 0, R(rz)) if upright else (R(90), 0, R(rz))
    o = cyl(name, loc, r, h, BARK, None, rot=rot)
    for sgn in ((1,) if upright else (1, -1)):
        cyl(name + f'_end{sgn}', (0, 0, sgn * (h / 2 + 0.002)), r * 0.9, 0.006, WOOD, o, sub=0)
        cyl(name + f'_ring{sgn}', (0, 0, sgn * (h / 2 + 0.005)), r * 0.35, 0.004, RING, o, sub=0)
    return o


import random as _r
rr = _r.Random(5)
spots = [(1.25, -0.2), (1.55, 0.55), (-1.3, 0.25), (-1.6, -0.55), (0.95, -1.35), (-1.0, -1.45), (1.9, -0.9),
         (-0.3, 1.5), (0.6, 1.35), (-1.9, 0.95), (2.1, 0.2), (-0.15, -1.75)]
for i, (x, y) in enumerate(spots):
    r = rr.uniform(0.12, 0.17)
    up = rr.random() < 0.35
    h = rr.uniform(0.17, 0.26)
    round_log(f'round{i}', (x, y, h / 2 if up else r * 0.98), r, h, up, rr.uniform(0, 180))
# little stacked woodpile at the clearing's edge
for row in range(3):
    for i in range(5 - row):
        x = -1.25 + i * 0.16 + row * 0.08
        cyl(f'pile{row}_{i}', (x, 1.05, 0.08 + row * 0.14), 0.075, 0.45, BARK, None, rot=(R(90), 0, 0))
        cyl(f'pilef{row}_{i}', (x, 0.822, 0.08 + row * 0.14), 0.068, 0.01, WOOD, None, rot=(R(90), 0, 0), sub=0)

# ---------------------------------------------------------------- set: a small sunny clearing deep in the forest
FLOOR = mat('floor', '#5E7A4A', 0.95, 0.05)
MOSS = mat('moss', '#7FA65E', 0.95, 0.05)
PINE = mat('pine', '#3F6B4A', 0.95, 0.05)
PINE2 = mat('pine2', '#4F7D52', 0.95, 0.05)
DEEP = mat('deep', '#2F4E3C', 0.95, 0.05)
DTRUNK = mat('dtrunk', '#6E4A33', 0.95, 0.05)
MUSH = mat('mush', '#E0614F', 0.8, 0.2)
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=14, depth=0.2, location=(0, 0, -0.1))
put(bpy.context.object, FLOOR, 0)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=3.4, fill_type='NGON', location=(0, 0, 0.001))
put(bpy.context.object, GRASS, 0)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.05, fill_type='NGON', location=(0, -0.45, 0.003))
put(bpy.context.object, PATH, 0)
tr = _r.Random(11)


def pine(name, x, y, s, m):
    cyl(name + '_t', (x, y, 0.45 * s), 0.1 * s, 0.9 * s, DTRUNK, None)
    for k in range(3):
        cyl(name + f'_c{k}', (x, y, (0.75 + k * 0.55) * s), (0.75 - k * 0.18) * s, 0.9 * s, m, None, r2=0.05 * s, sub=0, v=8)


def round_tree(name, x, y, s, m):
    cyl(name + '_t', (x, y, 0.7 * s), 0.12 * s, 1.4 * s, DTRUNK, None)
    sphere(name + '_c', (x, y, 1.7 * s), (0.75 * s, 0.75 * s, 0.8 * s), m, None, ico=True)
    sphere(name + '_c2', (x + 0.35 * s, y - 0.2 * s, 1.35 * s), (0.45 * s, 0.45 * s, 0.45 * s), m, None, ico=True)


# ring of trees around the clearing, denser and darker further in
n = 0
for ring, (r0, cnt, sc0) in enumerate([(3.9, 18, 1.1), (5.3, 24, 1.4), (7.0, 32, 1.7), (9.2, 40, 2.0)]):
    for k in range(cnt):
        a = 2 * math.pi * (k + tr.uniform(-0.3, 0.3)) / cnt
        rad = r0 + tr.uniform(-0.4, 0.5)
        x, y = rad * math.cos(a), rad * math.sin(a)
        if y < -1.2 and abs(x) < 3.5 and ring < 2:    # keep the camera side open
            continue
        s_ = sc0 * tr.uniform(0.8, 1.2)
        m = [PINE2, PINE, PINE, DEEP][ring]
        (pine if tr.random() < 0.65 else round_tree)(f'tree{n}', x, y, s_, m if tr.random() < 0.7 else [LEAF2, PINE2, PINE, DEEP][ring])
        n += 1
for i in range(14):   # bushes + mushrooms along the clearing edge
    a = tr.uniform(0, 2 * math.pi); rad = tr.uniform(3.0, 3.6)
    x, y = rad * math.cos(a), rad * math.sin(a)
    if y < -1.5 and abs(x) < 2.5:
        continue
    sphere(f'bush{i}', (x, y, 0.12), (0.3, 0.26, 0.2), MOSS, None, ico=True)
for i, (x, y) in enumerate([(1.45, 0.95), (-1.6, -0.15), (0.35, 1.75), (-0.9, 1.3)]):
    cyl(f'mstem{i}', (x, y, 0.04), 0.018, 0.08, WOOD, None)
    sphere(f'mcap{i}', (x, y, 0.085), (0.05, 0.05, 0.03), MUSH, None)

# ---------------------------------------------------------------- light, world, camera, look
world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = hexc('#A9CBB8')
bg.inputs['Strength'].default_value = 0.7
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sc.collection.objects.link(sun)
sun.data.energy = 3.6
sun.data.angle = R(12)
sun.data.color = (1.0, 0.96, 0.9)
sun.rotation_euler = (R(30), R(-10), R(-35))      # high sun: only the clearing is lit

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 42
cam.location = tuple(map(float, os.environ.get('CAM', '2.4,-2.9,1.05').split(',')))
tgt = empty('cam_tgt', tuple(map(float, os.environ.get('TGT', '0.0,-0.3,0.62').split(','))))
c = cam.constraints.new('TRACK_TO')
c.target, c.track_axis, c.up_axis = tgt, 'TRACK_NEGATIVE_Z', 'UP_Y'
cam.data.dof.use_dof = True
cam.data.dof.focus_object = tgt
cam.data.dof.aperture_fstop = 5.6

sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = spp
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.resolution_percentage = pct
sc.view_settings.view_transform = 'Standard'     # flat, poster-like colours (no filmic wash-out)
sc.view_settings.look = 'None'
sc.render.use_freestyle = False                  # no outlines: shapes read by their low-poly facets

if pose == 'stand':   # model sheet: only the dwarf on a plain cream backdrop
    keep = {root} | set(root.children_recursive) | {o for o in bpy.data.objects if o.name.startswith('fist')}
    for o in bpy.data.objects:
        if o.type == 'MESH' and o not in keep:
            o.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    put(bpy.context.object, mat('sheet', '#F6E9D6', 0.95, 0.05), 0)
    bg.inputs['Color'].default_value = hexc('#F6E9D6')
    bg.inputs['Strength'].default_value = 1.0
    tgt.location = (0, 0, 0.52)
    cam.data.dof.use_dof = False
    if not os.environ.get('CAM'):
        cam.location = (0, -2.3, 0.6)

os.makedirs(os.path.join(ROOT, 'blender'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'dwarf.blend'))
out = os.path.join(ROOT, 'render', 'lookdev', f'dwarf_{pose}.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('WROTE', out)
