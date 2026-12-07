"""Animated dwarf woodcutter, synced to the ASMR loop (scripts/asmr_pakan_karan.py: PAKAAN -> KARAN every 2.3 s).

blender -b -P scripts/dwarf_anim.py -- [pct=100] [spp=256] [frames=all|a-b] [mode=all|build|render|mux]
  (also: python3 scripts/dwarf_anim.py 100 256 ...  with the bpy module)

  build : build the animated scene -> blender/dwarf_anim.blend
  render: + render PNG frames      -> render/dwarf_anim/f_####.png   (resumable: existing frames are skipped)
  mux   : encode frames + audio    -> render/dwarf_asmr.mp4           (Blender's own FFmpeg, H.264 + AAC)
  all   : build + render + mux (default)

GPU: picks OptiX > CUDA > HIP > oneAPI > Metal automatically; env DEVICE=CPU|OPTIX|CUDA|HIP|ONEAPI|METAL forces one.
Needs audio/mix/asmr_pakan_karan_events.json (+ .m4a for mux) from scripts/asmr_pakan_karan.py.

Sync: the axe edge meets the log on the frame of each PAKAAN onset; the halves fly apart and touch the
ground on the frame of each KARAN (first half on the side the KARAN is panned to; the softer second
karan = second half). A fresh log pops onto the block while the dwarf rests.
"""
import os, sys, json, math, random
import bpy
from mathutils import Vector, Quaternion, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
pct = int(ARGV[0]) if len(ARGV) > 0 else 100
spp = int(ARGV[1]) if len(ARGV) > 1 else 256
frames_arg = ARGV[2] if len(ARGV) > 2 else 'all'
mode = ARGV[3] if len(ARGV) > 3 else 'all'
FPS = int(os.environ.get('FPS', 30))
# ASMR=<name>  : audio/mix/<name>.m4a + <name>_events.json (from scripts/asmr_pakan_karan.py <cycles> <name>)
# DURATION=s   : cut the clip to this length (default: the whole audio file)
# CHOP=1       : no resting - he keeps chopping; the next log pops onto the block as soon as the axe is out
# TAG=<t>      : output names get _<t>
ASMR = os.environ.get('ASMR', 'asmr_pakan_karan')
TAG = ('_' + os.environ['TAG']) if os.environ.get('TAG') else ''
CHOP = bool(os.environ.get('CHOP'))
EVENTS = os.path.join(ROOT, 'audio', 'mix', ASMR + '_events.json')
AUDIO = os.path.join(ROOT, 'audio', 'mix', ASMR + '.m4a')
OUTDIR = os.path.join(ROOT, 'render', 'dwarf_anim' + TAG)
MP4 = os.path.join(ROOT, 'render', 'dwarf_asmr' + TAG + '.mp4')
BLEND = os.path.join(ROOT, 'blender', 'dwarf_anim' + TAG + '.blend')
R = math.radians

# ---------------------------------------------------------------- base scene (characters, set, light, camera, look)
os.environ['DWARF_BUILD_ONLY'] = '1'
LD = os.path.join(ROOT, 'scripts', 'dwarf_lookdev.py')
_argv = sys.argv
sys.argv = [LD, '--', str(pct), str(spp), 'raise']
G = {'__file__': LD, '__name__': 'dwarf_lookdev'}
try:
    exec(compile(open(LD, encoding='utf-8').read(), LD, 'exec'), G)
except SystemExit:
    pass
sys.argv = _argv
sc = bpy.context.scene
set_pose, POSES, HIT, BH, LOGH, BLK = G['set_pose'], G['POSES'], G['HIT'], G['BH'], G['LOGH'], G['BLK']
half_log, cyl, mat = G['half_log'], G['cyl'], G['mat']
BARK, WOOD = G['BARK'], G['WOOD']
sh, head, axe, arms, elbows = G['sh'], G['head'], G['axe'], G['arms'], G['elbows']

