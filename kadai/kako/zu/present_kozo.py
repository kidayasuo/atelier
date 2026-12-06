"""育ち舎架構プレゼン.ai の6枚目「構造　架構と耐力壁の分布」を描き直す（12-06）。クラウドで：python3 kadai/kako/zu/present_kozo.py [確認の png]
本館は前の課題と同じ（sodachiya/present/tools/kozo.py と同じ 3dm・投影・倍率・位置）。西館は西館のモデル（kako.3dm）から：
Rhino で zu/present_kozo_rh.py を走らせて zu/data/kozo_nishi.json（架構の部材と外壁の構造用合板、世界座標 mm）を書いておく。

西館の耐力壁（kettei.md 6節、ユーザー 11-29〜12-04）：
  南北（桁の方向）：西の壁のスパン12〜17（低い窓の帯の上の横材 z750 より上の合板）、東の壁のスパン12〜17（全部片面張り）。
  東西（梁間）：北の妻。斜め（両方向）：北西の斜めの壁と曲がり（面の向きで分ける）。
  南の妻（k8）は合板の耐力壁にせず、柱と上下の壁の枠で受ける：本館の南の妻と同じ「門型」の色（淡い青）で示す。
  階段の箱の壁は耐力壁にしない（ユーザー 11-30）ので描かない。スパン8〜11の東と西の壁も数えない（描かない）。
出力：zu/data/present_kozo.json（素材の mm、左上から・下向き +。kozo.py の _parts.json と同じ group と並び）
"""
VERSION = 'present_kozo 2026-12-06 14:40'
import os, sys, math, json
import numpy as np
import rhino3dm as r
from matplotlib.colors import to_rgb, to_hex
from shapely.geometry import Polygon as SPoly, LineString as SLine
from shapely.ops import unary_union, linemerge

ATE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
SOD = os.path.join(ATE, 'kadai', 'sodachiya')
sys.path.insert(0, os.path.join(SOD, 'model', 'build', 'south'))
from uv import uv, xy  # noqa: E402

NISHI_JSON = os.path.join(ATE, 'kadai', 'kako', 'zu', 'data', 'kozo_nishi.json')
OUT = os.path.join(ATE, 'kadai', 'kako', 'zu', 'data', 'present_kozo.json')
PNG = sys.argv[1] if len(sys.argv) > 1 else None

H = 150.0
C_MEM, C_MEM_E = '#EEEAE3', '#3A3A3A'
WALL_C = {'NS': '#D24A2A', 'EW': '#2E6DB4', 'DG': '#8A4FB5', 'PT': '#9DB8DA'}

# ---- 投影（kozo.py と同じ）。倍率と位置は前の素材の「本館」「西館」の名前の位置から割り出した（12-06、階段の箱の印で確かめて 0.003 mm）
P0 = np.r_[xy(28.5, -1.0), 0.0] / 1000
GAP = 6.0
_t = xy(36.0, -5.0) - xy(36.0, 0.0)
SH = np.r_[_t / np.linalg.norm(_t) * GAP, 0.0]
AZ, EL = math.radians(225.0), math.radians(33.0)
CAM = np.array([math.sin(AZ) * math.cos(EL), math.cos(AZ) * math.cos(EL), math.sin(EL)])
FWD = -CAM
RIGHT = np.cross(FWD, [0, 0, 1.0]); RIGHT /= np.linalg.norm(RIGHT)
UP = np.cross(RIGHT, FWD)
SC = 4.307471977549547
OX, OY = 129.8993736, 48.07024903


def pj(P):
    Q = np.atleast_2d(P) - P0
    return np.c_[Q @ RIGHT, Q @ UP]


def dep(P):
    return float((np.atleast_2d(P) - P0).mean(0) @ CAM)


def A2(P):
    Q = pj(P)
    return np.c_[Q[:, 0] * SC + OX, Q[:, 1] * SC + OY]


# ---------------------------------------------------------------- 本館（kozo.py と同じ）
m = r.File3dm.Read(os.path.join(SOD, 'model', 'sodachiya_exact_mesh.3dm'))
lname = {l.Index: l.Name for l in m.Layers}
MEMBER_LAYERS = ('11a_', '11b_', '11c_')


