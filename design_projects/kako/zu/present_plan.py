# -*- coding: utf-8 -*-
VERSION = 'present_plan 2026-12-06 12:20'     # 版（直すたびに、そのときの時刻に）
"""前課題のプレゼン（育ち舎架構プレゼン.ai）の3枚目・4枚目の平面図の、西館の部分を描き起こす（12-05）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_plan.py', encoding='utf-8').read())

CAD の線をそのまま出さず、図として描く（ユーザー 12-05：前課題の講評「CAD の出力そのままで、何を示す図か分からない」）：
  壁＝内の面と外の面の二本と塗り（下地・合板・大和張りの線は描かない）、柱＝黒、窓＝ガラスの一本線、
  扉＝引き戸の二本線（開き勝手は描かない）、開いたままの開口＝何も描かない。
置き場所：育ち舎の 1/100 の図の変換（drawings/sodachiya_plan1F_1-100_views.json の model_to_paper）で紙の mm にし、
  .ai の3枚目では紙の線が右へ 19.0、上へ 4.93 ずれて置かれている（線の外形から割り出した）。
出力：zu/data/present_plan1F.json・present_plan2F.json（紙の mm、左上が原点・下へ y）
2階（4枚目）は exec の前に ZU_FLOOR = 2 とする。
"""
import json, math, os
import Rhino.Geometry as rg

ATE = '/Users/kida/Developer/atelier/'
ZU_DIR = ATE + 'kadai/kako/zu/'
FLOOR = globals().get('ZU_FLOOR', 1)  # 1＝3枚目の1階平面、2＝4枚目の2階平面（exec の前に ZU_FLOOR = 2）
FL2 = 3260.0
ZCUT = 1500.0 if FLOOR == 1 else FL2 + 1000.0   # 前課題の平面と同じ（1階 FL+1500、2階 2FL+1000 で切る）
T_WALL = 238.0                      # 壁の内の面から外の面（大和張りの外）まで
T_EAST = 150.0                      # 東の壁
# 紙→.ai（mm）。3枚目は線の外形から、4枚目は敷地の境の線の位置を3枚目と比べて割り出した（12-05）
SHIFT = (19.0, -4.93) if FLOOR == 1 else (9.28, -7.06)

exec(open(ATE + 'kadai/kako/gh/run.py', encoding='utf-8').read())
KB = {}
exec(open(ATE + 'kadai/kako/gh/kabeji.py', encoding='utf-8').read(), KB)
Wall, theta, CX, CY, RW, R_ECOL = KB['Wall'], KB['theta'], KB['CX'], KB['CY'], KB['RW'], KB['R_ECOL']

V = json.load(open(ATE + 'kadai/sodachiya/drawings/sodachiya_plan%dF_1-100_views.json' % FLOOR, encoding='utf-8'))
M = V['views'][0]['model_to_paper']


def paper(p):
    x, y = (p.X, p.Y) if hasattr(p, 'X') else p
    return [round(M['a'] * x + M['b'] * y + M['c'] + SHIFT[0], 3), round(M['d'] * x + M['e'] * y + M['f'] + SHIFT[1], 3)]


r = build(['kabe'])
_th13 = theta(13.0)
# 線の始まりは東の壁の K13（1500 の高さに開口の無い所）。北西の斜めの壁には搬入の大戸がある
W = Wall(r['kabe']['inner'], seam=rg.Point3d(CX + (RW + 1050) * math.cos(_th13), CY + (RW + 1050) * math.sin(_th13), 0))
kS, kN = 8, 18


def east_at(s):
    t_ = W.t(s)
    p = W.c.PointAt(t_)
    return math.hypot(p.X - CX, p.Y - CY) < RW + 1300.0


def thick(s):
    return T_EAST if east_at(s) else T_WALL