POSES = dict(POSES)
# solved like dwarf_lookdev.py SOLVE (no arm over-reach, arms clear of the head):
#   rest: axe head resting on the ground at his right front (not used with CHOP=1)
_h = POSES['hit']        # follow-through: lean 3 deg more, hands 3 cm lower, haft 15 deg down -> edge 3.3 cm into the block
POSES['follow'] = dict(_h, body=_h['body'] + R(3), g=(_h['g'][0], _h['g'][1], _h['g'][2] - 0.03), phi=_h['phi'] - R(15))
POSES['rest'] = dict(body=R(6.8), head=R(-2.4), g=(0.011, -0.072, -0.239), phi=R(5.2), yaw=R(44.9), gl=-0.160)
r_ = POSES['raise']
POSES['top'] = dict(r_, body=r_['body'] - R(2.0), head=r_['head'] + R(1.5), phi=r_['phi'] + R(3.0))   # tiny overshoot

# the static split pieces / log from the still are replaced by animated ones
for o in list(bpy.data.objects):
    if o.name.startswith(('piece', 'log')):
        bpy.data.objects.remove(o, do_unlink=True)

ev = json.load(open(EVENTS))
DUR = float(os.environ['DURATION']) if os.environ.get('DURATION') else ev['duration']
F_END = int(math.ceil(DUR * FPS)) - 1


def snap(t):
    return round(t * FPS) / FPS          # contact happens exactly on a frame


CYC = []
for c in [c for c in ev['cycles'] if c['split'] < DUR - 0.05]:
    h = snap(c['split'])
    lands = [snap(l['t']) for l in c['lands']]
    side = 1 if c['lands'][0]['pan'] >= 0 else -1          # +x is screen-right from this camera
    if len(lands) == 1:                                     # one KARAN: both halves land together
        lands.append(lands[0] + 1.0 / FPS)
    CYC.append(dict(h=h, lands=lands, side=side))


# ---------------------------------------------------------------- body animation (continuous in time, baked per frame)
def lerp_pose(A, B, u):
    A = dict(A); B = dict(B)
    A.setdefault('pole', G['POLE']); B.setdefault('pole', G['POLE'])
    P = {}
    for k in A:
        if isinstance(A[k], tuple):
            P[k] = tuple(a + (b - a) * u for a, b in zip(A[k], B[k]))
        else:
            P[k] = A[k] + (B[k] - A[k]) * u
    return P


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def pose_chop(t):
    """non-stop chopping: hit -> bite -> pull out and lift -> overshoot -> chop, timed on every split"""
    hs = [c['h'] for c in CYC]
    chop = lambda h, t: (lerp_pose(POSES['raise'], POSES['top'], smooth((t - h + 0.26) / 0.09)) if t < h - 0.17 else
                         lerp_pose(POSES['top'], POSES['hit'], ((t - h + 0.17) / 0.17) ** 2.2))
    if t < hs[0] - 0.26:
        P = dict(POSES['raise']); P['body'] += R(0.6) * math.sin(2 * math.pi * t / 2.3)
        return P
    for i, h in enumerate(hs):
        nxt = hs[i + 1] if i + 1 < len(hs) else None
        if t < h:
            return chop(h, t)
        if nxt is None or t < nxt - 0.26:
            if t < h + 0.07:
                return lerp_pose(POSES['hit'], POSES['follow'], 1 - (1 - (t - h) / 0.07) ** 2)
            if t < h + 0.30:
                return dict(POSES['follow'])
            end = (nxt - 0.26) if nxt else h + 1.6
            return lerp_pose(POSES['follow'], POSES['raise'], smooth((t - h - 0.30) / (end - h - 0.30)))
    return chop(hs[-1], t)


def pose_at(t):
    if CHOP:
        return pose_chop(t)
    # (t0, t1, from, to, easing) relative to the split time h
    for c in CYC:
        h = c['h']
        segs = [(-0.80, -0.26, 'rest', 'raise', smooth),
                (-0.26, -0.17, 'raise', 'top', smooth),
                (-0.17, 0.0, 'top', 'hit', lambda u: u ** 2.2),              # accelerating chop
                (0.0, 0.07, 'hit', 'follow', lambda u: 1 - (1 - u) ** 2),     # bites into the block
                (0.07, 0.45, 'follow', 'follow', smooth),
                (0.45, 1.05, 'follow', 'rest', smooth)]                      # pull out, back to rest
        for a, b, A, B, ez in segs:
            if h + a <= t < h + b:
                return lerp_pose(POSES[A], POSES[B], ez((t - h - a) / (b - a)))
    P = dict(POSES['rest'])
    P['body'] += R(0.8) * math.sin(2 * math.pi * t / 2.3)                    # breathing
    P['head'] += R(0.6) * math.sin(2 * math.pi * t / 2.3 + 0.8)
    return P


