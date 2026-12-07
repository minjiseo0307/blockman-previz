# -*- coding: utf-8 -*-
"""60초 가족드라마 — 13컷 콘티(최종본) 시네마틱 프리비즈

콘티_최종본_13컷 의 컷별 길이(1막 13초 · 2막 30.5초 · 3막 16.5초)로 각 컷을 새로 블로킹한다.
세트·조명·렌더·조립 도구는 film_15cuts.py 를 그대로 쓰고, 여기서는 컷 연출과 편집 목록만 정의한다.

사용:
  blender -b --factory-startup -P film_13cuts.py -- render K01,K02 <프레임폴더>
  blender -b --factory-startup -P film_13cuts.py -- test   K01,K02 <폴더>
  blender -b --factory-startup -P film_13cuts.py -- assemble <프레임폴더> <출력.mp4>
"""
import bpy, math, os, sys, glob, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import previz_blender as pv  # noqa: E402
import film_15cuts as F  # noqa: E402
from previz_blender import (R, hexc, bx, setk, mv, jump, keycol, osc, hdg, front, lie_q,  # noqa: E402
                            mvq, setq, getq, Char, Prop, Cam, walkman, spin, eat, earphones)


# ------------------------------------------------------------------ 1막
def K01(N):  # 3.5초 — 송이가 워크맨을 내민다
    F.light_2026()
    F.living_2026()
    sy = Char('SY', (1.9, 3.1, 0), 0)
    sy.pose_now(fwd=25)
    mj = Char('MJ46', (0.0, 1.95, 0), 0)
    mj.pose_now(fwd=30)
    bx('gbox', (0.36, 0.26, 0.12), (1.9, 3.78, 1.06), '#17A398')
    bx('glid', (0.37, 0.27, 0.03), (2.3, 3.8, 1.015), '#17A398')
    wm = walkman('wm')[0]
    rag = bx('rag', (0.15, 0.10, 0.03), (0.0, 2.45, 0.415), '#F2F2F2')
    osc(mj.waist, 'rotation_euler', 1, 1, 14, 0.0, R(6), 12)
    osc(rag, 'location', 0, 1, 14, 0.0, 0.15, 12)
    mj.lean(15, 22, fwd=0, side=0)
    sy.lean(1, 8, fwd=0)
    sy.face(6, 12, hdg(-1.9, -1.15))
    sy.go(10, 28, 0.77, 2.42)
    th = hdg(0.77, 0.47)
    mj.face(16, 26, th)
    sy.head(30, 34, tilt=5)
    mj.lean(37, 40, fwd=8)
    mj.head(37, 40, nod=-6)
    mj.lean(46, 54, fwd=10)
    mj.head(46, 54, nod=15)
    sy.head(46, 54, tilt=12)
    sy.lean(46, 54, fwd=-3)
    Prop(wm).fix(1, 2, (1.9, 3.78, 1.14), (90, 0, 0)).tr(2, 8, arc=0.06).att(8, 30, sy.chest, (0, 0.02, 0)) \
        .tr(30, 34).att(34, 40, sy.chest, (0, 0.2, 0)).tr(40, 45, ease='out').att(45, N, mj.chest, (0, 0.02, 0))
    pv.bake()
    c = Cam('A', 1, 32)
    c.key(1, (0.9, -2.6, 1.35), (0.9, 3.0, 0.95))
    c.key(N, (0.9, -2.2, 1.33), (0.9, 3.0, 0.95))
    F.dof(c, 5.6, dist=4.5)
    return 0.0


def K02(N):  # 2.5초 + 디졸브 핸들 — 재생
    F.light_2026()
    F.living_2026()
    th = hdg(0.77, 0.47)
    mj = Char('MJ46', (0.0, 1.95, 0), th)
    mj.pose_now(fwd=10, nod=15)
    wm, reels, play, stop = walkman('wm')

    def fiddle(f):
        if f <= 8:
            return Matrix.Rotation(R(8) * math.sin(2 * math.pi * f / 16.0), 4, 'Z')
        return Matrix.Identity(4)

    P = Prop(wm).att(1, N, mj.chest, (0, 0.02, 0), fn=fiddle)
    mv(play, 'location', 2, 9, 11, play.location.z - 0.01)
    spin(reels, 12, 22)
    pv.bake()
    W = P.M[11].to_translation()
    fr = front(th)
    rt = Vector((fr.y, -fr.x, 0))
    cp = W + fr * 0.6 + rt * 0.3 + Vector((0, 0, -0.22))
    lk = W + Vector((0, 0, 0.03))
    c = Cam('A', 1, 50)
    c.key(1, cp, lk, lens=50)
    c.key(14, cp, lk, lens=50)
    c.key(N, cp, lk, lens=88)
    F.dof(c, 2.0, obj=wm)
    return 0.0


