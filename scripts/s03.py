"""SCENE 03 (420-629): limbing the felled trunk with a billhook. 16 rapid cuts, branches pile up."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from env_forest import *

F0, F1 = 420, 629
reset(F0, F1, 'S03')
forest_env()
rnd = random.Random(33)

TY = 0.35
TR = 0.33
gz = ground_z(0.5, TY)
TZ = gz + TR * 0.85
trunk = obj('felled', m_log('felled_m', TR, 10.0, 40, 0.02), [M('bark'), M('endgrain_big')],
            loc=(1.5, TY, TZ), rot=(0, math.pi / 2, 0))
# crown remains at the far end
for i in range(6):
    obj(f'crownrest{i}', m_cyl(f'crr{i}', 1.6 - i * 0.2, 0.05, 1.8, 10, base_at_zero=True), [M('needles')],
        loc=(7.0 + i * 0.9, TY, TZ), rot=(0, math.pi / 2, i))

cuts = [440, 451, 462, 474, 484, 494, 504, 515, 525, 536, 546, 556, 568, 580, 590, 601]
PILE = Vector((1.2, 1.55, 0))
PILE.z = ground_z(PILE.x, PILE.y)
twig_mat = M('bark')
needle_mat = M('needles')

bases = []
for i, fc in enumerate(cuts):
    x = -1.4 + i * 0.27 + rnd.uniform(-0.05, 0.05)
    ang = math.radians(rnd.choice([70, 95, 115, 60, 125]) + rnd.uniform(-10, 10))  # around X, from +Y
    nrm = Vector((0, math.cos(ang), math.sin(ang)))
    base = Vector((x, TY, TZ)) + nrm * TR * 0.98
    d = (nrm + Vector((rnd.uniform(0.2, 0.6), 0, 0.25))).normalized()
    ln = rnd.uniform(0.6, 1.1)
    rr = rnd.uniform(0.022, 0.04)
    # branch object: origin at the cut point, along local Z
    br = empty(f'branch{i}', loc=base)
    br.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
    obj(f'br{i}_w', m_cyl(f'brm{i}', rr, rr * 0.3, ln, 8, base_at_zero=True), [twig_mat], parent=br)
    for k in range(3):
        t = 0.45 + k * 0.2
        obj(f'br{i}_n{k}', m_cyl(f'brn{i}{k}', 0.16 - k * 0.03, 0.01, 0.22, 7), [needle_mat],
            loc=(rnd.uniform(-0.03, 0.03), 0, ln * t), rot=(rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.5), k), parent=br)
    # stub cut face that appears after the cut
    stub = obj(f'stub{i}', m_cyl(f'stm{i}', rr * 1.05, rr * 1.05, 0.012, 10), [M('chip')], loc=base + d * 0.006,
               rot=d.to_track_quat('Z', 'Y').to_euler())
    vis(stub, fc, None)
    bases.append((fc, base, d, br, rr))

# rest pose until the cut, then fly to the pile (one compact pile that grows)
for k, (fc, base, d, br, rr) in enumerate(bases):
    key_loc(br, F0, base, 'CONSTANT')
    key_rot(br, F0, br.rotation_euler.copy(), 'CONSTANT')
    key_loc(br, fc, base, 'CONSTANT')
    tgt = PILE + Vector((rnd.uniform(-0.25, 0.25), rnd.uniform(-0.2, 0.2), 0.03 + 0.025 * k))
    br.rotation_euler = br.rotation_euler  # start orientation
    ballistic_to(br, fc + 1, base + d * 0.04, tgt, rnd.uniform(0.42, 0.55),
                 (rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-6, 6)),
                 rest_rot=(math.pi / 2 + rnd.uniform(-0.2, 0.2), 0, rnd.uniform(-0.6, 0.6)))
    chips('bchip', fc, base, (0.2, -1, 0.5), n=3, size=0.012, ground=gz + 0.02, speed=(1, 2.5), up=(0.6, 1.6),
          seed=k, life=26)
    ev(fc, 'BRANCH_CUT', var=k % 8, pan=round(-0.3 + 0.04 * k, 2))
    # branch landing on the pile (soft)
    if k % 3 == 0:
        ev(fc + 15, 'BRANCH_LAND', var=k % 2, pan=0.15, gain_db=-10)

# ---------------------------------------------------------------- first person rig
OFF_P = Vector((0.28, -0.80, 0.62))
cam = camera('cam_s03', (bases[0][1].x - 0.15, TY - 1.6, TZ + 1.35), bases[0][1], lens=30)
cam_marker(cam, F0)
sh_l, sh_r = fp_shoulders(cam2 if 'cam2' in dir() else cam)
N0 = bases[0][1]
piv, sw, L = swing_rig('hook_swing', N0 + OFF_P, N0, (-0.35, 0.45, -1.0))
hook, grip = make_billhook('hook', L, sw)
make_arm('armR', grip, sh_r, side=1)
# left hand steadies the trunk (resting glove)


end = None
key_rot(sw, F0, (0.6, 0, 0))
for i, (fc, base, d, br, rr) in enumerate(bases):
    contact = base + d * 0.05
    key_loc(piv, fc - 5, contact + OFF_P, 'BEZIER')
    key_loc(piv, fc + 2, contact + OFF_P, 'BEZIER')
    end = key_swing(sw, fc, up=1.55, ready=0.6, down=3, prev_end=end, embed=-0.25, hold=1, recover=4, windup=4)
key_rot(sw, 625, (0.7, 0, 0))

def cam_loc(f):
    # dolly along the trunk following the work
    xs = [b[1].x for b in bases]
    fs = [b[0] for b in bases]
    if f <= fs[0]:
        x = xs[0]
    elif f >= fs[-1]:
        x = xs[-1]
    else:
        for j in range(len(fs) - 1):
            if fs[j] <= f <= fs[j + 1]:
                t = (f - fs[j]) / (fs[j + 1] - fs[j])
                x = xs[j] + (xs[j + 1] - xs[j]) * t
    return Vector((x - 0.10, TY - 1.6, TZ + 1.35))

def cam_tgt(f):
    l = cam_loc(f)
    t = Vector((l.x + 0.2, TY + 0.1, TZ + 0.1))
    if f > 603:  # look at the pile at the end
        k = min(1, (f - 603) / 18) ** 1.5
        t = t.lerp(PILE + Vector((0, 0, 0.2)), k)
    return t

# left rest hand follows the camera on the trunk

handheld(cam, F0, F1, None, None, amp=0.004, shakes=[(c, 0.012) for c in cuts], loc_fn=cam_loc, target_fn=cam_tgt)

dump_events('s03')
save(os.path.join(ROOT, 'blender', 's03.blend'))
print('SAVED')