def sample(c, n=40):
    if isinstance(c, r.PolylineCurve):
        P = [(c.Point(i).X, c.Point(i).Y, c.Point(i).Z) for i in range(c.PointCount)]
    elif isinstance(c, r.NurbsCurve) and c.Degree == 1:
        P = [(c.Points[i].X, c.Points[i].Y, c.Points[i].Z) for i in range(len(c.Points))]
    else:
        d = c.Domain
        P = [(p.X, p.Y, p.Z) for p in (c.PointAt(d.T0 + (d.T1 - d.T0) * i / n) for i in range(n + 1))]
    P = np.array(P) / 1000
    if len(P) > 2 and np.linalg.norm(P[0] - P[-1]) < 1e-6:
        P = P[:-1]
    return P


def mesh_faces(g):
    V = np.array([(p.X, p.Y, p.Z) for p in g.Vertices]) / 1000
    F = []
    for i in range(len(g.Faces)):
        f = g.Faces[i]
        F.append([f[0], f[1], f[2]] if f[3] == f[2] else [f[0], f[1], f[2], f[3]])
    return V, F


def feature_edges(V, F, ang=25.0):
    nrm = []
    for f in F:
        P = V[f]
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if len(f) == 4:
            n = n + np.cross(P[2] - P[0], P[3] - P[0])
        nl = np.linalg.norm(n)
        nrm.append(n / nl if nl > 0 else n)
    key = np.round(V, 4)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    E = {}
    for fi, f in enumerate(F):
        for a, b in zip(f, f[1:] + f[:1]):
            k = tuple(sorted((inv[a], inv[b])))
            if k[0] == k[1]:
                continue
            E.setdefault(k, [a, b, []])[2].append(fi)
    out = []
    ca = math.cos(math.radians(ang))
    for a, b, fs in E.values():
        if len(fs) == 1 or any(abs(float(nrm[fs[0]] @ nrm[j])) < ca for j in fs[1:]):
            out.append((V[a], V[b]))
    return nrm, out


def prism(g):
    A = sample(g.Profile3d(0, 0.0))
    B = sample(g.Profile3d(0, 1.0))
    n = min(len(A), len(B))
    A, B = A[:n], B[:n]
    faces = [A, B[::-1]] + [np.array([A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]]) for i in range(n)]
    edges = [(A[i], A[(i + 1) % n]) for i in range(n)] + [(B[i], B[(i + 1) % n]) for i in range(n)]
    if n <= 12:
        edges += [(A[i], B[i]) for i in range(n)]
    return faces, edges


members = []        # (面のリスト, 辺のリスト)、座標は m
for o in m.Objects:
    ln = lname[o.Attributes.LayerIndex]
    if not ln.startswith(MEMBER_LAYERS):
        continue
    g = o.Geometry
    if isinstance(g, r.Extrusion):
        f, e = prism(g)
    elif isinstance(g, r.Mesh):
        V, F = mesh_faces(g)
        f = [V[ff] for ff in F]
        _, e = feature_edges(V, F)
    else:
        continue
    members.append((f, e))


def cls_honkan(u, v):
    if v > 13.0:
        return 'NS'
    if u > 57.1:
        return 'EW'
    if u < 0.3:
        return 'PT'
    if v < 0.15:
        return 'NS'
    return None


walls = []          # (面 or 辺, 分類)
for o in m.Objects:
    ln = lname[o.Attributes.LayerIndex]
    g = o.Geometry
    if not (ln.startswith('17_') and isinstance(g, r.Mesh)):
        continue
    V, F = mesh_faces(g)
    nrm, edges = feature_edges(V, F)
    for fi, f in enumerate(F):
        c = V[f].mean(0)
        k = cls_honkan(*uv(c[0] * 1000, c[1] * 1000))
        if k:
            walls.append((V[f], k))
    for a, b in edges:
        c = (a + b) / 2
        k = cls_honkan(*uv(c[0] * 1000, c[1] * 1000))
        if k:
            walls.append((np.array([a, b]), 'edge:' + k))
n_honkan = len(members)

# ---------------------------------------------------------------- 西館（kako.3dm から）
NJ = json.load(open(NISHI_JSON, encoding='utf-8'))
for mb in NJ['members']:
    V = np.array(mb['V']) / 1000 + SH
    f = [V[t] for t in mb['F']]
    e = []
    for pl in mb['E']:
        P = np.array(pl) / 1000 + SH
        e += [(P[i], P[i + 1]) for i in range(len(P) - 1)]
    members.append((f, e))


