# -*- coding: utf-8 -*-
VERSION = 'present_elev 2026-12-06 16:30'     # 版（直すたびに、そのときの時刻に）
"""育ち舎架構プレゼン.ai の5枚目「道路の側の立面図」（西から、右が南）の西館を、西館のモデル（kako.3dm）から描く（12-06）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_elev.py', encoding='utf-8').read())

ユーザー 12-06：外壁の大和張りは板の線を全部。屋根の下に見える架構は梁の先だけ（ガラスの奥の物は描かない）。
大和張り：上板 135・割り 240（裏の板の見え 105）、南の妻から北の妻まで一続き（育ち舎 nishikan 111・mokei 24、kako 11-30）。
  上板の両端に線、裏の板の見えは薄いグレー（ユーザー 12-06：均等な線はおかしい、裏の板に陰影）。下端は FL−250（kabeji の CLAD_BOT）。
梁が外壁を抜ける所は、梁と外壁の面の交わりの線を描く（ユーザー 12-06）。
モデルには外壁の仕上げの面が無い（下地の部品 jikumi まで）ので、ここで作る：
  外壁の外の面＝壁の内の面から 238（東は150）外の線を、FL±0 から屋根の構造用合板・縁の材の下面まで立てた面（隠す物）。
  板の線＝その面の上、135 ごと（開口の所は切る）。開口＝kabeji の OPEN_DEF の四角（面の上の線）。
  壁の面に穴をあけないので、窓・戸の奥の物は描かれない。
見え方は Rhino の隠れ線（HiddenLineDrawing）で、育ち舎の立面図と同じ向き（views の road）に投影する。
出力：zu/data/present_elev_road.json（紙の mm、5枚目の .ai の上の位置。線は {cls, pts}、mask は西館の外形（白く塗って、奥の本館の線を隠す））
"""
import json, math
import Rhino
import Rhino.Geometry as rg

ATE = '/Users/kida/Developer/atelier/'
ZU_DIR = ATE + 'kadai/kako/zu/'
MYVER = VERSION
T_WALL, T_EAST = 238.0, 150.0
BOARD, PITCH = 135.0, 240.0        # 大和張りの上板の幅（杉 135×15）と割り
Z_BOT = -250.0                     # 大和張りの下端（FL−250、kabeji の CLAD_BOT）
OUT = 8.0                          # 線を面より外へ浮かす（面に隠されないように。大和張りの厚さ15の内）
SHIFT = (0.0, 28.93)               # 育ち舎の立面図の紙→.ai の5枚目（GL の線と梁の先の位置から割り出した、12-06）

exec(open(ATE + 'kadai/kako/gh/run.py', encoding='utf-8').read())
KB = {}
exec(open(ATE + 'kadai/kako/gh/kabeji.py', encoding='utf-8').read(), KB)
Wall, theta, CX, CY, RW, R_ECOL = KB['Wall'], KB['theta'], KB['CX'], KB['CY'], KB['RW'], KB['R_ECOL']
V = json.load(open(ATE + 'kadai/sodachiya/drawings/sodachiya_elevations_1-100_views.json', encoding='utf-8'))
VW = [v for v in V['views'] if v['key'] == 'road'][0]
M3 = VW['model_to_paper_3d']
VDIR = rg.Vector3d(*VW['view_dir'])


def paper(p):
    return [round(M3[0][0] * p.X + M3[0][1] * p.Y + M3[0][2] * p.Z + M3[0][3] + SHIFT[0], 3),
            round(M3[1][0] * p.X + M3[1][1] * p.Y + M3[1][2] * p.Z + M3[1][3] + SHIFT[1], 3)]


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
    opens.append((sa, sb, z0, z1, ' '.join(c[5:])))

# ---- 屋根の下面（壁の上端）：屋根の構造用合板・縁の材・野地板のメッシュに、下から鉛直の線を当てる
doc = __rhino_doc__
mp = rg.MeshingParameters.FastRenderMesh


def layer_geoms(names):
    out = []
    for L_ in doc.Layers:
        if (L_.FullPath or '') in ['claude::モデル::' + n for n in names]:
            for o in doc.Objects.FindByLayer(L_) or []:
                g = o.Geometry
                if isinstance(g, rg.Extrusion):
                    g = g.ToBrep()
                out.append(g)
    return out