def K03(N):  # 앞 핸들 6 + 7초 — 식탁 롱테이크, "안 돼." 뒤 1초 정적
    pv.world(hexc('#8F8A84'), 0.6)
    F.sun('sun', (0.35, -0.7, -0.55), '#D6E4F5', 2.6, 4)
    F.point('pendant', (0, 0, 1.5), '#FFC98A', 45, 0.12)
    scr = F.dining_1997()
    remote = bx('remote', (0.20, 0.06, 0.03), (0.42, -0.15, 0.735), '#2A2A2A')
    mj = Char('MJ17', (-0.75, 0, 0), -90)
    mj.sit_now(0.6)
    mh = Char('MH46', (0.75, 0, 0), 90)
    mh.sit_now(0.6)
    keycol(scr, 1, '#9FB8D9')
    keycol(scr, 46, '#9FB8D9', 'CONSTANT')
    keycol(scr, 47, '#DDDDDD', 'CONSTANT')
    keycol(scr, 48, '#FFD400')
    eat(mh, 1, 30, 22)
    mh.lean(31, 34, fwd=0)
    mh.lean(35, 44, twist=-25)
    mh.head(35, 44, turn=-35)
    mh.lean(49, 58, twist=0)
    mh.head(49, 58, turn=0)
    mh.head(59, 63, nod=15)
    eat(mh, 64, 99, 22)
    mh.head(100, 103, nod=23)        # "안 돼." — 고개를 들지 않고 딱 끄덕
    mh.lean(100, 103, fwd=6)
    eat(mh, 122, N, 27)              # 1초 정적 뒤 다시 묵묵히
    eat(mj, 1, 49, 18)
    mj.lean(50, 52, fwd=0)
    mj.head(50, 55, turn=50, nod=-8)
    mj.head(56, 72, turn=50, nod=-8)
    mj.head(73, 80, turn=0, nod=0)
    mj.lean(73, 80, fwd=8)
    mj.head(81, 84, tilt=5)
    mj.head(84, 88, tilt=0)
    mj.head(90, 94, tilt=5)
    mj.head(94, 98, tilt=0)
    mj.lean(115, 130, fwd=0)
    mj.head(115, 130, nod=15)
    Prop(remote).fix(1, 35, (0.42, -0.15, 0.735)).tr(35, 40, arc=0.05).att(40, 48, mh.chest, (0, 0.02, 0)) \
        .tr(48, 54).fix(54, N, (0.42, -0.15, 0.735))
    pv.bake()
    c = Cam('A', 1, 35)
    c.key(1, (0, -4.0, 1.1), (0, 0.5, 1.08))
    c.key(N, (0, -2.7, 1.1), (0, 0.5, 1.13))
    F.dof(c, 4.0)
    F.focus(c, 1, 4.0)
    F.focus(c, N, 2.7)
    return -0.2


# ------------------------------------------------------------------ 2막
def K04(N):  # 3.5초 — 갈라진 구두를 내려다보다 찬다
    F.entrance_lights(43, 48, 55, 58)
    door = F.entrance_1997()
    SY_ = 1.15
    mshoes = [bx('mshoe', (0.09, 0.24, 0.08), (x, SY_, 0.04), '#E6E6E6') for x in (-0.30, -0.18)]
    dshoes = [bx('dshoe', (0.11, 0.28, 0.10), (x, SY_, 0.05), '#4A2F1D') for x in (0.02, 0.16)]
    mj = Char('MJ17', (-0.32, 0.2, 0.15), 0)
    mj.go(1, 8, -0.28, 0.88, 0.0, interp=None, bob=False)
    mj.bob(1, 8)
    mj.face(15, 19, -25)
    mj.head(15, 19, nod=25)          # 아빠 구두를 내려다본다
    mj.kick(29, 31, 20)
    mj.kick(32, 36, 0)
    mj.head(33, 37, nod=0)
    mj.face(35, 38, 0)
    mj.go(37, 48, -0.1, 1.42)
    mv(door, 'rotation_euler', 2, 43, 48, R(70))
    mj.go(48, 54, -0.1, 2.25)
    mv(door, 'rotation_euler', 2, 55, 58, 0.0)
    mj.jump_to(59, y=9.0)
    for i, s in enumerate(mshoes):
        Prop(s).fix(1, 6, (-0.30 + 0.12 * i, SY_, 0.04)).tr(6, 14).att(14, N, mj.body, ((i * 2 - 1) * 0.075, 0.07, 0.04))
    Prop(dshoes[0]).fix(1, 31, (0.02, SY_, 0.05)).tr(31, 36).fix(36, N, (0.02, SY_, 0.05), (0, 0, 15))
    Prop(dshoes[1]).fix(1, 31, (0.16, SY_, 0.05)).tr(31, 40, arc=0.12, ease='out').fix(40, N, (0.33, 1.42, 0.055), (0, 90, 25))
    pv.bake()
    c = Cam('A', 1, 24)
    c.key(1, (0.12, 0.5, 0.16), (0.0, 1.6, 0.22))
    c.key(N, (0.12, 0.57, 0.16), (0.0, 1.6, 0.22))
    F.dof(c, 4.0, dist=0.7)
    return 0.1


def K05(N):  # 4.5초 + 핸들 — 1초 정지 후 구두를 신고 빛 속으로
    F.entrance_lights(52, 60)
    door = F.entrance_1997()
    dsh = [bx('dshoe', (0.11, 0.28, 0.10), (0, 0, 0), '#4A2F1D') for _ in range(2)]
    brief = bx('brief', (0.42, 0.24, 0.32), (0, 0, 0), '#3E3A36')
    kit = bx('kitbag', (0.55, 0.32, 0.42), (0, 0, 0), '#6B6B3A')
    mh = Char('MH46', (0.1, 0.05, 0.15), 5)
    mh.head(1, 6, nod=25)            # 흩어진 구두를 내려다본다 → 7~24 아무 반응 없이 정지
    mh.go(25, 38, 0.09, 0.95, 0.0, interp=None, bob=False)
    mh.lean(25, 32, fwd=30)
    mh.lean(38, 43, fwd=0)
    mh.head(36, 43, nod=0)
    mh.lean(42, 52, side=4)
    mv(door, 'rotation_euler', 2, 52, 60, R(140))
    mh.go(58, 75, 0.0, 2.3)
    mh.jump_to(76, y=9.0)
    Prop(dsh[0]).fix(1, 25, (0.02, 1.15, 0.05), (0, 0, 15)).tr(25, 38).att(38, N, mh.body, (-0.09, 0.08, 0.05))
    Prop(dsh[1]).fix(1, 25, (0.33, 1.42, 0.055), (0, 90, 25)).tr(25, 38).att(38, N, mh.body, (0.09, 0.08, 0.05))
    Prop(brief).fix(1, 38, (-0.5, 0.2, 0.31)).tr(38, 46, arc=0.12).att(46, N, mh.waist, (-0.38, 0.0, -0.1))
    Prop(kit).fix(1, 42, (-1.0, 0.2, 0.36)).tr(42, 52, arc=0.15).att(52, N, mh.waist, (0.45, 0.0, 0.42))
    pv.bake()
    c = Cam('A', 1, 30)
    c.key(1, (-0.15, -1.9, 1.45), (-0.1, 1.6, 0.8))
    c.key(42, (-0.15, -1.9, 1.45), (-0.1, 1.6, 0.8), interp='SINE', easing='EASE_IN')
    c.key(N, (-0.05, 1.3, 1.1), (-0.05, 2.7, 1.1))
    F.dof(c, 5.6, dist=2.1)
    return 0.0


