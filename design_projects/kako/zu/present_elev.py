# -*- coding: utf-8 -*-
VERSION = 'present_elev 2026-12-06 15:20'     # 版（直すたびに、そのときの時刻に）
"""育ち舎架構プレゼン.ai の5枚目「道路の側の立面図」（西から、右が南）の西館を、西館のモデル（kako.3dm）から描く（12-06）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_elev.py', encoding='utf-8').read())
先に大和張りの板を焼き付けておく：exec(run.py)・bake_parts(['yamatobari'])（gh/yamatobari.py、レイヤー 外壁::大和張り::上板・裏の板）。

ユーザー 12-06：外壁の大和張りは板の線を全部。屋根の下に見える架構は梁の先だけ（ガラスの奥の物は描かない）。
上板 135・割り 240（裏の板の見え 105）、裏の板の見えは薄いグレー。梁が外壁を抜ける所の線も（ユーザー 12-06）。
12-06（ユーザー：Rhino から生成できないか）：前は板の線とグレーを紙の上で作っていて、軒の下の上端の不ぞろい・梁の脇の
グレーの三角が出た。いまは板が Rhino の立体（yamatobari）で、全部 Rhino の隠れ線から：
  線＝板・屋根・梁の隠れ線（梁が板を抜ける所は、板の穴の縁が線になる）。
  グレー＝隠れ線の見える線で紙を区切った面のうち、見る向きの光線がいちばん手前で当たる物が裏の板の面。
  板の奥に、穴の無い面（壁の層の大和張りの内の面 208、東は 150）を置いて、窓・戸の奥の物を隠す（この面の線は描かない）。
  線の種類：開口の縁（kabeji の OPEN_DEF の四角）に乗る板の線は 'open'、西館の外形に乗るのは 'wall'、
  梁の形の中の板の線（梁が板を抜ける所）は 'beam'、ほかの板の線は 'board'。
出力：zu/data/present_elev_road.json（紙の mm、5枚目の .ai の上の位置。線は {cls, pts}、mask は西館の外形（白く塗って、
奥の本館の線を隠す）、backs は裏の板の見える面（グレー））
"""
import json, math
import Rhino
import Rhino.Geometry as rg

ATE = '/Users/kida/Developer/atelier/'
ZU_DIR = ATE + 'kadai/kako/zu/'
MYVER = VERSION
T_WALL, T_EAST = 238.0, 150.0
Z_BOT = -250.0                     # 大和張りの下端（FL−250、kabeji の CLAD_BOT）
O_HIDE = 207.0                     # 奥の隠す面（大和張りの裏の板の内の面 208 の少し内）
OUT = 8.0                          # 大戸の召し合わせの線を、板の面より外へ浮かす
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


def to_mesh(gs):
    m = rg.Mesh()
    for g in gs:
        if isinstance(g, rg.Brep):
            for x in rg.Mesh.CreateFromBrep(g, mp) or []:
                m.Append(x)
        elif isinstance(g, rg.Mesh):
            m.Append(g)
    return m


UE = layer_geoms(['外壁::大和張り::上板'])
URA = layer_geoms(['外壁::大和張り::裏の板'])
if not UE or not URA:
    raise RuntimeError('大和張りの板が無い：先に run.py の bake_parts([\'yamatobari\'])')
ROOF_L = ['屋根::屋根材とPV', '屋根::縁の材', '屋根::棟のガラスの帯', '屋根::光の筋のガラス', '屋根::屋根の構造用合板', '屋根::野地板']
ROOF = layer_geoms(ROOF_L)
BEAM = layer_geoms(['架構::梁']) + layer_geoms(['屋根::母屋'])