RIG = [axe] + list(arms) + list(elbows)          # set via matrix_world -> keyed as quaternions
for o in RIG:
    o.rotation_mode = 'QUATERNION'
prevq = {}
sc.frame_start, sc.frame_end = 0, F_END
sc.render.fps = FPS
for f in range(0, F_END + 1):
    set_pose(pose_at(f / FPS))
    for o in RIG:
        loc, q, _ = o.matrix_basis.decompose()
        if o.name in prevq and prevq[o.name].dot(q) < 0:
            q.negate()
        prevq[o.name] = q
        o.location = loc
        o.rotation_quaternion = q
        o.keyframe_insert('location', frame=f)
        o.keyframe_insert('rotation_quaternion', frame=f)
    for o in (sh, head):                             # set_pose drives these with rotation_euler
        o.keyframe_insert('rotation_euler', frame=f)


POP = []
if CHOP:
    hd_ = G['hd']
    for c in CYC:
        f = int(round((c['h'] + 0.30) * FPS))
        while f < F_END:
            sc.frame_set(f)
            if min((hd_.matrix_world @ v.co).z for v in hd_.data.vertices) > BH + LOGH + 0.08:
                break
            f += 1
        POP.append(f / FPS)
    print('log pops at', [round(p, 2) for p in POP])

# ---------------------------------------------------------------- logs, halves, chips
def vis(o, spans):
    """spans: [(t_on, t_off)], times in s; constant visibility keys"""
    on_frames = set()
    for a, b in spans:
        on_frames.update(range(int(round(a * FPS)), int(round(b * FPS))))
    keys = sorted({0, F_END} | {int(round(a * FPS)) for a, _ in spans} | {int(round(b * FPS)) for _, b in spans})
    for f in keys:
        hidden = f not in on_frames
        o.hide_render = o.hide_viewport = hidden
        o.keyframe_insert('hide_render', frame=f)
        o.keyframe_insert('hide_viewport', frame=f)


def const_keys(o):
    ad = o.animation_data
    if not ad or not ad.action:
        return
    try:
        curves = ad.action.fcurves
    except AttributeError:                     # Blender 5 layered actions
        curves = [fc for l in ad.action.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]
    for fc in curves:
        if fc.data_path in ('hide_render', 'hide_viewport'):
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT'


HR = 0.135                                   # half-log radius
Z0 = BH + LOGH / 2
rnd = random.Random(42)
occupied = [Vector((BLK[0], BLK[1])), Vector((0, 0)), Vector((0.12, -0.2)), Vector((-0.12, -0.2))]
occupied += [Vector(o.matrix_world.translation[:2]) for o in bpy.data.objects if o.name.startswith('round') and '_' not in o.name]
occupied += [Vector((-1.25 + i * 0.16, 1.05)) for i in range(5)] + [Vector((0.36, -0.42)), Vector((0.2, -0.25))]   # woodpile, resting axe


def landing_spot(side):
    for tries in range(400):
        d = 0.45 + rnd.uniform(0, 0.5) + tries * 0.002
        a = rnd.uniform(0.15, 1.2) if side > 0 else rnd.uniform(-0.25, 1.0)   # sideways / backwards, keep the camera side clear
        p = Vector((BLK[0] + side * d * math.cos(a), BLK[1] + d * math.sin(a)))
        if all((p - q).length > 0.31 for q in occupied):
            occupied.append(p)
            return p
    occupied.append(p)
    return p