def K06(N):  # 앞 핸들 4 + 3.5초 — 교실 패닝 → 클로즈 투샷
    pv.world(hexc('#B9B2A6'), 0.35)
    F.sun('sun', (-0.8, -0.15, -0.55), '#FFF1DA', 5.0, 2)
    F.classroom_1997()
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
    osc(js.neck, 'rotation_euler', 0, 1, 33, -R(2), R(4), 9, 0.25)
    js.head(34, 37, nod=0)
    js.head(38, 43, turn=-45)
    js.head(46, 49, turn=-28)
    js.head(49, 52, turn=-45)
    mj.head(52, 56, turn=40, nod=0)
    mj.head(56, 58, nod=14)
    mj.head(58, 60, nod=0)
    Prop(jear).att(1, 34, js.headobj, (js.hw / 2 + 0.015, 0, js.hh * 0.5)).tr(34, 38) \
        .att(38, N, js.chest, (0.08, 0.0, -0.04))
    pv.bake()
    c = Cam('A', 1, 28)
    c.key(1, (-2.2, 0.2, 1.7), (1.8, 2.8, 0.9), lens=28)
    c.key(8, (-2.2, 0.2, 1.7), (1.8, 2.8, 0.9), lens=28)
    c.key(44, (0.6, 1.5, 1.25), (1.1, 3.25, 1.05), lens=35)
    c.key(N, (0.66, 1.62, 1.24), (1.1, 3.25, 1.05), lens=35)
    F.dof(c, 2.8)
    F.focus(c, 1, 4.0)
    F.focus(c, 44, 1.85)
    return -0.1


def K07(N):  # 4초 — 눈 내리는 시내, 웃으며 걷는 둘 / 전경 아빠
    F.street_light()
    F.street_1997()
    mh, gu, paper, gshoe, snw, water, cloth = F.street_cast()
    JY, MY = 5.55, 5.97
    js = Char('JS', (-5.96, JY, 0), -90)
    mj = Char('MJ17', (-5.96, MY, 0), -90)
    jwm = walkman('jswm', True, parent=js.body, loc=(js.uw / 2 + 0.02, 0.0, 0.62), rot=(0, 0, 90))[0]
    bx('tangle', (0.03, 0.03, 0.03), (0.0, 0.03, -0.07), '#F5F5F5', parent=jwm, rot=(20, 30, 0))
    bx('tangle', (0.03, 0.03, 0.03), (0.03, 0.03, -0.10), '#F5F5F5', parent=jwm, rot=(-30, 10, 45))
    js.go(1, N, -2.02, JY)
    mj.go(1, N, -2.02, MY)
    for a, b in ((12, 26), (40, 54)):           # 서로 마주 보며 웃는다
        js.head(a, a + 6, turn=25, tilt=-6)
        js.head(b, b + 6, turn=0, tilt=0)
        mj.head(a, a + 6, turn=-25, tilt=6)
        mj.head(b, b + 6, turn=0, tilt=0)
        mj.lean(a + 2, a + 8, fwd=-5)
        mj.lean(a + 8, a + 14, fwd=0)
    osc(gu.waist, 'rotation_euler', 1, 1, N, 0.0, R(4), 18)
    osc(mh.waist, 'rotation_euler', 0, 1, N, -R(35), R(5), 4)
    Prop(cloth).att(1, N, mh.chest, (0, 0.03, -0.1))
    for i, (x0, x1, y) in enumerate(((6, 1, 18.5), (8, 3.5, 18.2))):
        e = Char('EX', (x0, y, 0), 90, lh=0.74 + 0.04 * i)
        e.go(1, N, x1, y)
    F.snow('snow', -1.0, 3.0, 16, 16, 9, 1600, 0.7, N)
    pv.bake()
    c = Cam('A', 1, 50)
    rot = (R(90), 0, R(35))
    c.key(1, (-2.18, -0.63, 1.2), rot=rot, interp='LINEAR')
    c.key(50, (0.54, -0.63, 1.2), rot=rot, interp='QUAD', easing='EASE_OUT')
    c.key(N, (1.15, -0.63, 1.2), rot=rot)
    F.dof(c, 2.8, dist=7.0)
    return -0.15


