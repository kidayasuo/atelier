# -*- coding: utf-8 -*-
VERSION = 'present_sectC 2026-12-06 15:20'     # 版（直すたびに、そのときの時刻に）
"""育ち舎架構プレゼン.ai の6枚目「断面図C」の西館を、西館のモデル（kako.3dm）から描く（12-06）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_sectC.py', encoding='utf-8').read())

ユーザー 12-06：切る位置は摺鉢ネットの中心（スパン15の真ん中、u43.5＝15+1.5）へ移す。北を見る。奥行きは前と同じ3.2 m。
紙の上の置き方は前の断面C（育ち舎の views の断面C）と同じ：半径の向きの距離を同じ縮尺で、前と同じ所に。
  前の切る面は u41.75。半径 r0（前の原点）からの距離で横の位置を決めるので、架構の線（半径）の位置は前の図とそろう。
描く物：
  切り口（cut）：架構・屋根の層・基礎・床・遊具を切る面で切った形。外壁は、モデルに仕上げの面が無いので、
    壁の内の面から外の面（238、東は150）まで、FL±0 から屋根の下面までの四角で表す（開口の所は抜く）。
  見えがかり（out）：切る面から北へ3.2 m の物を、Rhino の隠れ線で（奥の物は手前の物に隠れる）。
    外壁は内の面（見える面）と開口の四角を足す（大戸・窓が奥の壁に見える）。
出力：zu/data/present_sectC.json（紙の mm、6枚目の .ai の上の位置）
"""
import json, math
import Rhino
import Rhino.Geometry as rg
from shapely.geometry import Polygon as SPoly, box as sbox
from shapely.ops import unary_union

ATE = '/Users/kida/Developer/atelier/'
ZU_DIR = ATE + 'kadai/kako/zu/'
MYVER = VERSION
U_CUT = 43.5                       # スパン15の真ん中（ユーザー 12-06）
DEPTH = 3200.0                     # 奥行き（前の断面Cと同じ）
T_WALL, T_EAST = 238.0, 150.0
SHIFT = (-361.0, -57.0)            # 育ち舎の断面の紙→.ai の6枚目（縦は FL の線、横は西館の東の外壁の外の面 RW+900（前の図と同じ線、.ai で 240）から、12-06）

exec(open(ATE + 'kadai/kako/gh/run.py', encoding='utf-8').read())
KB = {}
exec(open(ATE + 'kadai/kako/gh/kabeji.py', encoding='utf-8').read(), KB)
Wall, theta, CX, CY, RW, R_ECOL = KB['Wall'], KB['theta'], KB['CX'], KB['CY'], KB['RW'], KB['R_ECOL']
SV = json.load(open(ATE + 'kadai/sodachiya/drawings/sodachiya_sections_1-100_views.json', encoding='utf-8'))
VC = [v for v in SV['views'] if v['name'] == '断面C'][0]
O_old = VC['origin']
R0 = math.hypot(O_old[0] - CX, O_old[1] - CY)
C0 = VC['draw_to_paper']['c']                    # 原点の紙の x
F0 = VC['draw_to_paper']['f']                    # z＝0 の紙の y
TH = math.atan2(-65173.47495 - CY, -8965.4788 - CX)
th = TH - U_CUT * 1000.0 / RW
RHO = rg.Vector3d(math.cos(th), math.sin(th), 0)  # 半径の向き（外＝西へ）
NRM = rg.Vector3d(math.sin(th), -math.cos(th), 0) # 北へ（u が増す向き）
O = rg.Point3d(CX + R0 * RHO.X, CY + R0 * RHO.Y, 0)
PL = rg.Plane(O, -RHO, rg.Vector3d.ZAxis)        # 切る面（x＝東へ、y＝上）


def paper(p):
    v = p - O
    return [round(C0 + SHIFT[0] + 0.01 * (-(v * RHO)), 3), round(F0 + SHIFT[1] - 0.01 * p.Z, 3)]


r = build(['kabe'])
_th13 = theta(13.0)
W = Wall(r['kabe']['inner'], seam=rg.Point3d(CX + (RW + 1050) * math.cos(_th13), CY + (RW + 1050) * math.sin(_th13), 0))
kS, kN = 8, 18


def east_at(s):
    p = W.c.PointAt(W.t(s))
    return math.hypot(p.X - CX, p.Y - CY) < RW + 1300.0


def thick(s):
    return T_EAST if east_at(s) else T_WALL


def s_on_radial(k_, side):
    t_ = theta(k_)
    ln = rg.LineCurve(rg.Point3d(CX + (RW - 5000) * math.cos(t_), CY + (RW - 5000) * math.sin(t_), 0),
                      rg.Point3d(CX + (RW + 60000) * math.cos(t_), CY + (RW + 60000) * math.sin(t_), 0))
    xs = rg.Intersect.Intersection.CurveCurve(W.c, ln, 0.1, 0.1)
    if not xs or xs.Count == 0:
        return None
    pick = (max if side == 'W' else min)(list(xs), key=lambda x: math.hypot(x.PointA.X - CX, x.PointA.Y - CY))
    return W.s_of(pick.ParameterA)