def s_on_radial(k_, side):
    th = theta(k_)
    ln = rg.LineCurve(rg.Point3d(CX + (RW - 5000) * math.cos(th), CY + (RW - 5000) * math.sin(th), 0),
                      rg.Point3d(CX + (RW + 60000) * math.cos(th), CY + (RW + 60000) * math.sin(th), 0))
    xs = rg.Intersect.Intersection.CurveCurve(W.c, ln, 0.1, 0.1)
    if not xs or xs.Count == 0:
        return None
    pick = (max if side == 'W' else min)(list(xs), key=lambda x: math.hypot(x.PointA.X - CX, x.PointA.Y - CY))
    return W.s_of(pick.ParameterA)


def s_on_face(k_, s_):
    th = theta(k_)
    p = rg.Point3d(CX + (R_ECOL + s_) * math.cos(th), CY + (R_ECOL + s_) * math.sin(th), 0)
    ok, t_ = W.c.ClosestPoint(p)
    if not ok or W.c.PointAt(t_).DistanceTo(p) > 400.0:
        return None
    return W.s_of(t_)


opens = []
for l in KB['OPEN_DEF'].strip().splitlines():
    c = l.split()
    a, b, z0, z1 = (float(x) for x in c[1:5])
    # 切る高さを通る開口だけ。2階の横長の窓（3650〜4050）は切る高さ（4260）より下なので、壁は切れずに続く（12-05）
    if not (z0 < ZCUT < z1):
        continue
    if c[0] in ('W', 'E'):
        sa, sb = s_on_radial(a, c[0]), s_on_radial(b, c[0])
    else:
        sa, sb = s_on_face(kN if c[0] == 'N' else kS, a), s_on_face(kN if c[0] == 'N' else kS, b)
    if sa is None or sb is None:
        continue
    sa, sb = min(sa, sb), max(sa, sb)
    if sb - sa > W.L / 2:
        continue
    nm = ' '.join(c[5:])
    kind = 'open' if '大きな開口' in nm else ('door' if (z0 <= 120 or nm.startswith('2階の避難の戸')) else 'window')
    opens.append((sa, sb, kind, nm))


def in_open(s):
    return any(a <= s <= b for a, b, k_, nm in opens)


