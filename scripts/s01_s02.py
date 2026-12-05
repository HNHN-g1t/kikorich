"""SCENE 01 (0-119) morning forest + SCENE 02 (120-419) felling the big tree.
Both share one .blend because they share the set; S01 uses its own camera via markers."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from env_forest import *

F0, F1 = 0, 419
reset(F0, F1, 'S01_S02')
forest_env()

T = TREE_POS.copy()
T.z = ground_z(T.x, T.y)
R = TREE_R
H = 16.0
NOTCH_Z = T.z + 0.78

# ---------------------------------------------------------------- hero tree
bark = M('bark')
cut_mat = M('split')
# stump part and upper part share the notch boolean
stump = obj('stump', m_cyl('stump_m', R * 1.02, R * 1.02, NOTCH_Z - T.z + 0.2, 40), [bark],
            loc=(T.x, T.y, T.z + (NOTCH_Z - T.z + 0.2) / 2 - 0.2))
hinge = empty('hinge', loc=(T.x, T.y + 0.10, NOTCH_Z))
upper_len = H
upper = obj('upper', m_cyl('upper_m', R * 1.02, 0.09, upper_len, 40, base_at_zero=True), [bark],
            loc=(0, -0.10, 0), parent=hinge)
# crown tiers
for i in range(11):
    z = 4.0 + i * 1.05
    rr = 2.5 * (1 - i / 11 * 0.85) * random.uniform(0.9, 1.08)
    c = obj(f'crown{i}', m_cyl(f'crown_m{i}', rr, 0.06, 2.0, 11, base_at_zero=True), [M('needles')],
            loc=(0, -0.10, z), rot=(0, 0, i * 0.9), parent=hinge)
# root flare
flare = obj('flare', m_cyl('flare_m', R * 1.5, R * 1.05, 0.35, 40, base_at_zero=True), [bark], loc=(T.x, T.y, T.z - 0.1))

# notch cutter
cutter = obj('notch', m_prism_notch('notch_m', R * 1.6, 0.3, 1.0), [cut_mat], loc=(T.x, T.y - R - 0.01, NOTCH_Z),
             smooth=False)
cutter.hide_render = True
cutter.display_type = 'WIRE'
for o in (stump, upper):
    b = o.modifiers.new('notch', 'BOOLEAN')
    b.operation = 'DIFFERENCE'
    b.object = cutter
    b.solver = 'EXACT'
    try:
        b.material_mode = 'TRANSFER'
    except Exception:
        pass

# ---------------------------------------------------------------- S01 props: stump with buried axe, morning
s1_stump_pos = Vector((-0.85, -1.2, 0))
s1_stump_pos.z = ground_z(*s1_stump_pos.xy)
old = obj('oldstump', m_log('oldstump_m', 0.34, 0.5, 36, 0.03), [bark, M('endgrain_big')],
          loc=(s1_stump_pos.x, s1_stump_pos.y, s1_stump_pos.z + 0.2))
moss = obj('oldstump_moss', m_cyl('moss_m', 0.36, 0.35, 0.12, 36, base_at_zero=True), [M('moss')],
           loc=(s1_stump_pos.x, s1_stump_pos.y, s1_stump_pos.z - 0.05))
# axe buried in the stump top, handle pointing up-toward camera
s1_axe_root = empty('s1_axe_frame', loc=(s1_stump_pos.x + 0.05, s1_stump_pos.y + 0.02, s1_stump_pos.z + 0.43))
s1_axe_root.rotation_euler = (math.radians(-55), math.radians(12), math.radians(200))
s1_axe, _, _ = make_axe('s1axe', 0.0, s1_axe_root)

cam1 = camera('cam_s01', (-1.55, -2.55, 0.95), (s1_stump_pos.x, s1_stump_pos.y + 0.3, 0.6), lens=26)
cam_marker(cam1, F0)
# slow push-in toward the axe, tilt up to reveal the big tree
handheld(cam1, 0, 119, None, None, amp=0.003,
         loc_fn=lambda f: Vector((-1.55, -2.55, 0.95)).lerp(Vector((-1.25, -2.05, 1.05)), (f / 119) ** 1.2),
         target_fn=lambda f: Vector((s1_stump_pos.x, s1_stump_pos.y + 0.3, 0.6)).lerp(
             Vector((T.x - 0.2, T.y, 2.6)), max(0, (f - 50) / 69) ** 2 * 0.55))

# ---------------------------------------------------------------- S02 first-person chopping
CAM_POS = Vector((0.30, -0.95, T.z + 1.70))
LOOK = Vector((T.x, T.y - R, NOTCH_Z + 0.05))
cam2 = camera('cam_s02', CAM_POS, LOOK, lens=30, active=False)
cam_marker(cam2, 120)
sh_l, sh_r = fp_shoulders(cam2 if 'cam2' in dir() else cam)

N = Vector((T.x + 0.03, T.y - R + 0.03, NOTCH_Z))          # contact point at notch
P = Vector((0.42, -0.30, T.z + 1.28))                        # swing centre (shoulders)
piv, sw, L = swing_rig('axe_swing', P, N, (-1.0, 0.25, -0.35))
axe, (g_back, g_front), hz = make_axe('axe', L, sw)
make_arm('armL', g_back, sh_l, side=-1)
make_arm('armR', g_front, sh_r, side=1)

contacts = [150, 184, 214, 246, 275, 306]
interp('BEZIER')
key_rot(sw, 120, (0.55, 0, 0))
end = None
for i, fc in enumerate(contacts):
    end = key_swing(sw, fc, up=2.0, ready=0.55, down=6, prev_end=end, embed=-0.035, hold=4, recover=9)
    ev(fc, 'AXE_IMPACT', var=i, pan=-0.15, gain_db=0.0 if i else -1.5)
    # notch deepens: depth (scale y) and height (scale z) step at the contact frame
    depth = 0.10 + 0.085 * (i + 1)
    key_scale(cutter, fc - 1 if i else 120, (1, 0.0005 if i == 0 else 0.10 + 0.085 * i, 0.4 + 0.12 * i), 'CONSTANT')
    key_scale(cutter, fc, (1, depth, 0.55 + 0.14 * (i + 1)), 'CONSTANT')
    chips('chipA', fc, N + Vector((0.02, -0.03, 0.02)), (0.65, -1.0, 0.35), n=10, size=0.02,
          ground=T.z + 0.0, speed=(1.8, 4.0), up=(0.8, 2.6), seed=i)
key_rot(sw, 330, (0.9, 0, 0))

# camera: hand-held with impact recoil
shakes = [(fc, 0.035) for fc in contacts]
handheld(cam2, 120, 336, CAM_POS, LOOK, amp=0.004, shakes=shakes,
         target_fn=lambda f: LOOK + Vector((0, 0, 0.6 * max(0, (f - 312) / 24) ** 1.5)))

# ---------------------------------------------------------------- the fall (physics, time scaled 0.65)
ev(314, 'TREE_CRACK', var=0, pan=0.0)
g, h = 9.81, H
th, w = math.radians(0.0), 0.0
f_start = 318
th0 = math.radians(2.5)
th = th0
seq = []
dt = 1 / 3000
t = 0
while th < math.radians(86.5):
    w += 1.5 * g / h * math.sin(th) * dt
    th += w * dt
    t += dt
    seq.append((t, th))
TSCALE = 0.65
dur = t * TSCALE
impact = f_start + round(dur * FPS)
interp('LINEAR')
# slow creak tilt before the physics fall
key_rot(hinge, 300, (0, 0, 0), 'BEZIER')
key_rot(hinge, f_start, (th0, 0, 0.0), 'LINEAR')
k = 0
for f in range(f_start + 1, impact + 1):
    tt = (f - f_start) / FPS / TSCALE
    while k < len(seq) - 1 and seq[k][0] < tt:
        k += 1
    a = seq[k][1]
    key_rot(hinge, f, (a, 0, 0.12 * (a / math.radians(86.5)) ** 2), 'LINEAR')
fin = math.radians(86.5)
# bounce & settle
key_rot(hinge, impact + 3, (fin - math.radians(2.2), 0, 0.12), 'BEZIER')
key_rot(hinge, impact + 8, (fin + math.radians(0.4), 0, 0.12), 'BEZIER')
key_rot(hinge, impact + 13, (fin - math.radians(0.3), 0, 0.12), 'BEZIER')
key_rot(hinge, impact + 18, (fin, 0, 0.12), 'BEZIER')
ev(impact, 'TREE_FALL', var=0, pan=-0.2)
print('IMPACT FRAME', impact)

# impact debris: soil & needles kicked up along the trunk
for j in range(14):
    d = 3 + j * 0.9
    base = Vector((T.x - 0.12 * d * 0.12, T.y - d, 0))
    base.z = ground_z(base.x, base.y) + 0.05
    chips('dirt', impact + (j // 5), base, (random.uniform(-1, 1), random.uniform(-0.3, 0.3), 0.2), n=4,
          size=0.04, mat='ground' if j % 2 else 'needles', ground=base.z - 0.05, speed=(0.5, 1.6), up=(1.0, 2.4),
          seed=100 + j, life=30)

# wide shot for the fall
W0 = Vector((13.5, -5.0, 1.4))
cam3 = camera('cam_s02_wide', W0, (0.0, -5.0, 5.0), lens=17, active=False)
cam_marker(cam3, 336)
handheld(cam3, 336, 419, W0, None, amp=0.006, shakes=[(impact, 0.25)],
         target_fn=lambda f: Vector((0.0, -4.0, 6.0)).lerp(Vector((-0.5, -6.0, 1.2)),
                                                         min(1, max(0, (f - 336) / (impact - 336))) ** 1.6))

dump_events('s01_s02')
save(os.path.join(ROOT, 'blender', 's01_s02.blend'))
print('SAVED', impact)