# ---- 奥の隠す面：壁の線から O_HIDE（東は T_EAST）の線を、FL−250 から屋根の面の50上まで（板の上端は屋根の面、
#      屋根の層がその上を覆う）。穴は無い。この面の線は描かない
roofB = build(['yane'])['yane']['roof']
hide = rg.Mesh()
n_h = int(W.L // 100.0)
for i in range(n_h + 1):
    s = (i * 100.0) % W.L
    p = W.at(s, T_EAST if east_at(s) else O_HIDE)
    zr = KB['roof_z'](roofB, p.X, p.Y)
    zr = (zr if zr is not None else 4500.0) + 50.0
    hide.Vertices.Add(p.X, p.Y, Z_BOT)
    hide.Vertices.Add(p.X, p.Y, zr)
for i in range(n_h):
    hide.Faces.AddFace(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)
hide.Normals.ComputeNormals()


def outward(s):
    v = W.at(s % W.L, 100.0) - W.at(s % W.L, 0.0)   # 壁の内の面から外へ
    v.Unitize()
    return v


# ---- 開口の縁（線の種類を 'open' にするため）と大戸の召し合わせ
open_rings = []
extra = []                                          # (曲線, cls)
for a, b, z0, z1, nm in opens:
    if -(outward((a + b) / 2.0) * VDIR) < 0.05:
        continue                                    # 見る人に向かない面
    m_ = max(2, int((b - a) // 100))
    ss = [a + (b - a) * i / m_ for i in range(m_ + 1)]
    ring = [W.at(s % W.L, T_WALL) for s in ss]
    open_rings.append([paper(rg.Point3d(q.X, q.Y, z0)) for q in ring] + [paper(rg.Point3d(q.X, q.Y, z1)) for q in reversed(ring)])
    if '大戸' in nm:                                 # 外付けの引き戸2枚：真ん中の召し合わせ
        q = W.at(((a + b) / 2) % W.L, T_WALL) - VDIR * OUT
        extra.append((rg.LineCurve(rg.Point3d(q.X, q.Y, z0), rg.Point3d(q.X, q.Y, z1)), 'open'))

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


add(hide, 'hide')
for g in UE + URA:
    add(g, 'board')
for g in ROOF:
    add(g, 'roof')
for g in BEAM:
    add(g, 'beam')
for c, cls in extra:
    add(c, cls)
hld = rg.HiddenLineDrawing.Compute(hp, True)
if hld is None:
    raise RuntimeError('隠れ線が作れない')
ok, back = hld.WorldToHiddenLine.TryGetInverse()


def h2w(x, y):
    w = rg.Point3d(x, y, 0.0)
    w.Transform(back)
    return w


segs = []                                           # (tag, [(x, y) 隠れ線の面の上])
for seg in hld.Segments:
    if seg.SegmentVisibility != rg.HiddenLineDrawingSegment.Visibility.Visible:
        continue
    if seg.ParentCurve is None or seg.ParentCurve.SourceObject is None:
        continue
    crv = seg.CurveGeometry
    if crv is None:
        continue
    pl = crv.ToPolyline(0.5, 0.5, 0, 0)
    pl = pl.ToPolyline() if pl else None
    if pl is None or pl.Count < 2:
        continue
    segs.append((seg.ParentCurve.SourceObject.Tag, [(q.X, q.Y) for q in pl]))

# ---- 西館の外形（紙の上）：板・奥の面・屋根の三角形を紙に写して和をとる
from shapely.geometry import Polygon as _P, LineString as _L, MultiLineString as _ML, Point as _Pt
from shapely.ops import unary_union as _U, polygonize as _poly
tris = []
for m in [hide, to_mesh(UE), to_mesh(URA), to_mesh(ROOF)]:
    m.Faces.ConvertQuadsToTriangles()
    V_ = [paper(rg.Point3d(v)) for v in m.Vertices]
    for f in m.Faces:
        t_ = _P([V_[f.A], V_[f.B], V_[f.C]])
        if t_.area > 1e-6:
            tris.append(t_.buffer(0.02))
sil = _U(tris).buffer(-0.02)
mask = [[[round(x, 3), round(y, 3)] for x, y in p.exterior.coords] for p in getattr(sil, 'geoms', [sil])]

# ---- グレー：見える線（奥の面の線も含む）で区切った面ごとに、見る向きの光線がいちばん手前で当たる物を調べる
M_URA = to_mesh(URA)
M_ELSE = to_mesh(UE + ROOF + BEAM)
M_ELSE.Append(hide)
def _ext(p, d=3.0):
    """線の両端を d（mm、実寸）延ばす：隠れ線の見える線は、隠す物の縁の手前（許容差 0.5）で止まり、つながらないことがある"""
    p = list(p)
    for i0, i1, at in ((0, 1, 0), (-1, -2, len(p))):
        (x0, y0), (x1, y1) = p[i0], p[i1]
        L_ = math.hypot(x0 - x1, y0 - y1)
        if L_ > 1e-9:
            p.insert(at, (x0 + (x0 - x1) / L_ * d, y0 + (y0 - y1) / L_ * d))
    return p


W2H = hld.WorldToHiddenLine


def h_outline(g):
    """板の立体を隠れ線の面へ写した形（穴も含む）の縁の線。見える線だけでは、開口の縁が裏の板のすき間で
    閉じず、開口と下の板のすき間が一つの面になってグレーに塗られた（12-06）。板の形の縁も足して面を分ける"""
    m = to_mesh([g])
    m.Faces.ConvertQuadsToTriangles()
    V_ = []
    for v in m.Vertices:
        q = rg.Point3d(v)
        q.Transform(W2H)
        V_.append((q.X, q.Y))
    ts = [_P([V_[f.A], V_[f.B], V_[f.C]]) for f in m.Faces]
    u = _U([t.buffer(0.01) for t in ts if t.area > 1e-4]).buffer(-0.01)
    out_ = []
    for p_ in getattr(u, 'geoms', [u]):
        if p_.is_empty:
            continue
        out_.append(_L(p_.exterior.coords))
        out_ += [_L(r.coords) for r in p_.interiors]
    return out_


extra_l = []
for g in UE + URA:
    extra_l += h_outline(g)
from shapely import set_precision as _sp
# 0.5 mm（実寸）の格子にそろえてから結ぶ：ほぼ重なる線（隠れ線と板の形の縁）が細かく食い違うと、面が閉じず、
# 開口と隣の裏の板のすき間が一つの面になってグレーに塗られた（12-06）
lines = _U([g for g in (_sp(x, 0.5) for x in [_L(_ext(p)) for t, p in segs if len(p) >= 2] + extra_l) if not g.is_empty])
if globals().get('DEBUG_DUMP'):
    json.dump({'segs': [[t, p] for t, p in segs], 'extra': [list(l.coords) for l in extra_l]}, open(DEBUG_DUMP, 'w'))
def _no_holes(p):
    """穴のある面を、穴の真ん中を通る線で切って、穴の無い面の並びにする（backs は外の輪だけを塗るので、
    穴（開口など）があると開口までグレーになった、12-06）"""
    from shapely.ops import split as _split
    if not p.interiors:
        return [p]
    c = _P(p.interiors[0]).centroid
    x0, y0, x1, y1 = p.bounds
    out_ = []
    for q in _split(p, _L([(c.x, y0 - 10), (c.x, y1 + 10)])).geoms:
        out_ += _no_holes(q)
    return out_


backs = []
n_face = 0
for poly in _poly(lines):
    if poly.area < 1.0:                             # 隠れ線の面の上で 1 mm²（実寸）より小さいかけら
        continue
    n_face += 1
    q = poly.representative_point()
    w = h2w(q.x, q.y)
    ray = rg.Ray3d(w - VDIR * 1.0e6, VDIR)
    t1 = rg.Intersect.Intersection.MeshRay(M_URA, ray)
    if t1 < 0:
        continue
    t2 = rg.Intersect.Intersection.MeshRay(M_ELSE, ray)
    if t2 >= 0 and t2 < t1 - 0.5:
        continue
    for g in _no_holes(poly):
        backs.append([paper(h2w(x, y)) for x, y in g.exterior.coords])
print('面 %d・裏の板の見える面 %d' % (n_face, len(backs)))

# ---- 線の種類を決めて、紙へ
OPEN_Z = _U([_P(r).exterior.buffer(0.15) for r in open_rings]) if open_rings else None
SIL_Z = sil.boundary.buffer(0.15)
BEAM_P = []
for m in [to_mesh(BEAM)]:
    m.Faces.ConvertQuadsToTriangles()
    V_ = [paper(rg.Point3d(v)) for v in m.Vertices]
    for f in m.Faces:
        t_ = _P([V_[f.A], V_[f.B], V_[f.C]])
        if t_.area > 1e-6:
            BEAM_P.append(t_.buffer(0.05))
BEAM_Z = _U(BEAM_P)
out = []
for tag, p in segs:
    if tag == 'hide':
        continue
    qs = [paper(h2w(x, y)) for x, y in p]
    cls = tag
    if tag == 'board':
        ln = _L(qs)
        if ln.length > 0:
            if OPEN_Z is not None and ln.intersection(OPEN_Z).length > 0.9 * ln.length:
                cls = 'open'
            elif ln.intersection(SIL_Z).length > 0.9 * ln.length:
                cls = 'wall'
            elif ln.intersection(BEAM_Z).length > 0.9 * ln.length:
                cls = 'beam'
    out.append({'cls': cls, 'pts': qs})
json.dump({'items': out, 'mask': mask, 'backs': backs, 'version': MYVER}, open(ZU_DIR + 'data/present_elev_road.json', 'w', encoding='utf-8'), ensure_ascii=False)
from collections import Counter
print(MYVER, tags, len(out), dict(Counter(o['cls'] for o in out)))