# 壁：開口の無い所を続きの帯にして、内の面と外の面の点で多角形に
STEP = 100.0
n = int(W.L // STEP) + 1
S = [min(i * STEP, W.L) for i in range(n + 1)]
cuts = sorted(set([0.0, W.L] + [x for a, b, k_, nm in opens for x in (a, b)] + [a for a, b, k_ in W.segs] + [b for a, b, k_ in W.segs]))
S = sorted(set(S + cuts))
walls, run_ = [], []
for s in S:
    if in_open(s) and not any(abs(s - x) < 1e-6 for a, b, k_, nm in opens for x in (a, b)):
        if len(run_) > 1:
            walls.append(run_)
        run_ = []
        continue
    run_.append(s)
    if any(abs(s - a) < 1e-6 for a, b, k_, nm in opens) and len(run_) > 1:
        walls.append(run_)
        run_ = []
if len(run_) > 1:
    walls.append(run_)
# 線の始まり（0）と終わり（L）がつながるなら一つに
if len(walls) > 1 and walls[0][0] < 1e-6 and walls[-1][-1] > W.L - 1e-6:
    walls[0] = [s - W.L for s in walls[-1]] + walls[0][1:]
    walls.pop()

wall_polys = []
for ss in walls:
    inner = [paper(W.at(s % W.L, 0.0)) for s in ss]
    outer = [paper(W.at(s % W.L, thick(s % W.L))) for s in reversed(ss)]
    wall_polys.append(inner + outer)

# 開口：窓はガラスの一本線（壁の厚さの真ん中）＋両脇の枠、扉は引き戸の二本線
open_lines = []
for a, b, kind, nm in opens:
    if kind == 'open':
        continue
    m = (a + b) / 2.0
    t = thick(m)
    if kind == 'window':
        open_lines.append({'kind': 'glass', 'name': nm, 'pts': [paper(W.at(a, t * 0.5)), paper(W.at(b, t * 0.5))]})
        open_lines.append({'kind': 'frame', 'name': nm, 'pts': [paper(W.at(a, t * 0.38)), paper(W.at(b, t * 0.38))]})
        open_lines.append({'kind': 'frame', 'name': nm, 'pts': [paper(W.at(a, t * 0.62)), paper(W.at(b, t * 0.62))]})
    elif '調理の職員' in nm or nm.startswith('2階の避難の戸'):
        # 片開き戸、外へ開く。調理の職員の出入口は吊元が北の端（育ち舎 19b、12-05）、
        # 2階の避難の戸は吊元が西の端（育ち舎の決定、12-06）
        if nm.startswith('2階の避難の戸'):
            pa, pb = W.at(a, 0), W.at(b, 0)
            ra, rb = math.hypot(pa.X - CX, pa.Y - CY), math.hypot(pb.X - CX, pb.Y - CY)
            sh, sf = (a, b) if ra > rb else (b, a)
        else:
            ka, kb = KB['k_of'](*[(q.X, q.Y) for q in [W.at(a, 0)]][0]), KB['k_of'](*[(q.X, q.Y) for q in [W.at(b, 0)]][0])
            sh, sf = (b, a) if kb > ka else (a, b)
        hinge = W.at(sh, t)
        p0, T0, n0 = W.frame(sh)
        L = abs(b - a)
        leaf = hinge + n0 * L
        open_lines.append({'kind': 'door', 'name': nm, 'pts': [paper(hinge), paper(leaf)]})
        free = W.at(sf, t)
        arc = []
        for i in range(13):
            ang = math.pi / 2 * i / 12.0
            v = (leaf - hinge) * math.cos(ang) + (free - hinge) * math.sin(ang)
            arc.append(paper(hinge + v))
        open_lines.append({'kind': 'swing', 'name': nm, 'pts': arc})
    elif '倉庫の扉' in nm or '遊戯室への出入り口' in nm:
        # 片引き戸：倉庫は遊戯室の側（内）、遊戯室への出入り口は外（本館とのすき間）の側（ユーザー 12-04）
        off = -40.0 if '倉庫' in nm else t + 40.0
        open_lines.append({'kind': 'door', 'name': nm, 'pts': [paper(W.at(a - 40, off)), paper(W.at(b + 40, off))]})
    else:
        # 引き違い・引き分け（南の入口、搬入の大戸は外付けで壁の外）
        off = (t + 60.0, t + 120.0) if '大戸' in nm else (t * 0.35, t * 0.65)
        L = b - a
        open_lines.append({'kind': 'door', 'name': nm, 'pts': [paper(W.at(a, off[0])), paper(W.at(a + L * 0.55, off[0]))]})
        open_lines.append({'kind': 'door', 'name': nm, 'pts': [paper(W.at(a + L * 0.45, off[1])), paper(W.at(b, off[1]))]})

# 柱：切る高さで切る（架構の柱と付け柱）
doc = __rhino_doc__
pl = rg.Plane(rg.Point3d(0, 0, ZCUT), rg.Vector3d.ZAxis)
cols = []
for L_ in doc.Layers:
    fp = L_.FullPath or ''
    if fp in ('claude::モデル::架構::柱', 'claude::モデル::外壁::付け柱'):
        for o in doc.Objects.FindByLayer(L_) or []:
            g = o.Geometry
            if isinstance(g, rg.Extrusion):
                g = g.ToBrep()
            ok, cs, ps = rg.Intersect.Intersection.BrepPlane(g, pl, 0.1)
            for c in (cs or []):
                pp = c.ToPolyline(0.5, 0.1, 0, 0)
                if pp:
                    cols.append([paper(q) for q in pp.ToPolyline()])

out = {'walls': wall_polys, 'opens': open_lines, 'cols': cols, 'zcut': ZCUT,
       'opens_list': [[round(a), round(b), k_, nm] for a, b, k_, nm in opens]}
json.dump(out, open(ZU_DIR + 'data/present_plan%dF.json' % FLOOR, 'w', encoding='utf-8'), ensure_ascii=False)
print('壁 %d・開口の線 %d・柱 %d' % (len(wall_polys), len(open_lines), len(cols)))
print('\n'.join('%s %s' % (k_, nm[:20]) for a, b, k_, nm in opens))