def K08(N):  # 6.5초 — 구두 → 틸트업 → 낮은 앵글, 끝까지 숙이는 고개
    F.street_light()
    F.street_1997()
    mh, gu, paper, gshoe, snw, water, cloth = F.street_cast()
    osc(gu.waist, 'rotation_euler', 1, 1, 70, 0.0, R(4), 18)
    osc(mh.waist, 'rotation_euler', 0, 1, 70, -R(35), R(6), 4)
    mh.lean(71, 73, fwd=20)
    mh.lean(74, 86, fwd=20)
    for f in (87, 94, 101, 108):
        mh.lean(f, f + 3, fwd=42)
        mh.lean(f + 3, min(f + 7, N), fwd=20)
    mv(gshoe, 'location', 1, 70, 71, 1.21)
    mv(gshoe, 'location', 1, 72, 78, 1.36)
    mv(paper, 'location', 2, 72, 79, paper.location.z - 0.3)
    mv(paper, 'location', 2, 90, 100, paper.location.z - 0.15)
    gu.head(72, 79, nod=10)
    gu.lean(72, 76, fwd=12)
    gu.lean(82, 92, fwd=0)
    osc(gu.waist, 'rotation_euler', 1, 92, N, 0.0, R(4), 18)
    for i in range(3):
        mv(snw, 'scale', i, 1, 50, 0.4)
        mv(water, 'scale', i, 6, 36, 1.0)
    Prop(cloth).att(1, 71, mh.chest, (0, 0.03, -0.1)).tr(71, 78, ease='in').fix(78, N, (-0.3, 1.22, 0.03))
    F.snow('snow', 0.5, 1.5, 10, 10, 7, 900, 0.7, N, seed=5)
    pv.bake()
    c = Cam('A', 1, 35)
    shoe = Vector((-0.35, 1.08, 0.08))
    c.key(1, (0.78, 1.49, 0.22), shoe)
    c.key(30, (0.78, 1.49, 0.22), shoe)
    c.key(60, (1.75, 2.35, 0.6), (-0.35, 1.5, 0.95))
    c.key(N, (1.68, 2.3, 0.6), (-0.35, 1.5, 0.95))
    F.dof(c, 2.8)
    F.focus(c, 1, 1.2)
    F.focus(c, 30, 1.2)
    F.focus(c, 60, 2.25)
    return -0.15


def K09(N):  # 8.5초 — 미정 1.5 ↔ 문호 1.5 ↔ 미정 1.5 → 외면 2 → 시점 1 → 항공 1
    F.street_light()
    F.street_1997()
    mh, gu, paper, gshoe, snw, water, cloth = F.street_cast()
    snw.scale = (0.4, 0.4, 0.4)
    water.scale = (1, 1, 1)
    JY, MY = 5.55, 5.97
    js = Char('JS', (-3.4, JY, 0), -90)
    mj = Char('MJ17', (-3.4, MY, 0), -90)
    walkman('jswm', True, parent=js.body, loc=(js.uw / 2 + 0.02, 0.0, 0.62), rot=(0, 0, 90))
    mj.go(1, 36, -1.46, MY)
    js.go(1, 36, -1.46, JY)
    mj.go(36, 39, -1.41, MY, interp=None, bob=False)
    js.go(36, 41, -1.33, JY, interp=None, bob=False)
    js.go(41, 45, -1.40, JY, interp=None, bob=False)
    mj.head(10, 18, turn=-30)
    mj.lean(38, 41, fwd=-5)          # 멈칫
    mj.head(38, 41, nod=-3)
    mj.head(70, 74, tilt=8, nod=5)   # 찌푸림
    osc(mh.waist, 'rotation_euler', 0, 1, 29, -R(35), R(4), 4)
    mh.head(30, 38, nod=-5, turn=20)  # 고개를 들어 눈이 마주친다 → 그대로 정지
    mh.lean(30, 38, fwd=25)
    js.head(82, 88, turn=40)
    js.head(86, 92, tilt=8)
    mj.lean(94, 96, fwd=-6)
    mj.head(94, 96, nod=-6)
    mj.head(97, 100, turn=30, tilt=0)
    mj.lean(100, 104, fwd=0)
    js.lean(100, 104, side=-10)
    js.head(100, 106, turn=10, tilt=0)
    xe = -1.41 + 1.6 * (N - 102) / 18.0
    mj.go(102, N, xe, MY)
    js.go(102, N, xe, JY)
    gu.sit(136, 140, 1.0)
    gu.face(139, 142, 90)
    gu.go(142, N, -2.0, 2.3)
    for i, (x0, x1, y) in enumerate(((-11.4, -0.42, 2.4), (12.7, 0.88, 3.8), (-8.8, 1.33, -0.6),
                                     (8.6, -2.38, -1.9), (-14.5, -1.83, 4.7))):
        e = Char('EX', (x0, y, 0), -90 if x1 > x0 else 90, lh=0.72 + 0.02 * i)
        e.go(1, N, x1, y)
    e6 = Char('EX', (-30.0, 2.6, 0), -90, lh=0.78)
    e6.jump_to(121, x=-0.6)
    e6.go(121, 133, 2.2, 2.6)
    e6.go(133, N, 5.0, 2.6)
    F.snow('snow', -0.5, 3.0, 18, 18, 12, 2600, 0.7, N, seed=7)
    pv.bake()
    a1 = Cam('A1', 1, 85)
    a1.key(1, (0.6, 5.85, 1.45), (-3.4, 5.85, 1.35), interp='LINEAR')
    a1.key(27, (2.04, 5.85, 1.45), (-1.96, 5.85, 1.35))
    F.dof(a1, 2.8, dist=4.0)
    a2 = Cam('A2', 28, 50)
    a2.key(28, (-1.75, 1.85, 1.0), (-0.35, 1.3, 0.8))
    a2.key(54, (-1.66, 1.81, 0.99), (-0.35, 1.3, 0.8))
    F.dof(a2, 2.8, dist=1.5)
    a3 = Cam('A3', 55, 85)
    a3.key(55, (2.54, 5.9, 1.45), (-1.41, 5.9, 1.35))
    a3.key(81, (2.46, 5.9, 1.45), (-1.41, 5.9, 1.35))
    F.dof(a3, 2.8, dist=3.9)
    b = Cam('B', 82, 40)
    b.key(82, (-2.9, 9.1, 1.5), (-1.2, 3.5, 0.95))
    b.key(102, (-2.9, 9.1, 1.5), (-1.2, 3.5, 0.95))
    b.key(117, None, rot=(pv.getv(b.o, 'rotation_euler', 0, 102), 0, pv.getv(b.o, 'rotation_euler', 2, 102) + R(8)))
    F.dof(b, 4.0, dist=3.4)
    cc = Cam('C', 118, 35)
    cc.key(118, (-0.05, 1.3, 0.98), (1.9, 5.8, 1.0))
    cc.key(135, (-0.05, 1.3, 0.98), (1.9, 5.8, 0.88))
    F.dof(cc, 5.6, dist=5.0)
    d = Cam('D', 136, 35)
    up = Vector((0.57, 0.82, 0)).normalized()
    ctr = Vector((-0.35, 1.0, 0)) + up * 1.2
    d.key(136, (ctr.x, ctr.y, 8.0), rot=(0, 0, R(-35)), interp='SINE', easing='EASE_IN')
    d.key(N, (ctr.x, ctr.y, 10.0), rot=(0, 0, R(-29)))
    return -0.15


