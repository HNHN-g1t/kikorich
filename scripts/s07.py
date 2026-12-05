"""SCENE 07 (1500-1799): evening in the log house. Load the stove, strike a match, fire grows,
pour whiskey, sit in the leather chair and watch the fire and the dusk forest."""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *

F0, F1 = 1500, 1799
sc = reset(F0, F1, 'S07')
sc.view_settings.exposure = 1.5
rnd = random.Random(77)
w, wr, wbg = world_sky(zenith=(0.03, 0.05, 0.14), horizon=(0.55, 0.22, 0.08), ground=(0.01, 0.01, 0.012), strength=0.8)

# ---------------------------------------------------------------- room
floor = obj('floor', m_box('floorm', 6, 6, 0.1), [M('plank')], loc=(0, 0.5, -0.05))
for i in range(9):  # back wall logs (y=1.9) with a window gap on the right
    z = 0.14 + i * 0.25
    if 3 <= i <= 6:
        obj(f'bw_l{i}', m_log(f'bwl{i}', 0.14, 2.6, 16), [M('logwall'), M('endgrain_dry')], loc=(-0.6, 1.9, z), rot=(0, math.pi / 2, 0))
        obj(f'bw_r{i}', m_log(f'bwr{i}', 0.14, 0.9, 16), [M('logwall'), M('endgrain_dry')], loc=(2.45, 1.9, z), rot=(0, math.pi / 2, 0))
    else:
        obj(f'bw{i}', m_log(f'bwm{i}', 0.14, 6.0, 16), [M('logwall'), M('endgrain_dry')], loc=(0, 1.9, z), rot=(0, math.pi / 2, 0))
for side in (-1, 1):
    for i in range(10):
        obj(f'sw{side}{i}', m_log(f'swm{side}{i}', 0.14, 5.0, 16), [M('logwall'), M('endgrain_dry')],
            loc=(side * 2.9, -0.4, 0.14 + i * 0.25), rot=(math.pi / 2, 0, 0))
obj('ceiling', m_box('ceilm', 6, 6, 0.08), [M('plank')], loc=(0, 0.5, 2.45))
# window frame + panes (x 1.35..2.05, z 0.85..1.65)
WX, WZ = 1.7, 1.25
for (dx, dz, sx, sz) in ((0, 0.42, 0.8, 0.06), (0, -0.42, 0.8, 0.06), (-0.37, 0, 0.06, 0.9), (0.37, 0, 0.06, 0.9),
                         (0, 0, 0.8, 0.03), (0, 0, 0.03, 0.9)):
    obj(f'wf{dx}{dz}{sx}', m_box(f'wfm{dx}{dz}{sx}', sx, 0.1, sz), [M('plank')], loc=(WX + dx, 1.9, WZ + dz))
obj('pane', m_box('panem', 0.74, 0.01, 0.84), [mat_glass('pane', (0.9, 0.92, 0.9), 0.05)], loc=(WX, 1.9, WZ))
# outside: dusk forest silhouettes
for i in range(14):
    x = 1.7 + rnd.uniform(-6, 6)
    y = 1.9 + rnd.uniform(5, 16)
    hh = rnd.uniform(8, 14)
    obj(f'out{i}', m_cyl(f'outm{i}', rnd.uniform(1.4, 2.4), 0.05, hh, 9, base_at_zero=True),
        [mat_plain('silh', (0.008, 0.012, 0.01), 0.9)], loc=(x, y, -1.0))
obj('outground', m_box('ogm', 60, 40, 0.1), [mat_plain('og', (0.01, 0.012, 0.008), 1)], loc=(0, 22, -1.0))

# ---------------------------------------------------------------- cast iron stove (front opening on -Y)
SX, SY, SZ = 0.0, 1.35, 0.20   # stove base (bottom of firebox)
BW, BD, BH = 0.62, 0.52, 0.50
iron = M('iron')
def plate(n, sx, sy, sz, loc):
    o = obj(n, m_box(n + 'm', sx, sy, sz), [iron], loc=loc)
    bevel(o, 0.006, 2)
    return o
