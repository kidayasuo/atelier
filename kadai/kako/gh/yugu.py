# -*- coding: utf-8 -*-
#! python 3
# r: shapely==2.0.6
VERSION = 'yugu 2026-12-06 13:10'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
遊戯室の遊具（キャットウォーク・輪の通路・摺鉢ネット・短い橋・吊り橋・踊り場・はしご・すべり台・デッキ・ついたて）。

寸法は育ち舎の play.json（kadai/sodachiya/data/play.json、遊戯室のスレッドの決定）。位置は西館（kako）の壁と、
11-16の決定（摺鉢ネットの中心はスパン15の真ん中・東から4.35、踊り場は東から6.4・φ1.9・h2.0、
短い橋0.55・吊り橋）。「東から」e は東の壁の内の面（v−1.05、半径 RW+1050）から西へ（m）。
u は南の妻から北へ（m、架構 k は u＝3(k−1)、半径 RW の円弧の長さ）。
育ち舎の「東から」w は v−0.9 から測るので、e＝w−0.15（同じ所）。

入力  inner（外壁の内の面の曲線、平面）・cols（柱の Brep の並び、通路の床を抜く）
出力  catwalk・ring・bridge・landing・rails・net・ladder・slide・deck・screen・pit・soft・log
"""
import math
import Rhino.Geometry as rg
from shapely.geometry import Point, Polygon, LineString, MultiPolygon
from shapely.ops import unary_union

CX, CY, RW = 194662.93237, -41348.26335, 205017.7
TH = math.atan2(-65173.47495 - CY, -8965.4788 - CX)
E0 = RW + 1050.0                       # 東の壁の内の面の半径（e＝0）

# ---- 寸法（m。育ち舎の play.json と 11-16 の決定）
CW_H, CW_W, CW_T, RAIL, RAIL_T = 3.0, 0.9, 0.1, 1.1, 0.03          # キャットウォーク h3.0・幅0.9・床の厚さ・手すり h1.1・厚さ30
CW_U0 = 36.0                                                       # 東のキャットウォークの南の端（k13 の東の柱の芯）
STEP_N, STEP_RUN = 5, 0.3                                          # 段：5段（蹴上げ0.2・踏み面0.3）で 3.0→2.0
LOW_H = 2.0
NET_C, RIM_R, RING_R, NET_BR, NET_BH = (43.5, 4.35), 2.1, 2.9, 0.3, 0.15   # 11-16：スパン15の真ん中・東から4.35
PIT_R = 1.6
LAND_R = 0.95                                                      # 踊り場 φ1.9、h2.0（11-16）
BR_W, BR_SAG = 0.9, 0.3                                            # 吊り橋 幅0.9、真ん中が0.3垂れる
LAD_W, LAD_RUN, LAD_RUNG = 0.6, 0.86, 0.2                         # はしご 幅0.6、水平の長さ（育ち舎のはしごと同じ傾き）、段0.2
SL_W, SL_L, SL_Z1, SL_WALL = 0.6, 3.19, 0.35, 0.2                  # すべり台 幅0.6・水平の長さ・下端の高さ・壁とのあき（いちばん小さく。柱に当たれば広げる）
DECK = (36.2, 39.4, 0.10, 2.45, 1.2)                               # デッキ（育ち舎 w0.25〜2.6）
DSTEP = (35.0, 36.2, 0.25, 2.25, (0.3, 0.6, 0.9))                  # 家具階段（育ち舎 w0.4〜2.4）
SCREEN = (45.1, 48.1, 1.35, 0.12, 2.4, 0.0)                        # ついたて（育ち舎 w1.5、返しは壁まで）
SOFT_M, SOFT_FROM, SOFT_T = 1.5, 0.6, 0.03                         # デッキの縁の下のやわらかい床：縁から1.5、0.6より高い段だけ、厚さ30（育ち舎 10-28）
STUMP = (32.0, 7.45, 3.3)                                          # 切り株のやわらかい床（育ち舎 u32・w7.6、φ6.6）。重ねない
STAIR_BOX = (29.9, 33.1, -1.15, 5.37)                              # 階段の箱（育ち舎の範囲）。重ねない

log = [VERSION]


def P(u, e):
    t = TH - u * 1000.0 / RW
    r = E0 + e * 1000.0
    return (CX + r * math.cos(t), CY + r * math.sin(t))


def UE(x, y):
    t = math.atan2(y - CY, x - CX)
    t = t + 2 * math.pi * round((TH - t) / (2 * math.pi))
    return (TH - t) * RW / 1000.0, (math.hypot(x - CX, y - CY) - E0) / 1000.0


def region(u0, u1, e0, e1, n=40):
    """u・e の範囲（扇形の一部）"""
    a = [P(u0 + (u1 - u0) * i / n, e0) for i in range(n + 1)]
    b = [P(u1 - (u1 - u0) * i / n, e1) for i in range(n + 1)]
    return Polygon(a + b)


def circle(c, r):
    return Point(P(*c)).buffer(r * 1000.0, resolution=64)


def _loops(g):
    gs = list(g.geoms) if hasattr(g, 'geoms') else [g]
    out = []
    for p in gs:
        if p.is_empty or p.area < 1.0:
            continue
        out.append([list(p.exterior.coords)] + [list(h.coords) for h in p.interiors])
    return out


def prism(g, z0, z1):
    """平面の形 g（shapely）を z0〜z1 に押し出す"""
    res = []
    for loops in _loops(g):
        crvs = [rg.PolylineCurve([rg.Point3d(x, y, z0) for x, y in lp]) for lp in loops]
        fs = rg.Brep.CreatePlanarBreps(crvs, 0.01)
        if not fs:
            log.append('面ができない（%.0f, %.0f）' % loops[0][0])
            continue
        for f in fs:
            b = f.Faces[0].CreateExtrusion(rg.LineCurve(rg.Point3d(0, 0, z0), rg.Point3d(0, 0, z1)), True)
            if b is None:
                log.append('押し出せない（%.0f, %.0f）' % loops[0][0])
                continue
            res.append(b)
    return res


def box8(a, b, za, zb, half, t):
    """a→b（平面）の向きに幅 2×half の板。上面は za→zb、厚さ t（下へ）"""
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    nx, ny = -dy / L * half, dx / L * half
    pts = [rg.Point3d(a[0] + nx, a[1] + ny, za - t), rg.Point3d(b[0] + nx, b[1] + ny, zb - t),
           rg.Point3d(b[0] - nx, b[1] - ny, zb - t), rg.Point3d(a[0] - nx, a[1] - ny, za - t),
           rg.Point3d(a[0] + nx, a[1] + ny, za), rg.Point3d(b[0] + nx, b[1] + ny, zb),
           rg.Point3d(b[0] - nx, b[1] - ny, zb), rg.Point3d(a[0] - nx, a[1] - ny, za)]
    return rg.Brep.CreateFromBox(pts)


def rod(p0, p1, r):
    v = rg.Vector3d(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    pl = rg.Plane(rg.Point3d(*p0), v)
    return rg.Cylinder(rg.Circle(pl, r), v.Length).ToBrep(True, True)


# ---- 壁の内の面（部屋の形）と柱の足もと（h3.0 の高さで）
_c = getattr(inner, 'Value', inner)
ok, pl_ = _c.TryGetPolyline()
if ok:
    room_pts = [(p.X, p.Y) for p in pl_]
else:
    room_pts = [(p.X, p.Y) for p in (_c.PointAt(t) for t in _c.DivideByLength(50.0, True))]
ROOM = Polygon(room_pts).buffer(0)

colfoot = []
for b in (cols or []):
    b = getattr(b, 'Value', b)
    for z in (CW_H * 1000 - 50, LOW_H * 1000 - 50):
        cs = rg.Brep.CreateContourCurves(b, rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis))
        for c in cs or []:
            if c.IsClosed:
                q = [(p.X, p.Y) for p in (c.PointAt(t) for t in c.DivideByCount(64, True))]
                colfoot.append(Polygon(q).buffer(10))
COLS = unary_union(colfoot) if colfoot else Polygon()

# ---- キャットウォーク（12-06、ユーザー：今の壁と柱を前提に自然な形に）
# 東の柱・北の妻（k18）の柱は壁の内の面から0.3内へ出る。帯は壁から「柱の出＋0.9」にして、柱のところでも0.9通れるようにする。
# 帯の床の縁の材は柱から柱へ渡し（3 m）、柱が支える（11-11：壁沿いは壁か柱で支える）。
def _ue_box(g):
    q = [UE(x, y) for x, y in g.exterior.coords]
    return min(a for a, b in q), max(a for a, b in q), min(b for a, b in q), max(b for a, b in q)
cbox = [_ue_box(g) for g in (COLS.geoms if hasattr(COLS, 'geoms') else [COLS]) if not g.is_empty]
east_cols = [c for c in cbox if c[2] < 0.1 and c[3] < 1.0 and 35.0 < c[0] and c[1] < 50.0]   # 遊戯室の東の柱（k13〜k17。妻・角の柱は形が違う）
COL_D = max(c[3] for c in east_cols) if east_cols else 0.3           # 東の柱の出（壁の内の面から）
CW_D = COL_D + CW_W
log.append('キャットウォーク：壁から%.2f（柱の出%.2f＋%.1f）' % (CW_D, COL_D, CW_W))
BAND = ROOM.difference(ROOM.buffer(-CW_D * 1000, join_style=2))

# 段：東の帯の北の端、k17 と k18 の柱のあいだ（柱の間2.7 m に5段1.5 m が収まる）で 3.0→2.0。北の妻の帯は全部 h2.0。
# 北の妻の帯の柱の間（東の柱〜k18 の内の柱 約1.6 m、内の柱〜西の柱 約1.35 m）には5段が収まらない（セッション 12-06）
k17e = [c for c in east_cols if 47.0 < c[0] < 49.0]
STEP_U0 = (k17e[0][1] + 0.05) if k17e else 48.21
STEP_U1 = STEP_U0 + STEP_N * STEP_RUN
log.append('段：東の帯の u%.2f〜%.2f' % (STEP_U0, STEP_U1))
steps = [region(STEP_U0 + STEP_RUN * k, STEP_U0 + STEP_RUN * (k + 1), -0.5, CW_D + 0.5) for k in range(STEP_N)]


def wall_pt(u, e):
    q = Point(P(u, e))
    return ROOM.exterior.interpolate(ROOM.exterior.project(q))


def line_x(p1, p2, p3, p4):
    d = (p1.x - p2.x) * (p3.y - p4.y) - (p1.y - p2.y) * (p3.x - p4.x)
    a_ = p1.x * p2.y - p1.y * p2.x
    b_ = p3.x * p4.y - p3.y * p4.x
    return Point((a_ * (p3.x - p4.x) - (p1.x - p2.x) * b_) / d, (a_ * (p3.y - p4.y) - (p1.y - p2.y) * b_) / d)


# 踊り場：北西の角（北の妻と斜めの壁の出会う丸み R2000）に収め、北の妻・斜めの壁・k18 の西の柱で受ける
# （11-16：柱を立てない、壁・柱と上からの吊りで受ける）。11-16 の位置（東から6.4）は今の斜めの壁に約0.6食い込む
n1, n2 = wall_pt(51.0, 2.0), wall_pt(51.0, 3.5)                    # 北の妻の壁の線
d1, d2 = wall_pt(48.0, 8.4), wall_pt(46.5, 10.0)                   # 北西の斜めの壁の線（北東→南西）
V = line_x(n1, n2, d1, d2)                                         # 丸める前の角
OFF = ROOM.buffer(-LAND_R * 1000, join_style=1)
LCp = OFF.exterior.interpolate(OFF.exterior.project(V))
LC = (LCp.x, LCp.y)
LAND = Point(LC).buffer(LAND_R * 1000, resolution=64)
lu, le = UE(*LC)
log.append('踊り場：中心 u%.2f・東から%.2f（北西の角の丸みに接する）' % (lu, le))
sl_ = math.hypot(d2.x - d1.x, d2.y - d1.y)
sdir = ((d2.x - d1.x) / sl_, (d2.y - d1.y) / sl_)                  # 斜めの壁に沿って南西へ
n_in = (-sdir[1], sdir[0])
if not ROOM.contains(Point(d1.x + n_in[0] * 500, d1.y + n_in[1] * 500)):
    n_in = (-n_in[0], -n_in[1])                                    # 部屋の内へ向く

HI = BAND.intersection(region(CW_U0, STEP_U0, -0.5, CW_D + 0.5))
STEPS = [BAND.intersection(s) for s in steps]
low = BAND.intersection(region(STEP_U1, 52.0, -0.5, le))          # 段から北の妻に沿って踊り場まで（h2.0）

# ---- 輪の通路・ネット・短い橋・吊り橋
NC = P(*NET_C)
RING = circle(NET_C, RING_R).difference(circle(NET_C, RIM_R))
SHORT = region(NET_C[0] - BR_W / 2, NET_C[0] + BR_W / 2, CW_D - 0.02, NET_C[1]).difference(circle(NET_C, RING_R - 0.02))
dx, dy = LC[0] - NC[0], LC[1] - NC[1]
Lb = math.hypot(dx, dy)
ex, ey = dx / Lb, dy / Lb
B0 = (NC[0] + ex * RING_R * 1000, NC[1] + ey * RING_R * 1000)
B1 = (LC[0] - ex * LAND_R * 1000, LC[1] - ey * LAND_R * 1000)
log.append('短い橋：%.2f m' % (NET_C[1] - RING_R - CW_D))
log.append('吊り橋：%.2f m（輪の外の縁→踊り場の縁、芯で）' % (math.hypot(B1[0] - B0[0], B1[1] - B0[1]) / 1000))

T = CW_T * 1000
catwalk = prism(HI.difference(COLS), CW_H * 1000 - T, CW_H * 1000)
for k, s in enumerate(STEPS):
    z = (CW_H - (CW_H - LOW_H) * (k + 1) / STEP_N) * 1000
    catwalk += prism(s.difference(COLS), z - T, z)
catwalk += prism(low.difference(LAND).difference(COLS), LOW_H * 1000 - T, LOW_H * 1000)
ring = prism(RING.difference(COLS), CW_H * 1000 - T, CW_H * 1000) + prism(SHORT.difference(COLS), CW_H * 1000 - T, CW_H * 1000)
landing = prism(LAND.difference(COLS), LOW_H * 1000 - T, LOW_H * 1000)     # k18 の西の柱が縁を貫く

# 吊り橋（網の面）と縁綱（h0.9）
hx, hy = -ey * BR_W * 500, ex * BR_W * 500
G = []
for i in range(13):
    t = i / 12.0
    x, y = B0[0] + (B1[0] - B0[0]) * t, B0[1] + (B1[1] - B0[1]) * t
    z = CW_H * 1000 + (LOW_H - CW_H) * 1000 * t - BR_SAG * 1000 * 4 * t * (1 - t)
    G.append((x, y, z))
pts = [rg.Point3d(x + hx * s, y + hy * s, z) for s in (1, -1) for x, y, z in G]
bridge = [rg.NurbsSurface.CreateFromPoints(pts, 2, 13, 1, 3).ToBrep()]
for s in (1, -1):
    crv = rg.Curve.CreateInterpolatedCurve([rg.Point3d(x + hx * s, y + hy * s, z + 900) for x, y, z in G], 3)
    bridge += list(rg.Brep.CreatePipe(crv, 12, False, rg.PipeCapMode.Flat, True, 0.01, 0.01) or [])

# ---- 摺鉢ネット（上の縁 r2.1・h3.0 → 下の口 r0.3・h0.15）と穴（1階の床、r1.6）
grid = []
for i in range(17):
    t = i / 16.0
    rr = (NET_BR + (RIM_R - NET_BR) * t ** 1.6) * 1000
    z = (NET_BH + (CW_H - NET_BH) * t) * 1000
    grid += [rg.Point3d(NC[0] + rr * math.cos(a), NC[1] + rr * math.sin(a), z) for a in [2 * math.pi * j / 48 for j in range(49)]]
net = [rg.NurbsSurface.CreateFromPoints(grid, 17, 49, 3, 3).ToBrep()]
rim = Point(NC).buffer(RIM_R * 1000 + 40, resolution=64).difference(Point(NC).buffer(RIM_R * 1000, resolution=64))
net += prism(rim, CW_H * 1000 - 150, CW_H * 1000)
pit = prism(Point(NC).buffer(PIT_R * 1000, resolution=64).difference(Point(NC).buffer(PIT_R * 1000 - 50, resolution=64)), -450.0, 0.0)

# ---- はしご：踊り場の縁から床へ。吊り橋・すべり台・上の通路と重ならない向きのうち、部屋の広い所（輪と北の段のあいだ）へ向くもの
OPEN_C = P(47.0, 3.0)
busy = unary_union([HI, low, RING, SHORT] + STEPS).union(LineString([B0, B1]).buffer(BR_W * 500 + 50))
best = None
for deg in range(0, 360, 3):
    la_ = math.radians(deg)
    tp = (LC[0] + LAND_R * 1000 * math.cos(la_), LC[1] + LAND_R * 1000 * math.sin(la_))
    bs = (tp[0] + LAD_RUN * 1000 * math.cos(la_), tp[1] + LAD_RUN * 1000 * math.sin(la_))
    foot = LineString([tp, bs]).buffer(LAD_W * 500, cap_style=2)
    if not ROOM.buffer(-50).contains(foot) or foot.intersects(busy) or foot.intersects(COLS):
        continue
    want = math.atan2(OPEN_C[1] - LC[1], OPEN_C[0] - LC[0])
    sc = abs((la_ - want + math.pi) % (2 * math.pi) - math.pi)
    if best is None or sc < best[0]:
        best = (sc, la_, tp, bs)
if best is None:
    log.append('はしご：置ける向きが無い')
    best = (0, 0.0, LC, LC)
_, la, top, base = best
ang_br = math.degrees(math.acos(max(-1, min(1, math.cos(la) * ex + math.sin(la) * ey))))
log.append('はしご：吊り橋の向きから%.0f°' % ang_br)
hx2, hy2 = -math.sin(la) * LAD_W * 500, math.cos(la) * LAD_W * 500
ladder = []
for s in (1, -1):
    ladder.append(rod((base[0] + hx2 * s, base[1] + hy2 * s, 0), (top[0] + hx2 * s, top[1] + hy2 * s, LOW_H * 1000 + 100), 25))
nr = int(round(LOW_H / LAD_RUNG))
for k in range(1, nr):
    t = k / float(nr)
    x, y = base[0] + (top[0] - base[0]) * t, base[1] + (top[1] - base[1]) * t
    ladder.append(rod((x + hx2, y + hy2, t * LOW_H * 1000), (x - hx2, y - hy2, t * LOW_H * 1000), 15))

# ---- すべり台：踊り場から北西の斜めの壁に沿って南西へ（壁と柱をよけ、上端は踊り場の上面に合わせる）
d_lc = (LC[0] - d1.x) * n_in[0] + (LC[1] - d1.y) * n_in[1]     # 踊り場の中心と斜めの壁の線の距離
for k_ in range(20):                                 # 壁とのあきを、k17 の西の柱に当たらなくなるまで 50 ずつ広げる
    gap_ = SL_WALL + 0.05 * k_
    off = (gap_ + SL_W / 2) * 1000                   # 壁の線から滑り台の芯
    sh_ = off - d_lc
    t0 = math.sqrt(max(0.0, (LAND_R * 1000) ** 2 - sh_ ** 2))
    S0 = (LC[0] + n_in[0] * sh_ + sdir[0] * t0, LC[1] + n_in[1] * sh_ + sdir[1] * t0)
    S1 = (S0[0] + sdir[0] * SL_L * 1000, S0[1] + sdir[1] * SL_L * 1000)
    if not LineString([S0, S1]).buffer(SL_W * 500 + 20, cap_style=2).intersects(COLS):
        break
log.append('すべり台：斜めの壁とのあき %.2f' % gap_)
wd = (-n_in[0], -n_in[1])
slide = []
for b in [box8(S0, S1, LOW_H * 1000, SL_Z1 * 1000, SL_W * 500, 60)]:
    slide.append(b)
for s in (1, -1):
    o = (wd[0] * (SL_W * 500 - 15) * s, wd[1] * (SL_W * 500 - 15) * s)
    slide.append(box8((S0[0] + o[0], S0[1] + o[1]), (S1[0] + o[0], S1[1] + o[1]), LOW_H * 1000 + 200, SL_Z1 * 1000 + 200, 15, 200))
su, se = UE(*S1)
log.append('すべり台：下端 u%.2f・東から%.2f' % (su, se))

# ---- 手すり（h1.1、厚さ30）：通路の縁のうち、壁沿い・ネットの縁・橋・はしご・すべり台のつなぎを除く所
WALK = unary_union([HI, low, LAND, RING, SHORT] + STEPS).buffer(5, join_style=2).buffer(-5, join_style=2)
# 部分どうしの継ぎ目の細いすき間を閉じる（12-06、ユーザー：段の北の端で通路を横切る手すりが、通路の途中の扉に見えた）
skip = unary_union([ROOM.exterior.buffer(60), circle(NET_C, RIM_R + 0.01).exterior.buffer(30),
                    Point(B0).buffer(BR_W * 500 + 10), Point(B1).buffer(BR_W * 500 + 10),
                    Point(top).buffer(LAD_W * 500 + 10), Point(S0).buffer(SL_W * 500 + 10)])
rails = []
pieces = [(HI, CW_H), (RING.union(SHORT), CW_H), (low.union(LAND), LOW_H)] + [(s, CW_H - (CW_H - LOW_H) * (k + 1) / STEP_N) for k, s in enumerate(STEPS)]
for g, h in pieces:
    e_ = WALK.boundary.intersection(g.buffer(5)).difference(skip)
    if e_.is_empty:
        continue
    strip = e_.buffer(RAIL_T * 500, cap_style=2).intersection(g.buffer(1)).intersection(WALK)
    strip = unary_union([p for p in getattr(strip, 'geoms', [strip]) if p.area > RAIL_T * 1000 * 150])   # 150より短い切れ端は捨てる
    rails += prism(strip.difference(COLS), h * 1000, (h + RAIL) * 1000)

# ---- デッキ・家具階段・ついたて（育ち舎の寸法、位置は同じ所）
u0, u1, e0, e1, h = DECK
deck = prism(region(u0, u1, e0, e1).intersection(ROOM).difference(COLS), 0.0, h * 1000)
u0, u1, e0, e1, hs = DSTEP
for k, h in enumerate(hs):
    ua, ub = u0 + (u1 - u0) * k / len(hs), u0 + (u1 - u0) * (k + 1) / len(hs)
    deck += prism(region(ua, ub, e0, e1).intersection(ROOM), 0.0, h * 1000)
u0, u1, e, t, h, er = SCREEN
screen = prism(region(u0, u1, e, e + t).intersection(ROOM), 0.0, h * 1000)
screen += prism(region(u0, u0 + t, er, e + t).intersection(ROOM).difference(COLS), 0.0, h * 1000)

# デッキ・家具階段の落ちうる縁の下のやわらかい床（育ち舎 10-28 の決定。デッキ・階段・穴・切り株の床・階段の箱と重ねない）
u0, u1, e0, e1, h = DECK
DK = region(u0, u1, e0, e1)
su0, su1, se0, se1, hs = DSTEP
dst = [region(su0 + (su1 - su0) * k / len(hs), su0 + (su1 - su0) * (k + 1) / len(hs), se0, se1) for k in range(len(hs))]
DK_ALL = unary_union([DK] + dst)
DK_HI = unary_union([DK] + [g for g, hh in zip(dst, hs) if hh > SOFT_FROM])
stump_soft = Point(P(STUMP[0], STUMP[1])).buffer(STUMP[2] * 1000, resolution=48)
SOFT = (DK_HI.buffer(SOFT_M * 1000, join_style=3).intersection(ROOM).difference(DK_ALL.buffer(5))
        .difference(Point(NC).buffer(PIT_R * 1000, resolution=64)).difference(stump_soft).difference(region(*STAIR_BOX)).difference(COLS))
soft = prism(SOFT, 0.0, SOFT_T * 1000)

log = '\n'.join(log)
