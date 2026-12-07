# -*- coding: utf-8 -*-
"""60초 가족드라마 — 15컷 시네마틱 프리비즈 (최종본)

콘티 15컷을 각각 '실제 길이'로 블로킹한다(재생 속도 변경 없음).
블록맨 리그·소품·카메라 도구는 previz_blender.py 를 재사용하고, 여기서는
컷별 연출(구도·조명·분위기)과 최종 조립(전환·그레이딩·비네트)을 담당한다.

사용:
  blender -b --factory-startup -P film_15cuts.py -- render C01,C02 <프레임폴더>
  blender -b --factory-startup -P film_15cuts.py -- test   C01,C02 <폴더>
  blender -b --factory-startup -P film_15cuts.py -- assemble <프레임폴더> <출력.mp4>
"""
import bpy, math, os, sys, glob, time, random
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import previz_blender as pv  # noqa: E402
from previz_blender import (R, hexc, bx, cyl, mk, link, setk, mv, jump, keycol, osc, hdg, front, lie_q,  # noqa: E402
                            mvq, setq, getq, Char, Prop, Cam, walkman, spin, eat, earphones)

FPS = 18
TOTAL = 60 * FPS


# =================================================================== 공통 도구
def sun(name, toward, hx, energy, angle=2.0):
    L = pv.sun(name, toward, hexc(hx), energy)
    L.angle = R(angle)
    return L


def point(name, loc, hx, energy, radius=0.1):
    L = bpy.data.lights.new(name, 'POINT')
    L.color = hexc(hx)[:3]
    L.energy = energy
    L.shadow_soft_size = radius
    link(bpy.data.objects.new(name, L)).location = loc
    return L


def spot(name, loc, toward, hx, energy, size=60, blend=0.5, radius=0.05):
    L = bpy.data.lights.new(name, 'SPOT')
    L.color = hexc(hx)[:3]
    L.energy = energy
    L.spot_size = R(size)
    L.spot_blend = blend
    L.shadow_soft_size = radius
    o = link(bpy.data.objects.new(name, L))
    o.location = loc
    o.rotation_euler = Vector(toward).normalized().to_track_quat('-Z', 'Y').to_euler()
    return L


