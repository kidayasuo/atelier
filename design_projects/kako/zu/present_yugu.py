# -*- coding: utf-8 -*-
VERSION = 'present_yugu 2026-12-06 13:20'     # 版（直すたびに、そのときの時刻に）
"""育ち舎架構プレゼン.ai の3枚目（1階平面）・4枚目（2階平面）の遊具の線を、西館のモデルの遊具（gh/yugu.py）から描く（12-06）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_yugu.py', encoding='utf-8').read())

図として描く（ユーザー 12-05：CAD の出力そのままにしない。12-06：図は全て Rhino から）：
  2階（4枚目、2FL+1000 で切る）：遊具はみな切る高さより下。上から見て、高い物が低い物を隠す（隠れる線は描かない）。
    通路・踊り場・段・デッキ・ついたて・すべり台＝外形、手すり＝二本線（厚さ30）、吊り橋＝外形と縁綱、
    ネット＝上の縁（鋼の輪）と下の口、はしご＝二本の縦材と段。
  1階（3枚目、FL+1500 で切る）：切る高さより上の通路・輪・踊り場・吊り橋は破線（上部）。
    切る高さを通る物（ついたて・はしご・すべり台・ネット）は切り口、下の物（デッキ・家具階段・穴の縁）は外形。
出力：zu/data/present_yugu1F.json・present_yugu2F.json（紙の mm、左上が原点・下へ y）。線は {cls, pts, closed}。
  cls：out（外形）・rail（手すり）・thin（細い線）・up（上部の破線）・cut（切り口の線）・fill（切り口の塗り）・white（白い塗り）
2階は exec の前に ZU_FLOOR = 2 とする。
"""
import json, math
import Rhino.Geometry as rg
from shapely.geometry import Point, Polygon, LineString, MultiLineString
from shapely.ops import unary_union

ATE = '/Users/kida/Developer/atelier/'
ZU_DIR = ATE + 'kadai/kako/zu/'
FLOOR = globals().get('ZU_FLOOR', 1)
FL2 = 3260.0
ZCUT = 1500.0 if FLOOR == 1 else FL2 + 1000.0
SHIFT = (19.0, -4.93) if FLOOR == 1 else (9.28, -7.06)     # present_plan.py と同じ

MYVER = VERSION
exec(open(ATE + 'kadai/kako/gh/run.py', encoding='utf-8').read())
V = json.load(open(ATE + 'kadai/sodachiya/drawings/sodachiya_plan%dF_1-100_views.json' % FLOOR, encoding='utf-8'))
M = V['views'][0]['model_to_paper']


def paper(p):
    x, y = p
    return [round(M['a'] * x + M['b'] * y + M['c'] + SHIFT[0], 3), round(M['d'] * x + M['e'] * y + M['f'] + SHIFT[1], 3)]


Y = build(['yugu'])['yugu']
log_ = [MYVER, str(Y['log']).split('\n')[0]]
CW_H, LOW_H, STEP_N, RAIL, RAIL_T = Y['CW_H'] * 1000, Y['LOW_H'] * 1000, Y['STEP_N'], Y['RAIL'] * 1000, Y['RAIL_T'] * 1000
COLS = Y['COLS']

# ---- 平面の形と上端の高さ（上から見る）
polys = []                                           # (形, 上端, 下端, cls)
polys.append((Y['HI'].difference(COLS), CW_H, CW_H - 100, 'out'))
polys.append((Y['RING'].union(Y['SHORT']).difference(COLS), CW_H, CW_H - 100, 'out'))
for k, s in enumerate(Y['STEPS']):
    z = CW_H - (CW_H - LOW_H) * (k + 1) / STEP_N
    polys.append((s.difference(COLS), z, z - 100, 'out'))
polys.append((Y['low'].union(Y['LAND']).difference(COLS), LOW_H, LOW_H - 100, 'out'))
# 手すり（yugu.py と同じ作り方）
for g, h in Y['pieces']:
    e_ = Y['WALK'].boundary.intersection(g.buffer(5)).difference(Y['skip'])
    if e_.is_empty:
        continue
    strip = e_.buffer(RAIL_T / 2, cap_style=2).intersection(g.buffer(1)).intersection(Y['WALK']).difference(COLS)
    for p in getattr(strip, 'geoms', [strip]):
        if p.area > RAIL_T * 150:
            polys.append((p, h * 1000 + RAIL, h * 1000, 'rail'))
