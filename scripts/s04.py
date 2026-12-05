"""SCENE 04 (630-899): one-man crosscut saw. 8 push/pull cycles, kerf deepens, round drops, rings revealed."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from env_forest import *

F0, F1 = 630, 899
reset(F0, F1, 'S04')
forest_env()
rnd = random.Random(44)

R = 0.19
LZ = ground_z(0, 0) + 0.86     # log axis height
gz = ground_z(0.2, 0)
# sawbuck (two X frames)
for x in (-1.05, -0.35):
    for s in (-1, 1):
        leg = obj(f'buck{x}{s}', m_box(f'bk{x}{s}', 0.06, 0.06, 1.25), [M('plank')], loc=(x, 0, LZ - 0.42),
                  rot=(s * 0.55, 0, 0))
        bevel(leg, 0.006)
obj('buck_rail', m_box('bkr', 0.85, 0.05, 0.05), [M('plank')], loc=(-0.7, 0, LZ - 0.65))

# log parts: long part (x<0) and the round that will drop (0<x<0.42)
left = obj('log_left', m_log('logL', R, 1.6, 36, 0.01), [M('bark'), M('endgrain')], loc=(-0.80, 0, LZ),
           rot=(0, math.pi / 2, 0))
rnd_len = 0.42
rnd_piece = obj('log_round', m_log('logR', R * 0.995, rnd_len, 36, 0.01), [M('bark'), M('endgrain')],
                loc=(rnd_len / 2 + 0.001, 0, LZ), rot=(0, math.pi / 2, 0))
# kerf cutter
kerf = obj('kerf', m_box('kerfm', 0.0035, 1.0, 0.8), [M('endgrain')], loc=(0, 0, LZ + R + 0.4), smooth=False)
kerf.hide_render = True
for o in (left, rnd_piece):
    b = o.modifiers.new('kerf', 'BOOLEAN')
    b.operation = 'DIFFERENCE'
    b.object = kerf
    b.solver = 'EXACT'

# ---------------------------------------------------------------- saw (blade in YZ plane, teeth at local z=0)
saw = empty('saw')
bm_len = 1.05
bm = bmesh.new()
pts = []
n = 48
for i in range(n + 1):
    t = i / n
    y = -0.15 + bm_len * t                     # handle end at y=-0.15 .. tip at 0.9
    tooth = 0.012 if i % 2 else 0.0
    pts.append((y, tooth, 0.15 - 0.07 * t))    # (y, bottom z, top z)
vs = []
for (y, zb, zt) in pts:
    vs.append([bm.verts.new((-0.001, y, zb)), bm.verts.new((0.001, y, zb)), bm.verts.new((0.001, y, zt)), bm.verts.new((-0.001, y, zt))])
for i in range(n):
    a, b2 = vs[i], vs[i + 1]
    for k in range(4):
        bm.faces.new((a[k], a[(k + 1) % 4], b2[(k + 1) % 4], b2[k]))
bm.faces.new(list(reversed(vs[0])))
bm.faces.new(vs[-1])
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('blade')
bm.to_mesh(me)
bm.free()
obj('saw_blade', me, [M('steel_plain')], parent=saw, smooth=False)
# D handle (pistol grip) at the near end
hg = obj('saw_grip', m_cyl('sgm', 0.018, 0.018, 0.13, 12), [M('handle')], loc=(0, -0.23, 0.12), rot=(0.25, 0, 0), parent=saw)
obj('saw_hbody', m_box('shb', 0.026, 0.12, 0.05), [M('handle')], loc=(0, -0.17, 0.17), parent=saw)
obj('saw_hbody2', m_box('shb2', 0.026, 0.10, 0.04), [M('handle')], loc=(0, -0.20, 0.06), parent=saw)
grip = empty('saw_grip_pt', loc=(0, -0.23, 0.12), parent=saw)
# auxiliary handle on top of blade (left hand)
obj('saw_aux', m_cyl('sax', 0.016, 0.016, 0.14, 10), [M('handle')], loc=(0, 0.20, 0.20), parent=saw)
aux = empty('saw_aux_pt', loc=(0, 0.20, 0.2), parent=saw)

cam = camera('cam_s04', (-0.42, -1.05, LZ + 0.85), (0.0, 0.05, LZ + 0.05), lens=30)
cam_marker(cam, F0)
sh_l, sh_r = fp_shoulders(cam)
make_arm('armR', grip, sh_r, side=1)
make_arm('armL', aux, sh_l, side=-1)

push = [645 + 24 * i for i in range(8)]
STROKE = 0.30
TILT = 0.10   # nose-down tilt of the saw
depth_total = 2 * R * 0.93

def depth_at(f):
    if f <= push[0]:
        return 0.0
    k = min(1.0, (f - push[0]) / (push[-1] + 24 - push[0]))
    return depth_total * k

def saw_place(f, y_off, jitter=0.0):
    zb = LZ + R - depth_at(f)
    key_loc(saw, f, (0.0 + jitter * 0.0015, y_off - 0.35, zb), 'BEZIER')
    key_rot(saw, f, (TILT + jitter * 0.004, jitter * 0.01, 0), 'BEZIER')

# approach: saw rests on the log top
saw_place(F0, 0.0)
saw_place(push[0] - 4, 0.0)
for i, fp in enumerate(push):
    fl = fp + 12
    # push: accelerate away, small judder mid-stroke
    saw_place(fp, 0.0)
    saw_place(fp + 6, STROKE * 0.55, rnd.uniform(-1, 1))
    saw_place(fl, STROKE)
    saw_place(fl + 6, STROKE * 0.45, rnd.uniform(-1, 1))
    saw_place(fp + 24, 0.0)
    ev(fp, 'SAW_PUSH', var=i % 4, pan=0.05)
    ev(fl, 'SAW_PULL', var=i % 4, pan=0.0)
    # sawdust: falls from the kerf on both faces, more as the cut deepens
    zb = LZ + R - depth_at(fl)
    for side, f0 in ((1, fp + 3), (-1, fl + 3)):
        for j in range(7):
            gp = Vector((side * 0.004, rnd.uniform(-0.12, 0.12), zb + 0.01))
            o = obj(f'dust{fp}{side}{j}', m_box(f'dm{fp}{side}{j}', 0.006, 0.004, 0.003), [M('dust')], smooth=False)
            ballistic(o, f0 + j % 4, gp, (side * rnd.uniform(0.05, 0.25), rnd.uniform(-0.2, 0.2), rnd.uniform(-0.1, 0.3)),
                      (rnd.uniform(-20, 20), 0, rnd.uniform(-20, 20)), ground=gz + 0.005, frames=26, drag=0.02)
            vis(o, f0 + j % 4, None)
# kerf depth (step per frame, linear)
for f in range(push[0], push[-1] + 25, 3):
    key_loc(kerf, f, (0, 0, LZ + R + 0.4 - depth_at(f)), 'LINEAR')
key_loc(kerf, F0, (0, 0, LZ + R + 0.4), 'CONSTANT')

# sawdust heap grows under the cut
heap = obj('heap', m_sphere('heapm', 0.2, 16, 8), [M('dust')], loc=(0.0, 0.0, gz))
key_scale(heap, push[0], (0.01, 0.01, 0.01))
key_scale(heap, push[-1] + 24, (0.55, 0.45, 0.05), 'BEZIER')

# the drop: round pivots on the far edge then falls to the ground and rolls a little
drop = push[-1] + 24 + 3   # 840
ev(drop - 4, 'WOOD_CRACK_SMALL', var=0, pan=0.1, gain_db=-6)
key_loc(rnd_piece, drop - 1, rnd_piece.location.copy(), 'CONSTANT')
key_rot(rnd_piece, drop - 1, rnd_piece.rotation_euler.copy(), 'CONSTANT')
rnd_piece.rotation_euler = (0, math.pi / 2, 0)
ballistic(rnd_piece, drop, Vector((rnd_len / 2 + 0.01, 0, LZ)), (0.35, -0.15, 0.2), (0, 3.0, -2.2),
          ground=gz + R, frames=30, bounce=0.18, rest_rot=(0, math.pi / 2 + 0.9, -1.3))
land = drop + round(math.sqrt(2 * (LZ - gz - R) / 9.81) * FPS)
ev(land, 'LOG_DROP', var=0, pan=0.25)
# saw finishes through and lifts away
key_loc(saw, drop + 2, (0, -0.30, LZ - R - 0.01))
key_loc(saw, drop + 18, (0.1, -0.5, LZ + 0.2))

# camera: hand-held, follows the kerf slightly, then moves round to show the rings
shk = [(p, 0.004) for p in push] + [(land, 0.03)]
def cam_loc(f):
    a = Vector((-0.42, -1.05, LZ + 0.85))
    b = Vector((0.95, -0.55, LZ + 0.28))
    k = 0 if f < drop + 8 else min(1, (f - drop - 8) / 28)
    k = k * k * (3 - 2 * k)
    return a.lerp(b, k)
def cam_tgt(f):
    a = Vector((0.0, 0.05, LZ + R - depth_at(f) * 0.6))
    b = Vector((0.0, 0.0, LZ - 0.18))
    k = 0 if f < drop + 8 else min(1, (f - drop - 8) / 28)
    k = k * k * (3 - 2 * k)
    return a.lerp(b, k)
handheld(cam, F0, F1, None, None, amp=0.003, shakes=shk, loc_fn=cam_loc, target_fn=cam_tgt)

dump_events('s04')
save(os.path.join(ROOT, 'blender', 's04.blend'))
print('SAVED', drop, land)