plate('st_back', BW, 0.025, BH, (SX, SY + BD / 2, SZ + BH / 2))
plate('st_left', 0.025, BD, BH, (SX - BW / 2, SY, SZ + BH / 2))
plate('st_right', 0.025, BD, BH, (SX + BW / 2, SY, SZ + BH / 2))
plate('st_bottom', BW, BD, 0.025, (SX, SY, SZ))
plate('st_top', BW + 0.06, BD + 0.06, 0.035, (SX, SY, SZ + BH + 0.01))
# front frame around the door opening (opening 0.36 x 0.28)
OW, OH = 0.36, 0.28
OZ = SZ + 0.08 + OH / 2
plate('st_f_top', BW, 0.025, SZ + BH - (OZ + OH / 2), (SX, SY - BD / 2, (SZ + BH + OZ + OH / 2) / 2))
plate('st_f_bot', BW, 0.025, OZ - OH / 2 - SZ, (SX, SY - BD / 2, (OZ - OH / 2 + SZ) / 2))
plate('st_f_l', (BW - OW) / 2, 0.025, OH, (SX - (BW + OW) / 4, SY - BD / 2, OZ))
plate('st_f_r', (BW - OW) / 2, 0.025, OH, (SX + (BW + OW) / 4, SY - BD / 2, OZ))
for lx in (-1, 1):
    for ly in (-1, 1):
        obj(f'st_leg{lx}{ly}', m_cyl(f'slg{lx}{ly}', 0.03, 0.02, SZ, 10, base_at_zero=True), [iron],
            loc=(SX + lx * (BW / 2 - 0.04), SY + ly * (BD / 2 - 0.04), 0))
obj('st_pipe', m_cyl('spm', 0.075, 0.075, 2.0, 18, base_at_zero=True), [iron], loc=(SX, SY + 0.1, SZ + BH))
# door: hinge on the left edge of the opening, small mica window
hinge = empty('door_hinge', loc=(SX - OW / 2, SY - BD / 2 - 0.02, OZ))
door = obj('st_door', m_box('sdm', OW + 0.04, 0.02, OH + 0.04), [iron], loc=(OW / 2, 0, 0), parent=hinge)
bevel(door, 0.005, 2)
mica = obj('st_mica', m_box('smm', 0.28, 0.024, 0.19), [mat_glass('mica', (1.0, 0.75, 0.45), 0.25)],
           loc=(OW / 2, 0, 0.0), parent=hinge)
obj('st_knob', m_sphere('skm', 0.018, 10, 6), [M('steel_plain')], loc=(OW - 0.01, -0.03, 0), parent=hinge)
key_rot(hinge, F0, (0, 0, 0))
key_rot(hinge, 1510, (0, 0, math.radians(-105)))
ev(1503, 'STOVE_DOOR_OPEN', var=0, pan=0.0, gain_db=-4)
key_rot(hinge, 1680, (0, 0, math.radians(-105)))
key_rot(hinge, 1688, (0, 0, 0), 'BEZIER')
ev(1688, 'STOVE_DOOR_CLOSE', var=0, pan=0.0, gain_db=-3)

# kindling already in the box + ash bed
obj('ash', m_box('ashm', BW - 0.08, BD - 0.08, 0.02), [mat_noise('ashmat', (0.08, 0.075, 0.07), (0.22, 0.2, 0.18), scale=40)],
    loc=(SX, SY, SZ + 0.025))
for k in range(6):
    obj(f'kind{k}', m_box(f'kdm{k}', 0.25, 0.02, 0.02), [M('split_dry')], loc=(SX + rnd.uniform(-0.1, 0.1), SY + rnd.uniform(-0.1, 0.1), SZ + 0.05 + k * 0.012),
        rot=(0, 0, rnd.uniform(-0.8, 0.8)))

