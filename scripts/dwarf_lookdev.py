"""Look-dev still: cute dwarf woodcutter, flat-ish cute 3D (pastel, soft light, thin outlines).

python3 scripts/dwarf_lookdev.py [pct=50] [spp=32] [pose=raise|hit]
-> blender/dwarf.blend, render/lookdev/dwarf_<pose>.png
"""
import os, sys, math
import bpy
import bmesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pct = int(sys.argv[1]) if len(sys.argv) > 1 else 50
spp = int(sys.argv[2]) if len(sys.argv) > 2 else 32
pose = sys.argv[3] if len(sys.argv) > 3 else 'raise'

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
    MATS[name] = m
    return m


def put(o, m=None, sub=2, parent=None, smooth=True):
    if m:
        o.data.materials.append(m)
    if sub:
        md = o.modifiers.new('sub', 'SUBSURF')
        md.levels = md.render_levels = sub
    if smooth:
        for p in o.data.polygons:
            p.use_smooth = True
    if parent:
        o.parent = parent
    return o


def sphere(name, loc, scale, m, parent=None, sub=2, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    return put(o, m, sub, parent)


def cyl(name, loc, r, d, m, parent=None, rot=(0, 0, 0), sub=1, v=24, r2=None):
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


# ---------------------------------------------------------------- palette (warm storybook pastel)
SKIN = mat('skin', '#F2B48F', 0.7, 0.25, sss=0.15)
NOSE = mat('nose', '#EE9479', 0.6, 0.3, sss=0.15)
CHEEK = mat('cheek', '#F58C8C', 0.9, 0.1)
BEARD = mat('beard', '#F4EEE4', 0.95, 0.05)
HAT = mat('hat', '#D9483B', 0.9, 0.1)
TUNIC = mat('tunic', '#4E8F6A', 0.9, 0.1)
BELT = mat('belt', '#6B4129', 0.6, 0.2)
GOLD = mat('gold', '#F2C14E', 0.35, 0.5)
BOOT = mat('boot', '#5A3A28', 0.6, 0.2)
PANTS = mat('pants', '#8A6A4F', 0.9, 0.1)
EYE = mat('eye', '#2A1E1A', 0.2, 0.6)
WHITE = mat('white', '#FFFFFF', 0.2, 0.5)
HANDLE = mat('handle', '#B07A4A', 0.7, 0.15)
STEEL = mat('steel', '#B9C4CC', 0.3, 0.6)
BARK = mat('bark', '#8C5E3C', 0.9, 0.1)
WOOD = mat('wood', '#F0D3A0', 0.9, 0.1)
RING = mat('ring', '#E2B97F', 0.9, 0.1)
GRASS = mat('grass', '#A9D18E', 0.95, 0.05)
LEAF = mat('leaf', '#7FBF7A', 0.95, 0.05)
LEAF2 = mat('leaf2', '#94CC86', 0.95, 0.05)
TRUNK = mat('trunk', '#9C6B48', 0.95, 0.05)
PATH = mat('path', '#E8D3A8', 0.95, 0.05)

# ---------------------------------------------------------------- dwarf (about 2.4 heads tall, ~1.0 m)
root = empty('dwarf', (0, 0, 0))
# legs + boots
for s in (-1, 1):
    cyl(f'leg{s}', (s * 0.11, 0, 0.16), 0.075, 0.18, PANTS, root)
    sphere(f'boot{s}', (s * 0.12, -0.04, 0.055), (0.1, 0.15, 0.07), BOOT, root)
# body
body = sphere('body', (0, 0, 0.42), (0.27, 0.23, 0.26), TUNIC, root)
bpy.ops.mesh.primitive_torus_add(major_radius=0.262, minor_radius=0.03, location=(0, 0, 0.36))
belt = put(bpy.context.object, BELT, 1, root)
belt.scale = (1, 0.86, 1)
cyl('buckle', (0, -0.235, 0.36), 0.045, 0.02, GOLD, root, rot=(R(90), 0, 0))
# head group (tilts with the swing)
head = empty('head', (0, 0, 0.72), parent=root)
sphere('face', (0, 0, 0), (0.2, 0.19, 0.2), SKIN, head)
sphere('nose', (0, -0.19, -0.02), (0.075, 0.07, 0.07), NOSE, head)
for s in (-1, 1):
    sphere(f'cheek{s}', (s * 0.11, -0.15, -0.035), (0.045, 0.02, 0.03), CHEEK, head)
    sphere(f'eye{s}', (s * 0.075, -0.175, 0.04), (0.024, 0.016, 0.03), EYE, head)
    sphere(f'glint{s}', (s * 0.075 + 0.008, -0.19, 0.052), (0.007, 0.004, 0.008), WHITE, head, sub=1)
    sphere(f'brow{s}', (s * 0.08, -0.17, 0.095), (0.06, 0.03, 0.028), BEARD, head, rot=(0, R(-s * 12), 0))
    sphere(f'ear{s}', (s * 0.195, 0, 0), (0.035, 0.04, 0.05), SKIN, head)
# beard: big soft cloud, slightly pointed at the bottom
sphere('beard', (0, -0.1, -0.2), (0.21, 0.13, 0.25), BEARD, head)
sphere('beard_tip', (0, -0.15, -0.38), (0.1, 0.075, 0.12), BEARD, head)
sphere('braid', (0, -0.165, -0.53), (0.05, 0.045, 0.08), BEARD, head)
for s in (-1, 1):
    sphere(f'mous{s}', (s * 0.07, -0.205, -0.07), (0.085, 0.045, 0.04), BEARD, head, rot=(0, R(s * 20), 0))
    sphere(f'side{s}', (s * 0.16, -0.06, -0.08), (0.07, 0.09, 0.14), BEARD, head)
# knit beanie with a folded cuff and a little pompom (dwarf, not garden gnome)
sphere('cap', (0, 0.0, 0.07), (0.215, 0.21, 0.19), HAT, head)
bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.045, location=(0, 0.0, 0.07), rotation=(R(-6), 0, 0))
put(bpy.context.object, mat('cuff', '#B8392F', 0.95, 0.05), 1, head)
sphere('pom', (0, 0.03, 0.27), (0.065, 0.065, 0.06), mat('cuff', '#B8392F'), head)
# beard braid bead
cyl('bead', (0, -0.16, -0.46), 0.04, 0.05, GOLD, head)

