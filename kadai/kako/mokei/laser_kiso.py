"""構造模型（1/50）：基礎（底板・立ち上がり・床の板・柱の台）と、架構の間隔の駒（治具）のレーザーのデータ（模型係）。

入力：data/plan.json（Rhino の Grasshopper：部品 kabe の inner＝壁の内の面の閉じた線、kakou の rays＝架構の線、2026-11-30 朝）
      data/kakou_flat.json（柱の位置。kakou 2026-11-29 19:29）
決まり（../kettei.md 11-29）：底板の上面 FL−600（模型 −12）、外周の立ち上がりは上面 FL、外の面は壁の内の面から 100 外、内の面は 400 内。
      架構の線ごとに地中梁（幅 400）、上面は FL−床の厚さ（約 −129、模型 −3）。遊戯室の中の柱は柱の下だけ 500 角の台を FL まで。
模型の作り（案、セッション 11-30）：航空ベニヤ 3 を 4 層重ねて立ち上がり（12 mm）。
  L1（−12〜−9）・L2（−9〜−6）・L3（−6〜−3）＝外周＋東西の地中梁、L4（−3〜0）＝外周＋柱の台。床の板（航空ベニヤ 3）は L4 の高さ。
  柱の穴（COL_HOLE 角）は L2〜L4・台・床の板。柱は FL から 9 mm 下（L1 の上面）まで差す（laser_kako の FOOT＝450 のまま）。
  夜の風の口：東西の地中梁の、柱と柱のあいだの真ん中で L2・L3 を 10 mm 抜く（高さ 6 mm）。
  底板（しなベニヤ 3）は A1 の下の部分（03 の梁の帯の下）から。立ち上がりの線を彫って、重ねる目安に。

  python3 kadai/kako/mokei/laser_kiso.py
"""
import json, math, os, importlib.util
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('lk', os.path.join(HERE, 'laser_kako.py'))
lk = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lk)
VERSION = 'laser_kiso 2026-11-30 08:20'
S = lk.S
KERF = lk.KERF
COL_HOLE = lk.COL_HOLE
PLAN = json.load(open(os.path.join(HERE, 'data', 'plan.json')))
FLAT = lk.D

OUT_FACE = 100 * S     # 基礎の外の面：壁の内の面から外へ
IN_FACE = 400 * S      # 外周の立ち上がりの内の面：壁の内の面から内へ
BEAM_W = 400 * S       # 東西の地中梁の幅
PAD = 500 * S          # 柱の台
VENT = 500 * S         # 夜の風の口の長さ
BEAM_T = 3.0           # しなベニヤ3 の実際の厚さ（測って直す）
SLIT = 4.0             # 模型の光の筋（芯の 4 層）
BAR_H = 8.0            # 間隔の駒の高さ
BAR_SLOT_D = 3.0       # 駒の溝の深さ（梁の上端にかぶせる）


def world_to_model(x, y):
    return (x * S, y * S)


inner = Polygon([world_to_model(*p) for p in PLAN['inner'][0]['pts']]).buffer(0)
outer_f = inner.buffer(OUT_FACE, join_style=1)          # 基礎の外の面
inner_f = inner.buffer(-IN_FACE, join_style=1)          # 外周の立ち上がりの内の面
perim = outer_f.difference(inner_f)
rays = [LineString([world_to_model(*a), world_to_model(*b)]) for a, b in PLAN['rays']]


def ray_k(i):
    return i + 8


def ext_line(l, ext=200.0):
    (x0, y0), (x1, y1) = l.coords
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    return LineString([(x0 - ux * ext, y0 - uy * ext), (x1 + ux * ext, y1 + uy * ext)]), (ux, uy)


# 柱の平面の位置（芯）と向き
cols = []
cur = None
for p in FLAT['cols']:
    k, sd = lk.frame_of(p['c'])
    if abs(sd) >= 30:
        continue
    g = lk.poly(p)
    shaft = g.intersection(box(-1e6, 0.4, 1e6, 0.6))      # FL の少し上の柱の幅（模型 mm、枠の座標）
    xs = (shaft.bounds[0] + shaft.bounds[2]) / 2 / S       # 実物
    X = np.array(p['X'][:2]); n = np.array(p['n'][:2])
    off = p['c'][0] * p['n'][0] + p['c'][1] * p['n'][1]
    P = xs * X + off * n
    ang = math.degrees(math.atan2(X[1], X[0]))
    cols.append(dict(k=k, P=(P[0] * S, P[1] * S), ang=ang))
for k in range(8, 19):
    cs = sorted([c for c in cols if c['k'] == k], key=lambda c: -(c['P'][0] * 1))
for c in cols:
    c['interior'] = inner_f.buffer(-0.01).contains(Point(c['P']))


def col_sq(c, a):
    return affinity.rotate(box(c['P'][0] - a / 2, c['P'][1] - a / 2, c['P'][0] + a / 2, c['P'][1] + a / 2), c['ang'], origin=c['P'])


# 東西の地中梁
beams = []
for l in rays:
    el, u = ext_line(l)
    beams.append(el.buffer(BEAM_W / 2, cap_style=2).intersection(outer_f))
