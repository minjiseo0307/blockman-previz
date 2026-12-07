# -*- coding: utf-8 -*-
"""60초 가족드라마 — 블록맨 프리비즈 생성기 (Blender 5.2 / EEVEE)

docs/scene-prompts.ko.md 의 장면 1~9를 그대로 블로킹한다.
사용법:
  blender -b --factory-startup -P previz_blender.py -- 1,2,3          # 장면 1·2·3 MP4 렌더
  blender -b --factory-startup -P previz_blender.py -- 1,2,3 test     # 저해상도 콘택트 시트만
출력: 이 스크립트와 같은 폴더의 장면N.mp4 (1280x720, 18fps, 180프레임, H.264)
"""
import bpy, math, os, sys, time
import numpy as np
from mathutils import Vector, Matrix, Euler, Quaternion
from bpy_extras import anim_utils

HERE = os.path.dirname(os.path.abspath(__file__))
NF, FPS, GAP = 180, 18, 0.02
R = math.radians
SC = None
MAT = {}
PROPS = []
NAMECOUNT = [0]

# 조명 보정값 (Standard 뷰 기준)
AMB = 0.55        # 환경광 세기
SUN_DAY = 1.6     # 낮 방향광
SUN_IN = 1.1      # 실내 약한 방향광
MOON = 3.0        # 달빛 (어두워도 블록이 읽히도록 밝게)
NIGHT_SKY = '#4A5578'


# ------------------------------------------------------------------ 색
def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h):
    h = h.lstrip('#')
    return (lin(int(h[0:2], 16) / 255.0), lin(int(h[2:4], 16) / 255.0), lin(int(h[4:6], 16) / 255.0), 1.0)


def uname(base):
    NAMECOUNT[0] += 1
    return '%s_%d' % (base, NAMECOUNT[0])


# ------------------------------------------------------------------ 씬 초기화
def make_mat(name, emit):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    nt.nodes.clear()
    oi = nt.nodes.new('ShaderNodeObjectInfo')
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if emit:
        sh = nt.nodes.new('ShaderNodeEmission')
        sh.inputs['Strength'].default_value = 1.0
        nt.links.new(oi.outputs['Color'], sh.inputs['Color'])
        nt.links.new(sh.outputs['Emission'], out.inputs['Surface'])
    else:
        sh = nt.nodes.new('ShaderNodeBsdfDiffuse')
        nt.links.new(oi.outputs['Color'], sh.inputs['Color'])
        nt.links.new(sh.outputs['BSDF'], out.inputs['Surface'])
    return m


def reset():
    global SC
    SC = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras, bpy.data.materials,
                 bpy.data.actions, bpy.data.worlds):
        for b in list(coll):
            coll.remove(b)
    SC.timeline_markers.clear()
    SC.camera = None
    # 이전 컷의 시간 리매핑이 남아 있으면 소품 굽기가 틀어진다
    SC.render.frame_map_old, SC.render.frame_map_new = 100, 100
    SC.frame_start, SC.frame_end = 1, NF
    SC.frame_set(1)
    PROPS.clear()
    MAT['solid'] = make_mat('SOLID', False)
    MAT['emit'] = make_mat('EMIT', True)


def link(ob):
    SC.collection.objects.link(ob)
    return ob


