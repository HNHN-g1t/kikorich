"""SCENE 06 (1305-1499): stacking firewood (FP) + homestead time-lapse (stacks grow, cart leaves,
shed -> log house, day -> golden hour)."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from env_forest import *

F0, F1 = 1305, 1499
reset(F0, F1, 'S06')
excl = lambda x, y: (-14 < x < 9 and -9 < y < 14)
sunobj = forest_env(exclude=excl, n=130, debris=False, clearing=6)
scatter_debris(60, (-12, 9, -8, 3), seed=6)
rnd = random.Random(66)
W = bpy.context.scene.world
bg = W.node_tree.nodes.get('Background')

def gzv(x, y, dz=0.0):
    return Vector((x, y, ground_z(x, y) + dz))

# ---------------------------------------------------------------- piece meshes (shared)
PH = 0.40
RR = 0.17
mats = [M('bark'), M('endgrain_dry'), M('split_dry')]
src = {
    'thick': [m_sector('pk_half', RR, PH, math.pi / 4, 3 * math.pi / 4 + math.pi / 4),
              m_sector('pk_q', RR, PH, math.pi / 4, 3 * math.pi / 4)],
    'mid': [m_sector('pk_e', RR, PH, 3 * math.pi / 8, 5 * math.pi / 8 + 0.1)],
    'thin': [m_sector('pk_s', RR * 0.9, PH, 7 * math.pi / 16, 9 * math.pi / 16 + 0.05)],
}
for v in src.values():
    for me in v:
        for m in mats:
            me.materials.append(m)

def place_piece(name, kind, loc, roll):
    me = rnd.choice(src[kind])
    o = bpy.data.objects.new(name, me)
    coll().objects.link(o)
    o.location = loc
    o.rotation_euler = (-math.pi / 2, roll, 0)
    return o

def build_stack(prefix, kind, x0, x1, y, h, dx, dz, start_frac, f_grow0, f_grow1, ev_every=0):
    """Pieces end-on to camera (-Y). Pieces beyond start_frac pop in between f_grow0..f_grow1."""
    cells = []
    z = 0.0
    row = 0
    while z < h:
        x = x0 + (dx / 2 if row % 2 else 0)
        while x < x1:
            cells.append((x + rnd.uniform(-0.01, 0.01), z))
            x += dx
        z += dz
        row += 1
    n0 = int(len(cells) * start_frac)
    objs = []
    for i, (x, z) in enumerate(cells):
        base = ground_z(x, y)
        o = place_piece(f'{prefix}{i}', kind, (x, y - PH / 2 + rnd.uniform(-0.03, 0.03), base + z + dz * 0.55),
                        rnd.uniform(-0.6, 0.6) + (math.pi if (i + row) % 2 else 0))
        if i >= n0:
            f = int(f_grow0 + (f_grow1 - f_grow0) * (i - n0) / max(1, len(cells) - n0 - 1))
            vis(o, f, None)
            if ev_every and (i - n0) % ev_every == 0:
                ev(f, 'WOOD_STACK', var=(i // ev_every) % 4, pan=round(max(-0.8, min(0.8, x / 4)), 2), gain_db=-16)
        objs.append(o)
    # end posts
    for xx in (x0 - dx * 0.6, x1 + dx * 0.1):
        obj(f'{prefix}post{xx:.2f}', m_box(f'{prefix}pm{xx:.2f}', 0.07, 0.07, h + 0.3), [M('plank')],
            loc=(xx, y, ground_z(xx, y) + (h + 0.3) / 2 - 0.1))
    obj(f'{prefix}base', m_box(f'{prefix}bm', x1 - x0 + 0.3, 0.12, 0.06), [M('plank')],
        loc=((x0 + x1) / 2, y - 0.1, ground_z((x0 + x1) / 2, y) + 0.02))
    return objs, cells

TL0 = 1365   # time-lapse start
YS = 2.8
thick, _ = build_stack('tk', 'thick', -3.0, -1.7, YS, 1.15, 0.20, 0.16, 0.30, TL0 + 5, 1460, ev_every=4)
mid, _ = build_stack('md', 'mid', -1.45, -0.15, YS, 1.15, 0.13, 0.12, 0.25, TL0 + 8, 1465, ev_every=6)
thin, _ = build_stack('tn', 'thin', 0.1, 1.2, YS, 1.15, 0.10, 0.09, 0.20, TL0 + 10, 1470, ev_every=9)
# small roof over stacks
roof = obj('stackroof', m_box('srm', 4.6, 0.9, 0.04), [M('shingle')], loc=(-0.9, YS - 0.15, ground_z(-0.9, YS) + 1.75),
           rot=(-0.25, 0, 0))

# ---------------------------------------------------------------- FP stacking shot (1305-1364)
camA = camera('cam_s06a', (-2.55, YS - 1.10, ground_z(-2.4, YS) + 0.85), (-2.35, YS, ground_z(-2.4, YS) + 0.35), lens=28)
cam_marker(camA, F0)
sh_l, sh_r = fp_shoulders(camA)
hand = empty('stack_hand')
held = place_piece('held', 'thick', (0, 0, 0), 0.3)
held.parent = hand
held.location = (0, 0, 0)
gr = empty('stack_grip', loc=(0.0, -0.22, 0.08), parent=hand)
make_arm('stackR', gr, sh_r, side=1)
# targets: two free cells in the thick stack top rows
def free_cell(o):
    vis(o, None, None)
targets = []
for k, f in enumerate((1327, 1352)):
    tgt = thick[int(len(thick) * 0.30) + k].location.copy()   # first not-yet-visible cells
    targets.append((f, tgt))
# hand path: from below-right, into the cell, back for the second piece
start = Vector((-2.05, YS - 0.95, ground_z(-2.4, YS) + 0.6))
key_loc(hand, F0, start)
for k, (f, tgt) in enumerate(targets):
    key_loc(hand, f - 14, tgt + Vector((0.08, -0.35, 0.14)))
    key_rot(hand, f - 14, (-math.pi / 2 + 0.25, 0.4, 0.1))
    key_loc(hand, f, tgt + Vector((0, -0.02, 0)), 'BEZIER')
    key_rot(hand, f, (-math.pi / 2, 0.3, 0))
    ev(f, 'WOOD_STACK', var=k, pan=-0.1, gain_db=0)
    key_loc(hand, f + 3, tgt + Vector((0, -0.02, 0)))
    key_loc(hand, f + 11, start)
# the held piece becomes a stack piece at contact: hide held, the cell's piece is already scheduled
held_cells = [thick[int(len(thick) * 0.30)], thick[int(len(thick) * 0.30) + 1]]
vis(held, None, targets[1][0] + 1)
key_loc(held, targets[0][0] + 1, (0, 0, 0), 'CONSTANT')
for k, c in enumerate(held_cells):
    # override: make these two cells appear exactly when placed (they are earliest in the grow list)
    c.animation_data_clear()
    vis(c, targets[k][0] + 1, None)
# hide the held piece between the two placements (re-grabbed off-frame)
held.hide_render = True
key_prop(held, 'hide_render', targets[0][0] + 1, 'CONSTANT')
held.hide_render = False
key_prop(held, 'hide_render', targets[0][0] + 9, 'CONSTANT')
vis_tree(gr, None, TL0)
handheld(camA, F0, TL0 - 1, None, None, amp=0.003,
         loc_fn=lambda f: Vector((-2.55, YS - 1.10, ground_z(-2.4, YS) + 0.85)),
         target_fn=lambda f: Vector((-2.35, YS, ground_z(-2.4, YS) + 0.35)))

# ---------------------------------------------------------------- shed (exists) and log house (grows)
SX, SY = -5.2, 6.0
gS = ground_z(SX, SY)
shed = obj('shed', m_box('shedm', 1.9, 1.6, 1.9), [M('plank')], loc=(SX, SY, gS + 0.9))
obj('shedroof', m_box('shedr', 2.3, 2.0, 0.06), [M('shingle')], loc=(SX, SY, gS + 1.95), rot=(0.18, 0, 0))
obj('sheddoor', m_box('shedd', 0.7, 0.04, 1.4), [M('logwall')], loc=(SX + 0.3, SY - 0.81, gS + 0.72))

HX, HY = 1.8, 8.0
gH = ground_z(HX, HY)
HW, HD = 5.2, 4.2
LOGR = 0.13
courses = 14
logs = []
log_long = m_log('hl_long', LOGR, HW + 0.5, 14)
log_short = m_log('hl_short', LOGR, HD + 0.5, 14)
for me in (log_long, log_short):
    me.materials.append(M('logwall'))
    me.materials.append(M('endgrain_dry'))
B0, B1 = 1392, 1468
for c in range(courses):
    z = gH + LOGR + c * LOGR * 1.75
    f = int(B0 + (B1 - B0) * c / courses)
    for side in (-1, 1):
        if c % 2 == 0:
            o = bpy.data.objects.new(f'hlog{c}{side}', log_long)
            o.location = (HX, HY + side * HD / 2, z)
            o.rotation_euler = (0, math.pi / 2, 0)
        else:
            o = bpy.data.objects.new(f'hlog{c}{side}', log_short)
            o.location = (HX + side * HW / 2, HY, z)
            o.rotation_euler = (math.pi / 2, 0, 0)
        coll().objects.link(o)
        vis(o, f + (0 if side < 0 else 2), None)
        key_loc(o, f, Vector(o.location) + Vector((0, 0, 0.5)), 'BEZIER')
        key_loc(o, f + 3, Vector(o.location) - Vector((0, 0, 0.5)) + Vector((0, 0, 0.5)), 'BEZIER')
        if c % 3 == 0 and side < 0:
            ev(f + 3, 'LOG_THUD', var=c % 2, pan=0.3, gain_db=-14)
wall_top = gH + LOGR + courses * LOGR * 1.75
# door and windows (dark until lit at night)
win = mat_emit('window_glow', (1.0, 0.62, 0.25), 0.0)
win_em = win.node_tree.nodes.get('Emission')
for i, x in enumerate((-1.4, 1.4)):
    w = obj(f'window{i}', m_box(f'winm{i}', 0.8, 0.12, 0.7), [win], loc=(HX + x, HY - HD / 2 - 0.05, gH + 1.3))
    vis(w, int(B0 + (B1 - B0) * 9 / courses), None)
door = obj('door', m_box('doorm', 0.95, 0.12, 1.85), [M('plank')], loc=(HX, HY - HD / 2 - 0.05, gH + 0.95))
vis(door, int(B0 + (B1 - B0) * 11 / courses), None)
interp('BEZIER')
win_em.inputs['Strength'].default_value = 0.0
win_em.inputs['Strength'].keyframe_insert('default_value', frame=1478)
win_em.inputs['Strength'].default_value = 6.0
win_em.inputs['Strength'].keyframe_insert('default_value', frame=1495)
# roof (two planes) + chimney
RW = HD / 2 + 0.6
for side in (-1, 1):
    r = obj(f'roof{side}', m_box(f'roofm{side}', HW + 1.0, RW * 1.12, 0.10), [M('shingle')],
            loc=(HX, HY + side * RW * 0.5, wall_top + 0.7), rot=(-side * 0.62, 0, 0))
    vis(r, 1470 + (side + 1), None)
ch = obj('chimney', m_box('chm', 0.45, 0.45, 1.9), [M('stone')], loc=(HX + HW / 2 - 0.6, HY + 0.4, wall_top + 0.8))
vis(ch, 1474, None)
ev(1471, 'LOG_THUD', var=1, pan=0.3, gain_db=-12)

# ---------------------------------------------------------------- horse + cart leaving with timber
cart = empty('cart')
bed = obj('cart_bed', m_box('cbm', 2.2, 1.1, 0.12), [M('plank')], loc=(0, 0, 0.75), parent=cart)
for sx in (-1, 1):
    obj(f'cart_side{sx}', m_box(f'csm{sx}', 2.2, 0.06, 0.3), [M('plank')], loc=(0, sx * 0.55, 0.95), parent=cart)
wheels = []
for wx in (-0.75, 0.75):
    for wy in (-0.62, 0.62):
        wh = obj(f'wheel{wx}{wy}', m_cyl(f'whm{wx}{wy}', 0.45, 0.45, 0.07, 18), [M('logwall')], loc=(wx, wy, 0.45),
                 rot=(math.pi / 2, 0, 0), parent=cart)
        wheels.append(wh)
for k in range(6):
    obj(f'cart_log{k}', m_log(f'clm{k}', 0.13, 2.6, 16), [M('bark'), M('endgrain')],
        loc=(0.1, -0.33 + (k % 3) * 0.33, 0.95 + (k // 3) * 0.24), rot=(0, math.pi / 2, 0), parent=cart)
obj('cart_pole', m_cyl('cpm', 0.04, 0.04, 1.8, 8), [M('plank')], loc=(-1.9, 0, 0.75), rot=(0, math.pi / 2, 0), parent=cart)
# horse (simple, readable silhouette), faces -X
horse = empty('horse', loc=(-3.0, 0, 0), parent=cart)
hm = mat_noise('horsehide', (0.10, 0.05, 0.025), (0.20, 0.10, 0.05), scale=6, rough=0.5, bump_s=0.05)
mane = mat_plain('mane', (0.02, 0.015, 0.01), 0.8)
body = obj('h_body', m_sphere('hbm', 1.0, 20, 12), [hm], loc=(0, 0, 1.25), scale=(0.95, 0.38, 0.42), parent=horse)
neck = obj('h_neck', m_cyl('hnm', 0.2, 0.13, 0.85, 12), [hm], loc=(-0.95, 0, 1.65), rot=(0, -0.75, 0), parent=horse)
head = obj('h_head', m_cyl('hhm', 0.11, 0.07, 0.55, 10), [hm], loc=(-1.35, 0, 1.75), rot=(0, -2.0, 0), parent=horse)
obj('h_mane', m_box('hmm', 0.5, 0.05, 0.12), [mane], loc=(-0.85, 0, 1.92), rot=(0, 0.75, 0), parent=horse)
obj('h_tail', m_cyl('htm', 0.06, 0.02, 0.6, 8), [mane], loc=(0.98, 0, 1.15), rot=(0, 0.5, 0), parent=horse)
legs = []
for lx in (-0.6, 0.6):
    for ly in (-0.2, 0.2):
        hip = empty(f'hip{lx}{ly}', loc=(lx, ly, 1.1), parent=horse)
        obj(f'leg{lx}{ly}', m_cyl(f'lgm{lx}{ly}', 0.07, 0.05, 1.05, 8), [hm], loc=(0, 0, -0.52), parent=hip)
        obj(f'hoof{lx}{ly}', m_cyl(f'hfm{lx}{ly}', 0.07, 0.07, 0.08, 8), [mane], loc=(0, 0, -1.06), parent=hip)
        legs.append((hip, (1 if lx > 0 else -1) * (1 if ly > 0 else -1)))
C0 = gzv(-0.8, 0.6)
C1 = gzv(-15.0, -1.5)
CA, CB = 1368, 1455
for f in range(TL0, F1 + 1, 2):
    k = min(1, max(0, (f - CA) / (CB - CA)))
    k = k * k * (3 - 2 * k)
    p = C0.lerp(C1, k)
    p.z = ground_z(p.x, p.y)
    key_loc(cart, f, p, 'LINEAR')
    key_rot(cart, f, (0, 0, math.atan2(C1.y - C0.y, C1.x - C0.x) + math.pi), 'LINEAR')
    dist = (p - C0).length
    for wh in wheels:
        key_rot(wh, f, (math.pi / 2, dist / 0.45, 0), 'LINEAR')
    for hip, ph in legs:
        a = 0.45 * math.sin(dist * 3.2 + (0 if ph > 0 else math.pi)) * min(1, k * 8 if k < 1 else 0)
        key_rot(hip, f, (0, a, 0), 'LINEAR')
ev(CA, 'HORSE_CART', var=0, pan=0.0, gain_db=-6)

# ---------------------------------------------------------------- time of day (time-lapse)
key_rot(sunobj, TL0, (math.radians(55), 0, math.radians(150)))
key_rot(sunobj, F1, (math.radians(80), 0, math.radians(230)))
sunobj.data.color = (1.0, 0.9, 0.75)
sunobj.data.keyframe_insert('color', frame=TL0)
sunobj.data.color = (1.0, 0.55, 0.28)
sunobj.data.keyframe_insert('color', frame=F1)
sunobj.data.energy = 6.0
sunobj.data.keyframe_insert('energy', frame=TL0)
sunobj.data.energy = 3.5
sunobj.data.keyframe_insert('energy', frame=F1)
bg.inputs['Strength'].default_value = 1.1
bg.inputs['Strength'].keyframe_insert('default_value', frame=TL0)
bg.inputs['Strength'].default_value = 0.45
bg.inputs['Strength'].keyframe_insert('default_value', frame=F1)

camB = camera('cam_s06b', (-0.9, -3.6, 1.55), (-0.6, 5.0, 1.7), lens=20, active=False)
cam_marker(camB, TL0)
handheld(camB, TL0, F1, None, None, amp=0.0015,
         loc_fn=lambda f: Vector((-0.9, -3.6, 1.55)).lerp(Vector((-0.5, -2.9, 1.65)), (f - TL0) / (F1 - TL0)),
         target_fn=lambda f: Vector((-0.8, 5.0, 1.6)).lerp(Vector((0.4, 6.0, 1.9)), (f - TL0) / (F1 - TL0)))

dump_events('s06')
save(os.path.join(ROOT, 'blender', 's06.blend'))
print('SAVED')