# ---------------------------------------------------------------- pieces into the stove (FP shot A)
camA = camera('cam_s07a', (0.10, 0.25, 1.22), (SX, SY - 0.1, OZ), lens=28)
cam_marker(camA, F0)
shA_l, shA_r = fp_shoulders(camA)
pmats = [M('bark'), M('endgrain_dry'), M('split_dry')]
RR, PH = 0.15, 0.34
kinds = [(7 * math.pi / 16, 9 * math.pi / 16 + 0.05), (3 * math.pi / 8, 5 * math.pi / 8), (math.pi / 4, 3 * math.pi / 4)]
loads = [1518, 1543, 1568]
gripA = empty('loadgrip')
make_arm('loadR', gripA, shA_r, side=1)
start = Vector((0.35, 0.55, 0.55))
key_loc(gripA, F0, start + Vector((0.1, -0.2, -0.3)))
for k, (f, (a0, a1)) in enumerate(zip(loads, kinds)):
    pc = obj(f'load{k}', m_sector(f'ldm{k}', RR, PH, a0, a1), pmats, smooth=False)
    rest = Vector((SX - PH / 2 + 0.02, SY + 0.05 - k * 0.07, SZ + 0.09 + k * 0.05))
    # carried: parented-like via keyframes (follow grip)
    path = [(f - 16, start + Vector((0, 0, 0))), (f - 6, Vector((SX + 0.05, SY - BD / 2 - 0.1, OZ + 0.02))), (f, rest + Vector((PH / 2, -0.02, 0.06)))]
    key_loc(gripA, f - 16, path[0][1])
    key_loc(gripA, f - 6, path[1][1])
    key_loc(gripA, f, path[2][1])
    key_loc(gripA, f + 10, start)
    for (ff, p) in path:
        key_loc(pc, ff, p - Vector((PH / 2 - 0.0, 0, 0.06)), 'BEZIER')
        key_rot(pc, ff, (0, math.pi / 2, 0.2 * (k - 1)), 'BEZIER')
    key_loc(pc, f + 2, rest, 'BEZIER')
    vis(pc, f - 16, None)
    ev(f + 1, 'STOVE_LOAD', var=k, pan=0.0, gain_db=-4 + k)
vis_tree(gripA, None, 1590)
handheld(camA, F0, 1589, (0.10, 0.25, 1.22), (SX, SY - 0.1, OZ), amp=0.002)

# ---------------------------------------------------------------- match (shot B)
camB = camera('cam_s07b', (0.18, 0.78, 0.92), (SX + 0.02, SY - 0.2, OZ + 0.05), lens=30, active=False)
cam_marker(camB, 1590)
shB_l, shB_r = fp_shoulders(camB)
boxg = empty('matchbox_grip', loc=(-0.06, 1.0, 0.70))
obj('matchbox', m_box('mbm', 0.05, 0.075, 0.02), [mat_noise('mbx', (0.35, 0.22, 0.08), (0.55, 0.4, 0.2), scale=20)], parent=boxg,
    loc=(0.0, 0.0, 0.0), rot=(0.3, 0, 0.4))
make_arm('boxL', boxg, shB_l, side=-1)
mg = empty('match_grip', loc=(0.12, 0.95, 0.74))
stick = obj('match', m_cyl('msm', 0.0025, 0.0025, 0.07, 6), [mat_plain('matchwood', (0.8, 0.65, 0.4), 0.7)],
            loc=(-0.035, 0.0, 0.0), rot=(0, math.pi / 2, 0), parent=mg)
headm = obj('match_head', m_sphere('mhm', 0.0045, 8, 6), [mat_plain('matchhead', (0.35, 0.03, 0.02), 0.6)],
            loc=(-0.07, 0, 0), parent=mg)
make_arm('matchR', mg, shB_r, side=1)
STRIKE = 1606
key_loc(mg, 1590, (0.14, 0.95, 0.72))
key_loc(mg, STRIKE - 6, (0.04, 1.0, 0.715))
key_loc(mg, STRIKE, (-0.04, 1.03, 0.705), 'LINEAR')
key_loc(mg, STRIKE + 3, (-0.06, 1.05, 0.72))
key_loc(mg, STRIKE + 12, (0.02, 1.08, 0.74))
key_loc(mg, 1632, (SX + 0.12, SY - BD / 2 + 0.05, OZ - 0.04))
key_loc(mg, 1648, (SX + 0.10, SY - BD / 2 - 0.1, OZ + 0.05))
ev(STRIKE - 3, 'MATCH_STRIKE', var=0, pan=-0.05, gain_db=0)
mflame = obj('match_flame', m_sphere('mfm', 0.012, 10, 8), [mat_flame('matchflame', 18, 1590, 1660, 0.08)],
             loc=(-0.075, 0, 0.012), scale=(0.7, 0.7, 1.6), parent=mg)