# 吊り橋（網の床。高さは真ん中で）
B0, B1, BR_W = Y['B0'], Y['B1'], Y['BR_W'] * 1000
bridge = LineString([B0, B1]).buffer(BR_W / 2, cap_style=2)
polys.append((bridge, (CW_H + LOW_H) / 2 - Y['BR_SAG'] * 1000, LOW_H - Y['BR_SAG'] * 1000, 'out'))
# すべり台
S0, S1, SLW = Y['S0'], Y['S1'], Y['SL_W'] * 1000
slide = LineString([S0, S1]).buffer(SLW / 2, cap_style=2)
polys.append((slide, LOW_H + 200, Y['SL_Z1'] * 1000, 'out'))
# デッキ・家具階段・ついたて
u0, u1, e0, e1, h = Y['DECK']
polys.append((Y['region'](u0, u1, e0, e1).intersection(Y['ROOM']).difference(COLS), h * 1000, 0.0, 'out'))
u0, u1, e0, e1, hs = Y['DSTEP']
for k, h in enumerate(hs):
    ua, ub = u0 + (u1 - u0) * k / len(hs), u0 + (u1 - u0) * (k + 1) / len(hs)
    polys.append((Y['region'](ua, ub, e0, e1).intersection(Y['ROOM']), h * 1000, 0.0, 'out'))
u0, u1, e, t, h, er = Y['SCREEN']
scr = Y['region'](u0, u1, e, e + t).intersection(Y['ROOM']).union(
    Y['region'](u0, u0 + t, er, e + t).intersection(Y['ROOM']).difference(COLS))
polys.append((scr, h * 1000, 0.0, 'out'))
polys.append((Y['SOFT'], Y['SOFT_T'] * 1000, 0.0, 'thin'))       # やわらかい床（デッキの縁の下）

# ---- 線だけの物（高さ付き）
lines = []                                           # (線, 高さ, cls)
NC = Y['NC']
rim = Point(NC).buffer(Y['RIM_R'] * 1000, resolution=64).exterior
lines.append((rim, CW_H, 'out'))
lines.append((Point(NC).buffer(Y['RIM_R'] * 1000 + 40, resolution=64).exterior, CW_H, 'thin'))
lines.append((Point(NC).buffer(Y['NET_BR'] * 1000, resolution=32).exterior, Y['NET_BH'] * 1000, 'thin'))
pit = Point(NC).buffer(Y['PIT_R'] * 1000, resolution=64).exterior
ex, ey = Y['ex'], Y['ey']
hx, hy = -ey * BR_W / 2, ex * BR_W / 2
for s in (1, -1):                                    # 吊り橋の縁綱
    lines.append((LineString([(B0[0] + hx * s, B0[1] + hy * s), (B1[0] + hx * s, B1[1] + hy * s)]), (CW_H + LOW_H) / 2 + 900, 'thin'))
wd = Y['wd']
for s in (1, -1):                                    # すべり台の立ち上がりの内の面
    o = (wd[0] * (SLW / 2 - 30) * s, wd[1] * (SLW / 2 - 30) * s)
    lines.append((LineString([(S0[0] + o[0], S0[1] + o[1]), (S1[0] + o[0], S1[1] + o[1])]), LOW_H + 200, 'thin'))
top, base, la, LADW = Y['top'], Y['base'], Y['la'], Y['LAD_W'] * 1000
hx2, hy2 = -math.sin(la) * LADW / 2, math.cos(la) * LADW / 2
for s in (1, -1):
    lines.append((LineString([(base[0] + hx2 * s, base[1] + hy2 * s), (top[0] + hx2 * s, top[1] + hy2 * s)]), LOW_H, 'out'))
nr = int(round(Y['LOW_H'] / Y['LAD_RUNG']))
for k in range(1, nr):
    tt = k / float(nr)
    x, y = base[0] + (top[0] - base[0]) * tt, base[1] + (top[1] - base[1]) * tt
    lines.append((LineString([(x + hx2, y + hy2), (x - hx2, y - hy2)]), tt * LOW_H, 'thin'))

out = []


def emit(geom, cls, closed=False):
    gs = list(getattr(geom, 'geoms', [geom]))
    for g in gs:
        if g.is_empty:
            continue
        if g.geom_type == 'Polygon':
            for ring in [g.exterior] + list(g.interiors):
                out.append({'cls': cls, 'pts': [paper(q) for q in ring.coords], 'closed': True})
        elif g.geom_type in ('LineString', 'LinearRing'):
            if g.length < 5:
                continue
            out.append({'cls': cls, 'pts': [paper(q) for q in g.coords], 'closed': closed and g.is_ring})
        elif hasattr(g, 'geoms'):
            emit(g, cls, closed)


def merged(b):
    """境界の線をつないで長い線に"""
    from shapely.ops import linemerge
    try:
        return linemerge(b) if b.geom_type == 'MultiLineString' else b
    except Exception:
        return b