def bake_half(o, side, h, tl, spot, flip, yaw):
    """upright half (round side facing `side`) -> ballistic arc + outward tumble -> lands at tl, small bounce"""
    q0 = Euler((0, 0, -side * math.pi / 2)).to_quaternion()
    tip = side * (math.pi / 2 + (math.pi if flip else 0))           # 90: lands bark-down, 270: split-face down
    z1 = (0.004 if flip else HR + 0.003)
    p0 = Vector((BLK[0] + side * 0.004, BLK[1], Z0))
    T = tl - h
    gz = 9.81
    vz = (z1 - Z0 + gz * T * T / 2) / T
    o.rotation_mode = 'QUATERNION'
    f0, f1 = int(round(h * FPS)), min(F_END, int(round((tl + 0.3) * FPS)))
    for f in range(f0 - 1, f1 + 1):
        t = f / FPS
        tau = t - h
        if tau <= 0:
            pos, q = p0, q0
        elif tau < T:
            u = tau / T
            pos = Vector((p0.x + (spot.x - p0.x) * u, p0.y + (spot.y - p0.y) * u, Z0 + vz * tau - gz * tau * tau / 2))
            q = Quaternion((0, 0, 1), yaw * u) @ Quaternion((0, 1, 0), tip * u) @ q0
        else:
            s = tau - T                                              # settle: little hop, slide, rocking
            k = math.exp(-s * 14)
            slide = 0.05 * (1 - math.exp(-s * 12))
            pos = Vector((spot.x + side * slide, spot.y, z1 + 0.022 * abs(math.sin(s * 32)) * k))
            rock = 0.10 * math.sin(s * 30) * k
            q = Quaternion((0, 0, 1), yaw) @ Quaternion((0, 1, 0), tip + side * rock) @ q0
        o.location = pos
        o.rotation_quaternion = q
        o.keyframe_insert('location', frame=f)
        o.keyframe_insert('rotation_quaternion', frame=f)


CHIP = mat('chip', '#F3DDB0', 0.9, 0.1)
bpy.ops.mesh.primitive_cube_add(size=1)
chip_src = bpy.context.object
chip_src.name = 'chip_src'
chip_src.scale = (0.03, 0.014, 0.006)
chip_src.data.materials.append(CHIP)
bpy.ops.object.transform_apply(scale=True)
bv = chip_src.modifiers.new('bev', 'BEVEL'); bv.width = 0.002
chip_src.hide_render = chip_src.hide_viewport = True

prev_off = 0.0
for i, c in enumerate(CYC):
    h = c['h']
    # the log for this cycle: pops onto the block after the previous split's halves are down
    appear = 0.0 if i == 0 else (POP[i - 1] if CHOP else CYC[i - 1]['h'] + 1.12)
    log = cyl(f'log{i}', (BLK[0], BLK[1], Z0), 0.14, LOGH, BARK, None)
    top = cyl(f'log{i}_top', (0, 0, LOGH / 2 + 0.002), 0.13, 0.01, WOOD, log, sub=0)
    vis(log, [(appear, h)]); vis(top, [(appear, h)])
    const_keys(log); const_keys(top)
    if i > 0:
        fa = int(round(appear * FPS))
        for df, s, dz in [(0, 0.05, 0.10), (2, 0.75, 0.05), (4, 1.10, 0.0), (6, 0.96, 0.0), (8, 1.0, 0.0)]:
            log.scale = (s, s, s)
            log.location = (BLK[0], BLK[1], Z0 + dz)
            log.keyframe_insert('scale', frame=fa + df)
            log.keyframe_insert('location', frame=fa + df)
    # the two halves
    first = c['side']
    for j, side in enumerate((first, -first)):
        o = half_log(f'half{i}_{j}', (0, 0, 0), HR, LOGH, (0, 0, 0))
        spot = landing_spot(side)
        bake_half(o, side, h, c['lands'][j], spot, flip=rnd.random() < 0.35, yaw=rnd.uniform(-0.6, 0.6))
        vis(o, [(h, DUR + 1)])
        const_keys(o)
    # a few chips
    for k in range(5):
        ch = chip_src.copy(); ch.data = chip_src.data
        sc.collection.objects.link(ch)
        ch.rotation_mode = 'XYZ'
        side = rnd.choice((-1, 1))
        T = rnd.uniform(0.28, 0.5)
        dx, dy = side * rnd.uniform(0.2, 0.7), rnd.uniform(-0.45, 0.25)
        z0, z1 = HIT.z - 0.02, 0.006
        vz = (z1 - z0 + 9.81 * T * T / 2) / T
        spin = Vector((rnd.uniform(-25, 25), rnd.uniform(-25, 25), rnd.uniform(-10, 10)))
        for f in range(int(round(h * FPS)), int(round((h + T) * FPS)) + 2):
            tau = min(f / FPS - h, T)
            u = tau / T
            ch.location = (BLK[0] + dx * u, BLK[1] + dy * u, z0 + vz * tau - 9.81 * tau * tau / 2)
            e = spin * tau
            ch.rotation_euler = (e.x, e.y, e.z) if u < 1 else (0, 0, e.z)
            ch.keyframe_insert('location', frame=f)
            ch.keyframe_insert('rotation_euler', frame=f)
        vis(ch, [(h, DUR + 1)])
        const_keys(ch)