def u_dir(u, v):
    a, b = xy(u - 0.25, v), xy(u + 0.25, v)
    return (b - a) / np.linalg.norm(b - a)


Z_BAND = 750.0          # 西の低い窓の帯の上の横材（椅子の窓の上 z0.75）。その上の合板を数える


def cls_at(x, y, nx, ny):
    """壁の点（世界 mm）と外向きから：(分類, 西の帯の下を除くか)"""
    u, v = uv(x, y)
    cc = abs(float(np.array([nx, ny]) @ u_dir(u, v)))
    if cc > 0.9:
        return ('EW' if u > 36.0 else 'PT'), False     # 北の妻／南の妻（柱と上下の壁の枠）
    if u < 33.0:
        return None, False                              # スパン8〜11の東と西の壁（南西の角の丸みも）は数えない
    if v > -3.0:
        return 'NS', False                              # 東の壁のスパン12〜17
    return ('NS' if cc < 0.42 else 'DG'), True          # 西の壁・曲がり・北西の斜め（帯の下は数えない）


from shapely.geometry import box as sbox
from shapely.ops import unary_union as _uu
S = np.array(NJ['S'])                    # s, x, y, nx, ny
WP = _uu([SPoly(w['ext'], w['holes']).buffer(0) for w in NJ['wall']])
REG = {}
for i in range(len(S) - 1):
    m_ = (S[i] + S[i + 1]) / 2
    k, band = cls_at(m_[1], m_[2], m_[3], m_[4])
    if k:
        REG.setdefault(k, []).append(sbox(S[i, 0], Z_BAND if band else -1e4, S[i + 1, 0], 1e5))


def to3d(pts):
    """(s, z) の線を、100 mm ごとに細かくして世界の m へ"""
    out = []
    P = np.array(pts)
    for j in range(len(P) - 1):
        a, b = P[j], P[j + 1]
        n = max(1, int(np.hypot(*(b - a)) / 100.0))
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(a + (b - a) * t)
    out.append(P[-1])
    Q = np.array(out)
    X = np.interp(Q[:, 0], S[:, 0], S[:, 1]); Y = np.interp(Q[:, 0], S[:, 0], S[:, 2])
    return np.c_[X, Y, Q[:, 1]] / 1000 + SH


wall_regions = {}       # 分類 → [(外形 3D, [穴 3D])]
for k, rects in REG.items():
    G = WP.intersection(_uu(rects).buffer(0.5).buffer(-0.5))
    for pg in getattr(G, 'geoms', [G]):
        if pg.geom_type != 'Polygon' or pg.area < 1e4:
            continue
        wall_regions.setdefault(k, []).append((pg, to3d(list(pg.exterior.coords)), [to3d(list(h.coords)) for h in pg.interiors]))

# ---------------------------------------------------------------- 部品（kozo.py と同じ形）
GRN = {'kako': '架構（柱・梁・桁・2階の床梁）', 'wall.NS': '耐力壁：南北（桁の方向）', 'wall.EW': '耐力壁：東西（梁間）',
       'wall.DG': '耐力壁：斜め（両方向）', 'wall.PT': '南の妻の垂れ壁・袖壁（門型）'}
GR = {}


def rec_path(g, pts, stroke=None, fill=None, lw=0.0, closed=False, op=1.0):
    GR.setdefault(g, []).append(dict(pts=[[round(float(x), 3), round(float(H - y), 3)] for x, y in pts], closed=closed,
                                     stroke=stroke, fill=fill, lw=round(float(lw), 3), op=round(op, 3)))


def _polys(geo):
    gs = getattr(geo, 'geoms', [geo])
    return [g for g in gs if g.geom_type == 'Polygon' and g.area > 1e-4]


def _rec_union(g, polys2d, fill, op, extra=()):
    U = unary_union([SPoly(q).buffer(0.01) for q in polys2d if len(q) >= 3] + [p.buffer(0.01) for p in extra])
    for pg in _polys(U.simplify(0.02)):
        rec_path(g, list(pg.exterior.coords)[:-1], fill=fill, closed=True, op=op)
        GR[g][-1]['holes'] = [[[round(float(x), 3), round(float(H - y), 3)] for x, y in list(h.coords)[:-1]]
                              for h in pg.interiors if SPoly(h).area > 0.05]