if FLOOR == 2:
    # 上から見て、上端が高い物が低い物を隠す（網の床・ネットは透けるので隠さない）
    opaque = [(g, zt) for g, zt, zb, c in polys]
    for g, zt, zb, c in polys:
        hide = unary_union([g2 for g2, z2 in opaque if z2 > zt + 1 and g2.intersects(g)] or [Polygon()])
        emit(merged(g.boundary.difference(hide)), c)
    for ln, z, c in lines:
        hide = unary_union([g2 for g2, z2 in opaque if z2 > z + 1 and g2.intersects(ln)] or [Polygon()])
        emit(merged(ln.difference(hide)), c, closed=True)
    hide = unary_union([g2 for g2, z2 in opaque if g2.intersects(pit)] or [Polygon()])
    emit(merged(pit.difference(hide)), 'thin', closed=True)
else:
    # 1階：切る高さより上は破線（上部、外形の和だけ）、通る物は切り口、下の物は外形
    emit(Polygon(pit.coords), 'white')             # 穴（床の色を白く抜く、いちばん後ろ）
    above = unary_union([g for g, zt, zb, c in polys if zb > ZCUT and c == 'out'] + [bridge])
    emit(merged(above.boundary), 'up')
    emit(rim, 'up', closed=True)
    below = [(g, zt, c) for g, zt, zb, c in polys if zt <= ZCUT and c in ('out', 'thin')]
    for g, zt, c in below:
        hide = unary_union([g2 for g2, z2, c2 in below if z2 > zt + 1 and g2.intersects(g)] or [Polygon()])
        emit(merged(g.boundary.difference(hide)), c)
    # ついたて：切り口
    emit(scr, 'fill')
    # すべり台：上面の高さが ZCUT を通る所で切る。下の部分は外形、切り口は線
    L_ = math.hypot(S1[0] - S0[0], S1[1] - S0[1])
    z0s, z1s = LOW_H, Y['SL_Z1'] * 1000
    tc = (z0s - ZCUT) / (z0s - z1s)
    if 0 < tc < 1:
        C = (S0[0] + (S1[0] - S0[0]) * tc, S0[1] + (S1[1] - S0[1]) * tc)
        low_sl = LineString([C, S1]).buffer(SLW / 2, cap_style=2)
        emit(merged(low_sl.boundary), 'out')
        for s in (1, -1):
            o = (wd[0] * (SLW / 2 - 30) * s, wd[1] * (SLW / 2 - 30) * s)
            emit(LineString([(C[0] + o[0], C[1] + o[1]), (S1[0] + o[0], S1[1] + o[1])]), 'thin')
        ux, uy = (S1[0] - S0[0]) / L_, (S1[1] - S0[1]) / L_
        emit(LineString([(C[0] - uy * SLW / 2, C[1] + ux * SLW / 2), (C[0] + uy * SLW / 2, C[1] - ux * SLW / 2)]), 'cut')
    # はしご：縦材の切り口（φ50）と、切る高さより下の段
    tc = ZCUT / LOW_H
    for s in (1, -1):
        c = (base[0] + (top[0] - base[0]) * tc + hx2 * s, base[1] + (top[1] - base[1]) * tc + hy2 * s)
        emit(Point(c).buffer(25, resolution=8), 'fill')
        emit(LineString([(base[0] + hx2 * s, base[1] + hy2 * s), (c[0], c[1])]), 'out')
    for k in range(1, nr):
        tt = k / float(nr)
        if tt * LOW_H < ZCUT:
            x, y = base[0] + (top[0] - base[0]) * tt, base[1] + (top[1] - base[1]) * tt
            emit(LineString([(x + hx2, y + hy2), (x - hx2, y - hy2)]), 'thin')
    # ネット：ZCUT で切った輪（切り口）と下の口
    tt = (ZCUT / 1000 - Y['NET_BH']) / (Y['CW_H'] - Y['NET_BH'])
    rc = (Y['NET_BR'] + (Y['RIM_R'] - Y['NET_BR']) * tt ** 1.6) * 1000
    emit(Point(NC).buffer(rc, resolution=64).exterior, 'cut', closed=True)
    emit(Point(NC).buffer(Y['NET_BR'] * 1000, resolution=32).exterior, 'thin', closed=True)
    emit(pit, 'out', closed=True)

json.dump({'items': out, 'zcut': ZCUT, 'version': MYVER, 'stump': paper(Y['P'](Y['STUMP'][0], Y['STUMP'][1])), 'stump_r': Y['STUMP'][2] * 1000 * math.hypot(M['a'], M['b'])}, open(ZU_DIR + 'data/present_yugu%dF.json' % FLOOR, 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter
print(log_, len(out), dict(Counter(o['cls'] for o in out)))