def glow_cone(name, loc, r, h, hx, strength):
    """가로등 빛기둥: 반투명 가산 발광 원뿔."""
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexc(hx)
    em.inputs['Strength'].default_value = strength
    add = nt.nodes.new('ShaderNodeAddShader')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(tr.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED'
    ob = cyl(name, r, h, 16, hexc(hx), loc, r2=0.04)
    ob.data.materials[0] = m
    ob.visible_shadow = False
    return ob


def snow(name, cx, cy, sx, sy, h, count, speed, N, seed=3, drift=0.12, size=0.012):
    """눈: 한 메시 안의 작은 정육면체 수백 개를 한꺼번에 떨어뜨린다(파티클 없이)."""
    rnd = random.Random(seed)
    verts, faces = [], []
    for _ in range(count):
        x = cx + (rnd.random() - 0.5) * sx
        y = cy + (rnd.random() - 0.5) * sy
        z = rnd.random() * h
        s = size * (0.6 + 0.8 * rnd.random())
        b = len(verts)
        for (dx, dy, dz) in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                             (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            verts.append((x + dx * s, y + dy * s, z + dz * s))
        faces += [tuple(b + k for k in f) for f in pv.CUBE_F]
    ob = mk(name, verts, faces, hexc('#F2F4F7'), (0, 0, 0), shadow=False)
    setk(ob, 'location', 2, 1, 0.0, 'LINEAR')
    setk(ob, 'location', 2, N, -speed * N / FPS)
    setk(ob, 'location', 0, 1, 0.0, 'LINEAR')
    setk(ob, 'location', 0, N, drift * N / FPS)
    return ob


def dof(cam, fstop=2.8, obj=None, dist=None):
    d = cam.d.dof
    d.use_dof = True
    d.aperture_fstop = fstop
    if obj is not None:
        d.focus_object = obj
    if dist is not None:
        d.focus_distance = dist


def focus(cam, f, dist):
    cam.d.dof.focus_distance = dist
    cam.d.dof.keyframe_insert('focus_distance', frame=f)


def wall_y(name, y, x0, x1, h, hx, opening=None, t=0.1):
    """y 위치에 놓인 벽(정면 방향). opening=(x0,x1,z0,z1) 창/문 구멍."""
    def piece(a0, a1, z0, z1):
        if a1 - a0 > 1e-3 and z1 - z0 > 1e-3:
            bx(name, (a1 - a0, t, z1 - z0), ((a0 + a1) / 2, y, (z0 + z1) / 2), hx)
    if not opening:
        piece(x0, x1, 0, h)
        return
    a, b, z0, z1 = opening
    piece(x0, a, 0, h)
    piece(b, x1, 0, h)
    piece(a, b, 0, z0)
    piece(a, b, z1, h)


def wall_x(name, x, y0, y1, h, hx, opening=None, t=0.1):
    def piece(a0, a1, z0, z1):
        if a1 - a0 > 1e-3 and z1 - z0 > 1e-3:
            bx(name, (t, a1 - a0, z1 - z0), (x, (a0 + a1) / 2, (z0 + z1) / 2), hx)
    if not opening:
        piece(y0, y1, 0, h)
        return
    a, b, z0, z1 = opening
    piece(y0, a, 0, h)
    piece(b, y1, 0, h)
    piece(a, b, 0, z0)
    piece(a, b, z1, h)


def gift_box(loc, rot_z=90, lid_on=True):
    g = bx('gift', (0.36, 0.26, 0.12), loc, '#17A398', rot=(0, 0, rot_z))
    lid = bx('lid', (0.37, 0.27, 0.03), (0, 0, 0.125 if lid_on else 0.2), '#17A398', parent=g)
    wm = walkman('newwm', True, parent=g, loc=(-0.03, 0.0, 0.08), rot=(90, 0, 0))[0]
    bx('wrap', (0.18, 0.005, 0.02), (0, 0.025, 0.0), '#FFFFFF', parent=wm)
    bx('tape', (0.15, 0.10, 0.02), (0.08, 0.06, 0.07), '#3A3A3A', parent=g)
    for x in (0.12, 0.15):
        bx('ear', (0.03, 0.03, 0.03), (x, -0.08, 0.075), '#F5F5F5', parent=g)
    return g, lid


# =================================================================== 세트
def living_2026():
    bx('lv_floor', (6.2, 7.4, 0.02), (0, 0.5, -0.01), '#D3CCBF')
    bx('lv_rug', (2.6, 1.9, 0.012), (-0.2, 2.1, 0.006), '#A79F93')
    wall_y('lv_back', 4.05, -3.1, 3.1, 2.7, '#ECE7DF', opening=(-2.4, -0.5, 0.8, 2.3))
    bx('lv_sky', (4.5, 0.02, 3.5), (-1.45, 5.8, 1.6), '#DDEBF8', emit=True)
    bx('lv_sill', (2.0, 0.25, 0.05), (-1.45, 3.95, 0.8), '#D8D2C8')
    wall_x('lv_left', -3.05, -3.2, 4.1, 2.7, '#E4DFD7')
    wall_x('lv_right', 3.05, -3.2, 4.1, 2.7, '#E4DFD7', opening=(0.4, 1.4, 0.0, 2.1))
    bx('lv_hall', (0.02, 1.4, 2.4), (3.7, 0.9, 1.2), '#55504B')
    bx('lv_ceil', (6.4, 7.6, 0.05), (0, 0.5, 2.72), '#E6E1D9')
    cx = 1.9
    bx('cab_low', (1.6, 0.4, 1.0), (cx, 3.8, 0.5), '#A3ABB3')
    bx('cab_up', (1.6, 0.4, 0.4), (cx, 3.8, 1.6), '#A3ABB3')
    bx('cab_sl', (0.2, 0.4, 0.4), (cx - 0.7, 3.8, 1.2), '#A3ABB3')
    bx('cab_sr', (0.2, 0.4, 0.4), (cx + 0.7, 3.8, 1.2), '#A3ABB3')
    bx('cab_back', (1.2, 0.02, 0.4), (cx, 3.99, 1.2), '#6F7780')
    bx('sofa_seat', (0.9, 2.0, 0.42), (-2.5, 1.5, 0.21), '#AEB4BA')
    bx('sofa_back', (0.22, 2.0, 0.5), (-2.89, 1.5, 0.67), '#AEB4BA')
    for y in (0.5, 2.5):
        bx('sofa_arm', (0.9, 0.18, 0.55), (-2.5, y, 0.275), '#A2A8AE')
    bx('ctable', (0.9, 0.55, 0.40), (-0.2, 2.6, 0.2), '#8E8274')
    cyl('pot', 0.15, 0.35, 8, hexc('#9A9A92'), (0.15, 3.7, 0))
    cyl('plant', 0.30, 1.0, 8, hexc('#8FAF8F'), (0.15, 3.7, 0.35), r2=0)
    cyl('lamp_pole', 0.02, 1.5, 8, hexc('#4A4744'), (-2.65, 3.55, 0))
    cyl('lamp_shade', 0.22, 0.3, 12, hexc('#E8DCC6'), (-2.65, 3.55, 1.45), r2=0.14)
    bx('frame1', (0.5, 0.03, 0.4), (0.35, 3.99, 1.75), '#6B6258')
    bx('frame2', (0.3, 0.03, 0.4), (-0.15, 3.99, 1.65), '#7D7268')
    for (x, y, z) in ((2.45, -0.4, 0.175), (2.45, 0.1, 0.175), (2.45, -0.15, 0.525)):
        bx('clean_box', (0.5, 0.4, 0.35), (x, y, z), '#B5B5B5')


def light_2026():
    pv.world(hexc('#C9D3DD'), 0.45)
    sun('sun', (0.3, -0.75, -0.6), '#FFE3BD', 4.8, 2.0)
    point('bounce', (0.5, 0.5, 2.3), '#FFF1DE', 60, 1.5)


def dining_1997():
    bx('floor', (4.2, 4.2, 0.02), (0, 0.4, -0.01), '#6F5E4E')
    wall_y('back', 2.05, -2.1, 2.1, 2.5, '#B8AD9B', opening=(-1.75, -0.85, 1.0, 2.0))
    bx('sky', (2.5, 0.02, 2.5), (-1.3, 3.2, 1.6), '#D9E3EE', emit=True)
    wall_x('left', -2.1, -1.8, 2.1, 2.5, '#B1A592')
    wall_x('right', 2.1, -1.8, 2.1, 2.5, '#B1A592')
    bx('table', (1.2, 0.75, 0.72), (0, 0, 0.36), '#6A5340')
    for sgn in (-1, 1):
        bx('seat', (0.42, 0.42, 0.45), (sgn * 0.98, 0, 0.225), '#5E4A38')
        bx('cback', (0.06, 0.42, 0.45), (sgn * 1.16, 0, 0.675), '#5E4A38')
        cyl('bowl', 0.07, 0.08, 8, hexc('#E8E2D0'), (sgn * 0.4, -0.05, 0.72))
    for (x, y) in ((-0.12, 0.15), (0.12, 0.15), (0.0, -0.15)):
        cyl('plate', 0.09, 0.03, 8, hexc('#D8CDB8'), (x, y, 0.72))
    bx('tvcab', (1.0, 0.4, 0.8), (0, 1.3, 0.4), '#4F3F31')
    bx('tv', (0.7, 0.5, 0.55), (0, 1.3, 1.075), '#1E1E1E')
    scr = bx('screen', (0.58, 0.01, 0.42), (0, 1.045, 1.075), '#9FB8D9', emit=True)
    cyl('cord', 0.008, 0.7, 6, hexc('#2A2A2A'), (0, 0, 1.78))
    cyl('shade', 0.26, 0.22, 16, hexc('#3A332C'), (0, 0, 1.56), r2=0.07)
    bx('bulb', (0.06, 0.06, 0.06), (0, 0, 1.55), '#FFE2B0', emit=True)
    bx('calendar', (0.35, 0.02, 0.5), (1.2, 2.0, 1.55), '#D9D1C2')
    bx('ceil', (4.4, 4.4, 0.05), (0, 0.4, 2.5), '#7E7364')
    return scr


def entrance_1997():
    bx('tile', (1.5, 1.2, 0.02), (0, 1.0, -0.01), '#6E665C')
    bx('maru', (6, 4.4, 0.15), (0, -1.8, 0.075), '#7A6652')
    wc = '#BDB09A'
    bx('wL', (2.55, 0.1, 2.4), (-1.725, 1.65, 1.2), wc)
    bx('wR', (2.55, 0.1, 2.4), (1.725, 1.65, 1.2), wc)
    bx('wT', (0.9, 0.1, 0.4), (0, 1.65, 2.2), wc)
    bx('sideL', (0.1, 1.2, 2.4), (-0.8, 1.0, 1.2), wc)
    bx('sideR', (0.1, 1.2, 2.4), (0.8, 1.0, 1.2), wc)
    bx('ceil', (2.0, 1.4, 0.05), (0, 1.0, 2.42), '#8C8272')
    door = bx('door', (0.9, 0.06, 2.0), (-0.45, 1.6, 0), '#4E3C2E', org=(0.45, 0, 1.0))
    bx('outside', (3, 0.02, 3), (0, 2.7, 1.2), '#FFFFFF', emit=True)
    bx('peep', (0.25, 0.02, 0.6), (0.6, 1.59, 1.55), '#C9D6E4', emit=True)
    return door


def classroom_1997():
    bx('floor', (6.6, 6.0, 0.02), (0, 1.8, -0.01), '#8C7558')
    wall_y('front', -1.05, -3.3, 3.3, 3.0, '#CFC3AC')
    bx('blackboard', (3.0, 0.04, 1.1), (-0.3, -0.98, 1.55), '#2E4637')
    wall_y('back', 4.75, -3.3, 3.3, 3.0, '#CFC3AC')
    bx('board', (2.0, 0.05, 1.0), (-0.5, 4.68, 1.6), '#7E6C55')
    wall_x('leftw', -3.3, -1.1, 4.8, 3.0, '#C7BBA4')
    # 오른쪽 벽: 창 3개를 실제 구멍으로 → 책상 위에 햇빛 조각
    x = 3.3
    for (a, b) in ((-1.1, 0.0), (1.2, 1.6), (2.8, 3.2), (4.4, 4.8)):
        bx('rw', (0.1, b - a, 3.0), (x, (a + b) / 2, 1.5), '#C7BBA4')
    for (a, b) in ((0.0, 1.2), (1.6, 2.8), (3.2, 4.4)):
        bx('rw_lo', (0.1, b - a, 0.9), (x, (a + b) / 2, 0.45), '#C7BBA4')
        bx('rw_hi', (0.1, b - a, 0.7), (x, (a + b) / 2, 2.65), '#C7BBA4')
        bx('mullion', (0.06, 0.05, 1.4), (x, (a + b) / 2, 1.6), '#9C9080')
    bx('csky', (0.02, 7, 4), (5.0, 1.8, 1.8), '#EEF1F2', emit=True)
    for yr in (1.1, 1.95, 2.8):
        for xx in (-1.4, -0.8, 0.8, 1.4):
            bx('desk', (0.6, 0.45, 0.72), (xx, yr, 0.36), '#9A7B58')


def street_1997():
    pv.street()
    # 어두운 가게 유리창 → 따뜻하게 불 켜진 가게 (눈송이가 별처럼 보이지 않게)
    for o in bpy.data.objects:
        if o.name.startswith('shopwin'):
            o.data.materials[0] = pv.MAT['emit']
            o.color = hexc('#B8925E')


def street_cast():
    return pv.street_cast()


def room_1997(sky='#22305A'):
    """미정의 방: 창은 실제 구멍(달빛이 침대에 떨어지게), 문은 복도 쪽으로 열림."""
    bx('rm_floor', (3.8, 3.6, 0.02), (1.8, 1.5, -0.01), '#7A6652')
    wall_y('rm_back', 3.25, -0.1, 3.7, 2.4, '#B7AA95', opening=(0.75, 1.65, 1.0, 1.9))
    winsky = bx('rm_sky', (2.0, 0.02, 2.0), (1.2, 4.2, 1.5), sky, emit=True)
    bx('rm_mullion', (0.05, 0.08, 0.9), (1.2, 3.25, 1.45), '#8C7E6A')
    wall_x('rm_left', -0.05, -0.3, 3.3, 2.4, '#B0A38D')
    bx('rm_r1', (0.1, 0.3, 2.4), (3.65, 0.15, 1.2), '#B0A38D')
    bx('rm_r2', (0.1, 2.05, 2.4), (3.65, 2.175, 1.2), '#B0A38D')
    bx('rm_r3', (0.1, 0.85, 0.4), (3.65, 0.725, 2.2), '#B0A38D')
    bx('rm_ceil', (3.8, 3.6, 0.05), (1.8, 1.5, 2.42), '#8E826F')
    bx('bed', (1.0, 2.0, 0.30), (0.5, 2.0, 0.15), '#6A5340')
    bx('mattress', (1.0, 2.0, 0.15), (0.5, 2.0, 0.375), '#DED5C5')
    bx('pillow', (0.5, 0.3, 0.10), (0.5, 2.82, 0.50), '#EEE8DC')
    bx('desk', (0.9, 0.5, 0.72), (2.85, 2.95, 0.36), '#5E4A38')
    bx('chair_s', (0.42, 0.42, 0.45), (2.85, 2.35, 0.225), '#4E3D2E')
    bx('chair_b', (0.42, 0.06, 0.45), (2.85, 2.14, 0.675), '#4E3D2E')
    bx('poster', (0.5, 0.02, 0.7), (2.6, 3.19, 1.5), '#8A7E9A')
    door = bx('rm_door', (0.06, 0.85, 2.0), (3.6, 1.15, 0), '#4E3C2E', org=(0, -0.425, 1.0))
    bx('hall', (0.02, 1.5, 2.2), (4.25, 0.72, 1.1), '#FFD9A0', emit=True)
    strip = bx('strip', (1.0, 1.0, 0.004), (3.58, 0.55, 0.0), '#FFD9A0', org=(-0.5, 0, 0.002), emit=True)
    strip.scale = (0.0, 0.05, 1.0)
    return dict(door=door, strip=strip, sky=winsky)


NIGHT_WORLD = '#55658A'
MOON_TO = (-0.45, -0.7, -0.6)   # 창 → 침대로 떨어지는 달빛


def night_light(moon_toward=MOON_TO, moon=5.0, fill=(2.2, 1.2, 2.1), fill_w=40):
    pv.world(hexc(NIGHT_WORLD), 1.0)
    point('nightfill', fill, '#9DB2DD', fill_w, 0.8)   # 달빛 반사광(방 안 채움)
    return sun('moon', moon_toward, '#9DB2DD', moon, 1.5)


def blanket_obj(scale_y):
    b = bx('blanket', (0.9, 1.0, 0.46), (0.5, 1.05, 0.45), '#B0A088', org=(0, 0.5, 0.23))
    b.scale = (1, scale_y, 1)
    return b


# =================================================================== 컷 1~15
def C01(N):
    light_2026()
    living_2026()
    sy = Char('SY', (1.9, 3.1, 0), 0)
    sy.pose_now(fwd=25)
    mj = Char('MJ46', (0.0, 1.95, 0), 0)
    mj.pose_now(fwd=30)
    bx('gbox', (0.36, 0.26, 0.12), (1.9, 3.78, 1.06), '#17A398')
    bx('glid', (0.37, 0.27, 0.03), (2.3, 3.8, 1.015), '#17A398')
    wm = walkman('wm')[0]
    rag = bx('rag', (0.15, 0.10, 0.03), (0.0, 2.45, 0.415), '#F2F2F2')
    osc(mj.waist, 'rotation_euler', 1, 1, 26, 0.0, R(6), 12)
    osc(rag, 'location', 0, 1, 26, 0.0, 0.15, 12)
    mj.lean(27, 34, fwd=0, side=0)
    sy.lean(6, 14, fwd=0)
    sy.face(16, 24, hdg(-1.9, -1.15))
    sy.go(22, 40, 0.77, 2.42)
    th = hdg(0.77, 0.47)
    mj.face(28, 38, th)
    sy.head(42, 46, tilt=5)
    mj.lean(49, 52, fwd=8)
    mj.head(49, 52, nod=-6)
    mj.lean(58, 66, fwd=10)
    mj.head(58, 66, nod=15)
    sy.head(58, 66, tilt=12)
    sy.lean(58, 66, fwd=-3)
    Prop(wm).fix(1, 8, (1.9, 3.78, 1.14), (90, 0, 0)).tr(8, 16, arc=0.06).att(16, 40, sy.chest, (0, 0.02, 0)) \
        .tr(40, 44).att(44, 52, sy.chest, (0, 0.2, 0)).tr(52, 57, ease='out').att(57, N, mj.chest, (0, 0.02, 0))
    pv.bake()
    c = Cam('A', 1, 32)
    c.key(1, (0.9, -2.6, 1.35), (0.9, 3.0, 0.95))
    c.key(N, (0.9, -2.15, 1.33), (0.9, 3.0, 0.95))
    dof(c, 5.6, dist=4.5)
    return 0.0


def C02(N):
    light_2026()
    living_2026()
    th = hdg(0.77, 0.47)
    mj = Char('MJ46', (0.0, 1.95, 0), th)
    mj.pose_now(fwd=10, nod=15)
    wm, reels, play, stop = walkman('wm')

    def fiddle(f):
        if f <= 9:
            return Matrix.Rotation(R(8) * math.sin(2 * math.pi * f / 18.0), 4, 'Z')
        return Matrix.Identity(4)

    P = Prop(wm).att(1, N, mj.chest, (0, 0.02, 0), fn=fiddle)
    mv(play, 'location', 2, 10, 12, play.location.z - 0.01)
    spin(reels, 13, 26)
    pv.bake()
    W = P.M[12].to_translation()
    fr = front(th)
    rt = Vector((fr.y, -fr.x, 0))
    cp = W + fr * 0.6 + rt * 0.3 + Vector((0, 0, -0.22))   # 아래에서 올려다봐 흐린 얼굴이 위에 걸리게
    lk = W + Vector((0, 0, 0.03))
    c = Cam('A', 1, 50)
    c.key(1, cp, lk, lens=50)
    c.key(20, cp, lk, lens=50)
    c.key(N, cp, lk, lens=88)
    dof(c, 2.0, obj=wm)
    return 0.0


def C03(N):
    pv.world(hexc('#8F8A84'), 0.6)
    sun('sun', (0.35, -0.7, -0.55), '#D6E4F5', 2.6, 4)
    point('pendant', (0, 0, 1.5), '#FFC98A', 45, 0.12)
    scr = dining_1997()
    remote = bx('remote', (0.20, 0.06, 0.03), (0.42, -0.15, 0.735), '#2A2A2A')
    mj = Char('MJ17', (-0.75, 0, 0), -90)
    mj.sit_now(0.6)
    mh = Char('MH46', (0.75, 0, 0), 90)
    mh.sit_now(0.6)
    keycol(scr, 1, '#9FB8D9')
    keycol(scr, 56, '#9FB8D9', 'CONSTANT')
    keycol(scr, 57, '#DDDDDD', 'CONSTANT')
    keycol(scr, 58, '#FFD400')
    eat(mh, 1, 40, 22)
    mh.lean(41, 44, fwd=0)
    mh.lean(45, 55, twist=-25)
    mh.head(45, 55, turn=-35)
    mh.lean(60, 70, twist=0)
    mh.head(60, 70, turn=0)
    mh.head(71, 76, nod=15)
    eat(mh, 77, 118, 22)
    mh.head(120, 123, nod=23)
    eat(mh, 132, N, 27)
    eat(mj, 1, 61, 18)
    mj.lean(62, 64, fwd=0)
    mj.head(62, 67, turn=50, nod=-8)
    mj.head(68, 90, turn=50, nod=-8)
    mj.head(91, 98, turn=0, nod=0)
    mj.lean(91, 98, fwd=8)
    mj.head(99, 102, tilt=5)
    mj.head(102, 106, tilt=0)
    mj.head(108, 112, tilt=5)
    mj.head(112, 116, tilt=0)
    mj.lean(126, 142, fwd=0)
    mj.head(126, 142, nod=15)
    Prop(remote).fix(1, 45, (0.42, -0.15, 0.735)).tr(45, 50, arc=0.05).att(50, 60, mh.chest, (0, 0.02, 0)) \
        .tr(60, 66).fix(66, N, (0.42, -0.15, 0.735))
    pv.bake()
    c = Cam('A', 1, 35)
    c.key(1, (0, -4.0, 1.1), (0, 0.5, 1.08))
    c.key(N, (0, -2.6, 1.1), (0, 0.5, 1.13))
    dof(c, 4.0)
    focus(c, 1, 4.0)
    focus(c, N, 2.6)
    return -0.2


def entrance_lights(open_f0, open_f1, close_f0=None, close_f1=None):
    pv.world(hexc('#6A6258'), 0.8)
    spot('hall', (-0.4, -2.6, 2.3), (0.15, 1.0, -0.55), '#FFD2A0', 300, 55, 0.6, 0.3)
    point('doorfill', (0.3, 1.3, 1.9), '#BFD0E6', 40, 0.3)
    flood = spot('flood', (0.0, 2.6, 1.6), (0.0, -1.0, -0.35), '#FFF6E8', 0.0, 80, 0.3, 0.1)
    setk(flood, 'energy', -1, open_f0, 0.0)
    setk(flood, 'energy', -1, open_f1, 1200.0)
    if close_f0:
        setk(flood, 'energy', -1, close_f0, 1200.0)
        setk(flood, 'energy', -1, close_f1, 0.0)


def C04(N):
    entrance_lights(34, 39, 47, 50)
    door = entrance_1997()
    SY_ = 1.15
    mshoes = [bx('mshoe', (0.09, 0.24, 0.08), (x, SY_, 0.04), '#E6E6E6') for x in (-0.30, -0.18)]
    dshoes = [bx('dshoe', (0.11, 0.28, 0.10), (x, SY_, 0.05), '#4A2F1D') for x in (0.02, 0.16)]
    mj = Char('MJ17', (-0.32, 0.2, 0.15), 0)
    mj.go(1, 8, -0.28, 0.88, 0.0, interp=None, bob=False)
    mj.bob(1, 8)
    mj.face(15, 19, -25)
    mj.kick(20, 22, 20)
    mj.kick(23, 27, 0)
    mj.face(27, 30, 0)
    mj.go(28, 40, -0.1, 1.42)
    mv(door, 'rotation_euler', 2, 34, 39, R(70))
    mj.go(40, 46, -0.1, 2.25)
    mv(door, 'rotation_euler', 2, 47, 50, 0.0)
    mj.jump_to(51, y=9.0)
    for i, s in enumerate(mshoes):
        Prop(s).fix(1, 6, (-0.30 + 0.12 * i, SY_, 0.04)).tr(6, 14).att(14, N, mj.body, ((i * 2 - 1) * 0.075, 0.07, 0.04))
    Prop(dshoes[0]).fix(1, 22, (0.02, SY_, 0.05)).tr(22, 27).fix(27, N, (0.02, SY_, 0.05), (0, 0, 15))
    Prop(dshoes[1]).fix(1, 22, (0.16, SY_, 0.05)).tr(22, 31, arc=0.12, ease='out').fix(31, N, (0.33, 1.42, 0.055), (0, 90, 25))
    pv.bake()
    # 바닥 높이 정면 원근: 신발이 전경, 현관문이 소실점 중앙, 미정의 다리가 왼쪽 전경으로 들어온다
    c = Cam('A', 1, 24)
    c.key(1, (0.12, 0.5, 0.16), (0.0, 1.6, 0.22))
    c.key(N, (0.12, 0.56, 0.16), (0.0, 1.6, 0.22))
    dof(c, 4.0, dist=0.7)
    return 0.1


def C05(N):
    entrance_lights(26, 34)
    door = entrance_1997()
    dsh = [bx('dshoe', (0.11, 0.28, 0.10), (0, 0, 0), '#4A2F1D') for _ in range(2)]
    brief = bx('brief', (0.42, 0.24, 0.32), (0, 0, 0), '#3E3A36')
    kit = bx('kitbag', (0.55, 0.32, 0.42), (0, 0, 0), '#6B6B3A')
    mh = Char('MH46', (0.1, 0.05, 0.15), 5)
    mh.head(1, 7, nod=25)
    mh.go(8, 18, 0.09, 0.95, 0.0, interp=None, bob=False)
    mh.lean(8, 14, fwd=30)
    mh.lean(18, 22, fwd=0)
    mh.head(16, 22, nod=0)
    mh.lean(20, 28, side=4)
    mv(door, 'rotation_euler', 2, 26, 34, R(140))
    mh.go(33, 50, 0.0, 2.3)
    mh.jump_to(51, y=9.0)
    Prop(dsh[0]).fix(1, 8, (0.02, 1.15, 0.05), (0, 0, 15)).tr(8, 18).att(18, N, mh.body, (-0.09, 0.08, 0.05))
    Prop(dsh[1]).fix(1, 8, (0.33, 1.42, 0.055), (0, 90, 25)).tr(8, 18).att(18, N, mh.body, (0.09, 0.08, 0.05))
    Prop(brief).fix(1, 16, (-0.5, 0.2, 0.31)).tr(16, 24, arc=0.12).att(24, N, mh.waist, (-0.38, 0.0, -0.1))
    Prop(kit).fix(1, 20, (-1.0, 0.2, 0.36)).tr(20, 28, arc=0.15).att(28, N, mh.waist, (0.45, 0.0, 0.42))
    pv.bake()
    c = Cam('A', 1, 30)
    c.key(1, (-0.15, -1.9, 1.45), (-0.1, 1.6, 0.8))
    c.key(20, (-0.15, -1.9, 1.45), (-0.1, 1.6, 0.8), interp='SINE', easing='EASE_IN')
    c.key(N, (-0.05, 1.3, 1.1), (-0.05, 2.7, 1.1))
    dof(c, 5.6, dist=2.1)
    return 0.0


def C06(N):
    pv.world(hexc('#B9B2A6'), 0.35)
    sun('sun', (-0.8, -0.15, -0.55), '#FFF1DA', 5.0, 2)
    classroom_1997()
    seats = [(-1.4, 1.55), (-0.8, 1.55), (-1.4, 2.4), (-0.8, 2.4), (-1.4, 3.25), (-0.8, 3.25)]
    lhs = [0.74, 0.79, 0.76, 0.72, 0.80, 0.75]
    phases = [0.0, 0.37, 0.71, 0.18, 0.55, 0.9]
    for i, (x, y) in enumerate(seats):
        e = Char('EX', (x, y, 0), 180, lh=lhs[i])
        e.sit_now(0.6)
        earphones(e)
        if i < 3:
            walkman('exwm', True, loc=(x + 0.1, y - 0.5, 0.74), rot=(90, 0, 15 * i))
        else:
            walkman('exwm', True, parent=e.waist, loc=(0.1, e.ud / 2 + 0.025, 0.08))
        osc(e.neck, 'rotation_euler', 0, 1, N, -R(2), R(4), 9, phases[i])
    mj = Char('MJ17', (0.8, 3.25, 0), 180)
    mj.sit_now(0.6)
    mj.pose_now(nod=15, turn=12)
    js = Char('JS', (1.4, 3.25, 0), 180)
    js.sit_now(0.6)
    earphones(js, skip_right=True)
    jear = bx('jear', (0.03, 0.03, 0.03), (0, 0, 0), '#F5F5F5')
    walkman('jswm', True, loc=(1.05, 2.85, 0.74), rot=(90, 0, -10))
    osc(js.neck, 'rotation_euler', 0, 1, 29, -R(2), R(4), 9, 0.25)
    js.head(30, 33, nod=0)
    js.head(34, 39, turn=-45)
    js.head(42, 45, turn=-28)
    js.head(45, 48, turn=-45)
    mj.head(48, 52, turn=40, nod=0)
    mj.head(52, 54, nod=14)
    mj.head(54, 56, nod=0)
    Prop(jear).att(1, 30, js.headobj, (js.hw / 2 + 0.015, 0, js.hh * 0.5)).tr(30, 34) \
        .att(34, N, js.chest, (0.08, 0.0, -0.04))
    pv.bake()
    c = Cam('A', 1, 28)
    c.key(1, (-2.2, 0.2, 1.7), (1.8, 2.8, 0.9), lens=28)
    c.key(8, (-2.2, 0.2, 1.7), (1.8, 2.8, 0.9), lens=28)
    c.key(40, (0.6, 1.5, 1.25), (1.1, 3.25, 1.05), lens=35)
    c.key(N, (0.66, 1.62, 1.24), (1.1, 3.25, 1.05), lens=35)
    dof(c, 2.8)
    focus(c, 1, 4.0)
    focus(c, 40, 1.85)
    return -0.1


def street_light():
    pv.world(hexc('#9EA6B0'), 0.9)
    sun('sun', (0.5, 0.5, -0.7), '#E6EAF0', 1.6, 6)


def C07(N):
    street_light()
    street_1997()
    mh, gu, paper, gshoe, snw, water, cloth = street_cast()
    JY, MY = 5.55, 5.97
    js = Char('JS', (-4.96, JY, 0), -90)
    mj = Char('MJ17', (-4.96, MY, 0), -90)
    jwm = walkman('jswm', True, parent=js.body, loc=(js.uw / 2 + 0.02, 0.0, 0.62), rot=(0, 0, 90))[0]
    bx('tangle', (0.03, 0.03, 0.03), (0.0, 0.03, -0.07), '#F5F5F5', parent=jwm, rot=(20, 30, 0))
    bx('tangle', (0.03, 0.03, 0.03), (0.03, 0.03, -0.10), '#F5F5F5', parent=jwm, rot=(-30, 10, 45))
    js.go(1, N, -2.02, JY)
    mj.go(1, N, -2.02, MY)
    osc(gu.waist, 'rotation_euler', 1, 1, N, 0.0, R(4), 18)
    osc(mh.waist, 'rotation_euler', 0, 1, N, -R(35), R(5), 4)
    Prop(cloth).att(1, N, mh.chest, (0, 0.03, -0.1))
    for i, (x0, x1, y) in enumerate(((6, 2, 18.5), (8, 4.5, 18.2))):
        e = Char('EX', (x0, y, 0), 90, lh=0.74 + 0.04 * i)
        e.go(1, N, x1, y)
    snow('snow', -1.0, 3.0, 16, 16, 9, 1600, 0.7, N)
    pv.bake()
    c = Cam('A', 1, 50)
    rot = (R(90), 0, R(35))
    c.key(1, (-1.35, -0.63, 1.2), rot=rot, interp='LINEAR')
    c.key(36, (0.65, -0.63, 1.2), rot=rot, interp='QUAD', easing='EASE_OUT')
    c.key(N, (1.15, -0.63, 1.2), rot=rot)
    dof(c, 2.8, dist=7.0)
    return -0.15


def C08(N):
    street_light()
    street_1997()
    mh, gu, paper, gshoe, snw, water, cloth = street_cast()
    osc(gu.waist, 'rotation_euler', 1, 1, 56, 0.0, R(4), 18)
    osc(mh.waist, 'rotation_euler', 0, 1, 56, -R(35), R(6), 4)
    mh.lean(57, 59, fwd=20)
    mh.lean(60, 73, fwd=20)
    for f in (74, 79, 84):
        mh.lean(f, f + 2, fwd=40)
        mh.lean(f + 2, min(f + 5, N), fwd=20)
    mv(gshoe, 'location', 1, 56, 57, 1.21)
    mv(gshoe, 'location', 1, 58, 63, 1.36)
    mv(paper, 'location', 2, 58, 64, paper.location.z - 0.3)
    mv(paper, 'location', 2, 70, 78, paper.location.z - 0.15)
    gu.head(58, 64, nod=10)
    gu.lean(58, 62, fwd=12)
    gu.lean(66, 74, fwd=0)
    for i in range(3):
        mv(snw, 'scale', i, 1, 40, 0.4)
        mv(water, 'scale', i, 5, 30, 1.0)
    Prop(cloth).att(1, 57, mh.chest, (0, 0.03, -0.1)).tr(57, 64, ease='in').fix(64, N, (-0.3, 1.22, 0.03))
    snow('snow', 0.5, 1.5, 10, 10, 6, 900, 0.7, N, seed=5)
    pv.bake()
    c = Cam('A', 1, 35)
    shoe = Vector((-0.35, 1.08, 0.08))
    c.key(1, (0.78, 1.49, 0.22), shoe)
    c.key(22, (0.78, 1.49, 0.22), shoe)
    c.key(48, (1.75, 2.35, 0.6), (-0.35, 1.5, 0.95))   # 낮은 앵글: 손님이 문호 위로 버티고 선 구도
    c.key(N, (1.7, 2.32, 0.6), (-0.35, 1.5, 0.95))
    dof(c, 2.8)
    focus(c, 1, 1.2)
    focus(c, 22, 1.2)
    focus(c, 48, 2.25)
    return -0.15


def C09(N):
    street_light()
    street_1997()
    mh, gu, paper, gshoe, snw, water, cloth = street_cast()
    snw.scale = (0.4, 0.4, 0.4)
    water.scale = (1, 1, 1)
    JY, MY = 5.55, 5.97
    js = Char('JS', (-3.4, JY, 0), -90)
    mj = Char('MJ17', (-3.4, MY, 0), -90)
    walkman('jswm', True, parent=js.body, loc=(js.uw / 2 + 0.02, 0.0, 0.62), rot=(0, 0, 90))
    mj.go(1, 33, -1.62, MY)
    js.go(1, 33, -1.62, JY)
    mj.go(33, 35, -1.57, MY, interp=None, bob=False)
    js.go(33, 37, -1.50, JY, interp=None, bob=False)
    js.go(37, 40, -1.55, JY, interp=None, bob=False)
    mj.head(8, 14, turn=-30)
    mj.lean(33, 36, fwd=-5)
    mj.head(33, 36, nod=-3)
    mj.head(40, 44, tilt=8, nod=5)
    osc(mh.waist, 'rotation_euler', 0, 1, 18, -R(35), R(4), 4)
    mh.head(19, 25, nod=-5, turn=20)
    mh.lean(19, 25, fwd=25)
    js.head(49, 55, turn=40)
    js.head(52, 58, tilt=8)
    mj.lean(58, 60, fwd=-6)
    mj.head(58, 60, nod=-6)
    mj.head(61, 64, turn=30, tilt=0)
    mj.lean(64, 68, fwd=0)
    js.lean(64, 68, side=-10)
    js.head(64, 70, turn=10, tilt=0)
    xe = -1.57 + 1.6 * (N - 64) / 18.0
    mj.go(64, N, xe, MY)
    js.go(64, N, xe, JY)
    gu.sit(87, 92, 1.0)
    gu.face(90, 94, 90)
    gu.go(94, N, -2.6, 2.4)
    for i, (x0, x1, y) in enumerate(((-7.79, -0.06, 2.4), (8.81, 0.49, 3.8), (-5.47, 1.67, -0.6),
                                     (4.99, -2.74, -1.9), (-10.33, -1.42, 4.7))):
        e = Char('EX', (x0, y, 0), -90 if x1 > x0 else 90, lh=0.72 + 0.02 * i)
        e.go(1, N, x1, y)
    e6 = Char('EX', (-30.0, 2.6, 0), -90, lh=0.78)
    e6.jump_to(74, x=-0.6)
    e6.go(74, 86, 2.2, 2.6)
    e6.go(86, N, 5.0, 2.6)
    snow('snow', -0.5, 3.0, 18, 18, 11, 2600, 0.7, N, seed=7)
    pv.bake()
    a1 = Cam('A1', 1, 85)
    a1.key(1, (0.6, 5.85, 1.45), (-3.4, 5.85, 1.35), interp='LINEAR')
    a1.key(16, (1.43, 5.85, 1.45), (-2.57, 5.85, 1.35))
    dof(a1, 2.8, dist=4.0)
    a2 = Cam('A2', 17, 50)
    a2.key(17, (-1.75, 1.85, 1.0), (-0.35, 1.3, 0.8))
    a2.key(30, (-1.68, 1.82, 0.99), (-0.35, 1.3, 0.8))
    dof(a2, 2.8, dist=1.5)
    a3 = Cam('A3', 31, 85)
    a3.key(31, (2.4, 5.9, 1.45), (-1.57, 5.9, 1.35))
    dof(a3, 2.8, dist=3.97)
    b = Cam('B', 49, 40)
    b.key(49, (-3.0, 9.1, 1.5), (-1.3, 3.5, 0.95))
    b.key(64, (-3.0, 9.1, 1.5), (-1.3, 3.5, 0.95))
    b.key(70, None, rot=(pv.getv(b.o, 'rotation_euler', 0, 64), 0, pv.getv(b.o, 'rotation_euler', 2, 64) + R(8)))
    dof(b, 4.0, dist=3.4)
    cc = Cam('C', 71, 35)
    cc.key(71, (-0.05, 1.3, 0.98), (1.9, 5.8, 1.0))
    cc.key(80, (-0.05, 1.3, 0.98), (1.9, 5.8, 1.0))
    cc.key(86, (-0.05, 1.3, 0.98), (1.9, 5.8, 0.84))
    dof(cc, 5.6, dist=5.0)
    d = Cam('D', 87, 35)
    up = Vector((0.57, 0.82, 0)).normalized()
    ctr = Vector((-0.35, 1.0, 0)) + up * 1.2
    d.key(87, (ctr.x, ctr.y, 8.0), rot=(0, 0, R(-35)), interp='SINE', easing='EASE_IN')
    d.key(N, (ctr.x, ctr.y, 10.5), rot=(0, 0, R(-27)))
    return -0.15


def C10(N):
    pv.world(hexc('#34406E'), 0.8)
    sun('sunset', (0.6, 0.75, -0.2), '#FFA36B', 2.2, 1)
    bx('road', (60, 50, 0.02), (0, 5, -0.01), '#57524D')
    bx('wallL', (5.5, 0.25, 1.8), (-3.25, 0, 0.9), '#9C8B6E')
    bx('wallR', (5.5, 0.25, 1.8), (3.25, 0, 0.9), '#9C8B6E')
    gate = bx('gate', (1.0, 0.08, 1.7), (-0.5, 0, 0), '#3F3128', org=(0.5, 0, 0.85))
    bx('house', (8, 6, 5), (0, 6, 2.5), '#A8977C')
    pv.pyramid('roof', 8.6, 6.6, 2.0, (0, 6, 5), '#5C3D30')
    for x in (-2.2, 2.2):
        for z in (1.5, 3.6):
            bx('hwin', (1.0, 0.02, 0.8), (x, 2.99, z), '#2E2E3A')
    for (x, w, h, d) in ((-10, 6, 4, 6), (10, 6, 5, 6), (-17, 5, 6, 6), (17, 5, 4.5, 6)):
        bx('nb', (w, d, h), (x, 6, h / 2), '#5E5650')
        bx('nbwin', (1.0, 0.02, 0.7), (x + 1.2, 2.99, h * 0.55), '#FFC27A', emit=True)
    bx('glow_lo', (90, 0.02, 4), (0, 40, 2.0), '#D98A5E', emit=True)
    bx('glow_hi', (90, 0.02, 8), (0, 40.2, 8.0), '#55618E', emit=True)
    cyl('lamp', 0.07, 4.2, 8, hexc('#3D3A38'), (3.2, -0.9, 0))
    bx('lamphead', (0.5, 0.25, 0.12), (3.0, -0.9, 4.2), '#3D3A38')
    bx('bulb', (0.2, 0.15, 0.03), (3.0, -0.9, 4.13), '#FFE6B8', emit=True)
    glow_cone('beam', (3.0, -0.9, 0.0), 1.1, 4.1, '#FFD59A', 0.07)
    spot('lampspot', (3.0, -0.9, 4.05), (0, 0, -1), '#FFD59A', 600, 70, 0.6, 0.1)
    for x in (-4, -2, 2, 4):
        cyl('snow', 0.4, 0.25, 8, hexc('#E6E6E6'), (x, -0.4, 0), r2=0)
    mj = Char('MJ17', (0.0, -0.6, 0), 0)
    mv(gate, 'rotation_euler', 2, 1, 6, R(60))
    mj.go(3, 14, 0.0, 0.9)
    mv(gate, 'rotation_euler', 2, 13, N, R(25))
    pv.bake()
    c = Cam('A', 1, 28)
    c.key(1, (0, -13.0, 1.6), (0, 0, 2.7))
    c.key(N, (0, -12.85, 1.6), (0, 0, 2.7))
    return -0.2


def C11(N):
    bg = pv.world(hexc('#7E726C'), 0.9)
    dusk = sun('dusk', (-0.3, -0.75, -0.35), '#FFA878', 3.0, 1.5)
    moon = sun('moon', MOON_TO, '#9DB2DD', 0.0, 1.5)
    fill = point('nightfill', (2.2, 1.2, 2.1), '#9DB2DD', 0.0, 0.8)
    rm = room_1997('#E2A27C')
    bag = bx('bag', (0.36, 0.15, 0.30), (0, 0, 0), '#3A3530')
    coat = bx('coat', (0.45, 0.06, 0.50), (0, 0, 0), '#5E4F46')
    blanket = blanket_obj(0.6)
    mj = Char('MJ17', (2.3, 1.55, 0), 150)
    mj.face(6, 10, 90)
    mj.go(6, 20, 1.25, 1.8)
    mj.lie(20, 28, (-1, 0, 0), (0, 1, 0), (0.5, 1.22, 0.65))
    mv(blanket, 'scale', 1, 26, 32, 1.0)
    mj.head(38, 41, nod=-5)
    mj.lift(42, 45, 0.03)
    mj.lift(45, 48, 0.0)
    mv(blanket, 'scale', 1, 44, N, 1.95)
    Prop(bag).att(1, 1, mj.chest, (0, 0.06, -0.05)).tr(1, 6, arc=0.25).fix(6, N, (2.85, 2.35, 0.53), (0, 0, 10))
    Prop(coat).att(1, 3, mj.chest, (0, 0.0, 0.0)).tr(3, 9, arc=0.3).fix(9, N, (2.85, 2.16, 0.93), (-80, 0, 0))
    # 같은 앵글 디졸브(해 질 녘 → 밤) = 26~36 프레임 조명 전환
    setk(dusk, 'energy', -1, 26, 3.0)
    setk(dusk, 'energy', -1, 36, 0.0)
    setk(moon, 'energy', -1, 26, 0.0)
    setk(moon, 'energy', -1, 36, 5.0)
    setk(fill, 'energy', -1, 26, 0.0)
    setk(fill, 'energy', -1, 36, 40.0)
    pv.key_world(bg, 26, '#7E726C')
    pv.key_world(bg, 36, NIGHT_WORLD)
    keycol(rm['sky'], 26, '#E2A27C')
    keycol(rm['sky'], 36, '#22305A')
    pv.bake()
    c = Cam('A', 1, 24)
    c.key(1, (3.0, -0.3, 1.6), (0.7, 2.3, 0.45))
    dof(c, 5.6, dist=3.0)
    return 0.1


def C12(N):
    night_light()
    rm = room_1997()
    door, strip = rm['door'], rm['strip']
    blanket_obj(1.95)
    mj = Char('MJ17', (0.5, 1.22, 0.65), 0)
    mj.body.rotation_quaternion = lie_q((-1, 0, 0), (0, 1, 0), 0)
    mh = Char('MH46', (3.85, 0.55, 0), 90)
    for sgn in (-1, 1):
        sk = bx('sock', (0.10, 0.26, 0.05), (sgn * 0.08, 0.06, 0.025), '#3A3A3A', parent=mh.body)
        bx('wet', (0.04, 0.04, 0.04), (0, 0.1, 0.03), '#4FC3F7', parent=sk)
    gift = bx('gift', (0.36, 0.26, 0.12), (0, 0, 0), '#17A398')
    bx('lid', (0.37, 0.27, 0.03), (0, 0, 0.075), '#17A398', parent=gift)
    spot('hallspot', (4.6, 0.7, 2.1), (-1.0, 0.0, -0.45), '#FFD9A0', 0.0, 40, 0.5, 0.2)
    hs = bpy.data.lights['hallspot']
    mv(door, 'rotation_euler', 2, 3, 14, R(40))
    mv(strip, 'scale', 0, 3, 14, 1.6)
    mv(strip, 'scale', 1, 3, 14, 0.25)
    setk(hs, 'energy', -1, 3, 0.0)
    setk(hs, 'energy', -1, 14, 220.0)
    mh.go(15, 20, 3.6, 0.55)
    mh.go(25, 28, 3.4, 0.55)
    mh.lean(29, 40, fwd=15)
    mh.head(29, 40, turn=-20, nod=10)
    mj.lift(43, 45, 0.01)
    mj.lift(45, 47, 0.0)
    mh.lean(46, 60, fwd=35)
    mh.lean(60, 64, fwd=0)
    mh.head(60, 64, turn=0, nod=0)
    mh.go(64, 70, 4.0, 0.55)
    mh.jump_to(71, x=9.0)
    mv(door, 'rotation_euler', 2, 64, N, 0.0)
    mv(strip, 'scale', 0, 64, N, 0.0)
    setk(hs, 'energy', -1, 64, 220.0)
    setk(hs, 'energy', -1, N, 0.0)
    Prop(gift).att(1, 48, mh.chest, (0, 0.08, 0)).tr(48, 58).fix(58, N, (3.4, 1.6, 0.06), (0, 0, 90))
    pv.bake()
    a = Cam('A', 1, 35)
    a.key(1, (2.1, 0.6, 0.10), (3.6, 0.6, 0.13))
    a.key(28, (2.15, 0.6, 0.10), (3.6, 0.6, 0.13))
    dof(a, 2.8, dist=1.5)
    b = Cam('B', 29, 28)
    b.key(29, (0.35, 2.95, 1.25), (3.35, 0.55, 0.95))
    b.key(N, (0.4, 2.9, 1.24), (3.35, 0.55, 0.95))
    dof(b, 2.8, dist=3.7)
    return 0.35


def C13(N):
    night_light()
    room_1997()
    blanket = blanket_obj(1.95)
    g, lid = gift_box((3.4, 1.6, 0.06))
    mj = Char('MJ17', (0.5, 1.22, 0.65), 0)
    mj.body.rotation_quaternion = lie_q((-1, 0, 0), (0, 1, 0), 0)
    mvq(mj.body, 4, 15, lie_q((1, 0, 0), (0, 1, 0), 0))
    mv(blanket, 'scale', 1, 16, 25, 1.35)
    mj.head(26, 34, nod=30)
    # 13b: 상자 앞에 무릎 꿇기 (컷 사이에 이동)
    mj.jump_to(41, x=3.0, y=1.55, z=0.0, heading=-90)
    setq(mj.body, 40, getq(mj.body, 40), 'CONSTANT')
    setq(mj.body, 41, pv.Quaternion())
    jump(mj.hip, 'location', 2, 41, 0.45 * mj.lh)
    jump(mj.lower, 'scale', 2, 41, 0.45)
    jump(mj.waist, 'location', 2, 41, 0.45 * mj.lh + pv.GAP)
    jump(mj.waist, 'rotation_euler', 0, 41, -R(30))
    jump(mj.neck, 'rotation_euler', 0, 41, -R(20))
    jump(mj.neck, 'rotation_euler', 2, 41, 0.0)
    mv(lid, 'location', 2, 46, 51, 0.28)
    mv(lid, 'location', 1, 49, 56, -0.45)
    pv.bake()
    c1 = Cam('C1', 1, 35)   # 베개 쪽을 비스듬히 내려다봐 이불을 내리고 고개 돌리는 얼굴이 보이게
    c1.key(1, (1.75, 2.15, 1.55), (0.5, 2.62, 0.62))
    c1.key(40, (1.68, 2.2, 1.5), (0.5, 2.62, 0.62))
    dof(c1, 4.0, dist=1.65)
    c2 = Cam('C2', 41, 50)
    c2.key(41, (3.25, 1.2, 0.8), (3.4, 1.6, 0.08))
    c2.key(N, (3.27, 1.24, 0.78), (3.4, 1.6, 0.08))
    dof(c2, 2.8, dist=0.83)
    return 0.35


def C14(N):
    night_light((0.7, -0.3, -0.6), 3.0)
    room_1997()
    gift_box((3.4, 1.6, 0.06), lid_on=False)
    mj = Char('MJ17', (2.85, 1.5, 0), 90)
    mj.sit_now(0.45)
    mj.pose_now(nod=20)
    wmA = walkman('wmA')[0]
    tear = bx('tear', (0.04, 0.04, 0.04), (0, 0, 0), '#4FC3F7')
    tear.scale = (0, 0, 0)
    mj.lift(4, 6, 0.02)
    mj.head(4, 10, nod=15)
    mj.lift(7, 12, 0.0)
    mj.head(40, 43, nod=20)
    for i in range(3):
        mv(tear, 'scale', i, 30, 36, 1.0)
    mv(tear, 'scale', 2, 58, 60, 0.3)
    wl = (0, mj.ud / 2 + 0.14, mj.uh - 0.07)

    def tremble(f):
        if 61 <= f <= 72:
            return Matrix.Rotation(R(1) * (1 if (f // 3) % 2 else -1), 4, 'Z')
        return Matrix.Identity(4)

    PA = Prop(wmA).att(1, N, mj.waist, wl, fn=tremble)
    eye = (-0.05, mj.hd / 2 + 0.012, mj.hh / 2 + 0.03)
    Prop(tear).att(1, 43, mj.headobj, eye).tr(43, 48, ease='lin') \
        .att(48, 49, mj.headobj, (eye[0], eye[1] + 0.01, 0.0)).tr(49, 58, ease='in') \
        .att(58, N, mj.waist, (wl[0], wl[1], wl[2] + 0.065))
    pv.bake()
    WA = PA.M[72].to_translation()
    fr = front(90)
    hc = Vector((2.85, 1.5, 0.45 * mj.lh + pv.GAP + mj.uh + pv.GAP + mj.hh / 2))
    eyeW = hc + Vector((0, -0.05, 0.02))
    c = Cam('A', 1, 50)
    c.key(1, hc + fr * 1.0 + Vector((0, 0, -0.07)), hc)
    c.key(10, hc + fr * 1.0 + Vector((0, 0, -0.07)), hc)
    c.key(36, eyeW + fr * 0.5 + Vector((0, 0, -0.02)), eyeW)
    c.key(43, eyeW + fr * 0.5 + Vector((0, 0, -0.02)), eyeW)
    end = WA + fr * 0.32 + Vector((0, 0, 0.02))
    c.key(60, end, WA)
    c.key(N, end, WA)
    dof(c, 2.0)
    focus(c, 1, 0.9)
    focus(c, 10, 0.9)
    focus(c, 36, 0.45)
    focus(c, 43, 0.45)
    focus(c, 60, 0.32)
    return 0.35


def C15(N):
    light_2026()
    living_2026()
    th = hdg(-2.1, -1.3)
    m46 = Char('MJ46', (1.3, 2.9, 0), th)
    wmB, reels, play, stop = walkman('wmB')
    face_mh = hdg(0.51, -0.86)
    mh = Char('MH75', (-0.6, 1.2, 0), face_mh)
    bigbox = bx('bigbox', (0.60, 0.45, 0.45), (0, 0, 0), '#B5B5B5')
    bpos = Vector((-0.6, 1.2, 0.225)) + front(face_mh) * 0.42
    sy = Char('SY', (-1.4, 1.55, 0), hdg(0.8, -0.35))
    gbox = bx('gbox', (0.36, 0.26, 0.12), (1.9, 3.62, 1.06), '#17A398')
    bx('glid', (0.37, 0.27, 0.03), (2.3, 3.8, 1.015), '#17A398')
    mv(play, 'location', 2, 15, 17, play.location.z - 0.01)
    mv(stop, 'location', 2, 15, 17, stop.location.z - 0.01)
    spin(reels, 1, 1, f_stop=18)
    mh.lean(32, 48, fwd=33)
    sy.go(42, 50, -1.15, 1.45)
    sy.face(42, 50, hdg(0.55, -0.25))
    m46.head(66, 68, nod=-10)
    m46.lean(69, 73, fwd=10)
    m46.face(72, 78, th - 60)
    th_cab = hdg(0.35, 1.0)
    m46.jump_to(79, x=1.55, y=3.15, heading=th_cab)
    m46.lean(83, 94, fwd=18)
    m46.go(95, 100, 0.9, 2.4)
    mv(gbox, 'location', 1, 83, 94, 3.80, interp='QUAD', easing='EASE_OUT')

    def wobble(f):
        if f < 40:
            return Matrix.Identity(4)
        upz = min(1.0, (f - 40) / 12.0) * 0.05
        return Matrix.Translation((0, 0, upz)) @ Matrix.Rotation(R(3) * (1 if (f // 3) % 2 else -1), 4, 'Y')

    Prop(bigbox).fix(1, N, tuple(bpos), (0, 0, face_mh), fn=wobble)
    PB = Prop(wmB).att(1, 79, m46.waist, (0, m46.ud / 2 + 0.14, m46.uh - 0.07)).tr(79, 84, arc=0.06) \
        .att(84, N, gbox, (0, 0, 0.08), (90, 0, 0))
    pv.bake()
    WB = PB.M[5].to_translation()
    frB = front(th)
    b1 = Cam('B1', 1, 50)
    b1.key(1, WB + frB * 0.32 + Vector((0, 0, 0.02)), WB)
    dof(b1, 2.0, obj=wmB)
    rgt = Vector((frB.y, -frB.x, 0))
    sh = Vector((1.3, 2.9, 1.3)) - rgt * 0.2
    look2 = Vector((-0.8, 1.3, 0.8))
    p2 = sh - frB * 0.6 - rgt * 0.3 + Vector((0, 0, 0.25))
    b2 = Cam('B2', 29, 35)
    b2.key(29, p2, look2)
    b2.key(78, p2 + (look2 - p2).normalized() * 0.2, look2)
    dof(b2, 4.0, dist=(look2 - p2).length)
    b3 = Cam('B3', 79, 40)
    b3.key(79, (2.35, 2.8, 1.3), (1.9, 3.68, 1.1))
    b3.key(88, (2.35, 2.8, 1.3), (1.9, 3.68, 1.1))
    b3.key(N, (2.31, 2.87, 1.29), (1.9, 3.68, 1.1))
    dof(b3, 2.8, dist=0.98)
    return 0.0


# =================================================================== 편집 결정 목록
# (ID, 함수, 본편 길이F, 앞 핸들F, 뒤 핸들F, 콘티 메모)
SHOTS = [
    ('C01', C01, 72, 0, 0, '현재·거실 풀샷 — 송이가 워크맨을 내민다'),
    ('C02', C02, 54, 0, 6, '워크맨 클로즈업 → 줌인, 재생'),
    ('C03', C03, 144, 6, 0, '1997 식탁 측면 투샷 롱테이크'),
    ('C04', C04, 54, 0, 0, '현관 발·신발 로우앵글'),
    ('C05', C05, 54, 0, 4, '현관문 정면 → 바깥 빛'),
    ('C06', C06, 54, 4, 0, '교실 패닝 → 클로즈 투샷'),
    ('C07', C07, 54, 0, 0, '시내 트래킹, 전경 문호'),
    ('C08', C08, 90, 0, 0, '구두 → 틸트업 → 미디엄'),
    ('C09', C09, 108, 0, 0, '교차 클로즈업 → 문호 시점 → 항공'),
    ('C10', C10, 18, 0, 0, '해 질 녘 집 외경'),
    ('C11', C11, 54, 0, 0, '방 고정 풀샷 (해 질 녘 → 밤)'),
    ('C12', C12, 72, 0, 0, '문틈 발 인서트 → 문 쪽'),
    ('C13', C13, 72, 0, 0, '침대 미디엄 → 상자 인서트'),
    ('C14', C14, 72, 0, 4, '얼굴 → 눈 → 눈물 → 워크맨'),
    ('C15', C15, 108, 4, 0, '현재 귀환 → 아빠·송이 → 장식장'),
]
TRANS = [('C02', 'C03', 12), ('C05', 'C06', 8), ('C14', 'C15', 8)]
FADE_IN, FADE_OUT = 12, 18
GRADE = [  # (시작F, 끝F, 채도, lift, gamma, gain)
    (1, 126, 0.92, (1.0, 1.0, 1.01), (1.0, 1.0, 1.0), (1.02, 1.0, 0.98)),
    (127, 702, 0.72, (0.97, 1.0, 1.04), (1.02, 1.0, 0.97), (1.06, 1.0, 0.9)),
    (703, 972, 0.8, (0.95, 0.98, 1.06), (1.0, 1.0, 1.02), (1.0, 1.0, 1.04)),
    (973, 1080, 0.92, (1.0, 1.0, 1.01), (1.0, 1.0, 1.0), (1.02, 1.0, 0.98)),
]


def shot_len(s):
    return s[2] + s[3] + s[4]


def setup_film(exposure, test=False):
    sc = pv.SC
    r = sc.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y = 1280, 720
    r.resolution_percentage = 37 if test else 100
    r.fps, r.fps_base = FPS, 1.0
    r.use_motion_blur = not test
    r.motion_blur_shutter = 0.5
    e = sc.eevee
    e.taa_render_samples = 4 if test else 8
    e.use_shadows = True
    e.shadow_ray_count = 1
    e.shadow_step_count = 3
    e.use_raytracing = False
    e.use_fast_gi = False
    e.motion_blur_steps = 1
    vs = sc.view_settings
    vs.view_transform = 'AgX'
    try:
        vs.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    vs.exposure = exposure
    r.image_settings.media_type = 'IMAGE'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 15


def build(shot):
    sid, fn, L, hin, hout, _ = shot
    N = L + hin + hout
    pv.reset()
    pv.NF = N
    exposure = fn(N)
    sc = pv.SC
    sc.frame_start, sc.frame_end = 1, N
    return N, exposure


def cam_ranges(N):
    sc = pv.SC
    ms = sorted(((m.frame, m.camera) for m in sc.timeline_markers), key=lambda t: t[0])
    out = []
    for i, (f, cam) in enumerate(ms):
        f1 = ms[i + 1][0] - 1 if i + 1 < len(ms) else N
        out.append((f, f1, cam))
    return out


def render_shots(ids, root):
    for shot in SHOTS:
        if shot[0] not in ids:
            continue
        t0 = time.time()
        N, ex = build(shot)
        setup_film(ex)
        sc = pv.SC
        ranges = cam_ranges(N)
        sc.timeline_markers.clear()   # 카메라 구간별로 따로 렌더 → 컷 경계에서 모션블러 번짐 방지
        d = os.path.join(root, shot[0])
        os.makedirs(d, exist_ok=True)
        for p in glob.glob(os.path.join(d, '*.png')):
            os.remove(p)
        for (f0, f1, cam) in ranges:
            sc.camera = cam
            sc.frame_start, sc.frame_end = f0, f1
            sc.render.filepath = os.path.join(d, 'f_')
            bpy.ops.render.render(animation=True)
        print('FILM %s %d frames %.1fs' % (shot[0], N, time.time() - t0), flush=True)


def test_shots(ids, outdir):
    for shot in SHOTS:
        if shot[0] not in ids:
            continue
        N, ex = build(shot)
        setup_film(ex, test=True)
        sc = pv.SC
        frames = sorted(set([1, max(1, N // 4), N // 2, (3 * N) // 4, N] + [r[0] for r in cam_ranges(N)]))
        paths = []
        for f in frames:
            sc.frame_set(f)
            p = os.path.join(outdir, '_t_%s_%03d.png' % (shot[0], f))
            sc.render.filepath = p
            bpy.ops.render.render(write_still=True)
            paths.append(p)
        _sheet(paths, os.path.join(outdir, 'test_%s.png' % shot[0]), cols=4)
        print('TEST', shot[0], frames, flush=True)


def _sheet(paths, out, cols=4):
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        imgs.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
        os.remove(p)
    h, w = imgs[0].shape[:2]
    rows = (len(imgs) + cols - 1) // cols
    pad = 3
    sheet = np.ones(((h + pad) * rows, (w + pad) * cols, 4), np.float32)
    for i, a in enumerate(imgs):
        rr, cc = i // cols, i % cols
        y0 = (rows - 1 - rr) * (h + pad)
        sheet[y0:y0 + h, cc * (w + pad):cc * (w + pad) + w] = a
    img = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0])
    img.pixels.foreach_set(sheet.ravel())
    img.filepath_raw = out
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def make_vignette(path):
    w, h = 1280, 720
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (x - w / 2) / (w / 2)
    ny = (y - h / 2) / (h / 2)
    r = np.sqrt(nx * nx * 0.9 + ny * ny * 1.1)
    t = np.clip((r - 0.55) / (1.25 - 0.55), 0, 1)
    v = 1.0 - 0.42 * (t * t * (3 - 2 * t))
    img = np.stack([v, v, v, np.ones_like(v)], axis=-1)
    im = bpy.data.images.new('vignette', w, h)
    im.pixels.foreach_set(img.ravel())
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()


def assemble(root, out):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.fps, r.fps_base = FPS, 1.0
    sc.frame_start, sc.frame_end = 1, TOTAL
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    r.use_sequencer = True
    r.image_settings.media_type = 'VIDEO'
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'
    r.ffmpeg.ffmpeg_preset = 'GOOD'
    r.ffmpeg.gopsize = 18
    se = sc.sequence_editor_create()
    st = se.strips
    black = st.new_effect(name='black', type='COLOR', channel=1, frame_start=1, length=TOTAL)
    black.color = (0, 0, 0)
    pos = 1
    strips = {}
    for i, shot in enumerate(SHOTS):
        sid, _, L, hin, hout, _ = shot
        files = sorted(glob.glob(os.path.join(root, sid, '*.png')))
        if len(files) != L + hin + hout:
            raise RuntimeError('%s: %d frames (expected %d)' % (sid, len(files), L + hin + hout))
        s = st.new_image(name=sid, filepath=files[0], channel=2 + (i % 2), frame_start=pos - hin)
        for f in files[1:]:
            s.elements.append(os.path.basename(f))
        strips[sid] = s
        pos += L
    if pos - 1 != TOTAL:
        raise RuntimeError('total %d frames' % (pos - 1))
    for a, b, T in TRANS:
        B = strips[b]
        st.new_effect(name='x_' + b, type='CROSS', channel=4, frame_start=B.frame_final_start, length=T,
                      input1=strips[a], input2=B)
    for j, (f0, f1, sat, lift, gamma, gain) in enumerate(GRADE):
        adj = st.new_effect(name='grade%d' % j, type='ADJUSTMENT', channel=5, frame_start=f0, length=f1 - f0 + 1)
        adj.color_saturation = sat
        cb = adj.modifiers.new(name='cb', type='COLOR_BALANCE').color_balance
        cb.lift, cb.gamma, cb.gain = lift, gamma, gain
    vpath = os.path.join(root, 'vignette.png')
    make_vignette(vpath)
    vg = st.new_image(name='vignette', filepath=vpath, channel=6, frame_start=1)
    vg.frame_final_duration = TOTAL
    vg.blend_type = 'MULTIPLY'
    first, last = strips[SHOTS[0][0]], strips[SHOTS[-1][0]]
    first.blend_alpha = 0.0
    first.keyframe_insert('blend_alpha', frame=1)
    first.blend_alpha = 1.0
    first.keyframe_insert('blend_alpha', frame=FADE_IN)
    last.blend_alpha = 1.0
    last.keyframe_insert('blend_alpha', frame=TOTAL - FADE_OUT)
    last.blend_alpha = 0.0
    last.keyframe_insert('blend_alpha', frame=TOTAL)
    r.filepath = out
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print('FILM assembled %.1fs' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    P = os.path.abspath  # 상대 경로(.\폴더)도 받도록 — Blender는 상대 경로를 다른 기준으로 해석한다
    if argv[0] == 'render':
        render_shots(set(argv[1].split(',')), P(argv[2]))
    elif argv[0] == 'test':
        test_shots(set(argv[1].split(',')), P(argv[2]))
    elif argv[0] == 'assemble':
        assemble(P(argv[1]), P(argv[2]))