def _rec_lines(g, segs2d, color, lw, op):
    L = [SLine(q) for q in segs2d if np.linalg.norm(q[1] - q[0]) > 1e-3]
    if not L:
        return
    M_ = linemerge(L)
    for ln_ in getattr(M_, 'geoms', [M_]):
        rec_path(g, list(ln_.simplify(0.02).coords), stroke=color, lw=lw, op=op)


for faces, edges in sorted(members, key=lambda t: np.mean([dep(P) for P in t[0]])):
    _rec_union('kako', [A2(P) for P in faces], C_MEM, 1.0)
    _rec_lines('kako', [A2(np.array([a, b])) for a, b in edges], C_MEM_E, 0.18, 1.0)
for k in ('PT', 'NS', 'DG', 'EW'):
    fs = [A2(P) for P, kk in walls if kk == k]
    es = [A2(P) for P, kk in walls if kk == 'edge:' + k]
    fsp = []
    for pg, ext, holes in wall_regions.get(k, []):
        # 西館の壁：壁に沿って 300 ごとの帯に切って紙へ（曲がった壁も一つずつは平らに近い）。開口は帯の穴として抜ける
        s0, s1 = pg.bounds[0], pg.bounds[2]
        for x0 in np.arange(s0, s1, 300.0):
            piece = pg.intersection(sbox(x0, -1e5, min(x0 + 300.0, s1), 1e5))
            for q in getattr(piece, 'geoms', [piece]):
                if q.geom_type != 'Polygon' or q.area < 1.0:
                    continue
                qq = SPoly(A2(to3d(list(q.exterior.coords))), [A2(to3d(list(h.coords))) for h in q.interiors]).buffer(0)
                fsp.append(qq)
        es += [np.array([P[i], P[i + 1]]) for P in [A2(ext)] + [A2(h) for h in holes] for i in range(len(P) - 1)]
    if fs or fsp:
        _rec_union('wall.' + k, fs, WALL_C[k], 0.28 if k == 'PT' else 0.55, extra=fsp)
    if es:
        _rec_lines('wall.' + k, es, to_hex(np.array(to_rgb(WALL_C[k])) * 0.72), 0.25 if k != 'PT' else 0.18, 0.55 if k == 'PT' else 0.9)

# 西館のラベルの点（素材の mm）：前のラベルの指す点を描き直す時のために
def P3(u, v, z):
    return np.r_[xy(u, v) / 1000, z] + (SH if v < -0.8 else 0)


pts = {}
for key, (u, v, z) in dict(east=(42.0, -1.2, 1.8), south=(21.0, -6.0, 1.5), west=(29.0, -14.2, 0.8)).items():
    p = A2(P3(u, v, z))[0]
    pts[key] = [round(float(p[0]), 3), round(float(H - p[1]), 3)]

json.dump(dict(version=VERSION, nishi=NJ['version'], groups={g: dict(name=GRN[g], paths=p) for g, p in GR.items()}, pts=pts),
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
print(VERSION, '本館の部材', n_honkan, '西館の部材', len(members) - n_honkan, {g: len(p) for g, p in GR.items()})

if PNG:
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import PolyCollection
    fig = plt.figure(figsize=(380 / 25.4 * 2, H / 25.4 * 2))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 380); ax.set_ylim(H, 0); ax.set_aspect('equal'); ax.axis('off')
    for g in ('kako', 'wall.PT', 'wall.NS', 'wall.DG', 'wall.EW'):
        for p in GR.get(g, []):
            P = np.array(p['pts'])
            if p['closed']:
                from matplotlib.path import Path as MPath
                from matplotlib.patches import PathPatch
                vs = [P] + [np.array(h) for h in p.get('holes', [])]
                codes = []
                for v_ in vs:
                    codes += [MPath.MOVETO] + [MPath.LINETO] * (len(v_) - 1)
                ax.add_patch(PathPatch(MPath(np.vstack(vs), codes), fc=to_rgb(p['fill']) + (p['op'],), ec='none'))
            else:
                ax.plot(P[:, 0], P[:, 1], color=p['stroke'], lw=p['lw'] * 0.6, alpha=p['op'])
    fig.savefig(PNG, dpi=300)
