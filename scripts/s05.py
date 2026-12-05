"""SCENE 05 (900-1304): splitting firewood. 1 -> 2 -> 4 -> 8 -> 16, tempo accelerating."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from env_forest import *

F0, F1 = 900, 1304
reset(F0, F1, 'S05')
forest_env()
rnd = random.Random(55)

C = Vector((0.0, 0.80, 0))
gz = ground_z(C.x, C.y)
BR, BH = 0.33, 0.46
BZ = gz + BH - 0.04
block = obj('block', m_log('blockm', BR, BH, 40, 0.02), [M('bark'), M('endgrain_big')], loc=(C.x, C.y, gz + BH / 2 - 0.04))
# axe scars on the block top
for i in range(5):
    sc_ = obj(f'scar{i}', m_box(f'scm{i}', 0.004, 0.16, 0.004), [M('iron')], loc=(C.x + rnd.uniform(-0.15, 0.15),
              C.y + rnd.uniform(-0.15, 0.15), BZ + 0.001), rot=(0, 0, rnd.uniform(-0.4, 0.4)))

RR, PH = 0.17, 0.40
mats = [M('bark'), M('endgrain_dry'), M('split_dry')]

contacts = [940]
for d in [34, 32, 31, 29, 28, 27, 25, 24, 23, 22, 21, 20, 19, 18]:
    contacts.append(contacts[-1] + d)
stages = [0] + [1] * 2 + [2] * 4 + [3] * 8

def sector_for(stage):
    a = 2 * math.pi / (2 ** stage)
    if stage == 0:
        return 0.0, 2 * math.pi
    return math.pi / 2 - a / 2, math.pi / 2 + a / 2

def piece(name, a0, a1):
    return obj(name, m_sector(name + '_m', RR, PH, a0, a1), mats, smooth=False)

ground_pool = {1: [], 2: [], 3: [], 4: []}
CAM = Vector((0.06, -0.38, gz + 1.72))
LOOK = Vector((C.x, C.y + 0.02, BZ + 0.15))

# ---------------------------------------------------------------- axe rig
P_OFF = Vector((0.07, -0.60, 0.80))
N = Vector((C.x, C.y, BZ + PH))
piv, sw, L = swing_rig('maul_swing', N + P_OFF, N, (0.0, 0.25, -1.0))
maul, (g1, g2), hz = make_axe('maul', L, sw, heavy=True)
cam = camera('cam_s05', CAM, LOOK, lens=28)
cam_marker(cam, F0)
sh_l, sh_r = fp_shoulders(cam)
make_arm('armL', g1, sh_l, side=-1)
make_arm('armR', g2, sh_r, side=1)
AXE_ON = 931
vis_tree(piv, AXE_ON, None)
key_rot(sw, F0, (2.1, 0, 0), 'CONSTANT')

# ---------------------------------------------------------------- placing the first round with both hands
first = piece('p0', 0, 2 * math.pi)
centroid0 = sector_for(0)
hand_root = empty('place_root')
first.parent = hand_root
first.location = (0, 0, 0)
gl = empty('place_gl', loc=(-RR - 0.02, 0, PH * 0.55), rot=(0, 0, 0), parent=hand_root)
gr = empty('place_gr', loc=(RR + 0.02, 0, PH * 0.55), parent=hand_root)
pl_l = make_arm('plL', gl, sh_l, side=-1)
pl_r = make_arm('plR', gr, sh_r, side=1)
key_loc(hand_root, F0, (C.x + 0.05, C.y - 0.55, BZ + 0.35))
key_loc(hand_root, 918, (C.x, C.y - 0.02, BZ + 0.12))
key_loc(hand_root, 926, (C.x, C.y, BZ), 'CONSTANT')
ev(926, 'WOOD_PLACE', var=0, pan=0.0, gain_db=-3)
for o in descendants(gl) + descendants(gr):
    if o.type == 'MESH':
        vis(o, None, 931)
# the round itself: after placement it is detached from the hands (stays on block)
first_static = piece('p0s', 0, 2 * math.pi)
first_static.location = (C.x, C.y, BZ)
vis(first, None, 926)
vis(first_static, 926, contacts[0])

# ---------------------------------------------------------------- strikes
end = None
current = {'obj': first_static, 'a': (0, 2 * math.pi), 'axis': Vector((C.x, C.y, BZ))}
for i, fc in enumerate(contacts):
    st = stages[i]
    if i > 0:
        # place a new piece of this stage (picked from the ground pool)
        a0, a1 = sector_for(st)
        cen = sector_centroid(RR, a0, a1)
        axis = Vector((C.x, C.y, BZ)) - cen
        p = piece(f'p{i}', a0, a1)
        f_place = contacts[i - 1] + 5
        vis(p, f_place, fc)
        key_loc(p, f_place, axis + Vector((0.0, -0.06, 0.28)), 'BEZIER')
        key_rot(p, f_place, (0.12, 0, 0.1), 'BEZIER')
        key_loc(p, f_place + 4, axis, 'BEZIER')
        key_rot(p, f_place + 4, (0, 0, 0), 'BEZIER')
        ev(f_place + 4, 'WOOD_PLACE', var=i % 2, pan=0.0, gain_db=-9)
        if ground_pool[st]:
            g = ground_pool[st].pop(0)
            vis(g, None, f_place)
        current = {'obj': p, 'a': (a0, a1), 'axis': axis}
    a0, a1 = current['a']
    mid = (a0 + a1) / 2 if st > 0 else math.pi / 2
    if st == 0:
        halves = [(math.pi / 2, 3 * math.pi / 2, -1), (-math.pi / 2, math.pi / 2, 1)]
    else:
        halves = [(mid, a1, -1), (a0, mid, 1)]
    # swing
    up = 2.1 - 0.15 * min(1, i / 10)
    end = key_swing(sw, fc, up=up, ready=1.6, down=5 if i < 6 else 4, prev_end=end, embed=-0.42,
                    hold=3 if i < 8 else 2, recover=6 if i < 8 else 5, windup=7 if i < 6 else 5)
    ev(fc, 'LOG_SPLIT', var=i % 12, pan=0.0, gain_db=0.0 if i in (0, 14) else -1.0, stage=st)
    # children fly apart
    for (b0, b1, side) in halves:
        ch = piece(f'c{i}_{side}', b0, b1)
        vis(ch, fc, None)
        dist = rnd.uniform(0.42, 0.62) + 0.04 * st
        tgt = Vector((C.x + side * dist, C.y + rnd.uniform(-0.45, 0.35), 0))
        tgt.z = ground_z(tgt.x, tgt.y) + 0.07
        T = rnd.uniform(0.38, 0.5)
        lay = (math.pi / 2 + rnd.uniform(-0.15, 0.15), 0, rnd.uniform(-1.2, 1.2) + side * 0.4)
        r_end = (lay[0], side * math.pi * rnd.choice([1, 2]), lay[2])
        land = toss(ch, fc, current['axis'] + Vector((side * 0.012, 0, 0)), tgt, T, (0, 0, 0), r_end,
                    bounce_h=0.05)
        ev(land, 'WOOD_LAND', var=rnd.randrange(6), pan=round(side * 0.55, 2), gain_db=-7)
        ground_pool[st + 1].append(ch)
    chips('schip', fc, N + Vector((0, 0, -0.05)), (0, -1, 0.4), n=4, size=0.012, mat='split_dry',
          ground=gz + 0.01, speed=(0.8, 2.0), up=(0.8, 2.0), seed=i, life=24)

key_rot(sw, F1, (1.6, 0, 0))
handheld(cam, F0, F1, CAM, LOOK, amp=0.003, shakes=[(c, 0.022) for c in contacts])

dump_events('s05')
save(os.path.join(ROOT, 'blender', 's05.blend'))
print('SAVED', contacts[-1])