# arms: shoulder pivots, both hands on the axe handle
POSES = {'raise': dict(arm=R(-170), head=R(10), body=R(-10), axe=R(-35)),    # wind-up, axe cocked behind the head
         'hit':   dict(arm=R(-92), head=R(-16), body=R(14), axe=R(8))}     # contact: PAKAAN
sh = empty('shoulders', (0, 0, 0.53), (0, 0, 0), root)
arms = []
for s_ in (-1, 1):
    a = empty(f'arm{s_}', (s_ * 0.24, 0, 0), (0, s_ * R(26), 0), sh)
    a.rotation_mode = 'YXZ'      # inward tilt first, then the swing
    cyl(f'upper{s_}', (0, 0, -0.14), 0.06, 0.28, TUNIC, a)
    sphere(f'hand{s_}', (0, 0, -0.32), (0.065, 0.065, 0.065), SKIN, a)
    arms.append(a)
head.parent = sh
head.location = (0, 0, 0.19)
axe = empty('axe', (-0.05, 0, -0.30), (0, R(-26), 0), arms[1])
cyl('haft', (0, 0, -0.2), 0.022, 0.62, HANDLE, axe)
bpy.ops.mesh.primitive_cube_add(location=(0, -0.06, -0.47))
hd = bpy.context.object
hd.scale = (0.035, 0.12, 0.07)
put(hd, STEEL, 0, axe, smooth=False)
bv = hd.modifiers.new('bev', 'BEVEL'); bv.width = 0.02; bv.segments = 3
hd.modifiers.new('w', 'WEIGHTED_NORMAL')
edge = empty('edge', (0, -0.18, -0.47), parent=axe)       # cutting edge point


def set_pose(P):
    sh.rotation_euler = (P['body'], 0, 0)
    head.rotation_euler = (P['head'], 0, 0)
    for a in arms:
        a.rotation_euler.x = P['arm']
    axe.rotation_euler.x = P['axe']
    bpy.context.view_layer.update()