def s_on_face(k_, s_):
    t_ = theta(k_)
    p = rg.Point3d(CX + (R_ECOL + s_) * math.cos(t_), CY + (R_ECOL + s_) * math.sin(t_), 0)
    ok, tt = W.c.ClosestPoint(p)
    if not ok or W.c.PointAt(tt).DistanceTo(p) > 400.0:
        return None
    return W.s_of(tt)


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
    opens.append((sa, sb, z0, z1, ' '.join(c[5:])))

doc = __rhino_doc__
mp = rg.MeshingParameters.FastRenderMesh


def layer_objs(prefixes):
    out = []
    for L_ in doc.Layers:
        fp = L_.FullPath or ''
        if any(fp.startswith('claude::モデル::' + p) for p in prefixes) and '12-02の前' not in fp:
            for o in doc.Objects.FindByLayer(L_) or []:
                g = o.Geometry
                if isinstance(g, rg.Extrusion):
                    g = g.ToBrep()
                out.append((fp, g))
    return out


under = rg.Mesh()
for fp, g in layer_objs(['屋根::屋根の構造用合板', '屋根::縁の材', '屋根::野地板']):
    for m in (rg.Mesh.CreateFromBrep(g, mp) or []) if isinstance(g, rg.Brep) else [g]:
        under.Append(m)


def z_top(p):
    t = rg.Intersect.Intersection.MeshRay(under, rg.Ray3d(rg.Point3d(p.X, p.Y, 1000.0), rg.Vector3d(0, 0, 1)))
    return 1000.0 + t if t >= 0 else 4500.0


def u_of(p):
    t = math.atan2(p.Y - CY, p.X - CX)
    t = t + 2 * math.pi * round((TH - t) / (2 * math.pi))
    return (TH - t) * RW / 1000.0