# ---------------------------------------------------------------- quality render settings + GPU
sc.render.resolution_percentage = pct
sc.cycles.samples = spp
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.01
sc.cycles.max_bounces = 6
sc.cycles.use_denoising = True
sc.render.use_motion_blur = True
sc.render.motion_blur_shutter = 0.5
sc.render.use_persistent_data = False   # True left stale shrinkwrap beards (black) between frames
sc.render.film_transparent = False


def setup_device():
    want = os.environ.get('DEVICE', '').upper()
    if want == 'CPU':
        sc.cycles.device = 'CPU'
        return 'CPU'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except KeyError:
        sc.cycles.device = 'CPU'
        return 'CPU'
    for typ in ([want] if want else ['OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL']):
        try:
            prefs.compute_device_type = typ
        except TypeError:
            continue
        prefs.get_devices()
        devs = [d for d in prefs.devices if d.type == typ]
        if devs:
            for d in prefs.devices:
                d.use = d.type == typ
            sc.cycles.device = 'GPU'
            print('GPU:', typ, [d.name for d in devs])
            return typ
    sc.cycles.device = 'CPU'
    print('GPU not found -> CPU')
    return 'CPU'


DEV = setup_device()
try:
    sc.cycles.denoiser = 'OPTIX' if DEV == 'OPTIX' else 'OPENIMAGEDENOISE'
    sc.cycles.denoising_use_gpu = DEV != 'CPU'
except (TypeError, AttributeError):
    pass

# ---------------------------------------------------------------- cheap preview (check timing on CPU, final look later on GPU)
#   PREVIEW=workbench|eevee|cycles   lighter engine/settings; outputs go to *_preview so final frames are never mixed
#   PROXY=1                          dwarf as simple boxes, no face details (animation is identical)
PREVIEW = os.environ.get('PREVIEW', '').lower()
if PREVIEW:
    OUTDIR += '_preview'
    MP4 = MP4.replace('.mp4', '_preview.mp4')
    BLEND = BLEND.replace('.blend', '_preview.blend')
    if os.environ.get('PROXY'):
        import bmesh
        root_ = bpy.data.objects['dwarf']
        parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent and root_ in (o.parent, *o.parent_recursive)]
        dg = bpy.context.evaluated_depsgraph_get()
        for o in parts:
            if o.name.startswith(('eye', 'glint', 'brow', 'cheek', 'nose', 'mous', 'ear', 'beard_hull')):
                bpy.data.objects.remove(o, do_unlink=True)
                continue
            bb = [Vector(c) for c in o.evaluated_get(dg).bound_box]
            lo = Vector((min(c.x for c in bb), min(c.y for c in bb), min(c.z for c in bb)))
            hi = Vector((max(c.x for c in bb), max(c.y for c in bb), max(c.z for c in bb)))
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            for v in bm.verts:
                v.co = Vector((lo.x + (v.co.x + 0.5) * (hi.x - lo.x), lo.y + (v.co.y + 0.5) * (hi.y - lo.y),
                               lo.z + (v.co.z + 0.5) * (hi.z - lo.z)))
            me = bpy.data.meshes.new(o.name + '_box')
            bm.to_mesh(me); bm.free()
            for m in o.data.materials[:1]:
                me.materials.append(m)
            o.modifiers.clear()
            o.data = me
    for o in bpy.data.objects:                          # lighter geometry everywhere
        for md in o.modifiers:
            if md.type == 'SUBSURF':
                md.render_levels = min(md.render_levels, 1)
            elif md.type == 'BEVEL':
                md.segments = 1
    sc.render.use_motion_blur = False
    sc.render.use_persistent_data = False
    if PREVIEW == 'workbench':
        sc.render.engine = 'BLENDER_WORKBENCH'
        for m in bpy.data.materials:                     # workbench shows the viewport colour
            if m.use_nodes and 'Principled BSDF' in m.node_tree.nodes:
                m.diffuse_color = m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        sh_ = sc.display.shading
        sh_.light, sh_.color_type = 'STUDIO', 'MATERIAL'
        sh_.show_shadows, sh_.show_cavity = True, True
        sc.display.render_aa = '8'
    elif PREVIEW == 'eevee':
        sc.render.engine = 'BLENDER_EEVEE'
        sc.eevee.taa_render_samples = 16
    else:
        sc.cycles.samples = min(spp, 16)
        sc.cycles.max_bounces = 3
        sc.cycles.use_adaptive_sampling = True
        sc.cycles.adaptive_threshold = 0.05
    print('PREVIEW', PREVIEW, 'proxy' if os.environ.get('PROXY') else '', '->', OUTDIR)