under = rg.Mesh()
for g in layer_geoms(['屋根::屋根の構造用合板', '屋根::縁の材', '屋根::野地板', '屋根::光の筋のガラス']):   # 光の筋（対の梁のあいだ）には合板が無い（12-06：壁の上端がそこで落ちて嘴に見えた）
    if isinstance(g, rg.Brep):
        for m in rg.Mesh.CreateFromBrep(g, mp) or []:
            under.Append(m)
    elif isinstance(g, rg.Mesh):
        under.Append(g)


def z_top(p):
    ray = rg.Ray3d(rg.Point3d(p.X, p.Y, 1000.0), rg.Vector3d(0, 0, 1))
    t = rg.Intersect.Intersection.MeshRay(under, ray)
    return 1000.0 + t if t >= 0 else None


# ---- 外壁の外の面（メッシュ）と板の線・開口の線。点は上板の両端（割り 240 の 0 と 135）
S = sorted(set([i * PITCH for i in range(int(W.L // PITCH) + 1)] + [i * PITCH + BOARD for i in range(int(W.L // PITCH) + 1) if i * PITCH + BOARD < W.L] + [W.L]))
pts = []
for s in S:
    p = W.at(s % W.L, thick(s % W.L))
    zt = z_top(p)
    pts.append((s, p, zt))
# 見つからない所（東の壁の、屋根の縁より外など）は、隣の見つかった所から直線で補う
idx = [i for i, (s, p, zt) in enumerate(pts) if zt is not None]
for i, (s, p, zt) in enumerate(pts):
    if zt is None and idx:
        lo = max([j for j in idx if j < i], default=None)
        hi = min([j for j in idx if j > i], default=None)
        if lo is not None and hi is not None:
            zt = pts[lo][2] + (pts[hi][2] - pts[lo][2]) * (i - lo) / float(hi - lo)
        else:
            zt = pts[lo if lo is not None else hi][2]
        pts[i] = (s, p, zt)
wall = rg.Mesh()
for s, p, zt in pts:
    zt = zt if zt is not None else 4500.0
    wall.Vertices.Add(p.X, p.Y, Z_BOT)
    wall.Vertices.Add(p.X, p.Y, zt)
for i in range(len(pts) - 1):
    wall.Faces.AddFace(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
wall.Normals.ComputeNormals()


def outward(s):
    v = W.at(s % W.L, 100.0) - W.at(s % W.L, 0.0)   # 壁の内の面から外へ
    v.Unitize()
    return v


curves = []                                         # (曲線, cls)
for s, p, zt in pts[:-1]:
    if zt is None:
        continue
    q = p - VDIR * OUT                              # 見る人の側へ浮かす
    segs = [(Z_BOT, zt)]
    for a, b, z0, z1, nm in opens:
        if a <= s <= b:
            nsegs = []
            for lo, hi in segs:
                if z0 > lo:
                    nsegs.append((lo, min(hi, z0)))
                if z1 < hi:
                    nsegs.append((max(lo, z1), hi))
            segs = [x for x in nsegs if x[1] - x[0] > 1]
    for lo, hi in segs:
        curves.append((rg.LineCurve(rg.Point3d(q.X, q.Y, lo), rg.Point3d(q.X, q.Y, hi)), 'board'))
for a, b, z0, z1, nm in opens:
    m_ = max(2, int((b - a) // 100))
    ss = [a + (b - a) * i / m_ for i in range(m_ + 1)]
    ring = [W.at(s % W.L, thick(s % W.L)) - VDIR * OUT for s in ss]
    poly = [rg.Point3d(q.X, q.Y, z0) for q in ring] + [rg.Point3d(q.X, q.Y, z1) for q in reversed(ring)]
    poly.append(poly[0])
    curves.append((rg.PolylineCurve(poly), 'open'))
    if '大戸' in nm:                                 # 外付けの引き戸2枚：真ん中の召し合わせ
        q = W.at(((a + b) / 2) % W.L, thick(((a + b) / 2) % W.L)) - VDIR * OUT
        curves.append((rg.LineCurve(rg.Point3d(q.X, q.Y, z0), rg.Point3d(q.X, q.Y, z1)), 'open'))

# ---- 梁が外壁を抜ける所：梁と外壁の面の交わりの線（見る人の側へ浮かす）
beam_m = []
for g in layer_geoms(['架構::梁']):
    ms = rg.Mesh.CreateFromBrep(g, mp) if isinstance(g, rg.Brep) else [g]
    m1 = rg.Mesh()
    for m in ms or []:
        m1.Append(m)
    beam_m.append(m1)
nx = 0
for m in beam_m:
    lines = rg.Intersect.Intersection.MeshMeshFast(m, wall)
    if not lines:
        continue
    for c in rg.Curve.JoinCurves([rg.LineCurve(l) for l in lines], 1.0) or []:
        c.Translate(-VDIR * OUT)
        curves.append((c, 'beam'))
        nx += 1
print('梁と外壁の交わりの線', nx)

# ---- 裏の板の見え（割りの 135〜240）：紙の上の四角。外を向く面だけ、開口と、壁より外の梁の形を抜く
from shapely.geometry import Polygon as _P, Point as _Pt
from shapely.ops import unary_union as _U
outer_ring = _P([(W.at(s, thick(s)).X, W.at(s, thick(s)).Y) for s in [i * 50.0 for i in range(int(W.L // 50.0))]]).buffer(0)
front = []
for m in beam_m:
    m.Faces.ConvertQuadsToTriangles()
    V_ = [rg.Point3d(v) for v in m.Vertices]
    for f in m.Faces:
        c_ = (V_[f.A] + V_[f.B] + V_[f.C]) / 3.0
        if outer_ring.contains(_Pt(c_.X, c_.Y)):
            continue                                # 壁の内の部分（壁に隠れる）
        t_ = _P([paper(V_[f.A]), paper(V_[f.B]), paper(V_[f.C])])
        if t_.area > 1e-6:
            front.append(t_.buffer(0.01))
for g in layer_geoms(['屋根::屋根材とPV', '屋根::縁の材', '屋根::棟のガラスの帯', '屋根::光の筋のガラス', '屋根::屋根の構造用合板', '屋根::野地板']):
    for m in (rg.Mesh.CreateFromBrep(g, mp) or []) if isinstance(g, rg.Brep) else [g]:
        m.Faces.ConvertQuadsToTriangles()
        V_ = [rg.Point3d(v) for v in m.Vertices]
        for f in m.Faces:
            t_ = _P([paper(V_[f.A]), paper(V_[f.B]), paper(V_[f.C])])
            if t_.area > 1e-6:
                front.append(t_.buffer(0.01))     # 屋根は外壁の上で手前にある（軒の出）
holes = list(front)
for a, b, z0, z1, nm in opens:
    if -(outward((a + b) / 2.0) * VDIR) < 0.05:
        continue                                    # 見る人に向かない面の開口（東の壁など）は関係ない
    m_ = max(2, int((b - a) // 100))
    ss = [a + (b - a) * i / m_ for i in range(m_ + 1)]
    ring = [W.at(s % W.L, thick(s % W.L)) for s in ss]
    holes.append(_P([paper(rg.Point3d(q.X, q.Y, z0)) for q in ring] + [paper(rg.Point3d(q.X, q.Y, z1)) for q in reversed(ring)]).buffer(0))
HOLE = _U(holes) if holes else _P()
backs = []
zt_of = dict((round(s, 3), zt) for s, p, zt in pts)
for i in range(int(W.L // PITCH) + 1):
    s0, s1 = i * PITCH + BOARD, min((i + 1) * PITCH, W.L)
    if s1 - s0 < 1:
        continue
    sm = (s0 + s1) / 2.0
    if east_at(sm % W.L):
        continue                                    # 東の壁（本館とのすき間）は張らない
    nv = outward(sm)
    if -(nv * VDIR) < 0.05:
        continue                                    # 見る人に向かない面
    p0, p1 = W.at(s0 % W.L, thick(s0 % W.L)), W.at(s1 % W.L, thick(s1 % W.L))
    z0_, z1_ = zt_of.get(round(s0, 3), 4500.0), zt_of.get(round(s1, 3), 4500.0)
    q = _P([paper(rg.Point3d(p0.X, p0.Y, Z_BOT)), paper(rg.Point3d(p1.X, p1.Y, Z_BOT)), paper(rg.Point3d(p1.X, p1.Y, z1_)), paper(rg.Point3d(p0.X, p0.Y, z0_))]).buffer(0)
    q = q.difference(HOLE)
    for g in getattr(q, 'geoms', [q]):
        if g.area > 0.01:
            backs.append([[round(x, 3), round(y, 3)] for x, y in g.exterior.coords])

# ---- 隠れ線
hp = rg.HiddenLineDrawingParameters()
vp = Rhino.DocObjects.ViewportInfo()
vp.ChangeToParallelProjection(True)
c0 = rg.Point3d(CX, CY, 3000) - VDIR * 300000.0
vp.SetCameraLocation(c0)
vp.SetCameraDirection(VDIR)
vp.SetCameraUp(rg.Vector3d.ZAxis)
vp.SetFrustum(-200000, 200000, -200000, 200000, 1000, 1000000)
hp.SetViewport(vp)
hp.IncludeTangentEdges = False
hp.IncludeHiddenCurves = False
hp.AbsoluteTolerance = 0.5
tags = {}


def add(g, tag):
    if hp.AddGeometry(g, rg.Transform.Identity, tag):
        tags.setdefault(tag, 0)
        tags[tag] += 1


add(wall, 'wall')
for c, cls in curves:
    add(c, cls)
for nm, tag in (('屋根::屋根材とPV', 'roof'), ('屋根::縁の材', 'roof'), ('屋根::棟のガラスの帯', 'roof'), ('屋根::光の筋のガラス', 'roof'),
                ('屋根::屋根の構造用合板', 'roof'), ('屋根::野地板', 'roof'), ('屋根::母屋', 'beam'), ('架構::梁', 'beam')):
    for g in layer_geoms([nm]):
        add(g, tag)
hld = rg.HiddenLineDrawing.Compute(hp, True)
if hld is None:
    raise RuntimeError('隠れ線が作れない')
inv = hld.WorldToHiddenLine
ok, back = inv.TryGetInverse()
out = []
for seg in hld.Segments:
    if seg.SegmentVisibility != rg.HiddenLineDrawingSegment.Visibility.Visible:
        continue
    if seg.ParentCurve is None or seg.ParentCurve.SourceObject is None:
        continue
    tag = seg.ParentCurve.SourceObject.Tag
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
    out.append({'cls': tag, 'pts': qs})
# 西館の外形（紙の上）：外壁の面と屋根の層のメッシュの三角形を紙に写して和をとる
from shapely.geometry import Polygon as _Poly
from shapely.ops import unary_union as _union
tris = []
msh = [wall]
for g in layer_geoms(['屋根::屋根材とPV', '屋根::縁の材', '屋根::棟のガラスの帯', '屋根::光の筋のガラス', '屋根::屋根の構造用合板', '屋根::野地板']):
    if isinstance(g, rg.Brep):
        msh += list(rg.Mesh.CreateFromBrep(g, mp) or [])
    elif isinstance(g, rg.Mesh):
        msh.append(g)
for m in msh:
    m.Faces.ConvertQuadsToTriangles()
    V_ = [paper(rg.Point3d(v)) for v in m.Vertices]
    for f in m.Faces:
        t_ = _Poly([V_[f.A], V_[f.B], V_[f.C]])
        if t_.area > 1e-6:
            tris.append(t_.buffer(0.02))
sil = _union(tris).buffer(-0.02)
mask = [[[round(x, 3), round(y, 3)] for x, y in p.exterior.coords] for p in getattr(sil, 'geoms', [sil])]
json.dump({'items': out, 'mask': mask, 'backs': backs, 'version': MYVER}, open(ZU_DIR + 'data/present_elev_road.json', 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter
print(MYVER, tags, len(out), dict(Counter(o['cls'] for o in out)))
