"""KIKORICH common library: procedural modeling, materials, FP rigs, event logging.
Blender 5.x (bpy module). Every scene script imports this module."""
import bpy, bmesh, math, random, json, os
from mathutils import Vector, Matrix, Quaternion, Euler

FPS = 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVENTS = []
G = Vector((0, 0, -9.81))


# ------------------------------------------------------------------ events
def ev(frame, sound, **kw):
    """Register a sound event at the frame the tool touches the wood (global frame)."""
    d = dict(frame=int(frame), time=round(int(frame) / FPS, 4), sound=sound)
    d.update(kw)
    EVENTS.append(d)


def dump_events(scene_id):
    p = os.path.join(ROOT, 'blender', f'events_{scene_id}.json')
    with open(p, 'w') as f:
        json.dump(sorted(EVENTS, key=lambda e: e['frame']), f, indent=1, ensure_ascii=False)


# ------------------------------------------------------------------ scene
def reset(f0, f1, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    EVENTS.clear()
    sc = bpy.context.scene
    sc.name = name
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.fps = FPS
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = 16
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.volume_bounces = 0
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.45
    sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = 33
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Punchy'
    except Exception:
        pass
    sc.render.image_settings.file_format = 'PNG'
    sc.render.use_persistent_data = True
    sc.view_settings.exposure = 0.55
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.05
    random.seed(hash(name) & 0xffff)
    return sc


def interp(kind):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = kind


def coll():
    return bpy.context.scene.collection


def obj(name, me, mats=(), loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None, smooth=True):
    o = bpy.data.objects.new(name, me)
    coll().objects.link(o)
    if me is not None and mats and len(me.materials) == 0:
        for m in mats:
            me.materials.append(m)
    if parent is not None:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    if me is not None and smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    coll().objects.link(o)
    if parent is not None:
        o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.empty_display_size = 0.1
    return o


def instance(name, src, loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1), parent=None):
    """Linked duplicate sharing mesh data."""
    o = bpy.data.objects.new(name, src.data)
    coll().objects.link(o)
    if parent is not None:
        o.parent = parent
    o.location, o.rotation_euler, o.scale = loc, rot, scale
    return o


def bevel(o, w=0.004, seg=2):
    m = o.modifiers.new('bev', 'BEVEL')
    m.width, m.segments = w, seg
    m.limit_method = 'ANGLE'
    return m


def subsurf(o, lv=1):
    m = o.modifiers.new('sub', 'SUBSURF')
    m.levels = lv
    m.render_levels = lv
    return m


def look_at(o, target, roll_up=(0, 0, 1)):
    d = Vector(target) - o.matrix_world.translation if o.parent else Vector(target) - Vector(o.location)
    q = d.to_track_quat('-Z', 'Y')
    o.rotation_euler = q.to_euler()


def look_rot(loc, target, prev=None):
    q = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y')
    return q.to_euler('XYZ', prev) if prev is not None else q.to_euler()


def vis(o, f_on=None, f_off=None):
    """Constant visibility switching. Visible in [f_on, f_off)."""
    interp('CONSTANT')
    sc = bpy.context.scene
    if f_on is not None and f_on > sc.frame_start - 50:
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=sc.frame_start - 100)
        o.hide_render = False
        o.keyframe_insert('hide_render', frame=f_on)
    if f_off is not None:
        o.hide_render = False
        has = any(fc.data_path == 'hide_render' for fc in fcurves_of(o))
        if f_on is None and not has:
            o.keyframe_insert('hide_render', frame=sc.frame_start - 100)
        o.hide_render = True
        o.keyframe_insert('hide_render', frame=f_off)
    o.hide_viewport = False
    interp('BEZIER')


def fcurves_of(idb):
    ad = idb.animation_data
    if ad is None or ad.action is None:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except Exception:
        from bpy_extras import anim_utils
        cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
        return list(cb.fcurves) if cb else []


def set_interp(idb, path, f, kind):
    for fc in fcurves_of(idb):
        if fc.data_path == path:
            for kp in fc.keyframe_points:
                if abs(kp.co.x - f) < 0.01:
                    kp.interpolation = kind


def key_prop(idb, path, f, kind='BEZIER'):
    idb.keyframe_insert(path, frame=f)
    set_interp(idb, path, f, kind)


def key_loc(o, f, loc, kind='BEZIER'):
    o.location = loc
    key_prop(o, 'location', f, kind)


def key_rot(o, f, rot, kind='BEZIER'):
    o.rotation_euler = rot
    key_prop(o, 'rotation_euler', f, kind)


def key_scale(o, f, s, kind='BEZIER'):
    o.scale = s
    key_prop(o, 'scale', f, kind)


# ------------------------------------------------------------------ meshes
def _bm_to_me(bm, name):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return me