# ---- 外壁：切る面から奥（北へ3.2 m）までの部分を、内の面・外の面・上下で閉じたメッシュに。内の面に開口の四角
STEP = 100.0
S = [i * STEP for i in range(int(W.L // STEP) + 1)] + [W.L]
inslab = [s for s in S if U_CUT - 0.5 <= u_of(W.at(s, 0.0)) <= U_CUT + DEPTH / 1000.0 + 1.0]
runs, cur = [], []
for s in S:
    if s in inslab:
        cur.append(s)
    elif cur:
        runs.append(cur)
        cur = []
if cur:
    runs.append(cur)
wall_meshes, wall_curves = [], []
for run in runs:
    m = rg.Mesh()
    for s in run:
        pi_, po = W.at(s, 0.0), W.at(s, thick(s))
        zt = z_top(po)
        for q in (rg.Point3d(pi_.X, pi_.Y, 0), rg.Point3d(pi_.X, pi_.Y, zt), rg.Point3d(po.X, po.Y, 0), rg.Point3d(po.X, po.Y, zt)):
            m.Vertices.Add(q)
    n = len(run)
    for i in range(n - 1):
        a, b = 4 * i, 4 * (i + 1)
        m.Faces.AddFace(a, b, b + 1, a + 1)            # 内の面
        m.Faces.AddFace(a + 2, a + 3, b + 3, b + 2)    # 外の面
        m.Faces.AddFace(a + 1, b + 1, b + 3, a + 3)    # 上
        m.Faces.AddFace(a, a + 2, b + 2, b)            # 下
    m.Faces.AddFace(0, 1, 3, 2)
    e = 4 * (n - 1)
    m.Faces.AddFace(e, e + 2, e + 3, e + 1)
    m.Normals.ComputeNormals()
    wall_meshes.append(m)
for a, b, z0, z1, nm in opens:
    ss = [a + (b - a) * i / 10.0 for i in range(11)]
    if not any(U_CUT - 0.5 <= u_of(W.at(s, 0.0)) <= U_CUT + DEPTH / 1000.0 + 1.0 for s in ss):
        continue
    ring = []
    for s in ss:
        p = W.at(s, 0.0)
        v = W.at(s, 0.0) - W.at(s, 100.0)
        v.Unitize()
        ring.append(p + v * 3.0)                       # 内の面より 3 内へ浮かす
    poly = [rg.Point3d(q.X, q.Y, z0) for q in ring] + [rg.Point3d(q.X, q.Y, z1) for q in reversed(ring)]
    poly.append(poly[0])
    wall_curves.append(rg.PolylineCurve(poly))

# ---- 隠れ線（切る面より北、奥行き3.2 m）
hp = rg.HiddenLineDrawingParameters()
vp = Rhino.DocObjects.ViewportInfo()
vp.ChangeToParallelProjection(True)
vp.SetCameraLocation(O - NRM * 100000.0 + rg.Vector3d(0, 0, 3000))
vp.SetCameraDirection(NRM)
vp.SetCameraUp(rg.Vector3d.ZAxis)
vp.SetFrustum(-60000, 60000, -60000, 60000, 1000, 1000000)
hp.SetViewport(vp)
hp.IncludeTangentEdges = False
hp.IncludeHiddenCurves = False
hp.AbsoluteTolerance = 0.5
hp.AddClippingPlane(rg.Plane(O, -NRM))                                   # 切る面（手前を捨てる）
hp.AddClippingPlane(rg.Plane(O + NRM * DEPTH, NRM))                      # 奥の限り
PREF = ['架構::', '屋根::', '基礎::', '1階の床::', '遊具::', '外壁::']
objs = layer_objs(PREF)
for fp, g in objs:
    hp.AddGeometry(g, rg.Transform.Identity, fp.split('::')[2] if fp.count('::') >= 2 else fp)
for m in wall_meshes:
    hp.AddGeometry(m, rg.Transform.Identity, '外壁の面')
for c in wall_curves:
    hp.AddGeometry(c, rg.Transform.Identity, '開口')
hld = rg.HiddenLineDrawing.Compute(hp, True)
ok, back = hld.WorldToHiddenLine.TryGetInverse()
items = []
for seg in hld.Segments:
    if seg.SegmentVisibility != rg.HiddenLineDrawingSegment.Visibility.Visible:
        continue
    pc = seg.ParentCurve
    if pc is None or pc.SourceObject is None:
        continue
    crv = seg.CurveGeometry
    if crv is None:
        continue
    pl = crv.ToPolyline(0.5, 0.5, 0, 0)
    pl = pl.ToPolyline() if pl else None
    if pl is None or pl.Count < 2:
        continue
    qs = []
    for q in pl:
        w = rg.Point3d(q)
        w.Transform(back)
        qs.append(paper(w))
    sec = str(pc.SilhouetteType) == 'SectionCut'
    if pc.SourceObject.Tag == '外壁の面' and not sec and str(pc.SilhouetteType) in ('Crease', 'NonSilhouetteCrease'):
        continue                                     # 外壁の面のメッシュの折れ目（100 ごと）は描かない
    items.append({'cls': 'cutline' if sec else 'out', 'src': pc.SourceObject.Tag, 'pts': qs})

# ---- 切り口の塗り：物と切る面の交わり（閉じた形）と、外壁の四角
cut = rg.Plane(O, NRM)
fills = []
for fp, g in objs:
    crvs = []
    if isinstance(g, rg.Brep):
        ok_, cs, ps = rg.Intersect.Intersection.BrepPlane(g, cut, 0.5)
        crvs = list(cs or [])
    elif isinstance(g, rg.Mesh):
        crvs = [pl.ToPolylineCurve() for pl in (rg.Intersect.Intersection.MeshPlane(g, cut) or [])]
    joined = rg.Curve.JoinCurves(crvs, 1.0) if crvs else []
    for c in joined or []:
        if not c.IsClosed:
            continue
        pl = c.ToPolyline(0.5, 0.5, 0, 0)
        if pl is None:
            continue
        pts = [paper(q) for q in pl.ToPolyline()]
        if len(pts) >= 3:
            fills.append({'src': fp.split('::')[2], 'pts': pts})
wallcut = []
for side in ('W', 'E'):
    s = s_on_radial(U_CUT / 3.0 + 1.0, side)
    if s is None:
        continue
    pi_, po = W.at(s, 0.0), W.at(s, thick(s))
    zt = z_top(po)
    xa, xb = sorted([paper(pi_)[0], paper(po)[0]])
    poly = sbox(xa, F0 + SHIFT[1] - 0.01 * zt, xb, F0 + SHIFT[1])
    for a, b, z0, z1, nm in opens:
        if a <= s <= b:
            poly = poly.difference(sbox(xa - 1, F0 + SHIFT[1] - 0.01 * z1, xb + 1, F0 + SHIFT[1] - 0.01 * z0))
    for p in getattr(poly, 'geoms', [poly]):
        wallcut.append([[round(x, 3), round(y, 3)] for x, y in p.exterior.coords])
# 隠れ線の「切り口」には奥の限りの面で切れた所も入る：手前の切る面の形（fills・wallcut）の縁に乗らない物は捨てる
# （12-06：北西の斜めの壁が奥の限りで切れた線が、切り口として部屋の中に出ていた）
from shapely.geometry import LineString as SLine
edge = unary_union([SPoly(f['pts']).buffer(0).boundary for f in fills if len(f['pts']) >= 3] +
                   [SPoly(w).boundary for w in wallcut]).buffer(0.08)
keep = []
for it in items:
    if it['cls'] == 'cutline':
        ln = SLine(it['pts']) if len(it['pts']) > 1 else None
        if ln is None or ln.length < 1e-6 or ln.intersection(edge).length < 0.6 * ln.length:
            continue
    keep.append(it)
items = keep
json.dump({'items': items, 'fills': fills, 'wallcut': wallcut, 'version': MYVER, 'u_cut': U_CUT},
          open(ZU_DIR + 'data/present_sectC.json', 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter
print(MYVER, len(items), dict(Counter(i['cls'] for i in items)), 'fills', len(fills), dict(Counter(f['src'] for f in fills)), 'wallcut', len(wallcut))