beam_u = unary_union(beams)
pads = [col_sq(c, PAD) for c in cols if c['interior']]
holes = unary_union([col_sq(c, COL_HOLE) for c in cols])

# 夜の風の口（東西の地中梁の、柱と柱のあいだの真ん中。外周の帯の中は除く）
vents = []
for i, l in enumerate(rays):
    k = ray_k(i)
    el, u = ext_line(l)
    seg = el.intersection(inner_f)
    if seg.is_empty:
        continue
    segs = getattr(seg, 'geoms', [seg])
    stops = sorted([el.project(Point(c['P'])) for c in cols if c['k'] == k])
    for sgm in segs:
        a, b = el.project(Point(sgm.coords[0])), el.project(Point(sgm.coords[-1]))
        a, b = min(a, b), max(a, b)
        pts = [a] + [s for s in stops if a < s < b] + [b]
        for s0, s1 in zip(pts, pts[1:]):
            if s1 - s0 < VENT + 2 * PAD:
                continue
            m = el.interpolate((s0 + s1) / 2)
            v = box(m.x - VENT / 2, m.y - BEAM_W, m.x + VENT / 2, m.y + BEAM_W)
            ang = math.degrees(math.atan2(u[1], u[0]))
            vents.append(affinity.rotate(v, ang, origin=(m.x, m.y)))
vent_u = unary_union(vents)

L1 = unary_union([perim, beam_u])
L2 = unary_union([perim, beam_u.difference(vent_u)])
L3 = L2
L4 = unary_union([perim] + pads)
floor = inner_f.difference(unary_union([p.buffer(0.0) for p in pads]))


def clean(g):
    return g.buffer(0.02, join_style=2).buffer(-0.02, join_style=2)


def split_at(g, i_between):
    """架構 i と i+1 のあいだ（二等分の線）で二つに分ける"""
    a, b = rays[i_between], rays[i_between + 1]
    (ax0, ay0), (ax1, ay1) = a.coords
    (bx0, by0), (bx1, by1) = b.coords
    m0 = ((ax0 + bx0) / 2, (ay0 + by0) / 2)
    m1 = ((ax1 + bx1) / 2, (ay1 + by1) / 2)
    line, _ = ext_line(LineString([m0, m1]), 400)
    from shapely.ops import split
    parts = split(g, line)
    return [p for p in parts.geoms if p.area > 1]


def poly_parts(g):
    return [p for p in getattr(g, 'geoms', [g]) if p.area > 0.5]


def with_holes(g, hole_u):
    return clean(g.difference(hole_u))


# ---------------------------------------------------------------- 書き出し
def sheet_layers():
    """立ち上がり L1〜L4（航空ベニヤ3）。各層を 2 つに分け（L1・L3 は k12〜k13 のあいだ、L2・L4 は k13〜k14 のあいだ）、継ぎ目をずらす"""
    layers = [('L1', L1, 4, False), ('L2', L2, 5, True), ('L3', L3, 4, True), ('L4', L4, 5, True)]
    pieces = []
    for name, g, cut_i, with_h in layers:
        gg = with_holes(g, holes) if with_h else clean(g)
        for j, p in enumerate(split_at(gg, cut_i)):
            for q in poly_parts(p):
                pieces.append((f'{name}-{j + 1}', q))
    return pieces


def floor_pieces():
    """床の板（航空ベニヤ3）：架構の線（地中梁の芯）で区切って、架構のあいだごと。床下を見せる所は張らない"""
    out = []
    cuts = []
    for l in rays:
        el, _ = ext_line(l)
        cuts.append(el)
    from shapely.ops import split
    parts = poly_parts(floor)
    for el in cuts:
        nxt = []
        for q in parts:
            nxt += [r for r in split(q, el).geoms if r.area > 0.5]
        parts = nxt
    for p in parts:
        c = p.representative_point()
        # どの架構のあいだか
        d = [ln.distance(c) for ln in rays]
        i = int(np.argmin(d))
        out.append((p, c))
    out.sort(key=lambda t: (t[1].y, t[1].x))
    return [(f'床{i + 1}', clean(p)) for i, (p, c) in enumerate(out)]


def bars():
    """架構の間隔の駒（治具）：隣り合う架構の、対の梁の上端に溝をかぶせ、架構と架構の間隔と向きを決める。
    架構のあいだごとに 2 つ（東の柱から 1.5 m 西、西の柱から 1.5 m 東）。溝の幅＝梁 2 枚＋光の筋＋0.2"""
    pair = 2 * BEAM_T + SLIT + 0.2
    out = []
    for i in range(len(rays) - 1):
        a, b = rays[i], rays[i + 1]
        ea, ua = ext_line(a, 0)
        eb, ub = ext_line(b, 0)
        ca = sorted([c for c in cols if c['k'] == ray_k(i)], key=lambda c: ea.project(Point(c['P'])))
        cb = sorted([c for c in cols if c['k'] == ray_k(i + 1)], key=lambda c: eb.project(Point(c['P'])))
        for tag, s in (('東', ea.project(Point(ca[0]['P'])) + 1500 * S), ('西', ea.project(Point(ca[-1]['P'])) - 1500 * S)):
            A = ea.interpolate(s)
            B = eb.interpolate(eb.project(A))
            L = A.distance(B)
            total = L + pair + 2 * 6
            x0 = 6 + pair / 2
            g = box(0, 0, total, BAR_H)
            for xc in (x0, x0 + L):
                g = g.difference(box(xc - pair / 2 + KERF / 2, -1, xc + pair / 2 - KERF / 2, BAR_SLOT_D))
            out.append((f'{ray_k(i)}-{ray_k(i + 1)}{tag}', g, L))
    return out