# ------------------------------------------------------------------ 도형
CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mk(name, verts, faces, col, loc=(0, 0, 0), parent=None, emit=False, shadow=True, rot=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = link(bpy.data.objects.new(uname(name), me))
    me.materials.append(MAT['emit' if emit else 'solid'])
    ob.color = col
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    if rot:
        ob.rotation_euler = [R(a) for a in rot]
    if (not shadow) or emit:
        ob.visible_shadow = False
    return ob


def box(name, size, loc=(0, 0, 0), col=(0.6, 0.6, 0.6, 1), org=(0, 0, 0), **kw):
    sx, sy, sz = size
    ox, oy, oz = org
    v = [(ox + x * sx / 2, oy + y * sy / 2, oz + z * sz / 2) for (x, y, z) in
         ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    return mk(name, v, CUBE_F, col, loc, **kw)


def bx(name, size, loc, hx, **kw):
    return box(name, size, loc, hexc(hx), **kw)


def cyl(name, r, h, seg, col, loc=(0, 0, 0), r2=None, **kw):
    r2 = r if r2 is None else r2
    v, f = [], []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        v.append((r * math.cos(a), r * math.sin(a), 0))
    if r2 > 0:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v.append((r2 * math.cos(a), r2 * math.sin(a), h))
        for i in range(seg):
            j = (i + 1) % seg
            f.append((i, j, seg + j, seg + i))
        f.append(tuple(range(seg - 1, -1, -1)))
        f.append(tuple(range(seg, 2 * seg)))
    else:
        v.append((0, 0, h))
        for i in range(seg):
            j = (i + 1) % seg
            f.append((i, j, seg))
        f.append(tuple(range(seg - 1, -1, -1)))
    return mk(name, v, f, col, loc, **kw)


def pyramid(name, sx, sy, h, loc, hx):
    v = [(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0), (0, 0, h)]
    f = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (3, 2, 1, 0)]
    return mk(name, v, f, hexc(hx), loc)


def emp(name, loc=(0, 0, 0), parent=None):
    ob = link(bpy.data.objects.new(uname(name), None))
    ob.empty_display_size = 0.1
    if parent is not None:
        ob.parent = parent
    ob.location = loc
    return ob


# ------------------------------------------------------------------ 키프레임
def fc_of(owner, path, idx):
    ad = owner.animation_data
    if ad is None or ad.action is None:
        return None
    cb = anim_utils.animdata_get_channelbag_for_assigned_slot(ad)
    if cb is None:
        return None
    return cb.fcurves.find(path, index=idx)


def getv(owner, path, idx, f):
    fc = fc_of(owner, path, max(idx, 0))
    if fc is not None and len(fc.keyframe_points):
        return fc.evaluate(f)
    v = getattr(owner, path)
    return v[idx] if idx >= 0 else v


def setk(owner, path, idx, f, val, interp=None, easing=None):
    if idx >= 0:
        getattr(owner, path)[idx] = val
    else:
        setattr(owner, path, val)
    owner.keyframe_insert(path, index=idx, frame=f)
    if interp:
        fc = fc_of(owner, path, max(idx, 0))
        for kp in fc.keyframe_points:
            if abs(kp.co.x - f) < 0.01:
                kp.interpolation = interp
                if easing:
                    kp.easing = easing


def mv(owner, path, idx, f0, f1, v1, interp=None, easing=None):
    v0 = getv(owner, path, idx, f0)
    setk(owner, path, idx, f0, v0, interp, easing)
    setk(owner, path, idx, f1, v1)


def jump(owner, path, idx, f, v):
    setk(owner, path, idx, f - 1, getv(owner, path, idx, f - 1), 'CONSTANT')
    setk(owner, path, idx, f, v)


def keycol(ob, f, hx, interp=None):
    c = hexc(hx)
    for i in range(4):
        setk(ob, 'color', i, f, c[i], interp)


def getq(owner, f):
    return Quaternion([getv(owner, 'rotation_quaternion', i, f) for i in range(4)])


def setq(owner, f, q, interp=None):
    for i in range(4):
        setk(owner, 'rotation_quaternion', i, f, q[i], interp)


def mvq(owner, f0, f1, q1):
    q0 = getq(owner, f0)
    q1 = Quaternion(q1)
    if q0.dot(q1) < 0:
        q1.negate()
    setq(owner, f0, q0)
    setq(owner, f1, q1)


def osc(owner, path, idx, f0, f1, base, amp, period, phase=0.0):
    for f in range(f0, f1 + 1):
        setk(owner, path, idx, f, base + amp * math.sin(2 * math.pi * ((f - f0) / period + phase)))


def hdg(dx, dy):
    """+Y가 정면인 인물이 (dx,dy) 방향을 보게 하는 Z회전(도)."""
    return math.degrees(math.atan2(-dx, dy))


def front(deg):
    return Vector((-math.sin(R(deg)), math.cos(R(deg)), 0.0))


def lie_q(fr, headdir, heading_deg):
    Y = Vector(fr).normalized()
    Z = Vector(headdir).normalized()
    X = Y.cross(Z)
    Mw = Matrix((X, Y, Z)).transposed()
    Rh = Matrix.Rotation(R(heading_deg), 3, 'Z')
    return (Rh.inverted() @ Mw).to_quaternion()


# ------------------------------------------------------------------ 인물 (직육면체 3개)
SPEC = {
    'MJ17': dict(d=((0.30, 0.20, 0.75), (0.40, 0.22, 0.58), (0.20, 0.20, 0.23)), c=('#FFB872', '#FF8A1F', '#B85A00')),
    'MJ46': dict(d=((0.32, 0.22, 0.75), (0.44, 0.26, 0.58), (0.21, 0.21, 0.23)), c=('#D9905A', '#B8632A', '#7A3C12')),
    'SY':   dict(d=((0.30, 0.20, 0.78), (0.40, 0.22, 0.59), (0.20, 0.20, 0.23)), c=('#FFA3CB', '#F0559A', '#A82A64')),
    'MH46': dict(d=((0.34, 0.24, 0.82), (0.48, 0.26, 0.62), (0.22, 0.22, 0.24)), c=('#8EB6EE', '#2F6FD0', '#1A3F80')),
    'MH75': dict(d=((0.32, 0.22, 0.78), (0.42, 0.24, 0.56), (0.22, 0.22, 0.24)), c=('#BCCADB', '#7F94B0', '#4E5F78'), stoop=12.0),
    'JS':   dict(d=((0.30, 0.20, 0.74), (0.40, 0.22, 0.57), (0.20, 0.20, 0.23)), c=('#C8EC8C', '#8CC63F', '#4F7A1A')),
    'GU':   dict(d=((0.36, 0.26, 0.84), (0.52, 0.28, 0.64), (0.22, 0.22, 0.24)), c=('#C9A8EA', '#7A4DB8', '#472875')),
    'EX':   dict(d=((0.30, 0.21, 0.76), (0.42, 0.23, 0.60), (0.20, 0.20, 0.23)), c=('#C4C4C4', '#8F8F8F', '#5C5C5C')),
}


class Char:
    def __init__(s, key, pos, heading=0.0, lh=None):
        sp = SPEC[key]
        (lw, ld, l_h), (uw, ud, uh), (hw, hd, hh) = sp['d']
        if lh:
            l_h = lh
        c = [hexc(x) for x in sp['c']]
        n = key
        s.root = emp(n, pos)
        s.root.rotation_euler = (0, 0, R(heading))
        s.body = emp(n + '_body', (0, 0, 0), s.root)
        s.body.rotation_mode = 'QUATERNION'
        s.hip = emp(n + '_hip', (0, 0, l_h), s.body)
        s.lower = box(n + '_L', (lw, ld, l_h), (0, 0, 0), c[2], org=(0, 0, -l_h / 2), parent=s.hip)
        s.waist = emp(n + '_waist', (0, 0, l_h + GAP), s.body)
        s.upper = box(n + '_U', (uw, ud, uh), (0, 0, 0), c[1], org=(0, 0, uh / 2), parent=s.waist)
        s.neck = emp(n + '_neck', (0, 0, uh + GAP), s.waist)
        s.headobj = box(n + '_H', (hw, hd, hh), (0, 0, 0), c[0], org=(0, 0, hh / 2), parent=s.neck)
        s.chest = emp(n + '_chest', (0, ud / 2 + 0.05, uh * 0.55), s.waist)
        s.lh, s.uh, s.hh, s.ud, s.uw, s.hd, s.hw, s.lw = l_h, uh, hh, ud, uw, hd, hw, lw
        s.stoop = sp.get('stoop', 0.0)
        s.waist.rotation_euler.x = -R(s.stoop)

    # --- 즉시 포즈(키 없음, 첫 키보다 먼저 호출)
    def pose_now(s, fwd=None, side=None, twist=None, nod=None, turn=None, tilt=None):
        if fwd is not None:
            s.waist.rotation_euler.x = -R(fwd + s.stoop)
        if side is not None:
            s.waist.rotation_euler.y = R(side)
        if twist is not None:
            s.waist.rotation_euler.z = R(twist)
        if nod is not None:
            s.neck.rotation_euler.x = -R(nod)
        if tilt is not None:
            s.neck.rotation_euler.y = R(tilt)
        if turn is not None:
            s.neck.rotation_euler.z = R(turn)

    def sit_now(s, k):
        s.hip.location.z = k * s.lh
        s.lower.scale.z = k
        s.waist.location.z = k * s.lh + GAP

    # --- 키 동작
    def go(s, f0, f1, x, y, z=None, interp='LINEAR', easing=None, bob=True):
        mv(s.root, 'location', 0, f0, f1, x, interp, easing)
        mv(s.root, 'location', 1, f0, f1, y, interp, easing)
        if z is not None:
            mv(s.root, 'location', 2, f0, f1, z, interp, easing)
        if bob:
            s.bob(f0, f1)

    def bob(s, f0, f1, amp=0.02, sway=2.0):
        for f in range(f0, f1 + 1):
            t = (f - f0) / 9.0
            last = (f == f1)
            z = 0.0 if last else amp * abs(math.sin(math.pi * t))
            a = 0.0 if last else R(sway) * math.sin(math.pi * t)
            setk(s.body, 'location', 2, f, z)
            setq(s.body, f, Quaternion((0, 1, 0), a))

    def face(s, f0, f1, deg, interp=None):
        mv(s.root, 'rotation_euler', 2, f0, f1, R(deg), interp)

    def lean(s, f0, f1, fwd=None, side=None, twist=None, interp=None):
        if fwd is not None:
            mv(s.waist, 'rotation_euler', 0, f0, f1, -R(fwd + s.stoop), interp)
        if side is not None:
            mv(s.waist, 'rotation_euler', 1, f0, f1, R(side), interp)
        if twist is not None:
            mv(s.waist, 'rotation_euler', 2, f0, f1, R(twist), interp)

    def head(s, f0, f1, turn=None, nod=None, tilt=None, interp=None):
        if nod is not None:
            mv(s.neck, 'rotation_euler', 0, f0, f1, -R(nod), interp)
        if tilt is not None:
            mv(s.neck, 'rotation_euler', 1, f0, f1, R(tilt), interp)
        if turn is not None:
            mv(s.neck, 'rotation_euler', 2, f0, f1, R(turn), interp)

    def sit(s, f0, f1, k):
        mv(s.hip, 'location', 2, f0, f1, k * s.lh)
        mv(s.lower, 'scale', 2, f0, f1, k)
        mv(s.waist, 'location', 2, f0, f1, k * s.lh + GAP)

    def kick(s, f0, f1, deg):
        mv(s.hip, 'rotation_euler', 0, f0, f1, R(deg))

    def lift(s, f0, f1, dz):
        mv(s.body, 'location', 2, f0, f1, dz)

    def jump_to(s, f, x=None, y=None, z=None, heading=None):
        for i, v in enumerate((x, y, z)):
            if v is not None:
                jump(s.root, 'location', i, f, v)
        if heading is not None:
            jump(s.root, 'rotation_euler', 2, f, R(heading))

    def lie(s, f0, f1, fr, headdir, loc):
        h = math.degrees(getv(s.root, 'rotation_euler', 2, f1))
        mvq(s.body, f0, f1, lie_q(fr, headdir, h))
        for i in range(3):
            mv(s.root, 'location', i, f0, f1, loc[i])


def earphones(ch, skip_right=False):
    out = []
    for sgn in (-1, 1):
        if skip_right and sgn == 1:
            continue
        out.append(bx('ear', (0.03, 0.03, 0.03), (sgn * (ch.hw / 2 + 0.015), 0, ch.hh * 0.5), '#F5F5F5',
                      parent=ch.headobj))
    return out


def eat(ch, f0, f1, period, amp=10.0):
    for f in range(f0, f1 + 1):
        fwd = amp * 0.5 * (1 - math.cos(2 * math.pi * (f - f0) / period))
        setk(ch.waist, 'rotation_euler', 0, f, -R(fwd + ch.stoop))


# ------------------------------------------------------------------ 소품
def walkman(n, simple=False, parent=None, loc=(0, 0, 0), rot=None):
    body = bx(n, (0.16, 0.04, 0.11), loc, '#FFD400', parent=parent, rot=rot)
    if simple:
        return body, [], None, None
    dark = '#3A3A3A'
    reels = []
    for x in (-0.04, 0.04):
        r = cyl(n + '_reel', 0.0175, 0.01, 6, hexc(dark), (x, 0.02, 0.012), parent=body)
        r.rotation_mode = 'ZYX'
        r.rotation_euler = (R(-90), 0, 0)
        reels.append(r)
    play = bx(n + '_play', (0.025, 0.025, 0.025), (-0.035, 0, 0.063), dark, parent=body)
    stop = bx(n + '_stop', (0.025, 0.025, 0.025), (0.0, 0, 0.063), dark, parent=body)
    return body, reels, play, stop


def spin(reels, f0, f1, f_stop=None, rps=1.0):
    w_max = rps * 2 * math.pi / FPS
    ang = 0.0
    for f in range(1, NF + 1):
        if f_stop is not None and f >= f_stop:
            w = 0.0
        elif f < f0:
            w = 0.0
        elif f < f1:
            u = (f - f0) / float(f1 - f0)
            w = w_max * u * u
        else:
            w = w_max
        ang += w
        for r in reels:
            setk(r, 'rotation_euler', 2, f, ang)


def mat4(loc, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(loc)) @ Euler([R(a) for a in rot]).to_matrix().to_4x4()


class Prop:
    """프레임별 위치를 굽는 소품(손 대신 상체 앞에 붙어 다님)."""

    def __init__(s, ob):
        s.o = ob
        ob.rotation_mode = 'QUATERNION'
        s.segs = []
        s.M = {}
        PROPS.append(s)

    def fix(s, f0, f1, loc, rot=(0, 0, 0), fn=None):
        s.segs.append(dict(k='fix', f0=f0, f1=f1, M=mat4(loc, rot), fn=fn))
        return s

    def att(s, f0, f1, tgt, loc=(0, 0, 0), rot=(0, 0, 0), fn=None):
        s.segs.append(dict(k='att', f0=f0, f1=f1, t=tgt, M=mat4(loc, rot), fn=fn))
        return s

    def tr(s, f0, f1, arc=0.0, ease='smooth'):
        s.segs.append(dict(k='tr', f0=f0, f1=f1, arc=arc, ease=ease))
        return s


def _seg_pose(sg, f, T):
    M = sg['M'] if sg['k'] == 'fix' else T[sg['t'].name][f] @ sg['M']
    if sg.get('fn'):
        M = M @ sg['fn'](f)
    return M


def _ease(u, kind):
    if kind == 'in':
        return u * u
    if kind == 'out':
        return 1 - (1 - u) * (1 - u)
    if kind == 'lin':
        return u
    return u * u * (3 - 2 * u)


def _pose(segs, f, T):
    idx = None
    for i, sg in enumerate(segs):
        if sg['f0'] <= f <= sg['f1']:
            idx = i
            break
    if idx is None:
        sg = segs[0] if f < segs[0]['f0'] else segs[-1]
        idx = segs.index(sg)
        f = sg['f0'] if f < sg['f0'] else sg['f1']
    sg = segs[idx]
    if sg['k'] != 'tr':
        return _seg_pose(sg, f, T)
    A = _seg_pose(segs[idx - 1], sg['f0'], T)
    B = _seg_pose(segs[idx + 1], sg['f1'], T)
    u = (f - sg['f0']) / float(max(1, sg['f1'] - sg['f0']))
    e = _ease(u, sg['ease'])
    la, qa, _ = A.decompose()
    lb, qb, _ = B.decompose()
    loc = la.lerp(lb, e) + Vector((0, 0, sg['arc'] * 4 * u * (1 - u)))
    q = qa.slerp(qb, e)
    return Matrix.Translation(loc) @ q.to_matrix().to_4x4()


def bake():
    tg = {}
    for p in PROPS:
        for sg in p.segs:
            if sg['k'] == 'att':
                tg[sg['t'].name] = sg['t']
    T = {n: {} for n in tg}
    for f in range(1, NF + 1):
        SC.frame_set(f)
        for n, o in tg.items():
            T[n][f] = o.matrix_world.copy()
    for p in PROPS:
        prev = None
        for f in range(1, NF + 1):
            M = _pose(p.segs, f, T)
            p.M[f] = M
            loc, q, _ = M.decompose()
            if prev is not None and prev.dot(q) < 0:
                q.negate()
            prev = q
            p.o.location = loc
            p.o.rotation_quaternion = q
            p.o.keyframe_insert('location', frame=f)
            p.o.keyframe_insert('rotation_quaternion', frame=f)
    SC.frame_set(1)


# ------------------------------------------------------------------ 카메라·조명·월드
class Cam:
    def __init__(s, name, f0, lens=35.0):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.sensor_width = 36.0
        cd.sensor_fit = 'HORIZONTAL'
        cd.clip_start = 0.02
        cd.clip_end = 400.0
        s.o = link(bpy.data.objects.new(name, cd))
        s.d = cd
        s.last_yaw = None
        m = SC.timeline_markers.new(name, frame=f0)
        m.camera = s.o
        if SC.camera is None:
            SC.camera = s.o

    def key(s, f, loc=None, look=None, rot=None, lens=None, interp=None, easing=None):
        if loc is not None:
            loc = Vector(loc)
            for i in range(3):
                setk(s.o, 'location', i, f, loc[i], interp, easing)
        else:
            loc = Vector([getv(s.o, 'location', i, f) for i in range(3)])
        if look is not None:
            d = Vector(look) - loc
            yaw = math.atan2(-d.x, d.y)
            pitch = math.atan2(-d.z, math.hypot(d.x, d.y))
            if s.last_yaw is not None:
                while yaw - s.last_yaw > math.pi:
                    yaw -= 2 * math.pi
                while yaw - s.last_yaw < -math.pi:
                    yaw += 2 * math.pi
            s.last_yaw = yaw
            rot = (math.pi / 2 - pitch, 0.0, yaw)
        if rot is not None:
            for i in range(3):
                setk(s.o, 'rotation_euler', i, f, rot[i], interp, easing)
        if lens is not None:
            setk(s.d, 'lens', -1, f, lens, interp, easing)


def sun(name, toward, col, energy):
    L = bpy.data.lights.new(name, 'SUN')
    L.color = col[:3]
    L.energy = energy
    L.angle = 0.0
    try:
        L.use_shadow = True
    except Exception:
        pass
    o = link(bpy.data.objects.new(name, L))
    o.rotation_euler = Vector(toward).normalized().to_track_quat('-Z', 'Y').to_euler()
    return L


def world(col, strength=AMB):
    w = bpy.data.worlds.new('W')
    SC.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    bg = next((n for n in nt.nodes if n.type == 'BACKGROUND'), None)
    if bg is None:
        bg = nt.nodes.new('ShaderNodeBackground')
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_WORLD'), None) or nt.nodes.new('ShaderNodeOutputWorld')
        nt.links.new(bg.outputs[0], out.inputs[0])
    bg.inputs[0].default_value = col
    bg.inputs[1].default_value = strength
    return bg


def key_world(bg, f, hx):
    bg.inputs[0].default_value = hexc(hx)
    bg.inputs[0].keyframe_insert('default_value', frame=f)


# ------------------------------------------------------------------ 공통 세트
def living_room(ox):
    bx('lr_floor', (6, 5, 0.02), (ox, 1.5, -0.01), '#D9D4C7')
    bx('lr_back', (6, 0.1, 2.6), (ox, 4.05, 1.3), '#F2F0EA', shadow=False)
    bx('lr_left', (0.1, 5, 2.6), (ox - 3.05, 1.5, 1.3), '#F2F0EA', shadow=False)
    bx('lr_win', (2.4, 0.02, 1.6), (ox - 1.4, 3.99, 1.4), '#CFE6FF', emit=True)
    cx = ox + 1.9
    bx('cab_low', (1.6, 0.4, 1.0), (cx, 3.8, 0.5), '#A8B0B8')
    bx('cab_up', (1.6, 0.4, 0.4), (cx, 3.8, 1.6), '#A8B0B8')
    bx('cab_sl', (0.2, 0.4, 0.4), (cx - 0.7, 3.8, 1.2), '#A8B0B8')
    bx('cab_sr', (0.2, 0.4, 0.4), (cx + 0.7, 3.8, 1.2), '#A8B0B8')
    bx('cab_back', (1.2, 0.02, 0.4), (cx, 3.99, 1.2), '#7E868E')
    bx('sofa_seat', (2.0, 0.9, 0.45), (ox - 1.0, 2.95, 0.225), '#C9CDD2')
    bx('sofa_back', (2.0, 0.2, 0.40), (ox - 1.0, 2.6, 0.65), '#C9CDD2')
    cyl('pot', 0.15, 0.35, 8, hexc('#9A9A92'), (ox + 0.35, 3.6, 0))
    cyl('plant', 0.30, 1.0, 8, hexc('#8FAF8F'), (ox + 0.35, 3.6, 0.35), r2=0)
    for (x, y, z) in ((-2.5, 1.55, 0.175), (-2.5, 2.05, 0.175), (-2.5, 1.8, 0.525)):
        bx('clean_box', (0.5, 0.4, 0.35), (ox + x, y, z), '#B5B5B5')


def girl_room(ox=0.0, win='#22305A'):
    bx('rm_floor', (3.8, 3.4, 0.02), (ox + 1.8, 1.6, -0.01), '#8C7660')
    bx('rm_back', (3.8, 0.1, 2.4), (ox + 1.8, 3.25, 1.2), '#CDBFA6', shadow=False)
    bx('rm_left', (0.1, 3.4, 2.4), (ox - 0.05, 1.6, 1.2), '#CDBFA6', shadow=False)
    bx('rm_r1', (0.1, 0.3, 2.4), (ox + 3.65, 0.15, 1.2), '#CDBFA6', shadow=False)
    bx('rm_r2', (0.1, 2.05, 2.4), (ox + 3.65, 2.175, 1.2), '#CDBFA6', shadow=False)
    bx('rm_r3', (0.1, 0.85, 0.4), (ox + 3.65, 0.725, 2.2), '#CDBFA6', shadow=False)
    winobj = bx('rm_win', (1.0, 0.02, 0.9), (ox + 1.2, 3.19, 1.45), win, emit=True)
    bx('bed', (1.0, 2.0, 0.30), (ox + 0.5, 2.0, 0.15), '#7A6248')
    bx('mattress', (1.0, 2.0, 0.15), (ox + 0.5, 2.0, 0.375), '#E2DACB')
    bx('pillow', (0.5, 0.3, 0.10), (ox + 0.5, 2.82, 0.50), '#EEE8DC')
    bx('desk', (0.9, 0.5, 0.72), (ox + 2.85, 2.95, 0.36), '#6F5844')
    bx('chair_s', (0.42, 0.42, 0.45), (ox + 2.85, 2.35, 0.225), '#5E4A38')
    bx('chair_b', (0.42, 0.06, 0.45), (ox + 2.85, 2.14, 0.675), '#5E4A38')
    # 경첩은 안쪽(y=1.15), 문은 복도 쪽으로 열림 → 방 안에서 문틈이 가려지지 않게
    door = bx('rm_door', (0.06, 0.85, 2.0), (ox + 3.6, 1.15, 0), '#5A4636', org=(0, -0.425, 1.0))
    hall = bx('hall', (0.02, 1.5, 2.2), (ox + 4.25, 0.72, 1.1), '#FFD9A0', emit=True)
    strip = bx('strip', (1.0, 1.0, 0.004), (ox + 3.58, 0.55, 0.0), '#FFD9A0', org=(-0.5, 0, 0.002), emit=True)
    strip.scale = (0.0, 0.05, 1.0)
    return dict(door=door, win=winobj, strip=strip)


def street():
    bx('walk', (60, 10.5, 0.02), (0, 2.25, -0.01), '#B3AA9A')
    bx('road', (60, 10, 0.02), (0, 12.5, -0.13), '#8E877C')
    bx('walk2', (60, 3, 0.02), (0, 19.0, -0.01), '#B3AA9A')
    bx('bld_near', (24, 0.5, 4), (0, -3.25, 2), '#A89A88')
    for x in (-4.0, 3.0):
        bx('shopwin', (3, 0.02, 2), (x, -2.99, 1.3), '#4A4640')
    cols = ('#A89A88', '#8E8070', '#C2B49C', '#9C8C78', '#A89A88')
    hs = (8, 12, 6, 10, 7)
    for i in range(5):
        x = -14 + i * 7
        bx('bld', (6.6, 6, hs[i]), (x, 23.5, hs[i] / 2), cols[i])
    for x, c in zip((-12, -5, 2, 9), ('#9A6B5E', '#6B7F8E', '#A39060', '#7E8A6E')):
        bx('sign', (1.5, 0.1, 0.6), (x, 20.45, 3.2), c)
    for x in (-12, -4, 4, 12):
        cyl('lamp', 0.06, 4.5, 8, hexc('#555555'), (x, 7.3, 0))
        bx('lamphead', (0.3, 0.3, 0.3), (x, 7.3, 4.6), '#555555')
    for x in (-8, 0, 8):
        cyl('tree', 0.4, 3.0, 8, hexc('#5E5448'), (x, 7.0, 0), r2=0)
    for x in (-10, -6, -2, 2, 6, 10):
        cyl('snow', 0.4, 0.25, 8, hexc('#EFEFEF'), (x, 7.4, 0), r2=0)


def street_cast():
    """장면 5·6 공통: 구두닦이 자리의 문호·손님."""
    mh = Char('MH46', (-0.35, 1.0, 0), 0)
    mh.sit_now(0.45)
    mh.pose_now(fwd=35, nod=20)
    gu = Char('GU', (-0.35, 1.8, 0), 180)
    gu.sit_now(0.6)
    bx('stool', (0.4, 0.4, 0.4), (-0.35, 1.95, 0.2), '#5A5A5A')
    paper = bx('paper', (0.55, 0.01, 0.40), (0, gu.hd / 2 + 0.1, gu.uh + GAP + 0.12), '#E8E4D8', parent=gu.waist)
    bx('footrest', (0.30, 0.20, 0.25), (-0.25, 1.38, 0.125), '#7A5A3A')
    gshoe = bx('gshoe', (0.12, 0.30, 0.11), (-0.25, 1.36, 0.305), '#1E1E1E')
    shoes = []
    for sgn in (-1, 1):
        shoes.append(bx('oldshoe', (0.11, 0.28, 0.10), (sgn * 0.09, 0.08, 0.05), '#4A2F1D', parent=mh.body))
    snow = bx('shoesnow', (0.05, 0.05, 0.05), (0, 0.10, 0.075), '#F0F0F0', parent=shoes[1])
    water = bx('water', (0.04, 0.04, 0.04), (0, 0.13, 0.02), '#4FC3F7', parent=shoes[1])
    water.scale = (0, 0, 0)
    bx('kitbag', (0.55, 0.32, 0.42), (-0.95, 1.0, 0.21), '#6B6B3A')
    cloth = bx('cloth', (0.06, 0.06, 0.06), (0, 0, 0), '#3A3A3A')
    return mh, gu, paper, gshoe, snow, water, cloth


# ------------------------------------------------------------------ 장면 1
def scene1():
    world(hexc('#E6EEF5'))
    sun('sun', (0.45, -0.6, -0.75), hexc('#FFF4E0'), SUN_DAY)
    living_room(0.0)
    sy = Char('SY', (1.9, 3.05, 0), 0)
    mj = Char('MJ46', (-0.3, 2.05, 0), 0)
    bx('gbox', (0.36, 0.26, 0.12), (1.9, 3.78, 1.06), '#17A398')
    lid = bx('glid', (0.37, 0.27, 0.03), (1.9, 3.78, 1.135), '#17A398')
    wm, reels, play, stop = walkman('wm')
    rag = bx('rag', (0.15, 0.10, 0.03), (-0.3, 2.6, 0.865), '#F2F2F2')
    sy.pose_now(fwd=25)
    for f in range(1, 45):
        ph = 2 * math.pi * (f - 1) / 12.0
        setk(mj.waist, 'rotation_euler', 1, f, R(6) * math.sin(ph))
        setk(rag, 'location', 0, f, -0.3 + 0.15 * math.sin(ph))
    setk(mj.waist, 'rotation_euler', 1, 45, 0.0)
    sy.lean(19, 30, fwd=0)
    mv(lid, 'location', 2, 19, 24, 1.235)
    mv(lid, 'location', 0, 24, 30, 2.3)
    mv(lid, 'location', 2, 24, 30, 1.015)
    sy.face(41, 49, hdg(-2.2, -1.0))
    ex, ey = 0.565, 2.443
    sy.go(50, 67, ex, ey)
    th_m = hdg(ex + 0.3, ey - 2.05)
    mj.face(45, 56, th_m)
    sy.head(64, 68, tilt=5)
    mj.lean(69, 72, fwd=8)
    mj.head(69, 72, nod=-5)
    mj.lean(79, 90, fwd=10)
    mj.head(79, 90, nod=15)
    sy.head(79, 90, tilt=10)
    mj.head(98, 102, nod=20)

    def fiddle(f):
        if 91 <= f <= 108:
            return Matrix.Rotation(R(8) * math.sin(2 * math.pi * (f - 91) / 18.0), 4, 'Z')
        return Matrix.Identity(4)

    P = Prop(wm)
    P.fix(1, 31, (1.9, 3.78, 1.14), (90, 0, 0)).tr(31, 40, arc=0.08).att(40, 64, sy.chest, (0, 0.02, 0)) \
        .tr(64, 68).att(68, 72, sy.chest, (0, 0.22, 0)).tr(72, 78, ease='out') \
        .att(78, 180, mj.chest, (0, 0.02, 0), fn=fiddle)
    mv(play, 'location', 2, 109, 111, play.location.z - 0.01)
    spin(reels, 112, 126)
    bake()
    ca = Cam('A', 1, 28)
    p0 = Vector((2.6, -2.2, 2.4))
    tg = Vector((0.4, 2.6, 0.75))
    d = (tg - p0).normalized()
    ca.key(1, p0, tg)
    ca.key(90, p0 + d * 0.5, tg)
    cb = Cam('B', 91, 50)
    W = P.M[95].to_translation()
    fr = front(th_m)
    lf = Vector((-fr.y, fr.x, 0))
    cpos = W + (fr + lf).normalized() * 0.8 + Vector((0, 0, 0.15))
    cb.key(91, cpos, W, lens=50)
    cb.key(121, cpos, W, lens=50)
    cb.key(171, cpos, W, lens=100)


# ------------------------------------------------------------------ 장면 2
def scene2():
    world(hexc('#B8B0A4'))
    sun('sun', (0.75, 0.45, -0.36), hexc('#DDE6F0'), SUN_DAY)
    bx('floor', (4, 3.5, 0.02), (0, 0.5, -0.01), '#8C7660')
    bx('wall', (4, 0.1, 2.4), (0, 2.05, 1.2), '#CDBFA6', shadow=False)
    bx('win', (0.6, 0.02, 0.5), (-1.75, 1.99, 1.85), '#E8EEF5', emit=True)
    bx('table', (1.2, 0.75, 0.72), (0, 0, 0.36), '#7A6248')
    for sgn in (-1, 1):
        bx('seat', (0.42, 0.42, 0.45), (sgn * 0.98, 0, 0.225), '#6F5844')
        bx('cback', (0.06, 0.42, 0.45), (sgn * 1.16, 0, 0.675), '#6F5844')
        cyl('bowl', 0.07, 0.08, 8, hexc('#E8E2D0'), (sgn * 0.4, -0.05, 0.72))
    for (x, y) in ((-0.12, 0.15), (0.12, 0.15), (0.0, -0.15)):
        cyl('plate', 0.09, 0.03, 8, hexc('#D8CDB8'), (x, y, 0.72))
    bx('tvcab', (1.0, 0.4, 0.8), (0, 1.3, 0.4), '#5E4A38')
    bx('tv', (0.7, 0.5, 0.55), (0, 1.3, 1.075), '#222222')
    scr = bx('screen', (0.58, 0.01, 0.42), (0, 1.045, 1.075), '#9FB8D9', emit=True)
    remote = bx('remote', (0.20, 0.06, 0.03), (0.42, -0.15, 0.735), '#2A2A2A')
    mj = Char('MJ17', (-0.75, 0, 0), -90)
    mj.sit_now(0.6)
    mh = Char('MH46', (0.75, 0, 0), 90)
    mh.sit_now(0.6)
    keycol(scr, 1, '#9FB8D9')
    keycol(scr, 58, '#9FB8D9', 'CONSTANT')
    keycol(scr, 59, '#DDDDDD', 'CONSTANT')
    keycol(scr, 60, '#FFD400')
    # 문호
    eat(mh, 1, 36, 22)
    mh.lean(37, 40, fwd=0)
    mh.lean(41, 52, twist=-25)
    mh.head(41, 52, turn=-35)
    mh.lean(60, 70, twist=0)
    mh.head(60, 70, turn=0)
    mh.head(71, 76, nod=15)
    eat(mh, 77, 126, 22)
    mh.head(127, 129, nod=23)
    mh.head(130, 138, nod=23)
    eat(mh, 139, 180, 27)
    # 미정
    eat(mj, 1, 61, 18)
    mj.lean(62, 64, fwd=0)
    mj.head(62, 67, turn=50, nod=-8)
    mj.head(68, 95, turn=50, nod=-8)
    mj.head(96, 104, turn=0, nod=0)
    mj.lean(96, 104, fwd=8)
    mj.head(105, 108, tilt=5)
    mj.head(108, 112, tilt=0)
    mj.head(114, 118, tilt=5)
    mj.head(118, 122, tilt=0)
    mj.lean(140, 160, fwd=0)
    mj.head(140, 160, nod=15)
    Prop(remote).fix(1, 41, (0.42, -0.15, 0.735)).tr(41, 46, arc=0.05).att(46, 60, mh.chest, (0, 0.02, 0)) \
        .tr(60, 66).fix(66, 180, (0.42, -0.15, 0.735))
    bake()
    ca = Cam('A', 1, 35)
    ca.key(1, (0, -4.2, 1.15), (0, 0.5, 1.12))
    ca.key(180, (0, -2.6, 1.15))
    ca.key(150, None, (0, 0.5, 1.12))
    ca.key(180, None, (0, 0.5, 1.26))


# ------------------------------------------------------------------ 장면 3
def scene3():
    world(hexc('#6E665C'))
    sun('sun', (0.1, 0.6, -0.8), hexc('#E8DCC8'), SUN_IN)
    bx('tile', (1.5, 1.2, 0.02), (0, 1.0, -0.01), '#7D7468')
    bx('maru', (6, 4.4, 0.15), (0, -1.8, 0.075), '#8C7660')
    wc = '#CDBFA6'
    bx('wL', (2.55, 0.1, 2.4), (-1.725, 1.65, 1.2), wc, shadow=False)
    bx('wR', (2.55, 0.1, 2.4), (1.725, 1.65, 1.2), wc, shadow=False)
    bx('wT', (0.9, 0.1, 0.4), (0, 1.65, 2.2), wc, shadow=False)
    bx('sideL', (0.1, 1.2, 2.4), (-0.8, 1.0, 1.2), wc, shadow=False)
    bx('sideR', (0.1, 1.2, 2.4), (0.8, 1.0, 1.2), wc, shadow=False)
    door = bx('door', (0.9, 0.06, 2.0), (-0.45, 1.6, 0), '#5A4636', org=(0.45, 0, 1.0))
    bx('outside', (3, 0.02, 3), (0, 2.7, 1.2), '#FFFFFF', emit=True)
    bx('shoecab', (0.28, 0.9, 1.0), (0.6, 1.05, 0.5), '#6F5844')
    SY_ = 1.15  # 신발 줄 y
    mshoes = [bx('mshoe', (0.09, 0.24, 0.08), (x, SY_, 0.04), '#E6E6E6') for x in (-0.30, -0.18)]
    dshoes = [bx('dshoe', (0.11, 0.28, 0.10), (x, SY_, 0.05), '#4A2F1D') for x in (0.02, 0.16)]
    brief = bx('brief', (0.42, 0.24, 0.32), (0, 0, 0), '#3E3A36')
    kit = bx('kitbag', (0.55, 0.32, 0.42), (0, 0, 0), '#6B6B3A')
    mj = Char('MJ17', (-0.45, 0.2, 0.15), 0)
    mh = Char('MH46', (1.3, 0.0, 0.15), 90)
    # --- 샷 A (컷 4)
    mj.go(1, 12, -0.24, 0.98, 0.0, interp=None, bob=False)
    mj.bob(1, 12)
    mj.face(25, 30, -20)
    mj.kick(37, 39, 18)
    mj.kick(40, 45, 0)
    mj.face(46, 50, 0)
    mj.go(49, 60, -0.12, 1.42)
    mv(door, 'rotation_euler', 2, 56, 62, R(70))
    mj.go(60, 64, -0.10, 2.25)
    mv(door, 'rotation_euler', 2, 65, 68, 0.0)
    mj.jump_to(70, y=9.0)
    # --- 샷 B (컷 5)
    mh.go(73, 90, 0.12, 0.1)
    mh.face(86, 92, 10)
    mh.head(91, 99, nod=25)
    mh.go(109, 120, 0.09, 0.95, 0.0, interp=None, bob=False)
    mh.lean(109, 116, fwd=30)
    mh.lean(121, 126, fwd=0)
    mh.head(118, 124, nod=0)
    mh.lean(131, 139, side=4)
    mv(door, 'rotation_euler', 2, 140, 151, R(90))
    mh.go(148, 166, 0.0, 2.3)
    mh.jump_to(167, y=9.0)
    for i, s in enumerate(mshoes):
        x = -0.30 + 0.12 * i
        Prop(s).fix(1, 13, (x, SY_, 0.04)).tr(13, 24).att(24, 180, mj.body, ((i * 2 - 1) * 0.075, 0.07, 0.04))
    Prop(dshoes[0]).fix(1, 40, (0.02, SY_, 0.05)).tr(40, 46).fix(46, 109, (0.02, SY_, 0.05), (0, 0, 15)) \
        .tr(109, 120).att(120, 180, mh.body, (-0.09, 0.08, 0.05))
    Prop(dshoes[1]).fix(1, 40, (0.16, SY_, 0.05)).tr(40, 48, arc=0.12, ease='out') \
        .fix(48, 109, (0.33, 1.42, 0.055), (0, 90, 25)).tr(109, 120).att(120, 180, mh.body, (0.09, 0.08, 0.05))
    Prop(brief).fix(1, 127, (-0.5, 0.2, 0.31)).tr(127, 135, arc=0.12).att(135, 180, mh.waist, (-0.38, 0.0, -0.1))
    Prop(kit).fix(1, 131, (-1.0, 0.2, 0.36)).tr(131, 139, arc=0.15).att(139, 180, mh.waist, (0.45, 0.0, 0.42))
    bake()
    ca = Cam('A', 1, 40)
    ca.key(1, (0.05, -0.35, 0.35), (0.0, 1.6, 0.22))
    cb = Cam('B', 73, 30)
    cb.key(73, (-0.25, -1.9, 1.5), (-0.15, 1.6, 0.7))
    cb.key(136, (-0.25, -1.9, 1.5), (-0.15, 1.6, 0.7), interp='SINE', easing='EASE_IN')
    cb.key(154, (-0.2, -1.0, 1.4), (-0.08, 2.7, 1.05), interp='LINEAR')
    cb.key(180, (-0.05, 1.05, 1.1), (-0.05, 2.7, 1.1))


# ------------------------------------------------------------------ 장면 4
def scene4():
    world(hexc('#C8BFAE'))
    sun('sun', (-0.8, -0.2, -0.55), hexc('#F4F1E8'), SUN_DAY)
    bx('floor', (6.2, 5.6, 0.02), (0, 1.75, -0.01), '#9C8468')
    bx('backw', (6.2, 0.1, 3.0), (0, 4.55, 1.5), '#D8CDB5', shadow=False)
    bx('rightw', (0.1, 5.6, 3.0), (3.05, 1.75, 1.5), '#D8CDB5', shadow=False)
    bx('leftw', (0.1, 5.6, 3.0), (-3.05, 1.75, 1.5), '#D8CDB5', shadow=False)
    for y in (0.4, 2.0, 3.6):
        bx('cwin', (0.02, 1.4, 1.2), (2.99, y, 1.6), '#F2F0E6', emit=True)
    bx('board', (2.0, 0.05, 1.0), (-0.5, 4.48, 1.6), '#8A7860')
    for yr in (1.1, 1.95, 2.8):
        for x in (-1.4, -0.8, 0.8, 1.4):
            bx('desk', (0.6, 0.45, 0.72), (x, yr, 0.36), '#A08060')
    # 오른쪽 앞·가운데 쌍은 빈자리(미정·진숙 쌍을 가리지 않게)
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
        osc(e.neck, 'rotation_euler', 0, 1, 180, -R(2), R(4), 9, phases[i])
    mj = Char('MJ17', (0.8, 3.25, 0), 180)
    mj.sit_now(0.6)
    js = Char('JS', (1.4, 3.25, 0), 180)
    js.sit_now(0.6)
    earphones(js, skip_right=True)
    jear = bx('jear', (0.03, 0.03, 0.03), (0, 0, 0), '#F5F5F5')
    walkman('jswm', True, loc=(1.05, 2.85, 0.74), rot=(90, 0, -10))
    mj.pose_now(nod=15)
    osc(js.neck, 'rotation_euler', 0, 1, 126, -R(2), R(4), 9, 0.25)
    mj.head(85, 93, turn=20)
    # 샷 B
    mj.head(109, 112, nod=20, turn=15)
    js.head(127, 133, nod=0)
    js.head(134, 142, turn=-45)
    js.head(150, 153, turn=-30)
    js.head(154, 157, turn=-45)
    mj.head(158, 165, turn=40, nod=0)
    mj.head(166, 168, nod=15)
    mj.head(169, 171, nod=0)
    js.head(172, 180, turn=0)
    osc(js.neck, 'rotation_euler', 0, 172, 180, -R(2), R(4), 9)
    Prop(jear).att(1, 127, js.headobj, (js.hw / 2 + 0.015, 0, js.hh * 0.5)).tr(127, 133) \
        .att(133, 180, js.chest, (0.08, 0.0, -0.04))
    bake()
    ca = Cam('A', 1, 32)
    cpos = (-1.6, -0.4, 2.4)
    ca.key(1, cpos, (-2.0, 2.2, 0.6))
    ca.key(5, cpos, (-2.0, 2.2, 0.6))
    ca.key(99, cpos, (1.1, 3.25, 0.75))
    ca.key(108, cpos, (1.1, 3.25, 0.75))
    cb = Cam('B', 109, 35)
    look = Vector((1.1, 3.25, 1.05))
    p0 = Vector((0.75, 1.65, 1.2))
    cb.key(109, p0, look)
    cb.key(180, p0 + (look - p0).normalized() * 0.2, look)


# ------------------------------------------------------------------ 장면 5
def scene5():
    world(hexc('#A8A6A0'))
    sun('sun', (0.5, 0.5, -0.7), hexc('#E2E2DC'), SUN_DAY)
    street()
    mh, gu, paper, gshoe, snow, water, cloth = street_cast()
    # 팔짱 낀 두 사람: 어깨 간격 0.42m, 진숙이 카메라(문호) 쪽
    js = Char('JS', (-6.94, 5.55, 0), -90)
    mj = Char('MJ17', (-6.94, 5.97, 0), -90)
    jwm = walkman('jswm', True, parent=js.body, loc=(js.uw / 2 + 0.02, 0.0, 0.62), rot=(0, 0, 90))[0]
    bx('tangle', (0.03, 0.03, 0.03), (0.0, 0.03, -0.07), '#F5F5F5', parent=jwm, rot=(20, 30, 0))
    bx('tangle', (0.03, 0.03, 0.03), (0.03, 0.03, -0.10), '#F5F5F5', parent=jwm, rot=(-30, 10, 45))
    js.go(1, 180, 3.0, 5.55)
    mj.go(1, 180, 3.0, 5.97)
    for i, (x0, x1, y) in enumerate(((6, -6, 18.5), (9, -3, 18.2))):
        e = Char('EX', (x0, y, 0), 90, lh=0.74 + 0.04 * i)
        e.go(1, 180, x1, y)
    osc(gu.waist, 'rotation_euler', 1, 1, 149, 0.0, R(4), 18)
    osc(mh.waist, 'rotation_euler', 0, 1, 140, -R(35), R(5), 4)
    osc(mh.waist, 'rotation_euler', 0, 141, 150, -R(35), R(6), 4)
    mh.lean(151, 153, fwd=20)
    mh.lean(154, 165, fwd=20)
    for f in (166, 171, 176):
        mh.lean(f, f + 2, fwd=40)
        mh.lean(f + 2, min(f + 5, 180), fwd=20)
    mv(gshoe, 'location', 1, 150, 151, 1.21)
    mv(gshoe, 'location', 1, 152, 157, 1.36)
    mv(paper, 'location', 2, 152, 158, paper.location.z - 0.3)
    mv(paper, 'location', 2, 159, 165, paper.location.z - 0.15)
    gu.head(152, 158, nod=10)
    gu.lean(152, 156, fwd=10)
    gu.lean(159, 165, fwd=0)
    osc(gu.waist, 'rotation_euler', 1, 159, 180, 0.0, R(4), 18)
    mv(snow, 'scale', 0, 91, 140, 0.4)
    mv(snow, 'scale', 1, 91, 140, 0.4)
    mv(snow, 'scale', 2, 91, 140, 0.4)
    for i in range(3):
        mv(water, 'scale', i, 95, 125, 1.0)
    Prop(cloth).att(1, 150, mh.chest, (0, 0.03, -0.1)).tr(150, 158, ease='in').fix(158, 180, (-0.3, 1.22, 0.03))
    bake()
    # 소녀들 정면 쪽으로 35° 비튼 측면 트럭 (완전 측면이면 두 사람이 겹침)
    rotA = (R(90), 0, R(35))
    ca = Cam('A', 1, 50)
    ca.key(1, (-3.29, -0.63, 1.2), rot=rotA, interp='LINEAR')
    ca.key(72, (0.65, -0.63, 1.2), rot=rotA, interp='QUAD', easing='EASE_OUT')
    ca.key(90, (1.15, -0.63, 1.2), rot=rotA)
    cb = Cam('B', 91, 35)
    shoe = Vector((-0.35, 1.08, 0.08))
    cb.key(91, (0.78, 1.49, 0.25), shoe)
    cb.key(115, (0.78, 1.49, 0.25), shoe)
    cb.key(140, (2.05, 2.45, 1.1), (-0.35, 1.4, 0.65))
    cb.key(180, (1.97, 2.41, 1.1), (-0.35, 1.4, 0.65))


# ------------------------------------------------------------------ 장면 6
def scene6():
    world(hexc('#A8A6A0'))
    sun('sun', (0.5, 0.5, -0.7), hexc('#E2E2DC'), SUN_DAY)
    street()
    mh, gu, paper, gshoe, snow, water, cloth = street_cast()
    snow.scale = (0.4, 0.4, 0.4)
    water.scale = (1, 1, 1)
    JY, MY = 5.55, 5.97
    js = Char('JS', (-3.0, JY, 0), -90)
    mj = Char('MJ17', (-3.0, MY, 0), -90)
    walkman('jswm', True, parent=js.body, loc=(js.uw / 2 + 0.02, 0.0, 0.62), rot=(0, 0, 90))
    # 걷기 → 멈춤
    mj.go(1, 43, -0.95, MY)
    js.go(1, 43, -0.95, JY)
    mj.go(43, 45, -0.90, MY, interp=None, bob=False)
    js.go(43, 47, -0.80, JY, interp=None, bob=False)
    js.go(47, 50, -0.88, JY, interp=None, bob=False)
    mj.head(10, 16, turn=-30)
    mj.lean(45, 48, fwd=-5)
    mj.head(45, 48, nod=-3)
    mj.head(55, 58, tilt=8, nod=5)
    # 문호 눈 마주침
    osc(mh.waist, 'rotation_euler', 0, 1, 26, -R(35), R(4), 4)
    mh.head(27, 33, nod=-5, turn=20)
    mh.lean(27, 33, fwd=25)
    # 샷 B
    js.head(67, 75, turn=40)
    js.head(72, 78, tilt=8)
    mj.lean(84, 86, fwd=-6)
    mj.head(84, 86, nod=-6)
    mj.head(88, 91, turn=30, tilt=0)
    mj.lean(92, 96, fwd=0)
    js.lean(96, 100, side=-10)
    js.head(96, 104, turn=10, tilt=0)
    mj.go(96, 180, 0.17 + 1.6 * 84 / 18.0, MY)
    js.go(96, 180, 0.17 + 1.6 * 84 / 18.0, JY)
    # 손님 퇴장(샷 D)
    gu.sit(145, 150, 1.0)
    gu.face(148, 152, 90)
    gu.go(152, 175, -3.6, 2.6)
    # 행인
    walkers = [(-11.76, 1.17, 2.4), (13.1, -0.83, 3.8), (-9.13, 2.8, -0.6), (9.0, -3.97, -1.9), (-14.9, 0.0, 4.7)]
    for i, (x0, x1, y) in enumerate(walkers):
        e = Char('EX', (x0, y, 0), -90 if x1 > x0 else 90, lh=0.72 + 0.02 * i)
        e.go(1, 180, x1, y)
    e6 = Char('EX', (-30.0, 2.6, 0), -90, lh=0.78)
    e6.jump_to(112, x=-0.6)
    e6.go(112, 136, 2.2, 2.6)
    e6.go(136, 180, 5.0, 2.6)
    bake()
    a1 = Cam('A1', 1, 85)
    a1.key(1, (1.0, 5.85, 1.45), (-3.0, 5.85, 1.35), interp='LINEAR')
    a1.key(24, (2.17, 5.85, 1.45), (-1.83, 5.85, 1.35))
    a2 = Cam('A2', 25, 35)
    a2.key(25, (-1.75, 1.85, 1.0), (-0.35, 1.3, 0.8))
    a3 = Cam('A3', 43, 85)
    a3.key(43, (3.1, 5.9, 1.45), (-0.9, 5.9, 1.35))
    b = Cam('B', 67, 40)
    b.key(67, (-2.3, 9.1, 1.5), (-0.9, 3.0, 0.9))
    b.key(96, (-2.3, 9.1, 1.5), (-0.9, 3.0, 0.9))
    b.key(108, None, rot=(getv(b.o, 'rotation_euler', 0, 96), 0, getv(b.o, 'rotation_euler', 2, 96) + R(8)))
    c = Cam('C', 109, 35)
    c.key(109, (-0.05, 1.3, 0.98), (1.9, 5.8, 1.0))
    c.key(130, (-0.05, 1.3, 0.98), (1.9, 5.8, 1.0))
    c.key(144, (-0.05, 1.3, 0.98), (1.9, 5.8, 0.82))
    dd = Cam('D', 145, 35)
    up = Vector((0.57, 0.82, 0)).normalized()
    ctr = Vector((-0.35, 1.0, 0)) + up * 1.2
    dd.key(145, (ctr.x, ctr.y, 8.0), rot=(0, 0, R(-35)), interp='SINE', easing='EASE_IN')
    dd.key(180, (ctr.x, ctr.y, 10.5), rot=(0, 0, R(-27)))


# ------------------------------------------------------------------ 장면 7
def scene7():
    bg = world(hexc('#6A6F9A'))
    sunset = sun('sunset', (0.6, 0.75, -0.2), hexc('#FFB070'), 2.4)
    moon = sun('moon', (0.2, -0.75, -0.63), hexc('#8FA6D8'), 0.0)
    # 집 앞
    bx('road', (40, 30, 0.02), (0, 0, -0.01), '#6E6A64')
    bx('wallL', (5.5, 0.25, 1.8), (-3.25, 0, 0.9), '#A89878')
    bx('wallR', (5.5, 0.25, 1.8), (3.25, 0, 0.9), '#A89878')
    gate = bx('gate', (1.0, 0.08, 1.7), (-0.5, 0, 0), '#4A3A30', org=(0.5, 0, 0.85))
    bx('house', (8, 6, 5), (0, 6, 2.5), '#B8A88E')
    pyramid('roof', 8.6, 6.6, 2.0, (0, 6, 5), '#6E4A3A')
    for x in (-2.2, 2.2):
        for z in (1.5, 3.6):
            bx('hwin', (1.0, 0.02, 0.8), (x, 2.99, z), '#3A3A48')
    cyl('pole', 0.125, 7, 8, hexc('#6A6058'), (5.0, -0.6, 0))
    bx('nb1', (6, 6, 4), (-10, 6, 2), '#7A6E62')
    bx('nb2', (6, 6, 5), (10, 6, 2.5), '#7A6E62')
    for x in (-4, -2, 2, 4):
        cyl('snow', 0.4, 0.25, 8, hexc('#EFEFEF'), (x, -0.4, 0), r2=0)
    # 방 (x+50)
    OX = 50.0
    rm = girl_room(OX, '#6E6A9A')
    bag = bx('bag', (0.36, 0.15, 0.30), (0, 0, 0), '#3A3530')
    coat = bx('coat', (0.45, 0.06, 0.50), (0, 0, 0), '#6A5A50')
    blanket = bx('blanket', (0.9, 1.0, 0.46), (OX + 0.5, 1.05, 0.45), '#B5A48C', org=(0, 0.5, 0.23))
    blanket.scale = (1, 0.6, 1)
    mj = Char('MJ17', (0.2, -1.2, 0), 0)
    js = Char('JS', (1.0, -1.2, 0), 90)
    # 샷 A
    js.head(1, 4, nod=10)
    js.head(4, 7, nod=0)
    js.face(6, 10, -90)
    js.go(10, 45, 3.6, -1.2)
    mj.go(10, 24, 0.0, -0.35)
    mv(gate, 'rotation_euler', 2, 18, 26, R(60))
    mj.go(24, 36, 0.0, 1.2)
    mv(gate, 'rotation_euler', 2, 34, 42, 0.0)
    # 샷 B
    mj.jump_to(46, x=OX + 3.4, y=0.75, heading=90)
    mj.go(46, 60, OX + 2.6, 1.6)
    mj.face(58, 64, 150)
    mj.go(66, 80, OX + 1.25, 1.8)
    mj.face(66, 72, 90)
    mj.lie(80, 92, (-1, 0, 0), (0, 1, 0), (OX + 0.5, 1.22, 0.65))
    mv(blanket, 'scale', 1, 88, 96, 1.0)
    mj.head(146, 152, nod=-5)
    mj.lift(153, 157, 0.03)
    mj.lift(157, 162, 0.0)
    mv(blanket, 'scale', 1, 163, 176, 1.95)
    Prop(bag).att(1, 60, mj.chest, (0, 0.06, -0.05)).tr(60, 66, arc=0.25).fix(66, 180, (OX + 2.85, 2.35, 0.53), (0, 0, 10))
    Prop(coat).att(1, 62, mj.chest, (0, 0.0, 0.0)).tr(62, 68, arc=0.3).fix(68, 180, (OX + 2.85, 2.16, 0.93), (-80, 0, 0))
    # 조명 타임랩스
    setk(sunset, 'energy', -1, 45, 2.4)
    setk(sunset, 'energy', -1, 95, 1.8)
    setk(sunset, 'energy', -1, 132, 0.0)
    setk(moon, 'energy', -1, 95, 0.0)
    setk(moon, 'energy', -1, 132, MOON)
    key_world(bg, 45, '#6A6F9A')
    key_world(bg, 46, '#8A7E78')
    key_world(bg, 95, '#8A7E78')
    key_world(bg, 132, NIGHT_SKY)
    keycol(rm['win'], 46, '#6E6A9A')
    keycol(rm['win'], 95, '#6E6A9A')
    keycol(rm['win'], 132, '#22305A')
    bake()
    a = Cam('A', 1, 28)
    a.key(1, (0, -14, 1.6), (0, 0, 2.4))
    a.key(45, (0, -13.7, 1.6), (0, 0, 2.4))
    b = Cam('B', 46, 24)
    b.key(46, (OX + 3.0, -0.3, 1.9), (OX + 0.6, 2.2, 0.4))


# ------------------------------------------------------------------ 장면 8
def scene8():
    world(hexc(NIGHT_SKY))
    sun('moon', (0.45, -0.6, -0.65), hexc('#8FA6D8'), MOON)
    rm = girl_room(0.0)
    door, strip = rm['door'], rm['strip']
    blanket = bx('blanket', (0.9, 1.0, 0.46), (0.5, 1.05, 0.45), '#B5A48C', org=(0, 0.5, 0.23))
    blanket.scale = (1, 1.95, 1)
    mj = Char('MJ17', (0.5, 1.22, 0.65), 0)
    mj.body.rotation_quaternion = lie_q((-1, 0, 0), (0, 1, 0), 0)
    mh = Char('MH46', (3.85, 0.55, 0), 90)
    for sgn in (-1, 1):
        sk = bx('sock', (0.10, 0.26, 0.05), (sgn * 0.08, 0.06, 0.025), '#3A3A3A', parent=mh.body)
        bx('wet', (0.04, 0.04, 0.04), (0, 0.1, 0.03), '#4FC3F7', parent=sk)
    gift = bx('gift', (0.36, 0.26, 0.12), (0, 0, 0), '#17A398')
    lid = bx('lid', (0.37, 0.27, 0.03), (0, 0, 0.125), '#17A398', parent=gift)
    wm = walkman('newwm', True, parent=gift, loc=(-0.03, 0.0, 0.08), rot=(90, 0, 0))[0]
    bx('wrap', (0.18, 0.005, 0.02), (0, 0.025, 0.0), '#FFFFFF', parent=wm)
    bx('tape', (0.15, 0.10, 0.02), (0.08, 0.06, 0.07), '#3A3A3A', parent=gift)
    for x in (0.12, 0.15):
        bx('ear', (0.03, 0.03, 0.03), (x, -0.08, 0.075), '#F5F5F5', parent=gift)
    # 샷 A
    mv(door, 'rotation_euler', 2, 4, 16, R(40))
    mv(strip, 'scale', 0, 4, 16, 1.6)
    mv(strip, 'scale', 1, 4, 16, 0.25)
    mh.go(17, 22, 3.6, 0.55)
    mh.go(27, 32, 3.35, 0.55)
    # 샷 B
    mh.lean(37, 54, fwd=15)
    mh.head(37, 54, turn=-20, nod=10)
    mj.lift(58, 60, 0.01)
    mj.lift(60, 62, 0.0)
    mh.lean(61, 84, fwd=35)
    mh.lean(85, 90, fwd=0)
    mh.head(85, 90, turn=0, nod=0)
    mh.go(91, 100, 4.0, 0.55)
    mh.jump_to(101, x=9.0)
    mv(door, 'rotation_euler', 2, 94, 108, 0.0)
    mv(strip, 'scale', 0, 94, 108, 0.0)
    # 샷 C1
    mvq(mj.body, 112, 123, lie_q((1, 0, 0), (0, 1, 0), 0))
    mv(blanket, 'scale', 1, 124, 133, 1.35)
    mj.head(134, 142, nod=30)
    # 샷 C2 — 상자 앞에 무릎 꿇기
    mj.jump_to(151, x=3.0, y=1.55, z=0.0, heading=-90)
    setq(mj.body, 150, getq(mj.body, 150), 'CONSTANT')
    setq(mj.body, 151, Quaternion())
    jump(mj.hip, 'location', 2, 151, 0.45 * mj.lh)
    jump(mj.lower, 'scale', 2, 151, 0.45)
    jump(mj.waist, 'location', 2, 151, 0.45 * mj.lh + GAP)
    jump(mj.waist, 'rotation_euler', 0, 151, -R(30))
    jump(mj.neck, 'rotation_euler', 0, 151, -R(20))
    mv(lid, 'location', 2, 155, 160, 0.28)
    mv(lid, 'location', 1, 158, 164, -0.45)
    Prop(gift).att(1, 66, mh.chest, (0, 0.08, 0)).tr(66, 80).fix(80, 180, (3.4, 1.6, 0.06), (0, 0, 90))
    bake()
    a = Cam('A', 1, 35)
    a.key(1, (2.1, 0.6, 0.10), (3.6, 0.6, 0.13))
    b = Cam('B', 37, 28)
    b.key(37, (0.35, 2.95, 1.25), (3.35, 0.55, 0.9))
    c1 = Cam('C1', 109, 35)
    c1.key(109, (2.2, 1.4, 1.9), (0.55, 2.45, 0.6))
    c2 = Cam('C2', 151, 50)
    c2.key(151, (3.15, 1.15, 0.85), (3.4, 1.6, 0.08))


# ------------------------------------------------------------------ 장면 9
def scene9():
    bg = world(hexc(NIGHT_SKY))
    moon = sun('moon', (0.7, -0.3, -0.6), hexc('#8FA6D8'), MOON)
    day = sun('day', (0.45, -0.6, -0.75), hexc('#FFF4E0'), 0.0)
    girl_room(0.0)
    g = bx('gift', (0.36, 0.26, 0.12), (3.4, 1.6, 0.06), '#17A398', rot=(0, 0, 90))
    mj = Char('MJ17', (2.85, 1.5, 0), 90)
    mj.sit_now(0.45)
    mj.pose_now(nod=20)
    wmA = walkman('wmA')[0]  # 매치컷: 샷 B 워크맨과 같은 모델
    tear = bx('tear', (0.04, 0.04, 0.04), (0, 0, 0), '#4FC3F7')
    tear.scale = (0, 0, 0)
    # 거실 (x+30)
    OX = 30.0
    living_room(OX)
    th = hdg(-2.1, -1.3)
    m46 = Char('MJ46', (OX + 1.3, 2.9, 0), th)
    wmB, reels, play, stop = walkman('wmB')
    face_mh = hdg(0.51, -0.86)
    mh = Char('MH75', (OX - 0.6, 1.2, 0), face_mh)
    bigbox = bx('bigbox', (0.60, 0.45, 0.45), (0, 0, 0), '#B5B5B5')
    bpos = Vector((OX - 0.6, 1.2, 0.225)) + front(face_mh) * 0.42
    sy = Char('SY', (OX - 1.4, 1.55, 0), hdg(0.8, -0.35))
    gbox = bx('gbox', (0.36, 0.26, 0.12), (OX + 1.9, 3.62, 1.06), '#17A398')
    bx('glid', (0.37, 0.27, 0.03), (OX + 2.3, 3.8, 1.015), '#17A398')
    # 샷 A — 눈물
    mj.lift(4, 6, 0.02)
    mj.head(4, 10, nod=15)
    mj.lift(7, 12, 0.0)
    mj.head(40, 43, nod=20)
    for i in range(3):
        mv(tear, 'scale', i, 30, 36, 1.0)
    mv(tear, 'scale', 2, 58, 60, 0.3)
    wm_local = (0, mj.ud / 2 + 0.14, mj.uh - 0.07)

    def tremble(f):
        if 61 <= f <= 72:
            return Matrix.Rotation(R(1) * (1 if (f // 3) % 2 else -1), 4, 'Z')
        return Matrix.Identity(4)

    Prop(wmA).att(1, 180, mj.waist, wm_local, fn=tremble)
    eye = (-0.05, mj.hd / 2 + 0.012, mj.hh / 2 + 0.03)
    Prop(tear).att(1, 43, mj.headobj, eye).tr(43, 48, ease='lin') \
        .att(48, 49, mj.headobj, (eye[0], eye[1] + 0.01, 0.0)).tr(49, 58, ease='in') \
        .att(58, 180, mj.waist, (wm_local[0], wm_local[1], wm_local[2] + 0.065))
    # 샷 B — 현재
    jump(moon, 'energy', -1, 73, 0.0)
    jump(day, 'energy', -1, 73, SUN_DAY)
    key_world(bg, 72, '#1A2030')
    key_world(bg, 73, '#E6EEF5')
    mv(play, 'location', 2, 82, 84, play.location.z - 0.01)
    mv(stop, 'location', 2, 82, 84, stop.location.z - 0.01)
    spin(reels, 1, 1, f_stop=85)
    mh.lean(100, 112, fwd=33)
    sy.go(110, 118, OX - 1.15, 1.45)
    sy.face(110, 118, hdg(0.55, -0.25))
    m46.head(118, 120, nod=-10)
    m46.lean(121, 125, fwd=10)
    m46.face(140, 150, th - 60)
    # B3 — 장식장 앞으로 컷
    th_cab = hdg(0.35, 1.0)
    m46.jump_to(151, x=OX + 1.55, y=3.15, heading=th_cab)
    m46.lean(155, 166, fwd=18)
    m46.go(167, 172, OX + 0.9, 2.4)
    mv(gbox, 'location', 1, 155, 166, 3.80, interp='QUAD', easing='EASE_OUT')

    def wobble(f):
        if f < 108:
            return Matrix.Identity(4)
        up = min(1.0, (f - 108) / 12.0) * 0.05
        return Matrix.Translation((0, 0, up)) @ Matrix.Rotation(R(3) * (1 if (f // 3) % 2 else -1), 4, 'Y')

    Prop(bigbox).fix(1, 180, tuple(bpos), (0, 0, face_mh), fn=wobble)
    Prop(wmB).att(1, 151, m46.waist, (0, m46.ud / 2 + 0.14, m46.uh - 0.07)).tr(151, 156, arc=0.06) \
        .att(156, 180, gbox, (0, 0, 0.08), (90, 0, 0))
    bake()
    # 카메라
    WA = PROPS[0].M[72].to_translation()
    frA = front(90)
    head_c = Vector((2.85, 1.5, 0.45 * mj.lh + GAP + mj.uh + GAP + mj.hh / 2))
    a = Cam('A', 1, 50)
    a.key(1, head_c + frA * 1.0 + Vector((0, 0, -0.07)), head_c)
    a.key(10, head_c + frA * 1.0 + Vector((0, 0, -0.07)), head_c)
    eyeW = head_c + Vector((0, -0.05, 0.02))
    a.key(36, eyeW + frA * 0.5 + Vector((0, 0, -0.02)), eyeW)
    a.key(43, eyeW + frA * 0.5 + Vector((0, 0, -0.02)), eyeW)
    camA_end = WA + frA * 0.32 + Vector((0, 0, 0.02))
    a.key(60, camA_end, WA)
    a.key(72, camA_end, WA)
    WB = WA
    for p in PROPS:
        if p.o is wmB:
            WB = p.M[73].to_translation()
    frB = front(th)
    b1 = Cam('B1', 73, 50)
    b1.key(73, WB + frB * 0.32 + Vector((0, 0, 0.02)), WB)
    rgt = Vector((frB.y, -frB.x, 0))
    # 오른쪽 어깨 뒤는 장식장에 막혀서 왼쪽 어깨 너머로 잡는다
    sh = Vector((OX + 1.3, 2.9, 1.3)) - rgt * 0.2
    b2 = Cam('B2', 97, 35)
    look2 = Vector((OX - 0.8, 1.3, 0.8))
    p2 = sh - frB * 0.6 - rgt * 0.3 + Vector((0, 0, 0.25))
    b2.key(97, p2, look2)
    b2.key(150, p2 + (look2 - p2).normalized() * 0.2, look2)
    b3 = Cam('B3', 151, 40)
    b3.key(151, (OX + 2.35, 2.8, 1.3), (OX + 1.9, 3.68, 1.1))
    b3.key(160, (OX + 2.35, 2.8, 1.3), (OX + 1.9, 3.68, 1.1))
    b3.key(180, (OX + 2.31, 2.87, 1.29), (OX + 1.9, 3.68, 1.1))


SCENES = {1: scene1, 2: scene2, 3: scene3, 4: scene4, 5: scene5, 6: scene6, 7: scene7, 8: scene8, 9: scene9}
SHEET = {1: (1, 30, 55, 70, 85, 100, 140, 180), 2: (1, 50, 65, 90, 110, 128, 160, 180),
         3: (1, 38, 45, 62, 80, 120, 150, 176), 4: (1, 50, 100, 115, 140, 152, 168, 180),
         5: (1, 60, 90, 100, 130, 151, 160, 175), 6: (10, 30, 50, 75, 92, 120, 150, 178),
         7: (5, 30, 50, 75, 110, 140, 165, 180), 8: (10, 30, 45, 70, 100, 125, 145, 170),
         9: (5, 35, 50, 65, 80, 120, 155, 178)}


# ------------------------------------------------------------------ 렌더
def setup_render(test):
    r = SC.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y = 1280, 720
    r.resolution_percentage = 37 if test else 100
    r.fps, r.fps_base = FPS, 1.0
    r.use_motion_blur = False
    e = SC.eevee
    e.taa_render_samples = 4
    e.use_shadows = True
    e.shadow_ray_count = 1
    e.shadow_step_count = 1
    e.use_raytracing = False
    e.use_fast_gi = False
    vs = SC.view_settings
    vs.view_transform = 'Standard'
    vs.look = 'None'
    vs.exposure = 0.0
    vs.gamma = 1.0
    if test:
        r.image_settings.media_type = 'IMAGE'
        r.image_settings.file_format = 'PNG'
    else:
        r.image_settings.media_type = 'VIDEO'
        r.image_settings.file_format = 'FFMPEG'
        r.ffmpeg.format = 'MPEG4'
        r.ffmpeg.codec = 'H264'
        r.ffmpeg.constant_rate_factor = 'MEDIUM'
        r.ffmpeg.ffmpeg_preset = 'REALTIME'
        r.ffmpeg.gopsize = 18


def contact_sheet(n, outdir):
    frames = SHEET[n]
    paths = []
    for f in frames:
        SC.frame_set(f)
        p = os.path.join(outdir, 's%d_f%03d.png' % (n, f))
        SC.render.filepath = p
        bpy.ops.render.render(write_still=True)
        paths.append(p)
    imgs = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        imgs.append(a.reshape(h, w, 4))
        bpy.data.images.remove(im)
    h, w = imgs[0].shape[:2]
    cols, rows, pad = 4, 2, 4
    sheet = np.ones(((h + pad) * rows, (w + pad) * cols, 4), np.float32)
    for i, a in enumerate(imgs):
        rr, cc = i // cols, i % cols
        y0 = (rows - 1 - rr) * (h + pad)
        sheet[y0:y0 + h, cc * (w + pad):cc * (w + pad) + w] = a
    out = bpy.data.images.new('sheet%d' % n, sheet.shape[1], sheet.shape[0])
    out.pixels.foreach_set(sheet.ravel())
    out.filepath_raw = os.path.join(outdir, 'sheet_%d.png' % n)
    out.file_format = 'PNG'
    out.save()
    for p in paths:
        os.remove(p)


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    scenes = [int(x) for x in argv[0].split(',')] if argv else list(range(1, 10))
    test = 'test' in argv
    outdir = os.path.abspath(argv[argv.index('out') + 1]) if 'out' in argv else HERE
    for n in scenes:
        t0 = time.time()
        reset()
        SCENES[n]()
        setup_render(test)
        tb = time.time() - t0
        if test:
            contact_sheet(n, outdir)
        else:
            SC.render.filepath = os.path.join(outdir, '장면%d.mp4' % n)
            bpy.ops.render.render(animation=True)
        print('PREVIZ scene %d build %.1fs total %.1fs' % (n, tb, time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