# ------------------------------------------------------------------ 3막
def K10(N):  # 6초 — 방 고정 롱테이크: 해 질 녘 → 밤 → 아빠의 선물 (기존 10·11·12컷 통합)
    bg = pv.world(hexc('#7E726C'), 0.9)
    dusk = F.sun('dusk', (-0.3, -0.75, -0.35), '#FFA878', 3.0, 1.5)
    moon = F.sun('moon', F.MOON_TO, '#9DB2DD', 0.0, 1.5)
    fill = F.point('nightfill', (2.2, 1.2, 2.1), '#9DB2DD', 0.0, 0.8)
    rm = F.room_1997('#E2A27C')
    door, strip = rm['door'], rm['strip']
    F.blanket_obj(1.35)
    mj = Char('MJ17', (0.5, 1.22, 0.65), 0)
    mj.body.rotation_quaternion = lie_q((-1, 0, 0), (0, 1, 0), 0)
    mh = Char('MH46', (3.85, 0.55, 0), 90)
    for sgn in (-1, 1):
        sk = bx('sock', (0.10, 0.26, 0.05), (sgn * 0.08, 0.06, 0.025), '#3A3A3A', parent=mh.body)
        bx('wet', (0.04, 0.04, 0.04), (0, 0.1, 0.03), '#4FC3F7', parent=sk)
    gift = bx('gift', (0.36, 0.26, 0.12), (0, 0, 0), '#17A398')
    bx('lid', (0.37, 0.27, 0.03), (0, 0, 0.075), '#17A398', parent=gift)
    hs = F.spot('hallspot', (4.6, 0.7, 2.1), (-1.0, 0.0, -0.45), '#FFD9A0', 0.0, 40, 0.5, 0.2)
    # 같은 프레임 안에서 해 질 녘 → 밤
    setk(dusk, 'energy', -1, 8, 3.0)
    setk(dusk, 'energy', -1, 32, 0.0)
    setk(moon, 'energy', -1, 8, 0.0)
    setk(moon, 'energy', -1, 32, 5.0)
    setk(fill, 'energy', -1, 8, 0.0)
    setk(fill, 'energy', -1, 32, 40.0)
    pv.key_world(bg, 8, '#7E726C')
    pv.key_world(bg, 32, F.NIGHT_WORLD)
    keycol(rm['sky'], 8, '#E2A27C')
    keycol(rm['sky'], 32, '#22305A')
    # 아빠의 방문
    mv(door, 'rotation_euler', 2, 46, 56, R(40))
    mv(strip, 'scale', 0, 46, 56, 1.6)
    mv(strip, 'scale', 1, 46, 56, 0.25)
    setk(hs, 'energy', -1, 46, 0.0)
    setk(hs, 'energy', -1, 56, 220.0)
    mh.go(56, 61, 3.6, 0.55)
    mh.go(64, 68, 3.4, 0.55)
    mh.lean(66, 74, fwd=15)
    mh.head(66, 74, turn=-20, nod=10)
    mh.lean(75, 86, fwd=35)
    mh.lean(86, 90, fwd=0)
    mh.head(86, 90, turn=0, nod=0)
    mh.go(90, 98, 4.0, 0.55)
    mh.jump_to(99, x=9.0)
    mv(door, 'rotation_euler', 2, 94, N, 0.0)
    mv(strip, 'scale', 0, 94, N, 0.0)
    setk(hs, 'energy', -1, 94, 220.0)
    setk(hs, 'energy', -1, N, 0.0)
    mj.lift(80, 82, 0.01)            # 이불이 살짝 움찔 — 깨어 있다
    mj.lift(82, 84, 0.0)
    mj.head(100, 104, nod=-6)
    Prop(gift).att(1, 76, mh.chest, (0, 0.08, 0)).tr(76, 86).fix(86, N, (3.4, 1.6, 0.06), (0, 0, 90))
    pv.bake()
    # 전경: 벽 쪽 베개 머리맡에서 미정 너머로 문을 본다 → 초점이 미정 → 문 → 미정으로 옮겨 간다
    c = Cam('A', 1, 24)
    c.key(1, (0.16, 3.02, 0.82), (3.3, 0.85, 0.78))
    c.key(N, (0.16, 3.0, 0.82), (3.3, 0.85, 0.78))
    F.dof(c, 2.8)
    F.focus(c, 1, 0.55)
    F.focus(c, 42, 0.55)
    F.focus(c, 52, 3.4)
    F.focus(c, 98, 3.4)
    F.focus(c, 106, 0.55)
    return 0.25