def save_all():
    W, H = 1390, 890
    # 05：立ち上がり L1〜L4 と床の板（航空ベニヤ3）
    pcs = sheet_layers() + floor_pieces()
    t, fail = lk.raster_nest([(n, lk.outline(g) if g.interiors else Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2)) for n, g in pcs],
                             W, H, res=1.0, rots=(0, 90, 180, 270))
    s = lk.Sheet('05_基礎_立ち上がりと床_航空ベニヤ3', W, H,
                 f'{VERSION}。航空ベニヤ3。立ち上がり L1〜L4（各2つ、継ぎ目をずらす）と床の板（架構のあいだごと）。'
                 f'L1（底板の上）＝外周＋東西の地中梁、L2・L3＝同じに柱の穴と夜の風の口、L4＝外周と柱の台。床の板は L4 の高さで、柱の台のまわりに穴。'
                 f'柱の穴 {COL_HOLE} 角（試し切り T1 の 1〜3 で決める）', 'shina3')
    for n, g in pcs:
        if n not in t:
            continue
        gg = lk.tf(lk.outline(g) if g.interiors else Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2), t[n])
        s.add(gg, 'cut', tabs=max(gg.bounds[2] - gg.bounds[0], gg.bounds[3] - gg.bounds[1]) < 250)
        c = gg.representative_point()
        s.add(unary_union(lk.label(n.replace('L', '').replace('床', '0-'), c.x - 2, c.y - 0.8, 2.0)), 'eng')
    s.save()
    print('05', len(t), '置けない', fail)
    # 06：底板（しなベニヤ3、A1 の下の部分）＋立ち上がりの線を彫る
    base = outer_f
    bx0, by0, bx1, by1 = base.bounds
    # 長い向きを横に
    ang = 0
    if by1 - by0 > bx1 - bx0:
        ang = 90
    bb = affinity.rotate(base, ang, origin=(0, 0))
    eng = affinity.rotate(unary_union([perim.boundary, beam_u.boundary, holes.boundary]), ang, origin=(0, 0))
    x0, y0, x1, y1 = bb.bounds
    A1W, A1H, used = 841.0, 594.0, 240.0
    dx, dy = (A1W - (x1 - x0)) / 2 - x0, 4 - y0
    s6 = lk.Sheet('06_底板_しなベニヤ3_A1の下', int(A1W), int(A1H),
                  f'{VERSION}。しなベニヤ3 A1（841×594）の下の部分。03（梁の帯、上の約240）を切ったあと、同じ板で。'
                  f'底板＝基礎の外の面（壁の内の面から100外）の形。青は立ち上がり・地中梁・柱の穴の線（重ねる目安、彫る）', 'shina3')
    s6.add(box(0, 0, A1W, A1H), 'ref')
    s6.add(box(0, A1H - used, A1W, A1H), 'ref')
    s6.add(affinity.translate(Polygon(bb.exterior.coords).buffer(KERF / 2, join_style=2), dx, dy), 'cut')
    s6.add(affinity.translate(eng, dx, dy), 'eng')
    s6.save()
    print('06 底板', round(x1 - x0, 1), '×', round(y1 - y0, 1))
    # 07：架構の間隔の駒（航空ベニヤ3）
    bs = bars()
    t7, f7 = lk.raster_nest([(n, Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2)) for n, g, L in bs], 300, 120, res=0.5, rots=(0,))
    s7 = lk.Sheet('07_架構の間隔の駒_航空ベニヤ3', 300, 120,
                  f'{VERSION}。航空ベニヤ3の端（300×120）。架構のあいだごとに東・西の2つ、計{len(bs)}。'
                  f'溝（幅＝梁2枚＋光の筋＋0.2、梁の厚さ {BEAM_T} で計算、深さ {BAR_SLOT_D}）を対の梁の上端にかぶせる。番号は「南の架構-北の架構」と東・西', 'shina3')
    for n, g, L in bs:
        if n not in t7:
            continue
        gg = lk.tf(lk.outline(g), t7[n])
        s7.add(gg, 'cut', tabs=True)
        b = gg.bounds
        s7.add(unary_union(lk.label(n.replace('東', 'E').replace('西', 'W'), b[0] + 10, b[1] + 4.5, 1.6)), 'eng')
    s7.save()
    print('07', len(t7), f7, [(n, round(L, 1)) for n, g, L in bs])


if __name__ == '__main__':
    print(VERSION, '柱', len(cols), '中の柱（台）', sum(c['interior'] for c in cols),
          'inner', [round(v) for v in inner.bounds])
    save_all()