sc.frame_set(0)
os.makedirs(os.path.dirname(BLEND), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print('SAVED', BLEND, f'frames 0-{F_END} @ {FPS} fps ({DUR:.1f} s), hits at frames',
      [int(round(c['h'] * FPS)) for c in CYC])

if mode in ('all', 'render'):
    if frames_arg == 'all':
        fl = range(0, F_END + 1)
    elif '-' in frames_arg:
        a, b = map(int, frames_arg.split('-'))
        fl = range(a, b + 1)
    else:
        fl = [int(x) for x in frames_arg.split(',')]
    os.makedirs(OUTDIR, exist_ok=True)
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_depth = '8'
    import time
    t0 = time.time()
    for n, f in enumerate(fl):
        out = os.path.join(OUTDIR, f'f_{f:04d}.png')
        if os.path.exists(out):
            continue
        sc.frame_set(f)
        sc.render.filepath = out
        bpy.ops.render.render(write_still=True)
        el = time.time() - t0
        print(f'RENDERED {f}  {el:.0f}s elapsed', flush=True)

if mode in ('all', 'mux'):
    files = [os.path.join(OUTDIR, f'f_{f:04d}.png') for f in range(F_END + 1)]
    missing = [p for p in files if not os.path.exists(p)]
    if missing:
        print(f'MUX skipped: {len(missing)} of {F_END + 1} frames not rendered yet')
    else:
        v = bpy.data.scenes.new('mux')
        v.render.fps = FPS
        v.render.resolution_x, v.render.resolution_y = sc.render.resolution_x, sc.render.resolution_y
        v.render.resolution_percentage = pct
        v.frame_start, v.frame_end = 1, F_END + 1
        se = v.sequence_editor_create()
        strips = se.strips if hasattr(se, 'strips') else se.sequences
        img = strips.new_image('frames', files[0], 1, 1)
        for p in files[1:]:
            img.elements.append(os.path.basename(p))
        strips.new_sound('audio', AUDIO, 2, 1)
        try:
            v.render.image_settings.media_type = 'VIDEO'
        except (AttributeError, TypeError):
            pass
        v.render.image_settings.file_format = 'FFMPEG'
        v.render.ffmpeg.format = 'MPEG4'
        v.render.ffmpeg.codec = 'H264'
        v.render.ffmpeg.constant_rate_factor = 'HIGH'
        v.render.ffmpeg.ffmpeg_preset = 'GOOD'
        v.render.ffmpeg.audio_codec = 'AAC'
        v.render.ffmpeg.audio_bitrate = 256
        v.render.ffmpeg.audio_mixrate = 48000
        v.render.ffmpeg.audio_channels = 'STEREO'
        v.render.filepath = MP4
        with bpy.context.temp_override(scene=v):
            bpy.ops.render.render(animation=True, scene=v.name)
        print('WROTE', MP4)