key_scale(mflame, STRIKE, (0.01, 0.01, 0.01), 'CONSTANT')
key_scale(mflame, STRIKE + 1, (1.4, 1.4, 2.6))
key_scale(mflame, STRIKE + 6, (0.7, 0.7, 1.6))
vis(mflame, STRIKE, 1650)
ml = light('match_light', 'POINT', (0, 0, 0), 0, (1, 0.6, 0.25), 0.01, parent=mg)
ml.location = (-0.075, 0, 0.02)
ml.data.energy = 0
ml.data.keyframe_insert('energy', frame=STRIKE)
ml.data.energy = 3.0
ml.data.keyframe_insert('energy', frame=STRIKE + 2)
ml.data.energy = 1.2
ml.data.keyframe_insert('energy', frame=STRIKE + 8)
ml.data.keyframe_insert('energy', frame=1646)
ml.data.energy = 0
ml.data.keyframe_insert('energy', frame=1650)
for o in descendants(boxg) + descendants(mg):
    if o.type in ('MESH',):
        vis(o, 1590, 1650)
handheld(camB, 1590, 1649, (0.18, 0.78, 0.92), None, amp=0.002,
         target_fn=lambda f: Vector((0.0, 1.0, 0.72)).lerp(Vector((SX + 0.05, SY - 0.2, OZ)), min(1, max(0, (f - 1614) / 18))))

# ---------------------------------------------------------------- fire (grows from 1632)
CATCH = 1632
ev(CATCH, 'FIRE_CATCH', var=0, pan=0.0, gain_db=-3)
ev(CATCH, 'STOVE_FIRE', var=0, pan=0.0, gain_db=0, loop_to=F1 + 60)
fmat = mat_flame('fire', 1.6, 1600, F1, 0.05)
flames = []
for k in range(9):
    fl = obj(f'flame{k}', m_cone if False else m_cyl(f'flm{k}', rnd.uniform(0.06, 0.10), 0.005, rnd.uniform(0.22, 0.36), 10, base_at_zero=True),
             [fmat], loc=(SX + rnd.uniform(-0.17, 0.17), SY + rnd.uniform(-0.1, 0.12), SZ + 0.08), smooth=True)
    subsurf(fl, 1)
    t0 = CATCH + k * 5
    key_scale(fl, t0, (0.05, 0.05, 0.05), 'BEZIER')
    key_scale(fl, t0 + 25, (1, 1, 1), 'BEZIER')
    for f in range(t0 + 25, F1 + 1, 7):
        s = rnd.uniform(0.8, 1.25)
        key_scale(fl, f, (s * 0.9, s * 0.9, s * rnd.uniform(0.9, 1.3)), 'BEZIER')
    vis(fl, t0, None)
    flames.append(fl)
fl_light = light('fire_light', 'POINT', (SX, SY - 0.05, SZ + 0.22), 0, (1.0, 0.45, 0.12), 0.12)
interp('BEZIER')
fl_light.data.energy = 0
fl_light.data.keyframe_insert('energy', frame=CATCH)
for f in range(CATCH + 4, F1 + 1, 3):
    grow = min(1, (f - CATCH) / 60)
    fl_light.data.energy = (5 + 14 * grow) * rnd.uniform(0.75, 1.2)
    fl_light.data.keyframe_insert('energy', frame=f)
# glow spilling through the door / mica after closing
spill = light('spill', 'AREA', (SX, SY - BD / 2 - 0.08, OZ), 0, (1.0, 0.5, 0.18), 0.3)
spill.rotation_euler = (math.radians(90), 0, 0)
spill.data.energy = 0
spill.data.keyframe_insert('energy', frame=CATCH)
spill.data.energy = 6
spill.data.keyframe_insert('energy', frame=1685)
spill.data.energy = 1.5
spill.data.keyframe_insert('energy', frame=1690)

camC = camera('cam_s07c', (0.04, 0.82, 0.50), (SX, SY + 0.05, SZ + 0.14), lens=32, active=False)
cam_marker(camC, 1650)
handheld(camC, 1650, 1694, None, None, amp=0.0015,
         loc_fn=lambda f: Vector((0.04, 0.82, 0.50)).lerp(Vector((0.02, 0.70, 0.52)), (f - 1650) / 44),
         target_fn=lambda f: Vector((SX, SY + 0.05, SZ + 0.14)))

