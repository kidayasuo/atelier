# -*- coding: utf-8 -*-
VERSION = 'present_kozo_rh 2026-12-06 14:20'     # 版（直すたびに、そのときの時刻に）
"""育ち舎架構プレゼン.ai の6枚目「構造　架構と耐力壁の分布」の西館を、西館のモデル（kako.3dm）から描くための素材（12-06）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_kozo_rh.py', encoding='utf-8').read())
出力：zu/data/kozo_nishi.json（世界座標の mm）。軸測図への投影と .ai の座標は、クラウドの zu/present_kozo.py が行う。
  members：架構（柱・梁・桁とキー・2階の床梁）の部材ごとの三角形と辺（Rhino の立体の辺）
  wall：外壁の合板の面（壁の線 kabe の inner から外へ eD＋合板の半分）を、壁に沿った (s, z) の形で：
        上は天井の合板の下面（屋根−tTop、kabeji と同じ）、下は FL、開口（kabeji の OPEN_DEF）は抜く。
        S は s ごとの (x, y, 外向き)。耐力壁の数え方は present_kozo.py。
  12-06：kabeji の ply（構造用合板）は西と北にしか出来ていない（東の壁・南の妻・西のスパン8〜11が無い、kabeji の log では「合板 3」）。
  直すまでは、壁の線と開口の表から合板の面を作る（kabeji の合板と同じ面・同じ上端）。
kako.3dm は保存しない。
"""
import json, os
import Rhino
import Rhino.Geometry as rg

ATE = '/Users/kida/Developer/atelier/'
OUT = ATE + 'kadai/kako/zu/data/kozo_nishi.json'
doc = __rhino_doc__

mp = rg.MeshingParameters.FastRenderMesh
MEMBER = ['架構::柱', '架構::梁', '架構::桁とキー', '架構::2階の床梁']


def brep_of(g):
    if isinstance(g, rg.Extrusion):
        return g.ToBrep()
    return g if isinstance(g, rg.Brep) else None


def tris(m):
    m.Faces.ConvertQuadsToTriangles()
    V = [(round(v.X, 1), round(v.Y, 1), round(v.Z, 1)) for v in m.Vertices]
    return V, [[f.A, f.B, f.C] for f in m.Faces]


def edges_of(b):
    out = []
    for e in b.Edges:
        c = e.DuplicateCurve()
        if c is None:
            continue
        if c.IsLinear(0.5):
            P = [c.PointAtStart, c.PointAtEnd]
        else:
            n = max(4, int(c.GetLength() / 150.0))
            P = [c.PointAt(t) for t in c.DivideByCount(n, True)]
        out.append([(round(p.X, 1), round(p.Y, 1), round(p.Z, 1)) for p in P])
    return out


members = []
for L_ in doc.Layers:
    fp = L_.FullPath or ''
    if fp not in ['claude::モデル::' + n for n in MEMBER]:
        continue
    for o in doc.Objects.FindByLayer(L_) or []:
        b = brep_of(o.Geometry)
        if b is None:
            continue
        m = rg.Mesh()
        for x in rg.Mesh.CreateFromBrep(b, mp) or []:
            m.Append(x)
        V, F = tris(m)
        members.append(dict(layer=fp.split('::')[-1], V=V, F=F, E=edges_of(b)))

MYVER = VERSION
exec(open(ATE + 'kadai/kako/gh/run.py', encoding='utf-8').read())
import math
from shapely.geometry import Polygon as SPoly, box as sbox
from shapely.ops import unary_union
KB = {}
exec(open(ATE + 'kadai/kako/gh/kabeji.py', encoding='utf-8').read(), KB)
r = build(['tenjo'])
roof = r['yane']['roof']
Wall, theta, CX, CY, RW, R_ECOL = KB['Wall'], KB['theta'], KB['CX'], KB['CY'], KB['RW'], KB['R_ECOL']
D = KB['DEF']
_th13 = theta(13.0)
W = Wall(r['kabe']['inner'], seam=rg.Point3d(CX + (RW + 1050) * math.cos(_th13), CY + (RW + 1050) * math.sin(_th13), 0))
kS, kN = 8, 18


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
    if c[0] in ('W', 'E'):
        sa, sb = s_on_radial(a, c[0]), s_on_radial(b, c[0])
    else:
        sa, sb = s_on_face(kN if c[0] == 'N' else kS, a), s_on_face(kN if c[0] == 'N' else kS, b)
    if sa is None or sb is None:
        continue
    sa, sb = min(sa, sb), max(sa, sb)
    if sb - sa > W.L / 2:
        continue
    opens.append((sa, sb, z0, z1))

OFF = D['eD'] + D['tPly'] / 2.0
STEP = 100.0
S, top = [], []
n = int(W.L // STEP) + 1
for i in range(n + 1):
    s_ = min(i * STEP, W.L)
    p, T, nv = W.frame(s_)
    q = p + nv * OFF
    z = KB['roof_z'](roof, q.X, q.Y)
    S.append((round(s_, 1), round(q.X, 1), round(q.Y, 1), round(nv.X, 4), round(nv.Y, 4)))
    top.append(None if z is None else z - D['tTop'])
# (s, z) の形：上の線の続く所ごとに
polys = []
i = 0
while i <= n:
    if top[i] is None:
        i += 1
        continue
    j = i
    while j + 1 <= n and top[j + 1] is not None:
        j += 1
    if j > i:
        pts = [(S[k][0], 0.0) for k in (j, i)] + [(S[k][0], top[k]) for k in range(i, j + 1)]
        polys.append(SPoly(pts).buffer(0))
    i = j + 1
U = unary_union(polys).difference(unary_union([sbox(a, z0, b, z1) for a, b, z0, z1 in opens]))
wall = []
for pg in getattr(U, 'geoms', [U]):
    if pg.area < 1e3:
        continue
    wall.append(dict(ext=[(round(x, 1), round(y, 1)) for x, y in pg.exterior.coords],
                     holes=[[(round(x, 1), round(y, 1)) for x, y in h.coords] for h in pg.interiors]))

if not os.path.isdir(os.path.dirname(OUT)):
    os.makedirs(os.path.dirname(OUT))
json.dump(dict(version=MYVER, members=members, L=W.L, S=S, wall=wall, n_open=len(opens)), open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print(MYVER, '部材', len(members), '壁の長さ', round(W.L), '壁の形', len(wall), '開口', len(opens))