def m_box(name, sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    return _bm_to_me(bm, name)


def m_cyl(name, r1, r2, depth, seg=24, caps=True, base_at_zero=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=depth)
    if base_at_zero:
        bmesh.ops.translate(bm, vec=(0, 0, depth / 2), verts=bm.verts)
    return _bm_to_me(bm, name)


def m_sphere(name, r, u=16, v=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    return _bm_to_me(bm, name)


def m_ico(name, r, sub=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    return _bm_to_me(bm, name)


def m_log(name, r, length, seg=28, jitter=0.0):
    """Log along local Z, centered. mat 0 = bark (side), mat 1 = end grain (caps)."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r * 0.97, depth=length)
    for f in bm.faces:
        f.material_index = 1 if abs(f.normal.z) > 0.9 else 0
    if jitter:
        for v in bm.verts:
            rr = Vector((v.co.x, v.co.y)).length
            if rr > 1e-4:
                k = 1 + random.uniform(-jitter, jitter)
                v.co.x *= k
                v.co.y *= k
    return _bm_to_me(bm, name)


def m_sector(name, r, h, a0, a1, seg=None):
    """Firewood piece: circular sector of a round, axis at local origin, z in [0,h].
    mat 0 bark, mat 1 end grain, mat 2 split face."""
    full = abs(a1 - a0) >= 2 * math.pi - 1e-6
    n = seg or max(3, int(abs(a1 - a0) / (2 * math.pi) * 40))
    bm = bmesh.new()
    rings = []
    for z in (0.0, h):
        ring = []
        for i in range(n + (0 if full else 1)):
            a = a0 + (a1 - a0) * i / n
            rr = r * (1 + 0.015 * math.sin(a * 7 + 1.3))
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), z)))
        if not full:
            ring.append(bm.verts.new((0, 0, z)))
        rings.append(ring)
    lo, hi = rings
    m = len(lo)
    # caps
    f0 = bm.faces.new(list(reversed(lo)))
    f0.material_index = 1
    f1 = bm.faces.new(hi)
    f1.material_index = 1
    arc = n if full else n
    for i in range(arc):
        j = (i + 1) % m
        f = bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
        f.material_index = 0
    if not full:
        # split faces: last arc vertex -> center, center -> first vertex
        c = m - 1
        f = bm.faces.new((lo[n], lo[c], hi[c], hi[n]))
        f.material_index = 2
        f = bm.faces.new((lo[c], lo[0], hi[0], hi[c]))
        f.material_index = 2
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _bm_to_me(bm, name)


def sector_centroid(r, a0, a1):
    al = abs(a1 - a0)
    if al >= 2 * math.pi - 1e-6:
        return Vector((0, 0, 0))
    b = al / 2
    rc = 2 * r * math.sin(b) / (3 * b)
    am = (a0 + a1) / 2
    return Vector((rc * math.cos(am), rc * math.sin(am), 0))


def m_wedge_blade(name, L_head, h_edge2poll, edge_half=0.07, eye_half=0.04, thick=0.028):
    """Axe head. Edge line at z=0 along y in [-edge_half, edge_half] (local), poll at z=h."""
    bm = bmesh.new()
    e = edge_half
    t = thick
    h = h_edge2poll
    vs = [
        (-0.0015, -e, 0), (0.0015, -e, 0), (0.0015, e, 0), (-0.0015, e, 0),          # edge
        (-t * 0.55, -eye_half * 0.9, h * 0.55), (t * 0.55, -eye_half * 0.9, h * 0.55),
        (t * 0.55, eye_half * 0.9, h * 0.55), (-t * 0.55, eye_half * 0.9, h * 0.55),  # cheek
        (-t * 0.5, -eye_half, h), (t * 0.5, -eye_half, h), (t * 0.5, eye_half, h), (-t * 0.5, eye_half, h),  # poll
    ]
    v = [bm.verts.new(p) for p in vs]
    F = [(0, 1, 2, 3), (8, 11, 10, 9),
         (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0),
         (4, 8, 9, 5), (5, 9, 10, 6), (6, 10, 11, 7), (7, 11, 8, 4)]
    for f in F:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _bm_to_me(bm, name)


def m_prism_notch(name, w, h, d):
    """Triangular notch cutter: opening on -y face (width h in z), apex at depth d along +y."""
    bm = bmesh.new()
    pts = [(-w, -0.05, -h / 2), (-w, -0.05, h / 2), (-w, d, 0), (w, -0.05, -h / 2), (w, -0.05, h / 2), (w, d, 0)]
    v = [bm.verts.new(p) for p in pts]
    for f in [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]:
        bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _bm_to_me(bm, name)


# ------------------------------------------------------------------ materials
def _mat(name):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    return m, nt, nt.nodes.get('Principled BSDF'), nt.nodes.get('Material Output')


def nd(nt, t, loc=(0, 0), **kw):
    n = nt.nodes.new(t)
    n.location = loc
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def lk(nt, a, b):
    nt.links.new(a, b)


def ramp(nt, stops):
    r = nd(nt, 'ShaderNodeValToRGB')
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0][0], (*stops[0][1], 1)
    el[1].position, el[1].color = stops[-1][0], (*stops[-1][1], 1)
    for p, c in stops[1:-1]:
        e = el.new(p)
        e.color = (*c, 1)
    return r


def mix_rgb(nt):
    n = nd(nt, 'ShaderNodeMix')
    n.data_type = 'RGBA'
    ins = {s.identifier: s for s in n.inputs}
    outs = {s.identifier: s for s in n.outputs}
    return n, ins['Factor_Float'], ins['A_Color'], ins['B_Color'], outs['Result_Color']


def obj_coords(nt, scale=(1, 1, 1)):
    tc = nd(nt, 'ShaderNodeTexCoord')
    mp = nd(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = scale
    lk(nt, tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs['Vector']


def bump(nt, height, strength=0.3, dist=0.01):
    b = nd(nt, 'ShaderNodeBump')
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = dist
    lk(nt, height, b.inputs['Height'])
    return b.outputs['Normal']


HAZE = [(0.62, 0.70, 0.74)]


def add_haze(m, near=10.0, far=80.0, amount=0.5):
    """Aerial perspective: blend toward haze emission by camera distance."""
    nt = m.node_tree
    out = nt.nodes.get('Material Output')
    src = out.inputs['Surface'].links[0].from_socket
    cam = nd(nt, 'ShaderNodeCameraData')
    mr = nd(nt, 'ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = near
    mr.inputs['From Max'].default_value = far
    mr.inputs['To Max'].default_value = amount
    lk(nt, cam.outputs['View Distance'], mr.inputs['Value'])
    em = nd(nt, 'ShaderNodeEmission')
    em.inputs['Color'].default_value = (*HAZE[0], 1)
    em.inputs['Strength'].default_value = 1.0
    mx = nd(nt, 'ShaderNodeMixShader')
    lk(nt, mr.outputs['Result'], mx.inputs['Fac'])
    lk(nt, src, mx.inputs[1])
    lk(nt, em.outputs['Emission'], mx.inputs[2])
    lk(nt, mx.outputs['Shader'], out.inputs['Surface'])
    return m


def mat_plain(name, color, rough=0.6, metal=0.0, spec=0.5):
    m, nt, b, o = _mat(name)
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m


def mat_noise(name, c1, c2, scale=8.0, rough=0.7, bump_s=0.2, metal=0.0, coords=(1, 1, 1), detail=6.0):
    m, nt, b, o = _mat(name)
    v = obj_coords(nt, coords)
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    lk(nt, v, nz.inputs['Vector'])
    r = ramp(nt, [(0.3, c1), (0.7, c2)])
    lk(nt, nz.outputs['Fac'], r.inputs['Fac'])
    lk(nt, r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if bump_s:
        lk(nt, bump(nt, nz.outputs['Fac'], bump_s), b.inputs['Normal'])
    return m


def mat_bark(name='bark', dark=(0.045, 0.03, 0.022), light=(0.16, 0.12, 0.09), scale=5.0):
    m, nt, b, o = _mat(name)
    v = obj_coords(nt, (scale, scale, scale * 0.25))
    wv = nd(nt, 'ShaderNodeTexWave')
    wv.wave_type = 'BANDS'
    wv.bands_direction = 'X'
    wv.inputs['Scale'].default_value = 2.5
    wv.inputs['Distortion'].default_value = 14
    wv.inputs['Detail'].default_value = 6
    wv.inputs['Detail Scale'].default_value = 1.5
    lk(nt, v, wv.inputs['Vector'])
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 6
    nz.inputs['Detail'].default_value = 8
    lk(nt, v, nz.inputs['Vector'])
    r = ramp(nt, [(0.2, dark), (0.55, light), (0.9, (light[0] * 1.3, light[1] * 1.25, light[2] * 1.2))])
    mx = nd(nt, 'ShaderNodeMath', operation='MULTIPLY')
    lk(nt, wv.outputs['Fac'], mx.inputs[0])
    lk(nt, nz.outputs['Fac'], mx.inputs[1])
    lk(nt, wv.outputs['Fac'], r.inputs['Fac'])
    lk(nt, r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    lk(nt, bump(nt, mx.outputs['Value'], 0.9, 0.02), b.inputs['Normal'])
    return m


def mat_wood_split(name='wood_split', c1=(0.62, 0.44, 0.27), c2=(0.80, 0.62, 0.40)):
    """Freshly split fibrous face: long fibers along local Z."""
    m, nt, b, o = _mat(name)
    v = obj_coords(nt, (60, 60, 2.5))
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 1.0
    nz.inputs['Detail'].default_value = 10
    nz.inputs['Roughness'].default_value = 0.6
    lk(nt, v, nz.inputs['Vector'])
    r = ramp(nt, [(0.35, c1), (0.65, c2)])
    lk(nt, nz.outputs['Fac'], r.inputs['Fac'])
    lk(nt, r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.75
    lk(nt, bump(nt, nz.outputs['Fac'], 0.6, 0.004), b.inputs['Normal'])
    return m


def mat_endgrain(name='endgrain', R=0.2, rings=14, sap=(0.86, 0.70, 0.48), heart=(0.62, 0.38, 0.20),
                 line=(0.45, 0.28, 0.15)):
    """Concentric annual rings around the object's local Z axis."""
    m, nt, b, o = _mat(name)
    tc = nd(nt, 'ShaderNodeTexCoord')
    sep = nd(nt, 'ShaderNodeSeparateXYZ')
    lk(nt, tc.outputs['Object'], sep.inputs[0])
    cmb = nd(nt, 'ShaderNodeCombineXYZ')
    lk(nt, sep.outputs[0], cmb.inputs[0])
    lk(nt, sep.outputs[1], cmb.inputs[1])
    # radius
    ln = nd(nt, 'ShaderNodeVectorMath', operation='LENGTH')
    lk(nt, cmb.outputs[0], ln.inputs[0])
    # slight wobble of rings
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 3.0
    nz.inputs['Detail'].default_value = 3
    lk(nt, cmb.outputs[0], nz.inputs['Vector'])
    wob = nd(nt, 'ShaderNodeMath', operation='MULTIPLY_ADD')
    lk(nt, nz.outputs['Fac'], wob.inputs[0])
    wob.inputs[1].default_value = 0.012
    lk(nt, ln.outputs['Value'], wob.inputs[2])
    # ring pattern
    k = nd(nt, 'ShaderNodeMath', operation='MULTIPLY')
    lk(nt, wob.outputs['Value'], k.inputs[0])
    k.inputs[1].default_value = rings / R
    fr = nd(nt, 'ShaderNodeMath', operation='FRACT')
    lk(nt, k.outputs['Value'], fr.inputs[0])
    pw = nd(nt, 'ShaderNodeMath', operation='POWER')
    lk(nt, fr.outputs['Value'], pw.inputs[0])
    pw.inputs[1].default_value = 6.0
    # heartwood factor
    hm = nd(nt, 'ShaderNodeMapRange')
    hm.inputs['From Min'].default_value = R * 0.45
    hm.inputs['From Max'].default_value = R * 0.62
    lk(nt, ln.outputs['Value'], hm.inputs['Value'])
    mx, fac, A, B, res = mix_rgb(nt)
    lk(nt, hm.outputs['Result'], fac)
    A.default_value = (*heart, 1)
    B.default_value = (*sap, 1)
    mx2, fac2, A2, B2, res2 = mix_rgb(nt)
    lk(nt, pw.outputs['Value'], fac2)
    lk(nt, res, A2)
    B2.default_value = (*line, 1)
    # fine saw-texture noise
    fn = nd(nt, 'ShaderNodeTexNoise')
    fn.inputs['Scale'].default_value = 90
    lk(nt, tc.outputs['Object'], fn.inputs['Vector'])
    lk(nt, res2, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    lk(nt, bump(nt, fn.outputs['Fac'], 0.25, 0.002), b.inputs['Normal'])
    return m


def mat_steel(name='steel', edge=True):
    m, nt, b, o = _mat(name)
    v = obj_coords(nt, (30, 30, 30))
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 4
    nz.inputs['Detail'].default_value = 8
    lk(nt, v, nz.inputs['Vector'])
    r = ramp(nt, [(0.35, (0.05, 0.05, 0.055)), (0.6, (0.22, 0.21, 0.2))])
    lk(nt, nz.outputs['Fac'], r.inputs['Fac'])
    lk(nt, r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.9
    rr = ramp(nt, [(0.3, (0.35, 0.35, 0.35)), (0.7, (0.6, 0.6, 0.6))])
    lk(nt, nz.outputs['Fac'], rr.inputs['Fac'])
    lk(nt, rr.outputs['Color'], b.inputs['Roughness'])
    if edge:
        # bright honed edge near local z=0
        tc = nd(nt, 'ShaderNodeTexCoord')
        sp = nd(nt, 'ShaderNodeSeparateXYZ')
        lk(nt, tc.outputs['Object'], sp.inputs[0])
        mr = nd(nt, 'ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.0
        mr.inputs['From Max'].default_value = 0.025
        mr.inputs['To Min'].default_value = 1.0
        mr.inputs['To Max'].default_value = 0.0
        lk(nt, sp.outputs[2], mr.inputs['Value'])
        mx, fac, A, B, res = mix_rgb(nt)
        lk(nt, mr.outputs['Result'], fac)
        lk(nt, r.outputs['Color'], A)
        B.default_value = (0.75, 0.74, 0.72, 1)
        lk(nt, res, b.inputs['Base Color'])
    return m


def mat_handle(name='hickory'):
    m = mat_noise(name, (0.33, 0.19, 0.09), (0.55, 0.36, 0.18), scale=2.0, rough=0.45, bump_s=0.05,
                  coords=(30, 30, 1.2))
    return m


def mat_flannel(name='flannel', a=(0.16, 0.035, 0.03), bcol=(0.03, 0.028, 0.03)):
    """Buffalo check flannel."""
    m, nt, b, o = _mat(name)
    v = obj_coords(nt, (1, 1, 1))
    ch = nd(nt, 'ShaderNodeTexChecker')
    ch.inputs['Scale'].default_value = 16.0
    ch.inputs['Color1'].default_value = (*a, 1)
    ch.inputs['Color2'].default_value = (*bcol, 1)
    lk(nt, v, ch.inputs['Vector'])
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 300
    lk(nt, v, nz.inputs['Vector'])
    lk(nt, ch.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95
    lk(nt, bump(nt, nz.outputs['Fac'], 0.3, 0.002), b.inputs['Normal'])
    try:
        b.inputs['Sheen Weight'].default_value = 0.6
    except Exception:
        pass
    return m


def mat_leather(name='leather', c1=(0.20, 0.10, 0.05), c2=(0.34, 0.19, 0.09), rough=0.55):
    return mat_noise(name, c1, c2, scale=25.0, rough=rough, bump_s=0.15, detail=4)


def mat_skin(name='skin'):
    m, nt, b, o = _mat(name)
    b.inputs['Base Color'].default_value = (0.55, 0.34, 0.24, 1)
    b.inputs['Roughness'].default_value = 0.5
    try:
        b.inputs['Subsurface Weight'].default_value = 0.15
        b.inputs['Subsurface Radius'].default_value = (0.6, 0.25, 0.12)
        b.inputs['Subsurface Scale'].default_value = 0.01
    except Exception:
        pass
    return m


def mat_ground(name='ground'):
    m, nt, b, o = _mat(name)
    v = obj_coords(nt, (1, 1, 1))
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = 0.35
    nz.inputs['Detail'].default_value = 8
    lk(nt, v, nz.inputs['Vector'])
    r = ramp(nt, [(0.35, (0.030, 0.022, 0.014)), (0.48, (0.055, 0.040, 0.022)), (0.6, (0.035, 0.055, 0.018)),
                  (0.75, (0.06, 0.085, 0.025))])
    lk(nt, nz.outputs['Fac'], r.inputs['Fac'])
    fn = nd(nt, 'ShaderNodeTexNoise')
    fn.inputs['Scale'].default_value = 40
    fn.inputs['Detail'].default_value = 4
    lk(nt, v, fn.inputs['Vector'])
    mx, fac, A, B, res = mix_rgb(nt)
    fac.default_value = 0.25
    lk(nt, r.outputs['Color'], A)
    lk(nt, fn.outputs['Color'], B)
    mx.blend_type = 'MULTIPLY'
    lk(nt, res, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95
    lk(nt, bump(nt, fn.outputs['Fac'], 0.5, 0.03), b.inputs['Normal'])
    return m


def mat_foliage(name='needles', c1=(0.02, 0.06, 0.025), c2=(0.06, 0.13, 0.04)):
    m = mat_noise(name, c1, c2, scale=14, rough=0.8, bump_s=0.6, detail=3)
    return m


def mat_emit(name, color, strength):
    m, nt, b, o = _mat(name)
    nt.nodes.remove(b)
    em = nd(nt, 'ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    em.inputs['Strength'].default_value = strength
    lk(nt, em.outputs[0], o.inputs['Surface'])
    return m


def mat_glass(name='glass', tint=(0.95, 0.97, 0.95), rough=0.02):
    m, nt, b, o = _mat(name)
    b.inputs['Base Color'].default_value = (*tint, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = 1.5
    return m


def mat_flame(name='flame', strength=12.0, f0=0, f1=300, speed=0.04):
    """Animated flame: emission + transparency driven by object-Z gradient and 4D noise."""
    m, nt, b, o = _mat(name)
    nt.nodes.remove(b)
    tc = nd(nt, 'ShaderNodeTexCoord')
    sp = nd(nt, 'ShaderNodeSeparateXYZ')
    lk(nt, tc.outputs['Generated'], sp.inputs[0])
    nz = nd(nt, 'ShaderNodeTexNoise')
    nz.noise_dimensions = '4D'
    nz.inputs['Scale'].default_value = 3.5
    nz.inputs['Detail'].default_value = 4
    nz.inputs['Distortion'].default_value = 1.5
    lk(nt, tc.outputs['Object'], nz.inputs['Vector'])
    interp('LINEAR')
    nz.inputs['W'].default_value = 0
    nz.inputs['W'].keyframe_insert('default_value', frame=f0)
    nz.inputs['W'].default_value = (f1 - f0) * speed
    nz.inputs['W'].keyframe_insert('default_value', frame=f1)
    interp('BEZIER')
    inv = nd(nt, 'ShaderNodeMath', operation='SUBTRACT')
    inv.inputs[0].default_value = 1.0
    lk(nt, sp.outputs[2], inv.inputs[1])
    mul = nd(nt, 'ShaderNodeMath', operation='MULTIPLY')
    lk(nt, inv.outputs[0], mul.inputs[0])
    lk(nt, nz.outputs['Fac'], mul.inputs[1])
    mul2 = nd(nt, 'ShaderNodeMath', operation='MULTIPLY')
    mul2.inputs[1].default_value = 2.2
    lk(nt, mul.outputs[0], mul2.inputs[0])
    r = ramp(nt, [(0.18, (0, 0, 0)), (0.35, (0.8, 0.10, 0.01)), (0.6, (1.0, 0.32, 0.03)), (0.9, (1.0, 0.62, 0.18))])
    lk(nt, mul2.outputs[0], r.inputs['Fac'])
    em = nd(nt, 'ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    lk(nt, r.outputs['Color'], em.inputs['Color'])
    tr = nd(nt, 'ShaderNodeBsdfTransparent')
    al = nd(nt, 'ShaderNodeMath', operation='GREATER_THAN')
    al.inputs[1].default_value = 0.33
    lk(nt, mul2.outputs[0], al.inputs[0])
    mx = nd(nt, 'ShaderNodeMixShader')
    lk(nt, al.outputs[0], mx.inputs['Fac'])
    lk(nt, tr.outputs[0], mx.inputs[1])
    lk(nt, em.outputs[0], mx.inputs[2])
    lk(nt, mx.outputs[0], o.inputs['Surface'])
    return m


# ------------------------------------------------------------------ world / light
def world_sky(zenith=(0.25, 0.42, 0.75), horizon=(0.85, 0.80, 0.70), ground=(0.12, 0.10, 0.08), strength=1.0):
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = nt.nodes.get('Background')
    tc = nd(nt, 'ShaderNodeTexCoord')
    sp = nd(nt, 'ShaderNodeSeparateXYZ')
    lk(nt, tc.outputs['Generated'], sp.inputs[0])
    r = ramp(nt, [(0.0, ground), (0.5, horizon), (0.62, horizon), (1.0, zenith)])
    mr = nd(nt, 'ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = -1
    mr.inputs['From Max'].default_value = 1
    lk(nt, sp.outputs[2], mr.inputs['Value'])
    lk(nt, mr.outputs['Result'], r.inputs['Fac'])
    lk(nt, r.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    return w, r, bg


def sun(name, rot, energy=4.0, color=(1.0, 0.85, 0.65), angle=0.03):
    d = bpy.data.lights.new(name, 'SUN')
    d.energy = energy
    d.color = color
    d.angle = angle
    o = obj(name, d, rot=rot, smooth=False)
    return o


def light(name, kind, loc, energy, color=(1, 0.8, 0.6), size=0.1, parent=None):
    d = bpy.data.lights.new(name, kind)
    d.energy = energy
    d.color = color
    try:
        d.shadow_soft_size = size
    except Exception:
        pass
    return obj(name, d, loc=loc, parent=parent, smooth=False)


def camera(name, loc, target, lens=22.0, active=True):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.sensor_fit = 'AUTO'
    d.clip_start = 0.02
    d.clip_end = 400
    c = obj(name, d, loc=loc, smooth=False)
    c.rotation_euler = look_rot(loc, target)
    if active:
        bpy.context.scene.camera = c
    return c


def cam_marker(cam, frame):
    m = bpy.context.scene.timeline_markers.new(cam.name, frame=frame)
    m.camera = cam


def smooth_noise(t, seed, freqs=(0.37, 0.61, 1.13)):
    return sum(math.sin(t * f * 2 * math.pi + seed * (i + 1) * 1.7) / (i + 1) for i, f in enumerate(freqs)) / 1.8


def handheld(cam, f0, f1, base_loc, target, amp=0.006, shakes=(), step=2, target_fn=None, loc_fn=None):
    """Bake handheld drift + impact shakes. shakes = [(frame, strength)]."""
    prev = None
    interp('BEZIER')
    for f in range(f0, f1 + 1, step):
        t = f / FPS
        loc = Vector(loc_fn(f) if loc_fn else base_loc)
        tgt = Vector(target_fn(f) if target_fn else target)
        off = Vector((smooth_noise(t, 1), smooth_noise(t, 2), smooth_noise(t, 3) * 0.6)) * amp
        toff = Vector((smooth_noise(t * 0.8, 4), smooth_noise(t * 0.8, 5), smooth_noise(t * 0.8, 6))) * amp * 4
        for (fs, s) in shakes:
            dt = f - fs
            if 0 <= dt < 14:
                k = s * math.exp(-dt / 3.5)
                toff += Vector((math.sin(dt * 2.3) * k, 0, -math.cos(dt * 2.9) * k))
                off += Vector((0, 0, -k * 0.15))
        cam.location = loc + off
        cam.rotation_euler = look_rot(cam.location, tgt + toff, prev)
        prev = cam.rotation_euler.copy()
        cam.keyframe_insert('location', frame=f)
        cam.keyframe_insert('rotation_euler', frame=f)


# ------------------------------------------------------------------ props
_M = {}


def M(key):
    """Shared material cache."""
    if key in _M:
        return _M[key]
    f = {
        'bark': lambda: mat_bark('bark'),
        'bark_bg': lambda: add_haze(mat_bark('bark_bg')),
        'split': lambda: mat_wood_split('split'),
        'split_dry': lambda: mat_wood_split('split_dry', (0.55, 0.45, 0.33), (0.72, 0.62, 0.48)),
        'endgrain': lambda: mat_endgrain('endgrain', R=0.2, rings=16),
        'endgrain_big': lambda: mat_endgrain('endgrain_big', R=0.42, rings=30),
        'endgrain_dry': lambda: mat_endgrain('endgrain_dry', R=0.16, rings=12, sap=(0.72, 0.62, 0.48),
                                             heart=(0.55, 0.40, 0.26), line=(0.38, 0.27, 0.17)),
        'steel': lambda: mat_steel('steel'),
        'steel_plain': lambda: mat_steel('steel_plain', edge=False),
        'handle': lambda: mat_handle('handle'),
        'flannel': lambda: mat_flannel('flannel'),
        'glove': lambda: mat_leather('glove', (0.30, 0.18, 0.09), (0.45, 0.29, 0.15), 0.7),
        'leather': lambda: mat_leather('leather', (0.16, 0.06, 0.025), (0.30, 0.13, 0.05), 0.4),
        'skin': lambda: mat_skin('skin'),
        'ground': lambda: mat_ground('ground'),
        'needles': lambda: mat_foliage('needles'),
        'needles_bg': lambda: add_haze(mat_foliage('needles_bg')),
        'leaves': lambda: mat_foliage('leaves', (0.05, 0.12, 0.02), (0.16, 0.26, 0.05)),
        'leaves_bg': lambda: add_haze(mat_foliage('leaves_bg', (0.05, 0.12, 0.02), (0.16, 0.26, 0.05))),
        'chip': lambda: mat_wood_split('chip', (0.75, 0.58, 0.38), (0.9, 0.76, 0.55)),
        'dust': lambda: mat_noise('dust', (0.45, 0.33, 0.2), (0.7, 0.55, 0.36), scale=60, rough=0.95, bump_s=0.3),
        'iron': lambda: mat_noise('iron', (0.015, 0.015, 0.017), (0.06, 0.055, 0.05), scale=30, rough=0.6,
                                  metal=0.6, bump_s=0.25),
        'plank': lambda: mat_noise('plank', (0.25, 0.15, 0.08), (0.45, 0.30, 0.17), scale=3, rough=0.6,
                                   coords=(1, 12, 1), bump_s=0.1),
        'logwall': lambda: mat_bark('logwall', (0.18, 0.11, 0.06), (0.36, 0.24, 0.13), 4),
        'stone': lambda: mat_noise('stone', (0.12, 0.12, 0.11), (0.3, 0.29, 0.27), scale=6, rough=0.9, bump_s=0.5),
        'shingle': lambda: mat_noise('shingle', (0.10, 0.08, 0.07), (0.22, 0.18, 0.14), scale=1.5,
                                     coords=(1, 8, 1), bump_s=0.4),
        'moss': lambda: mat_foliage('moss', (0.04, 0.09, 0.02), (0.12, 0.2, 0.04)),
    }[key]
    _M[key] = f()
    return _M[key]


def ground_plane(size=160, sub=120, disp=0.35, seed=1):
    me = bpy.data.meshes.new('ground')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=sub, y_segments=sub, size=size / 2)
    for v in bm.verts:
        x, y = v.co.x, v.co.y
        v.co.z = disp * (math.sin(x * 0.21 + seed) * math.cos(y * 0.17) + 0.5 * math.sin(x * 0.53 + y * 0.41))
    bm.to_mesh(me)
    bm.free()
    g = obj('ground', me, [M('ground')])
    return g


def ground_z(x, y, disp=0.35, seed=1):
    return disp * (math.sin(x * 0.21 + seed) * math.cos(y * 0.17) + 0.5 * math.sin(x * 0.53 + y * 0.41))


def make_conifer_src(name, h=14, r=3.0, bg=True):
    root = bpy.data.objects.new(name, None)
    coll().objects.link(root)
    root.hide_render = True
    trunk = obj(name + '_t', m_cyl(name + '_tm', 0.28, 0.08, h, 10, base_at_zero=True), [M('bark_bg' if bg else 'bark')])
    parts = [trunk]
    tiers = 9
    for i in range(tiers):
        z = h * (0.22 + 0.72 * i / tiers)
        rr = r * (1 - i / tiers * 0.85) * random.uniform(0.9, 1.1)
        c = obj(f'{name}_c{i}', m_cyl(f'{name}_cm{i}', rr, 0.05, h * 0.2, 9, base_at_zero=True),
                [M('needles_bg' if bg else 'needles')], loc=(0, 0, z), rot=(0, 0, i * 0.9))
        parts.append(c)
    return parts


def make_broadleaf_parts(name, h=11, r=3.0, bg=True):
    trunk = obj(name + '_t', m_cyl(name + '_tm', 0.3, 0.14, h * 0.75, 10, base_at_zero=True),
                [M('bark_bg' if bg else 'bark')])
    parts = [trunk]
    for i in range(5):
        a = i * 1.3
        c = obj(f'{name}_b{i}', m_ico(f'{name}_bm{i}', r * random.uniform(0.55, 0.8), 2), [M('leaves_bg' if bg else 'leaves')],
                loc=(math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, h * random.uniform(0.62, 0.9)))
        parts.append(c)
    return parts


def tree_collection(name, parts):
    c = bpy.data.collections.new(name)
    for p in parts:
        for cc in p.users_collection:
            cc.objects.unlink(p)
        c.objects.link(p)
    return c


def forest(center=(0, 0), rmin=7, rmax=60, n=140, seed=3, exclude=None, zfn=ground_z):
    """Scatter collection instances of a few tree variants."""
    rnd = random.Random(seed)
    srcs = []
    for i in range(3):
        srcs.append(tree_collection(f'conifer{i}', make_conifer_src(f'con{i}', h=rnd.uniform(13, 20), r=rnd.uniform(2.2, 3.4))))
    for i in range(2):
        srcs.append(tree_collection(f'broad{i}', make_broadleaf_parts(f'brd{i}', h=rnd.uniform(9, 13), r=rnd.uniform(2.4, 3.2))))
    out = []
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        d = math.sqrt(rnd.uniform(rmin ** 2, rmax ** 2))
        x, y = center[0] + math.cos(a) * d, center[1] + math.sin(a) * d
        if exclude and exclude(x, y):
            continue
        src = srcs[rnd.choice([0, 0, 1, 1, 2, 3, 4])]
        o = bpy.data.objects.new(f'tree{k}', None)
        o.instance_type = 'COLLECTION'
        o.instance_collection = src
        coll().objects.link(o)
        s = rnd.uniform(0.75, 1.3)
        o.location = (x, y, zfn(x, y) - 0.1)
        o.rotation_euler = (rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.03), rnd.uniform(0, 6.3))
        o.scale = (s, s, s * rnd.uniform(0.9, 1.15))
        out.append(o)
    return out


def scatter_debris(n=80, area=(-4, 4, -2, 8), seed=5, zfn=ground_z):
    """Ground clutter: stones, ferns (green cones), twigs."""
    rnd = random.Random(seed)
    fern = m_cyl('fern', 0.35, 0.02, 0.35, 7)
    stone = m_ico('stone', 0.15, 1)
    twig = m_cyl('twig', 0.012, 0.008, 0.6, 5)
    for i in range(n):
        x = rnd.uniform(area[0], area[1])
        y = rnd.uniform(area[2], area[3])
        k = rnd.random()
        if k < 0.4:
            o = obj(f'fern{i}', fern, [M('leaves')], loc=(x, y, zfn(x, y)), scale=(1, 1, rnd.uniform(0.6, 1.4)))
            o.rotation_euler.z = rnd.uniform(0, 6)
        elif k < 0.7:
            s = rnd.uniform(0.4, 1.6)
            obj(f'stone{i}', stone, [M('stone')], loc=(x, y, zfn(x, y) - 0.03), scale=(s, s * 0.8, s * 0.5))
        else:
            obj(f'twig{i}', twig, [M('bark')], loc=(x, y, zfn(x, y) + 0.01),
                rot=(math.pi / 2, 0, rnd.uniform(0, 6)))


# ------------------------------------------------------------------ tools
def make_axe(name, L, parent, heavy=False):
    """Axe in swing space: edge point at (0, L, 0), edge faces -Z, handle along +Y towards the head
    at height z=hz. Returns (root, grips[2])."""
    root = empty(name, parent=parent)
    hz = 0.2 if heavy else 0.165
    head = obj(name + '_head', m_wedge_blade(name + '_hm', L, hz + 0.035, edge_half=0.06 if heavy else 0.075,
                                             eye_half=0.045 if heavy else 0.035, thick=0.06 if heavy else 0.032),
               [M('steel')], loc=(0, L, 0), parent=root, smooth=False)
    bevel(head, 0.003, 2)
    hl = 0.86 if heavy else 0.88
    # handle: slight S curve approximated by tapered cylinder
    hd = obj(name + '_handle', m_cyl(name + '_hdm', 0.017, 0.021, hl, 14), [M('handle')],
             loc=(0, L - hl / 2 + 0.06, hz), rot=(math.pi / 2, 0, 0), parent=root)
    knob = obj(name + '_knob', m_sphere(name + '_kn', 0.026, 12, 8), [M('handle')], loc=(0, L - hl + 0.06, hz),
               scale=(1, 0.8, 1), parent=root)
    g1 = empty(name + '_grip_back', loc=(0, L - hl + 0.12, hz), parent=root)
    g2 = empty(name + '_grip_front', loc=(0, L - (0.55 if heavy else 0.5), hz), parent=root)
    return root, (g1, g2), hz


def make_billhook(name, L, parent):
    root = empty(name, parent=parent)
    # blade: flat curved plate, edge at z=0
    bm = bmesh.new()
    pts = []
    for i in range(9):
        t = i / 8
        y = L - 0.30 + 0.30 * t
        ze = 0.0 + 0.04 * math.sin(t * math.pi)  # edge
        zb = 0.065 - 0.02 * t                    # spine
        pts.append((y, ze, zb))
    vs = []
    for (y, ze, zb) in pts:
        vs.append([bm.verts.new((-0.002, y, ze)), bm.verts.new((0.002, y, ze)),
                   bm.verts.new((0.004, y, zb)), bm.verts.new((-0.004, y, zb))])
    # hook tip
    tip = bm.verts.new((0, L + 0.03, 0.09))
    for i in range(8):
        a, b = vs[i], vs[i + 1]
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(list(reversed(vs[0])))
    last = vs[-1]
    for k in range(4):
        bm.faces.new((last[k], last[(k + 1) % 4], tip))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = _bm_to_me(bm, name + '_bm')
    bl = obj(name + '_blade', me, [M('steel')], parent=root)
    hd = obj(name + '_handle', m_cyl(name + '_hd', 0.017, 0.016, 0.16, 12), [M('handle')],
             loc=(0, L - 0.38, 0.05), rot=(math.pi / 2, 0, 0), parent=root)
    g = empty(name + '_grip', loc=(0, L - 0.40, 0.05), parent=root)
    return root, g


def make_glove(name, parent, side=1, mats=None):
    """Gloved fist wrapping a handle along local Y."""
    gl = M('glove')
    fist = obj(name + '_fist', m_sphere(name + '_fm', 0.05, 16, 10), [gl], scale=(0.85, 1.0, 1.05), parent=parent)
    knuck = obj(name + '_kn', m_cyl(name + '_knm', 0.03, 0.03, 0.085, 10), [gl], loc=(side * 0.025, 0, -0.03),
                rot=(math.pi / 2, 0, 0), parent=parent)
    thumb = obj(name + '_th', m_cyl(name + '_thm', 0.014, 0.012, 0.06, 8), [gl], loc=(-side * 0.028, -0.025, 0.02),
                rot=(0.9, -side * 0.4, 0), parent=parent)
    subsurf(fist, 1)
    return fist


def make_arm(name, grip, shoulder, side=1, gloved=True):
    """Forearm that always points from the grip to a shoulder empty (parented to camera)."""
    pivot = empty(name + '_armpiv', parent=grip)
    c = pivot.constraints.new('DAMPED_TRACK')
    c.target = shoulder
    c.track_axis = 'TRACK_Y'
    # cuff, wrist, rolled sleeve, sleeve
    obj(name + '_cuff', m_cyl(name + '_cf', 0.04, 0.042, 0.07, 14, base_at_zero=True), [M('glove')],
        loc=(0, 0.035, 0), rot=(-math.pi / 2, 0, 0), parent=pivot)
    obj(name + '_wrist', m_cyl(name + '_wr', 0.032, 0.042, 0.22, 14, base_at_zero=True), [M('skin')],
        loc=(0, 0.10, 0), rot=(-math.pi / 2, 0, 0), parent=pivot)
    roll = obj(name + '_roll', m_cyl(name + '_rl', 0.052, 0.054, 0.06, 16, base_at_zero=True), [M('flannel')],
               loc=(0, 0.31, 0), rot=(-math.pi / 2, 0, 0), parent=pivot)
    bevel(roll, 0.01, 3)
    obj(name + '_sleeve', m_cyl(name + '_sl', 0.05, 0.06, 0.8, 16, base_at_zero=True), [M('flannel')],
        loc=(0, 0.36, 0), rot=(-math.pi / 2, 0, 0), parent=pivot)
    make_glove(name, grip, side)
    return pivot


def fp_shoulders(cam):
    """Shoulder anchors in camera space (x right, y up, z back)."""
    return (empty('shoulder_l', loc=(-0.24, -0.42, 0.04), parent=cam),
            empty('shoulder_r', loc=(0.26, -0.40, 0.04), parent=cam))


def swing_rig(name, P, N, motion):
    """Pivot frame: local Y = P->N, local Z = -motion. rotation_euler.x of the child = swing angle
    (0 = contact, positive = raised)."""
    P, N, motion = Vector(P), Vector(N), Vector(motion)
    fwd = (N - P).normalized()
    z = -motion
    z = (z - fwd * z.dot(fwd)).normalized()
    x = fwd.cross(z)
    Mx = Matrix((x, fwd, z)).transposed()
    piv = empty(name, loc=P, rot=Mx.to_euler())
    sw = empty(name + '_sw', parent=piv)
    return piv, sw, (N - P).length


def key_swing(sw, fc, up=1.9, ready=0.7, down=6, prev_end=None, embed=-0.04, hold=4, recover=8,
              yaw=0.0, windup=7):
    """Strike keyframes: raise -> accelerate down -> contact at fc -> embed -> recover to ready."""
    t0 = fc - down
    tw = t0 - windup
    if prev_end is None or prev_end < tw:
        key_rot(sw, tw, (ready, 0, 0), 'BEZIER')
    key_rot(sw, t0, (up, 0, yaw), 'LINEAR')
    for i in range(1, down):
        s = i / down
        key_rot(sw, t0 + i, (up * (1 - s * s), 0, yaw * (1 - s)), 'LINEAR')
    key_rot(sw, fc, (0, 0, 0), 'LINEAR')
    key_rot(sw, fc + 1, (embed, 0, 0), 'CONSTANT')
    key_rot(sw, fc + hold, (embed, 0, 0), 'BEZIER')
    key_rot(sw, fc + hold + recover, (ready, 0, 0), 'BEZIER')
    return fc + hold + recover


# ------------------------------------------------------------------ ballistic debris
def ballistic(o, f0, p0, v0, spin, ground=0.0, frames=40, bounce=0.25, rest_rot=None, step=1, drag=0.0):
    """Bake a ballistic trajectory with one or two damped bounces."""
    interp('LINEAR')
    p = Vector(p0)
    v = Vector(v0)
    r = Vector(o.rotation_euler)
    sp = Vector(spin)
    dt = 1 / FPS
    landed = 0
    for i in range(frames + 1):
        f = f0 + i
        if i % step == 0 or i == frames:
            o.location = p
            o.rotation_euler = r
            o.keyframe_insert('location', frame=f)
            o.keyframe_insert('rotation_euler', frame=f)
        if landed >= 3:
            continue
        v += G * dt
        v *= (1 - drag)
        p += v * dt
        r += sp * dt
        if p.z <= ground:
            p.z = ground
            landed += 1
            v = Vector((v.x * 0.35, v.y * 0.35, -v.z * bounce))
            sp *= 0.3
            if landed >= 2 or v.z < 0.4:
                landed = 3
                if rest_rot is not None:
                    r = Vector(rest_rot)
    interp('BEZIER')


def ballistic_to(o, f0, p0, target, T, spin, rest_rot=None, ground=None, frames=None):
    """Throw so the object reaches `target` after T seconds."""
    p0, target = Vector(p0), Vector(target)
    v0 = (target - p0 - 0.5 * G * T * T) / T
    ballistic(o, f0, p0, v0, spin, ground=target.z if ground is None else ground,
              frames=frames or int(T * FPS) + 12, rest_rot=rest_rot, bounce=0.15)


def chips(prefix, f, at, dir_out, n=8, size=0.018, mat='chip', ground=0.0, speed=(2.5, 5.0), up=(1.0, 3.0),
          spread=0.9, seed=0, life=None):
    rnd = random.Random(seed + f)
    dir_out = Vector(dir_out).normalized()
    side = dir_out.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    out = []
    for i in range(n):
        s = size * rnd.uniform(0.4, 1.4)
        me = m_box(f'{prefix}{f}_{i}m', s * rnd.uniform(1.5, 3.5), s, s * rnd.uniform(0.25, 0.6))
        o = obj(f'{prefix}{f}_{i}', me, [M(mat)], smooth=False)
        v = dir_out * rnd.uniform(*speed) + side * rnd.uniform(-spread, spread) * rnd.uniform(*speed) * 0.6 \
            + Vector((0, 0, rnd.uniform(*up)))
        o.rotation_euler = (rnd.uniform(0, 6), rnd.uniform(0, 6), rnd.uniform(0, 6))
        ballistic(o, f, Vector(at) + Vector((rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02), rnd.uniform(-0.02, 0.02))),
                  v, (rnd.uniform(-25, 25), rnd.uniform(-25, 25), rnd.uniform(-25, 25)), ground=ground,
                  frames=life or 34, step=1, rest_rot=(0, 0, rnd.uniform(0, 6)))
        vis(o, f, None)
        out.append(o)
    return out


def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=path)


def toss(o, f0, p0, target, T, r0, r_end, bounce_h=0.04, settle=8):
    """Projectile from p0 to target in T seconds; rotation eases from r0 to r_end (no snapping);
    one small bounce on landing."""
    p0, target = Vector(p0), Vector(target)
    v0 = (target - p0 - 0.5 * G * T * T) / T
    r0, r_end = Vector(r0), Vector(r_end)
    nf = max(2, int(round(T * FPS)))
    for i in range(nf + 1):
        t = i / FPS
        p = p0 + v0 * t + 0.5 * G * t * t
        k = i / nf
        r = r0.lerp(r_end, 1 - (1 - k) ** 1.5)
        key_loc(o, f0 + i, p, 'LINEAR')
        key_rot(o, f0 + i, r, 'LINEAR')
    # bounce
    if bounce_h > 0:
        key_loc(o, f0 + nf + 3, target + Vector((0, 0, bounce_h)), 'BEZIER')
        key_rot(o, f0 + nf + 3, r_end + Vector((0.08, 0, 0.05)), 'BEZIER')
    key_loc(o, f0 + nf + settle, target, 'BEZIER')
    key_rot(o, f0 + nf + settle, r_end, 'BEZIER')
    return f0 + nf


def descendants(o):
    out = [o]
    for c in o.children:
        out += descendants(c)
    return out


def vis_tree(root, f_on=None, f_off=None):
    for d in descendants(root):
        if d.type in ('MESH', 'LIGHT'):
            vis(d, f_on, f_off)