# ---------------------------------------------------------------- side table, lamp, bottle, glass
TX, TY = 0.95, 0.35
TZ = 0.62
obj('table_top', m_cyl('ttm', 0.32, 0.32, 0.04, 28), [M('plank')], loc=(TX, TY, TZ - 0.02))
obj('table_leg', m_cyl('tlm', 0.04, 0.05, TZ - 0.04, 10, base_at_zero=True), [M('plank')], loc=(TX, TY, 0))
# oil lamp
obj('lamp_base', m_cyl('lbm', 0.07, 0.05, 0.10, 18, base_at_zero=True), [mat_plain('brass', (0.55, 0.38, 0.12), 0.3, 1.0)], loc=(TX + 0.15, TY + 0.12, TZ))
obj('lamp_glass', m_cyl('lgm', 0.045, 0.03, 0.18, 18, base_at_zero=True), [mat_glass('chimney', (1, 0.95, 0.9), 0.02)], loc=(TX + 0.15, TY + 0.12, TZ + 0.10))
obj('lamp_flame', m_sphere('lfm', 0.01, 8, 6), [mat_emit('lampflame', (1.0, 0.65, 0.3), 30)], loc=(TX + 0.15, TY + 0.12, TZ + 0.15), scale=(0.8, 0.8, 1.8))
lamp = light('lamp_light', 'POINT', (TX + 0.15, TY + 0.12, TZ + 0.17), 40, (1.0, 0.62, 0.3), 0.03)
winl = light('window_light', 'AREA', (WX, 1.75, WZ), 25, (0.45, 0.55, 1.0), 0.8)
winl.rotation_euler = (math.radians(-90), 0, 0)
fill = light('room_fill', 'AREA', (0, -0.5, 2.3), 15, (1.0, 0.7, 0.45), 2.5)
# glass tumbler and whiskey
GX, GY = TX - 0.08, TY - 0.06
obj('tumbler', m_cyl('tbm', 0.038, 0.034, 0.085, 24, caps=False, base_at_zero=True), [mat_glass('tumblerg')], loc=(GX, GY, TZ))
obj('tumbler_base', m_cyl('tbb', 0.034, 0.034, 0.012, 24, base_at_zero=True), [mat_glass('tumblerb')], loc=(GX, GY, TZ))
whisky_m = mat_glass('whisky', (0.85, 0.42, 0.10), 0.0)
liq = obj('whisky_in_glass', m_cyl('wig', 0.033, 0.033, 0.05, 24, base_at_zero=True), [whisky_m], loc=(GX, GY, TZ + 0.012))
POUR0, POUR1 = 1704, 1730
key_scale(liq, F0, (1, 1, 0.001), 'CONSTANT')
key_scale(liq, POUR0 + 2, (1, 1, 0.001), 'BEZIER')
key_scale(liq, POUR1, (1, 1, 1.0), 'BEZIER')
ev(POUR0, 'WHISKEY_POUR', var=0, pan=0.1, gain_db=-2)
# bottle in hand (shot D)
camD = camera('cam_s07d', (0.62, -0.12, 0.98), (GX, GY + 0.02, TZ + 0.06), lens=32, active=False)
cam_marker(camD, 1695)
shD_l, shD_r = fp_shoulders(camD)
bott = empty('bottle_grip', loc=(GX + 0.06, GY - 0.02, TZ + 0.18))
bottle_mat = mat_glass('bottleglass', (0.45, 0.32, 0.12), 0.05)
bpiv = empty('bottle_piv', parent=bott)
obj('bottle', m_cyl('btm', 0.04, 0.04, 0.2, 24, base_at_zero=True), [bottle_mat], loc=(0, 0, -0.10), parent=bpiv)
obj('bottle_neck', m_cyl('bnm', 0.04, 0.014, 0.10, 24, base_at_zero=True), [bottle_mat], loc=(0, 0, 0.10), parent=bpiv)
obj('bottle_liquid', m_cyl('blm', 0.035, 0.035, 0.13, 20, base_at_zero=True), [whisky_m], loc=(0, 0, -0.095), parent=bpiv)
obj('bottle_label', m_cyl('bll', 0.0405, 0.0405, 0.07, 24, caps=False, base_at_zero=True), [mat_plain('label', (0.75, 0.68, 0.5), 0.8)], loc=(0, 0, -0.06), parent=bpiv)
gripD = empty('bottle_hand', loc=(0, 0, -0.02), parent=bpiv)
make_arm('pourR', gripD, shD_r, side=1)
key_loc(bott, 1695, (GX + 0.14, GY - 0.10, TZ + 0.14))
key_rot(bott, 1695, (0, 0, 0))
key_loc(bott, POUR0, (GX + 0.07, GY - 0.02, TZ + 0.20))
key_rot(bott, POUR0, (0, math.radians(-95), 0))
key_rot(bott, POUR1, (0, math.radians(-105), 0))
key_loc(bott, POUR1 + 6, (GX + 0.14, GY - 0.10, TZ + 0.16))
key_rot(bott, POUR1 + 6, (0, 0, 0))
stream = obj('stream', m_cyl('stm', 0.004, 0.004, 0.14, 8, base_at_zero=True), [whisky_m], loc=(GX + 0.012, GY, TZ + 0.03))
vis(stream, POUR0 + 1, POUR1)
for o in descendants(bott):
    if o.type == 'MESH':
        vis(o, 1695, 1740)
