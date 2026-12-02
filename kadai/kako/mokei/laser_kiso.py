"""構造模型（1/50）：基礎（底板・立ち上がり・床の板・柱の台）と、架構の間隔の駒（治具）のレーザーのデータ（模型係）。

入力：data/plan.json（Rhino の Grasshopper：部品 kabe の inner＝壁の内の面の閉じた線、kakou の rays＝架構の線、2026-11-30 朝）
      data/kakou_flat.json（柱の位置。kakou 2026-11-30 15:43）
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
VERSION = 'laser_kiso 2026-12-02 15:30'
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
# 基礎の外の面（12-02、ユーザー：東と西の壁を柱の面で組み、外装が100内へ寄った。立ち上がりの外の面も東と西は
# 壁の内の面の線まで内へ。南北の妻は今のまま100外）。妻の範囲は端の架構の線（k8・k18）のまわり GABLE_W
GABLE_W = 400 * S
_rays0 = [LineString([world_to_model(*a), world_to_model(*b)]) for a, b in PLAN['rays']]
_gz = unary_union([_rays0[0].buffer(GABLE_W, cap_style=2), _rays0[-1].buffer(GABLE_W, cap_style=2)])
outer_f = unary_union([inner, inner.buffer(OUT_FACE, join_style=1).intersection(_gz)]).buffer(0)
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
for l in rays[1:-1]:        # k8・k18 の地中梁は南北の外周の帯の中に入るので、外周として扱う
    el, u = ext_line(l)
    beams.append(el.buffer(BEAM_W / 2, cap_style=2).intersection(outer_f))
beam_u = unary_union(beams)

# 大引受け（12-01、../kettei.md：外周の立ち上がりの内、幅120、上端 FL−148＝模型 −3）。L1〜L3 で外周の帯に付ける。床の板の外周の縁の支え
UKE = json.load(open(os.path.join(HERE, 'data', 'uke.json')))
uke_u = unary_union([Polygon([world_to_model(*p) for p in u['p']]).buffer(0) for u in UKE['uke']])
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

T = float(os.environ.get('KISO_T', '3.0'))   # 立ち上がりと床の板の厚さ（しなベニヤ3、ユーザー 11-30：航空ベニヤは精密で高い）
MAT = os.environ.get('KISO_MAT', 'しなベニヤ')
SW, SH = (float(v) for v in os.environ.get('KISO_SHEET', '841x594').split('x'))   # 板の大きさ
NL = int(round(12 / T))                     # 層の数（12 mm＝FL−600）
COL_BOT = -9.0                              # 柱の下の端（FL−450）


def layer_z(i):
    return -12 + i * T, -12 + (i + 1) * T


def clean(g):
    return g.buffer(0.02, join_style=2).buffer(-0.02, join_style=2)


def poly_parts(g):
    return [p for p in getattr(g, 'geoms', [g]) if p.area > 0.5]


def cut_lines(i):
    """層 i の分け方：奇数と偶数の層で継ぎ目をずらす。
    偶数の層：東西の地中梁は外周を横切って通し、外周の帯は地中梁のところで切る。
    奇数の層：外周の帯を地中梁のところで通し、帯は架構のあいだの真ん中で切る。地中梁は帯の内の面で止める。"""
    return i % 2


def layer_pieces(i):
    z0, z1 = layer_z(i)
    top = (i == NL - 1)
    interior_beam = (i < NL - 1)             # 地中梁は床の板の下まで
    with_hole = z1 > COL_BOT + 0.01
    vent = interior_beam and i >= 1 and i < NL - 2   # 夜の風の口（底板の上の層と、床の板のすぐ下の層は残す）
    bm = beam_u.difference(vent_u) if vent else beam_u
    ring = perim if top else clean(unary_union([perim, uke_u]))
    if top:
        g_beams = unary_union(pads)
        parts_beams = poly_parts(g_beams)
        ring_parts = poly_parts(ring)
    else:
        parts_beams = []
        ring_parts = []
    pieces = []
    if not top:
        if cut_lines(i) == 0:
            # 地中梁を外周の外の面まで通す（帯は地中梁の所で切れる）
            pieces += poly_parts(bm)
            pieces += poly_parts(ring.difference(beam_u))
        else:
            # 外周の帯を通し、架構のあいだの真ん中で切る
            mids = []
            for j in range(len(rays) - 1):
                a, b = rays[j], rays[j + 1]
                (ax0, ay0), (ax1, ay1) = a.coords
                (bx0, by0), (bx1, by1) = b.coords
                ml, _ = ext_line(LineString([((ax0 + bx0) / 2, (ay0 + by0) / 2), ((ax1 + bx1) / 2, (ay1 + by1) / 2)]), 400)
                mids.append(ml.buffer(0.01))
            rp = ring.difference(unary_union(mids))
            pieces += poly_parts(rp)
            pieces += poly_parts(bm.intersection(inner_f))
    else:
        # 一番上（FL の層）：外周の帯（地中梁の所で切る）と柱の台
        pieces += poly_parts(ring.difference(beam_u))
        pieces += poly_parts(ring.intersection(beam_u))
        pieces += [p for p in pads]
    out = []
    for p in pieces:
        p = clean(p.difference(holes) if with_hole else p)
        for q in poly_parts(p):
            out.append(q)
    return out


floor = inner_f.difference(unary_union(pads))


# ---------------------------------------------------------------- 書き出し
def sheet_layers():
    pieces = []
    for i in range(NL):
        for j, q in enumerate(layer_pieces(i)):
            pieces.append((f'L{i + 1}-{j + 1}', q))
    return pieces


OMIT = {int(x) for x in os.environ.get('KISO_OMIT', '13,14').split(',') if x}   # 床の板を張らないスパン（床下を見せる）


def floor_pieces():
    """床の板：架構の線（地中梁の芯）で区切って、スパン（架構 k と k+1 のあいだ＝スパン k）ごと。OMIT のスパンは張らない"""
    from shapely.ops import split
    parts = poly_parts(floor)
    for l in rays:
        el, _ = ext_line(l)
        nxt = []
        for q in parts:
            nxt += [r for r in split(q, el).geoms if r.area > 0.5]
        parts = nxt
    out = []
    for p in parts:
        c = p.representative_point()
        d = [ln.distance(c) for ln in rays]
        i = int(np.argmin(d))
        # c が架構 i のどちら側か：もう一方の隣の架構との距離で
        j = i - 1 if i > 0 and (i == len(rays) - 1 or d[i - 1] < d[i + 1]) else i
        span = j + 8
        if span in OMIT:
            continue
        out.append((f'床{span}', clean(p)))
    return out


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
    # 05：立ち上がりと床の板（航空ベニヤ T、300×600 の板に詰め、台に 4 枚ずつ並べる）
    pcs = sheet_layers() + floor_pieces() + [(f'駒{n}', g) for n, g, L in bars()]   # 間隔の駒も同じ板の残りに
    def fp(g):
        return lk.outline(g) if g.interiors else Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2)
    rest = [(n, fp(g)) for n, g in pcs]
    sheets = []
    while rest:
        t, fail = lk.raster_nest(rest, SW, SH, res=0.75, rots=(0, 90, 180, 270))
        if not t:
            print('置けない', fail); break
        sheets.append(t)
        rest = [(n, g) for n, g in rest if n in fail]
    print('05', f'{MAT}{T}', '層', NL, '部品', len(pcs), '板', len(sheets), f'{SW:g}×{SH:g}')
    geo = dict((n, fp(g)) for n, g in pcs)
    per = 4 if SW <= 620 else 1
    for bi in range(0, len(sheets), per):
        W, H = (1230, 630) if per == 4 else (int(SW) + 10, int(SH) + 10)
        s = lk.Sheet(f'05_基礎_立ち上がりと床_{MAT}{T:g}_{bi // per + 1}', W, H,
                     f'{VERSION}。{MAT}{T:g}（{SW:g}×{SH:g}）を{min(per, len(sheets) - bi)}枚、黒の枠に合わせて台に置く。'
                     f'立ち上がり L1〜L{NL}（L1＝底板の上。奇数と偶数の層で継ぎ目をずらす）、床の板（「0-」、架構のあいだごと、L{NL}の高さ）、柱の台（L{NL}）。'
                     f'番号は「層-片」。柱の穴 {COL_HOLE} 角は柱の下の端（FL−9）より上の層だけ。夜の風の口は中ほどの層の地中梁', 'shina3')
        for k, t in enumerate(sheets[bi:bi + per]):
            ox, oy = (5 + (k % 2) * 615, H - 5 - (k // 2 + 1) * 310) if per == 4 else (5, 5)
            s.add(box(ox, oy, ox + SW, oy + SH), 'ref')
            s.text(ox, oy + SH + 1.5, f'板{bi + k + 1}', 3)
            for n, tt in t.items():
                gg = affinity.translate(lk.tf(geo[n], tt), ox, oy)
                s.add(gg, 'cut', tabs=max(gg.bounds[2] - gg.bounds[0], gg.bounds[3] - gg.bounds[1]) < 250)
                lab = n.replace('L', '').replace('床', '0-').replace('駒', '').replace('東', 'E').replace('西', 'W')
                if gg.area < 120 and len(getattr(gg, 'interiors', [])) == 1:
                    continue        # 柱の台（10 角に 6.1 の穴）は文字が入らない。どれも同じ形なので番号は要らない
                # 番号は必ず部品の中に（ユーザー 12-02：多くの文字がはみ出ていた）。入る所・向き・大きさを探す
                fl = None
                for txt, hs, ins in ((lab, (2.4, 2.1, 1.8, 1.6, 1.4, 1.2), 0.5), (lab, (1.1, 1.0), 0.3), (lab.split('-')[-1], (1.4, 1.2, 1.0), 0.3)):
                    for part in sorted(getattr(gg, 'geoms', [gg]), key=lambda q: -q.area):
                        fl = lk.fit_label(txt, part, hs=hs, inset=ins)
                        if fl:
                            break
                    if fl:
                        break       # 小さな片は層の番号を省いて片の番号だけ
                if fl:
                    s.add(unary_union(fl[0]), 'eng')
                else:
                    print('番号が入らない', lab)
        s.save()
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


if __name__ == '__main__':
    print(VERSION, '柱', len(cols), '中の柱（台）', sum(c['interior'] for c in cols),
          'inner', [round(v) for v in inner.bounds])
    save_all()