set_pose(POSES['hit'])
HIT = edge.matrix_world.translation.copy()      # where the edge meets the log -> place the block there
print('edge at hit', tuple(round(v, 3) for v in HIT))
set_pose(POSES[pose])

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
for i, (x, y, rz) in enumerate([(0.55, -0.45, 20), (0.62, -0.62, 70), (-0.58, -0.5, -30), (-0.5, -0.75, 10)]):
    cyl(f'piece{i}', (x, y, 0.06), 0.07, 0.24, WOOD, None, rot=(R(90), 0, R(rz)), v=6)
# woodpile behind
for row in range(3):
    for i in range(6 - row):
        x = -0.95 + i * 0.16 + row * 0.08
        cyl(f'pile{row}_{i}', (x, 0.75, 0.08 + row * 0.14), 0.075, 0.5, BARK, None, rot=(R(90), 0, 0))
        cyl(f'pilef{row}_{i}', (x, 0.495, 0.08 + row * 0.14), 0.068, 0.01, WOOD, None, rot=(R(90), 0, 0), sub=0)

# ---------------------------------------------------------------- set: grass island, rounded trees, path
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=6, depth=0.2, location=(0, 0, -0.1))
put(bpy.context.object, GRASS, 0)
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.95, fill_type='NGON', location=(0, -0.45, 0.002))
put(bpy.context.object, PATH, 0)
for i, (x, y, s) in enumerate([(-1.7, 2.6, 1.0), (1.9, 3.2, 1.25), (-0.4, 4.2, 1.4), (2.9, 1.4, 0.8), (-2.8, 1.6, 0.85)]):
    cyl(f'trunk{i}', (x, y, 0.35 * s), 0.09 * s, 0.7 * s, TRUNK, None)
    sphere(f'crown{i}', (x, y, 1.05 * s), (0.55 * s, 0.55 * s, 0.6 * s), LEAF if i % 2 else LEAF2, None, sub=2)
    sphere(f'crown_b{i}', (x + 0.25 * s, y - 0.1, 0.85 * s), (0.35 * s, 0.35 * s, 0.35 * s), LEAF2 if i % 2 else LEAF, None, sub=2)
for i, (x, y) in enumerate([(1.0, 0.3), (-1.2, -0.1), (0.9, 1.6), (-0.7, 1.9)]):
    sphere(f'bush{i}', (x, y, 0.1), (0.22, 0.2, 0.17), LEAF2, None)

# ---------------------------------------------------------------- light, world, camera, look
world = bpy.data.worlds.new('w')
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = hexc('#CFE8F2')
bg.inputs['Strength'].default_value = 1.1
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sc.collection.objects.link(sun)
sun.data.energy = 3.2
sun.data.angle = R(12)
sun.data.color = (1.0, 0.96, 0.9)
sun.rotation_euler = (R(50), R(-15), R(-35))

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
sc.collection.objects.link(cam)
sc.camera = cam
cam.data.lens = 60
cam.location = tuple(map(float, os.environ.get('CAM', '2.25,-4.6,1.35').split(',')))
tgt = empty('cam_tgt', (0.05, -0.2, 0.55))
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
# thin warm-brown outlines
sc.render.use_freestyle = True
sc.render.line_thickness_mode = 'RELATIVE'
ls = sc.view_layers[0].freestyle_settings.linesets[0] if sc.view_layers[0].freestyle_settings.linesets else \
    sc.view_layers[0].freestyle_settings.linesets.new('lines')
ls.select_by_visibility = True
ls.select_by_edge_types = True
ls.select_silhouette = True
ls.select_border = True
ls.select_crease = False
if ls.linestyle is None:
    ls.linestyle = bpy.data.linestyles.new('outline')
ls.linestyle.color = (0.22, 0.13, 0.09)
ls.linestyle.thickness = 1.6

os.makedirs(os.path.join(ROOT, 'blender'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, 'blender', 'dwarf.blend'))
out = os.path.join(ROOT, 'render', 'lookdev', f'dwarf_{pose}.png')
os.makedirs(os.path.dirname(out), exist_ok=True)
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print('WROTE', out)