def K11(N):  # 2.5초 — 상자 인서트
    F.night_light()
    F.room_1997()
    F.blanket_obj(1.0)
    g, lid = F.gift_box((3.4, 1.6, 0.06))
    mj = Char('MJ17', (3.0, 1.55, 0), -90)
    mj.sit_now(0.45)
    mj.pose_now(fwd=20, nod=20)
    mj.lean(1, 6, fwd=30)
    mv(lid, 'location', 2, 6, 11, 0.28)
    mv(lid, 'location', 1, 9, 16, -0.45)
    pv.bake()
    c = Cam('A', 1, 50)
    c.key(1, (3.25, 1.2, 0.8), (3.4, 1.6, 0.08))
    c.key(N, (3.28, 1.25, 0.77), (3.4, 1.6, 0.08))
    F.dof(c, 2.8, dist=0.83)
    return 0.35


def K12(N):  # 3초 + 오버랩 핸들 — 얼굴 → 눈물 → 워크맨
    F.night_light((0.7, -0.3, -0.6), 3.0)
    F.room_1997()
    F.gift_box((3.4, 1.6, 0.06), lid_on=False)
    mj = Char('MJ17', (2.85, 1.5, 0), 90)
    mj.sit_now(0.45)
    mj.pose_now(nod=20)
    wmA = walkman('wmA')[0]
    tear = bx('tear', (0.04, 0.04, 0.04), (0, 0, 0), '#4FC3F7')
    tear.scale = (0, 0, 0)
    mj.lift(3, 5, 0.02)
    mj.head(3, 8, nod=15)
    mj.lift(6, 10, 0.0)
    mj.head(30, 33, nod=20)
    for i in range(3):
        mv(tear, 'scale', i, 22, 27, 1.0)
    mv(tear, 'scale', 2, 44, 46, 0.3)
    wl = (0, mj.ud / 2 + 0.14, mj.uh - 0.07)

    def tremble(f):
        if 47 <= f <= 54:
            return Matrix.Rotation(R(1) * (1 if (f // 3) % 2 else -1), 4, 'Z')
        return Matrix.Identity(4)

    PA = Prop(wmA).att(1, N, mj.waist, wl, fn=tremble)
    eye = (-0.05, mj.hd / 2 + 0.012, mj.hh / 2 + 0.03)
    Prop(tear).att(1, 32, mj.headobj, eye).tr(32, 36, ease='lin') \
        .att(36, 37, mj.headobj, (eye[0], eye[1] + 0.01, 0.0)).tr(37, 44, ease='in') \
        .att(44, N, mj.waist, (wl[0], wl[1], wl[2] + 0.065))
    pv.bake()
    WA = PA.M[54].to_translation()
    fr = front(90)
    hc = Vector((2.85, 1.5, 0.45 * mj.lh + pv.GAP + mj.uh + pv.GAP + mj.hh / 2))
    eyeW = hc + Vector((0, -0.05, 0.02))
    c = Cam('A', 1, 50)
    c.key(1, hc + fr * 1.0 + Vector((0, 0, -0.07)), hc)
    c.key(6, hc + fr * 1.0 + Vector((0, 0, -0.07)), hc)
    c.key(24, eyeW + fr * 0.5 + Vector((0, 0, -0.02)), eyeW)
    c.key(32, eyeW + fr * 0.5 + Vector((0, 0, -0.02)), eyeW)
    end = WA + fr * 0.32 + Vector((0, 0, 0.02))
    c.key(46, end, WA)
    c.key(N, end, WA)
    F.dof(c, 2.0)
    F.focus(c, 1, 0.9)
    F.focus(c, 6, 0.9)
    F.focus(c, 24, 0.45)
    F.focus(c, 32, 0.45)
    F.focus(c, 46, 0.32)
    return 0.35


def K13(N):  # 앞 핸들 4 + 5초 — 현재 귀환, "아잇-아빠!!!"
    F.light_2026()
    F.living_2026()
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
    mv(play, 'location', 2, 12, 14, play.location.z - 0.01)
    mv(stop, 'location', 2, 12, 14, stop.location.z - 0.01)
    spin(reels, 1, 1, f_stop=15)
    mh.lean(24, 36, fwd=33)
    sy.go(30, 38, -1.15, 1.45)
    sy.face(30, 38, hdg(0.55, -0.25))
    m46.head(50, 52, nod=-10)
    m46.lean(53, 56, fwd=10)
    m46.face(55, 60, th - 60)
    th_cab = hdg(0.35, 1.0)
    m46.jump_to(61, x=1.55, y=3.15, heading=th_cab)
    m46.lean(65, 76, fwd=18)
    m46.go(77, 82, 0.9, 2.4)
    mv(gbox, 'location', 1, 65, 76, 3.80, interp='QUAD', easing='EASE_OUT')

    def wobble(f):
        if f < 32:
            return Matrix.Identity(4)
        upz = min(1.0, (f - 32) / 10.0) * 0.05
        return Matrix.Translation((0, 0, upz)) @ Matrix.Rotation(R(3) * (1 if (f // 3) % 2 else -1), 4, 'Y')

    Prop(bigbox).fix(1, N, tuple(bpos), (0, 0, face_mh), fn=wobble)
    PB = Prop(wmB).att(1, 61, m46.waist, (0, m46.ud / 2 + 0.14, m46.uh - 0.07)).tr(61, 66, arc=0.06) \
        .att(66, N, gbox, (0, 0, 0.08), (90, 0, 0))
    pv.bake()
    WB = PB.M[5].to_translation()
    frB = front(th)
    b1 = Cam('B1', 1, 50)
    b1.key(1, WB + frB * 0.32 + Vector((0, 0, 0.02)), WB)
    F.dof(b1, 2.0, obj=wmB)
    rgt = Vector((frB.y, -frB.x, 0))
    sh = Vector((1.3, 2.9, 1.3)) - rgt * 0.2
    look2 = Vector((-0.8, 1.3, 0.8))
    p2 = sh - frB * 0.6 - rgt * 0.3 + Vector((0, 0, 0.25))
    b2 = Cam('B2', 23, 35)
    b2.key(23, p2, look2)
    b2.key(60, p2 + (look2 - p2).normalized() * 0.18, look2)
    F.dof(b2, 4.0, dist=(look2 - p2).length)
    b3 = Cam('B3', 61, 40)
    b3.key(61, (2.35, 2.8, 1.3), (1.9, 3.68, 1.1))
    b3.key(70, (2.35, 2.8, 1.3), (1.9, 3.68, 1.1))
    b3.key(N, (2.31, 2.87, 1.29), (1.9, 3.68, 1.1))
    F.dof(b3, 2.8, dist=0.98)
    return 0.0


# ------------------------------------------------------------------ 편집 결정 목록 (13컷 콘티 최종본)
SHOTS = [
    ('K01', K01, 63, 0, 0, '1 현재·거실 풀샷 (0–3.5초)'),
    ('K02', K02, 45, 0, 6, '2 워크맨 클로즈업 → 줌인 (3.5–6초)'),
    ('K03', K03, 126, 6, 0, '3 식탁 롱테이크 (6–13초)'),
    ('K04', K04, 63, 0, 0, '4 현관 발·신발 (13–16.5초)'),
    ('K05', K05, 81, 0, 4, '5 현관문 정면 → 빛 (16.5–21초)'),
    ('K06', K06, 63, 4, 0, '6 교실 (21–24.5초)'),
    ('K07', K07, 72, 0, 0, '7 시내 트래킹 (24.5–28.5초)'),
    ('K08', K08, 117, 0, 0, '8 구두 → 틸트업 → 미디엄 (28.5–35초)'),
    ('K09', K09, 153, 0, 0, '9 교차 → 외면 → 시점 → 항공 (35–43.5초)'),
    ('K10', K10, 108, 0, 0, '10 방 고정 롱테이크 (43.5–49.5초)'),
    ('K11', K11, 45, 0, 0, '11 상자 인서트 (49.5–52초)'),
    ('K12', K12, 54, 0, 4, '12 얼굴 → 눈물 → 워크맨 (52–55초)'),
    ('K13', K13, 90, 4, 0, '13 현재 귀환 (55–60초)'),
]
TRANS = [('K02', 'K03', 12), ('K05', 'K06', 8), ('K12', 'K13', 8)]
GRADE = [
    (1, 108, 0.92, (1.0, 1.0, 1.01), (1.0, 1.0, 1.0), (1.02, 1.0, 0.98)),
    (109, 783, 0.72, (0.97, 1.0, 1.04), (1.02, 1.0, 0.97), (1.06, 1.0, 0.9)),
    (784, 990, 0.8, (0.95, 0.98, 1.06), (1.0, 1.0, 1.02), (1.0, 1.0, 1.04)),
    (991, 1080, 0.92, (1.0, 1.0, 1.01), (1.0, 1.0, 1.0), (1.02, 1.0, 0.98)),
]
F.SHOTS, F.TRANS, F.GRADE = SHOTS, TRANS, GRADE

# ------------------------------------------------------------------ 컷별 영상 → 최종 편집
# 컷마다: Blender 장면 생성 → 컷NN.blend 저장 → 렌더 → 컷NN.mp4(시대별 그레이딩·비네트)
# 최종: 컷01~13.mp4 를 VSE에 올려 디졸브·화이트 전환·오버랩·페이드로 60초 한 편으로 편집
ERA_GRADE = {  # 채도, lift, gamma, gain
    'now': (0.92, (1.0, 1.0, 1.01), (1.0, 1.0, 1.0), (1.02, 1.0, 0.98)),
    'day97': (0.72, (0.97, 1.0, 1.04), (1.02, 1.0, 0.97), (1.06, 1.0, 0.9)),
    'night97': (0.8, (0.95, 0.98, 1.06), (1.0, 1.0, 1.02), (1.0, 1.0, 1.04)),
}
ERA = {'K01': 'now', 'K02': 'now', 'K03': 'day97', 'K04': 'day97', 'K05': 'day97', 'K06': 'day97',
       'K07': 'day97', 'K08': 'day97', 'K09': 'day97', 'K10': 'night97', 'K11': 'night97',
       'K12': 'night97', 'K13': 'now'}


def cut_name(sid):
    return '컷%02d' % int(sid[1:])


def video_out(r, crf='HIGH'):
    r.image_settings.media_type = 'VIDEO'
    r.image_settings.file_format = 'FFMPEG'
    r.ffmpeg.format = 'MPEG4'
    r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = crf
    r.ffmpeg.ffmpeg_preset = 'GOOD'
    r.ffmpeg.gopsize = 18


def encode_cut(sid, frames_dir, out_mp4, N, vignette):
    enc = bpy.data.scenes.new('enc_' + sid)
    r = enc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.fps, r.fps_base = F.FPS, 1.0
    enc.frame_start, enc.frame_end = 1, N
    enc.view_settings.view_transform = 'Standard'
    enc.view_settings.look = 'None'
    r.use_sequencer = True
    video_out(r)
    se = enc.sequence_editor_create()
    files = sorted(glob.glob(os.path.join(frames_dir, '*.png')))
    if len(files) != N:
        raise RuntimeError('%s: %d frames (expected %d)' % (sid, len(files), N))
    s = se.strips.new_image(name='shot', filepath=files[0], channel=1, frame_start=1)
    for f in files[1:]:
        s.elements.append(os.path.basename(f))
    sat, lift, gamma, gain = ERA_GRADE[ERA[sid]]
    adj = se.strips.new_effect(name='grade', type='ADJUSTMENT', channel=2, frame_start=1, length=N)
    adj.color_saturation = sat
    cb = adj.modifiers.new(name='cb', type='COLOR_BALANCE').color_balance
    cb.lift, cb.gamma, cb.gain = lift, gamma, gain
    vg = se.strips.new_image(name='vignette', filepath=vignette, channel=3, frame_start=1)
    vg.frame_final_duration = N
    vg.blend_type = 'MULTIPLY'
    r.filepath = out_mp4
    bpy.ops.render.render(animation=True, scene=enc.name)
    bpy.data.scenes.remove(enc)


def make_cuts(ids, frames_root, cutdir):
    os.makedirs(cutdir, exist_ok=True)
    vignette = os.path.join(frames_root, 'vignette_%d.png' % os.getpid())
    F.make_vignette(vignette)
    for shot in SHOTS:
        sid = shot[0]
        if sid not in ids:
            continue
        t0 = time.time()
        name = cut_name(sid)
        N, ex = F.build(shot)
        F.setup_film(ex)
        sc = pv.SC
        r = sc.render
        # 1) Blender 파일 저장 — 열면 카메라 전환(마커)까지 그대로, Render Animation 하면 MP4로 나온다
        video_out(r)
        r.filepath = '//%s_blender_' % name
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(cutdir, name + '.blend'), copy=True)
        # 2) 렌더 — 카메라 구간별로 따로(컷 경계에서 모션블러 번짐 방지)
        r.image_settings.media_type = 'IMAGE'
        r.image_settings.file_format = 'PNG'
        r.image_settings.color_mode = 'RGB'
        r.image_settings.compression = 15
        ranges = F.cam_ranges(N)
        sc.timeline_markers.clear()
        d = os.path.join(frames_root, sid)
        os.makedirs(d, exist_ok=True)
        for p in glob.glob(os.path.join(d, '*.png')):
            os.remove(p)
        for (f0, f1, cam) in ranges:
            sc.camera = cam
            sc.frame_start, sc.frame_end = f0, f1
            r.filepath = os.path.join(d, 'f_')
            bpy.ops.render.render(animation=True)
        # 3) 컷 영상
        encode_cut(sid, d, os.path.join(cutdir, name + '.mp4'), N, vignette)
        print('CUT %s %d frames %.1fs' % (sid, N, time.time() - t0), flush=True)


def final_edit(cutdir, out):
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.fps, r.fps_base = F.FPS, 1.0
    sc.frame_start, sc.frame_end = 1, F.TOTAL
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    r.use_sequencer = True
    video_out(r)
    se = sc.sequence_editor_create()
    st = se.strips
    black = st.new_effect(name='black', type='COLOR', channel=1, frame_start=1, length=F.TOTAL)
    black.color = (0, 0, 0)
    pos = 1
    strips = {}
    for i, shot in enumerate(SHOTS):
        sid, _, L, hin, hout, _ = shot
        path = os.path.join(cutdir, cut_name(sid) + '.mp4')
        s = st.new_movie(name=sid, filepath=path, channel=2 + (i % 2), frame_start=pos - hin)
        if s.frame_final_duration != L + hin + hout:
            raise RuntimeError('%s: %d frames (expected %d)' % (sid, s.frame_final_duration, L + hin + hout))
        strips[sid] = s
        pos += L
    if pos - 1 != F.TOTAL:
        raise RuntimeError('total %d' % (pos - 1))
    for a, b, T in TRANS:
        B = strips[b]
        st.new_effect(name='x_' + b, type='CROSS', channel=4, frame_start=B.frame_final_start, length=T,
                      input1=strips[a], input2=B)
    first, last = strips[SHOTS[0][0]], strips[SHOTS[-1][0]]
    first.blend_alpha = 0.0
    first.keyframe_insert('blend_alpha', frame=1)
    first.blend_alpha = 1.0
    first.keyframe_insert('blend_alpha', frame=F.FADE_IN)
    last.blend_alpha = 1.0
    last.keyframe_insert('blend_alpha', frame=F.TOTAL - F.FADE_OUT)
    last.blend_alpha = 0.0
    last.keyframe_insert('blend_alpha', frame=F.TOTAL)
    # 편집 프로젝트도 저장 — Blender 비디오 편집기에서 컷 배치·전환을 그대로 열어 볼 수 있다
    r.filepath = out
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(cutdir, '최종편집.blend'), copy=True)
    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print('FINAL edit %.1fs' % (time.time() - t0), flush=True)


if __name__ == '__main__':
    argv = sys.argv[sys.argv.index('--') + 1:]
    P = os.path.abspath  # 상대 경로(.\폴더)도 받도록 — Blender는 상대 경로를 다른 기준으로 해석한다
    if argv[0] == 'render':
        F.render_shots(set(argv[1].split(',')), P(argv[2]))
    elif argv[0] == 'test':
        F.test_shots(set(argv[1].split(',')), P(argv[2]))
    elif argv[0] == 'assemble':
        F.assemble(P(argv[1]), P(argv[2]))
    elif argv[0] == 'cuts':
        make_cuts(set(argv[1].split(',')), P(argv[2]), P(argv[3]))
    elif argv[0] == 'final':
        final_edit(P(argv[1]), P(argv[2]))