handheld(camD, 1695, 1739, (0.62, -0.12, 0.98), (GX, GY + 0.02, TZ + 0.06), amp=0.0015)

# ---------------------------------------------------------------- leather chair + final seated view
leather = M('leather')
CX, CY = 0.45, -0.45
for (n, sx, sy, sz, loc) in (('seat', 0.62, 0.6, 0.14, (CX, CY, 0.42)), ('back', 0.62, 0.14, 0.75, (CX, CY - 0.33, 0.82)),
                             ('armL', 0.12, 0.65, 0.22, (CX - 0.36, CY, 0.62)), ('armR', 0.12, 0.65, 0.22, (CX + 0.36, CY, 0.62))):
    o = obj('chair_' + n, m_box('chm_' + n, sx, sy, sz), [leather], loc=loc)
    bevel(o, 0.04, 4)
    subsurf(o, 1)
for i in range(6):  # brass tacks on arm fronts
    obj(f'tack{i}', m_sphere(f'tk{i}', 0.008, 8, 6), [mat_plain('brass2', (0.6, 0.42, 0.15), 0.25, 1.0)],
        loc=(CX + (-0.36 if i < 3 else 0.36), CY + 0.33, 0.56 + (i % 3) * 0.05))
camE = camera('cam_s07e', (0.55, -0.2, 1.05), (0.42, 1.6, 0.75), lens=18, active=False)
cam_marker(camE, 1740)
ev(1741, 'CHAIR_LEATHER', var=0, pan=0.0, gain_db=-6)
# glass in hand resting on the right arm
gE = empty('glass_hand', loc=(CX + 0.36, CY + 0.25, 0.80))
obj('tumbler2', m_cyl('tb2', 0.038, 0.034, 0.085, 24, caps=False, base_at_zero=True), [mat_glass('tumbler2g')], loc=(0, 0.0, -0.05), parent=gE)
obj('whisky2', m_cyl('wi2', 0.033, 0.033, 0.05, 24, base_at_zero=True), [whisky_m], loc=(0, 0, -0.045), parent=gE)
handE = empty('glass_grip', loc=(0.04, -0.02, -0.01), parent=gE)
make_arm('sitR', handE, fp_shoulders(camE)[1], side=1)
for o in descendants(gE):
    if o.type == 'MESH':
        vis(o, 1740, None)
def eloc(f):
    k = min(1, max(0, (f - 1740) / 18))
    k = k * k * (3 - 2 * k)
    return Vector((0.55, 0.0, 1.30)).lerp(Vector((0.55, -0.2, 1.05)), k)
handheld(camE, 1740, F1, None, None, amp=0.0012, loc_fn=eloc,
         target_fn=lambda f: Vector((0.38, 1.6, 0.7)).lerp(Vector((0.48, 1.6, 0.8)), (f - 1740) / 59))
key_loc(gE, 1740, (CX + 0.30, CY + 0.32, 0.92))
key_loc(gE, 1762, (CX + 0.36, CY + 0.25, 0.80))

# indoor room tone, distant evening outside
ev(F0, 'ROOM_TONE_EVENING', var=0, pan=0.0, gain_db=-14, loop_to=F1 + 60)

# per-shot exposure (the firebox close-up is much brighter)
for f, e in ((F0, 1.5), (1649, 1.5), (1650, 0.55), (1694, 0.75), (1695, 1.25), (F1, 1.25)):
    sc.view_settings.exposure = e
    key_prop(sc.view_settings, 'exposure', f, 'CONSTANT') if False else sc.view_settings.keyframe_insert('exposure', frame=f)

dump_events('s07')
save(os.path.join(ROOT, 'blender', 's07.blend'))
print('SAVED')
