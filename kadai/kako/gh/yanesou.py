# -*- coding: utf-8 -*-
#! python 3
VERSION = 'yanesou 2026-11-29 19:35'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「屋根の層」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm。

屋根の面（梁の上端の面、yane の roof）の上の層を、建物の全体に作る（kettei.md 4節の層、ユーザー 11-16・11-17・11-29）。
  梁の上端を0として：連続の断熱 tIns（0〜50、壁の外の面の線の内だけ、軒の出には入れない）／通気垂木 rW×rH @rP
  （50〜95、勾配の向き、架構の線に沿う向き）／野地板 tNoji（95〜119）／屋根材とPV tRoof（119〜159）
  光の筋：架構の線の上の対の梁のあいだ（幅 gap、180）は、屋根の層を切って乳白のガラス（野地板の高さ）
  棟の側：スリットの西の縁（棟の側の縁の材の東の面）より西だけ。帯のガラスとスリットは天井の部品
  通気垂木は、断熱の上から断熱ビスで母屋へ留める。軒の出では、壁ぎわの縁の材から片持ち（kettei.md 4節）。
  軒の出の断熱の無い50の段差の埋め方は未定（kettei.md）。部品では垂木の高さをそろえて、下は空けておく

入力  roof（Brep、yane の roof）・outer（Crv、kabe の outer、壁の外の面）・outline（Crv、kabe の roofB、屋根の縁）・k（List）
      tIns・rW・rH・rP・tNoji・tRoof・gap・bandW・slit・eW（棟の側、天井の部品と同じ）
出力  out（使わない）・ins（断熱）・rafters（通気垂木）・noji（野地板）・roofing（屋根材とPV）・hikari（光の筋のガラス）・log
"""
import math

try:
    import Rhino.Geometry as rg
    _RHINO = True
except Exception:
    _RHINO = False

CX, CY, RW = 194662.93237, -41348.26335, 205017.7
TH_S = math.atan2(-65173.47495 - CY, -8965.4788 - CX) % (2 * math.pi)
PITCH = 3000.0
V_EAST_OUT = 900.0
TOL = 0.1
DEF = dict(tIns=50.0, rW=60.0, rH=45.0, rP=455.0, tNoji=24.0, tRoof=40.0, gap=180.0, bandW=1600.0, slit=300.0, eW=100.0)


def theta(k):
    return TH_S - PITCH * (k - 1.0) / RW


def _th(x, y):
    t = math.atan2(y - CY, x - CX)
    return t + 2 * math.pi * round((TH_S - t) / (2 * math.pi))


def k_of(x, y):
    return 1.0 + (TH_S - _th(x, y)) * RW / PITCH


def roof_z(roof, x, y):
    ln = rg.LineCurve(rg.Point3d(x, y, -1e4), rg.Point3d(x, y, 3e4))
    ok, cs, ps = rg.Intersect.Intersection.CurveBrep(ln, roof, TOL)
    return ps[0].Z if ok and ps and len(ps) else None


def _normal(roof, p):
    ok, cp, ci, s, t, n = roof.ClosestPoint(p, 2000.0)
    if not ok:
        raise ValueError('屋根の面の上に点が無い')
    n.Unitize()
    return n if n.Z > 0 else -n


def slope_at(roof, k_):
    """架構の線 k（小数でもよい）の東の近くの勾配（tan）"""
    th = theta(k_)
    d = (math.cos(th), math.sin(th))
    zs = [roof_z(roof, CX + r_ * d[0], CY + r_ * d[1]) for r_ in (RW + V_EAST_OUT + 500.0, RW + V_EAST_OUT + 4500.0)]
    if None in zs:
        return None
    return (zs[0] - zs[1]) / 4000.0


class Band:
    """棟の側の線（本館の中心からの半径、k の関数）：帯の西の縁・スリットの西の縁（鋼板の帯の東）・鋼板の帯の西"""

    def __init__(self, roof, ks, P):
        self.kk, self.h = [], []
        k_ = ks[0] - 1.0
        while k_ <= ks[-1] + 1.0 + 1e-9:
            s_ = slope_at(roof, k_)
            if s_ is not None:
                self.kk.append(k_)
                self.h.append(P['bandW'] / math.sqrt(1.0 + s_ * s_))
            k_ += 0.25
        if len(self.kk) < 2:
            raise ValueError('棟の帯：屋根の面の勾配が取れない')
        self.P = P

    def hb(self, k_):
        kk, h = self.kk, self.h
        if k_ <= kk[0]:
            return h[0]
        if k_ >= kk[-1]:
            return h[-1]
        i = max(j for j in range(len(kk) - 1) if kk[j] <= k_)
        t = (k_ - kk[i]) / (kk[i + 1] - kk[i])
        return h[i] + (h[i + 1] - h[i]) * t

    def r(self, k_, which):
        b = RW + V_EAST_OUT + self.hb(k_)
        e = b + self.P['slit']                     # スリットの西の縁＝棟の側の縁の材の東の面
        return {'band': b, 'stripE': e, 'stripM': e + self.P['eW'] / 2.0, 'stripW': e + self.P['eW']}[which]

    def curve(self, which, k0, k1):
        pts = []
        k_ = k0
        while k_ <= k1 + 1e-9:
            th = theta(k_)
            r_ = self.r(k_, which)
            pts.append(rg.Point3d(CX + r_ * math.cos(th), CY + r_ * math.sin(th), 0))
            k_ += 0.1
        return rg.PolylineCurve(pts)

    def side(self, x, y, which):
        """点が線より西（+1）か東（−1）か"""
        return 1 if math.hypot(x - CX, y - CY) > self.r(k_of(x, y), which) else -1


def _thicken(pc, n0, c0, z0, t, log, what):
    """屋根の面の切れ端 pc を、法線の向きに z0 だけずらし、そこから厚さ t（z0、t は上が＋）の立体に"""
    base = pc
    if abs(z0) > 1e-6:
        base = None
        for sg in (1, -1):
            o = rg.Brep.CreateOffsetBrep(pc, sg * abs(z0), False, False, TOL)
            ob = o[0] if isinstance(o, tuple) else o
            if ob and len(ob) == 1:
                c1 = rg.AreaMassProperties.Compute(ob[0]).Centroid
                if ((c1 - c0) * n0 > 0) == (z0 > 0):
                    base = ob[0]
                    break
    if base is None:
        log.append('%s：面をずらせない' % what)
        return None
    cb = rg.AreaMassProperties.Compute(base).Centroid
    for sg in (1, -1):
        o = rg.Brep.CreateOffsetBrep(base, sg * abs(t), True, False, TOL)
        sb = o[0] if isinstance(o, tuple) else o
        if sb and len(sb) == 1 and sb[0].IsSolid:
            if sb[0].SolidOrientation == rg.BrepSolidOrientation.Inward:
                sb[0].Flip()
            c1 = rg.VolumeMassProperties.Compute(sb[0]).Centroid
            if ((c1 - cb) * n0 > 0) == (t > 0):
                return sb[0]
    log.append('%s：閉じた立体にならない' % what)
    return None


def ext(c, bb, dz=None):
    c_ = c.DuplicateCurve()
    c_.Translate(rg.Vector3d(0, 0, bb.Min.Z - 1000 - c_.PointAtStart.Z))
    return rg.Surface.CreateExtrusion(c_, rg.Vector3d(0, 0, bb.Max.Z - bb.Min.Z + 2000)).ToBrep()


def split_keep(pcs, cutter, keep):
    """面の列 pcs を刃 cutter（曲線の押し出し、一本）で割り、keep(中心) が真のものを残す。刃と交わらない面は割らない"""
    out = []
    cb = cutter.GetBoundingBox(True)
    for pc in pcs:
        parts = (pc.Split(cutter, TOL) or [pc]) if rg.BoundingBox.Intersection(pc.GetBoundingBox(True), cb).IsValid else [pc]
        for q in parts:
            am = rg.AreaMassProperties.Compute(q)
            if am and keep(am.Centroid):
                out.append(q)
    return out


def rafter(roof, a, b, w, h, z0):
    """屋根の面の上 z0 から高さ h、幅 w の材を、平面の a→b に沿って"""
    n_ = max(2, int(a.DistanceTo(b) / 1000.0) + 1)
    secs = []
    T = rg.Vector3d(b - a)
    T.Unitize()
    for i in range(n_):
        q = a + (b - a) * (i / (n_ - 1.0))
        z = roof_z(roof, q.X, q.Y)
        if z is None:
            return None
        p = rg.Point3d(q.X, q.Y, z)
        n = _normal(roof, p)
        g = rg.Vector3d.CrossProduct(n, T)
        g.Unitize()
        base = p + n * z0
        c0, c1 = base + g * (w / 2), base - g * (w / 2)
        secs.append(rg.PolylineCurve([c0, c1, c1 + n * h, c0 + n * h, c0]))
    lf = rg.Brep.CreateFromLoft(secs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not lf or len(lf) != 1:
        return None
    s = lf[0].CapPlanarHoles(TOL)
    if s is None or not s.IsSolid:
        return None
    if s.SolidOrientation == rg.BrepSolidOrientation.Inward:
        s.Flip()
    return s


def run(roof, outer, outline, ks, P):
    log = []
    ks = sorted(ks)
    bb = roof.GetBoundingBox(True)
    band = Band(roof, ks, dict(P))
    out0 = outer.DuplicateCurve()
    out0.Translate(rg.Vector3d(0, 0, -out0.PointAtStart.Z))
    ol = outline.DuplicateCurve()
    ol.Translate(rg.Vector3d(0, 0, -ol.PointAtStart.Z))
    g2 = P['gap'] / 2.0

    def offline(k_, o):
        th = theta(k_)
        d = (math.cos(th), math.sin(th))
        p = (-d[1], d[0])
        return rg.LineCurve(rg.Point3d(CX + RW * 0.95 * d[0] + o * p[0], CY + RW * 0.95 * d[1] + o * p[1], 0),
                            rg.Point3d(CX + (RW + 60000) * d[0] + o * p[0], CY + (RW + 60000) * d[1] + o * p[1], 0))

    def in_gap(c):
        t = _th(c.X, c.Y)
        r = math.hypot(c.X - CX, c.Y - CY)
        return any(abs(r * math.sin(theta(k_) - t)) < g2 for k_ in ks)

    # 光の筋の縁で割る（直線の刃はまとめて当てても取りこぼさない。一本ずつだと100秒かかった、11-29）
    pcs = list(roof.Split([ext(offline(k_, o), bb) for k_ in ks for o in (-g2, g2)], TOL) or [roof])
    west = lambda c: band.side(c.X, c.Y, 'stripE') > 0
    pcs = split_keep(pcs, ext(band.curve('stripE', ks[0] - 1.0, ks[-1] + 1.0), bb), west)
    strips = [pc for pc in pcs if not in_gap(rg.AreaMassProperties.Compute(pc).Centroid)]
    gaps = [pc for pc in pcs if in_gap(rg.AreaMassProperties.Compute(pc).Centroid)]
    inside = lambda c: out0.Contains(rg.Point3d(c.X, c.Y, 0), rg.Plane.WorldXY, TOL) == rg.PointContainment.Inside
    ins_pcs = split_keep(strips, ext(out0, bb), inside)
    res = dict(ins=[], rafters=[], noji=[], roofing=[], hikari=[])
    z1 = P['tIns'] + P['rH']
    for pc in ins_pcs:
        c0 = rg.AreaMassProperties.Compute(pc).Centroid
        b = _thicken(pc, _normal(roof, c0), c0, 0.0, P['tIns'], log, '断熱')
        if b:
            res['ins'].append(b)
    for pc in strips:
        c0 = rg.AreaMassProperties.Compute(pc).Centroid
        n0 = _normal(roof, c0)
        b = _thicken(pc, n0, c0, z1, P['tNoji'], log, '野地板')
        if b:
            res['noji'].append(b)
        b = _thicken(pc, n0, c0, z1 + P['tNoji'], P['tRoof'], log, '屋根材')
        if b:
            res['roofing'].append(b)
    for pc in gaps:
        c0 = rg.AreaMassProperties.Compute(pc).Centroid
        b = _thicken(pc, _normal(roof, c0), c0, z1, P['tNoji'], log, '光の筋のガラス')
        if b:
            res['hikari'].append(b)
    # 通気垂木：架構の線に沿う向き（放射の線）。光の筋の縁の両側と、そのあいだを rP 以下で割り付け
    kq = []
    for i_ in range(401):
        q = ol.PointAtNormalizedLength(i_ / 400.0)
        kq.append(k_of(q.X, q.Y))
    kmin, kmax = min(kq), max(kq)
    edges = [kmin] + ks + [kmax]
    rk = []
    for a_, b_ in zip(edges, edges[1:]):
        r0 = RW + V_EAST_OUT + 1500.0
        da = (g2 + P['rW'] / 2.0) * RW / (PITCH * r0 / 1.0) if a_ in ks else 0.0
        db = (g2 + P['rW'] / 2.0) * RW / (PITCH * r0 / 1.0) if b_ in ks else 0.0
        lo, hi = a_ + da, b_ - db
        if hi <= lo:
            continue
        span = (hi - lo) * PITCH * r0 / RW
        n_ = max(1, int(math.ceil(span / P['rP'])))
        rk += [lo + (hi - lo) * j / n_ for j in range(n_ + 1)]
    for k_ in rk:
        th = theta(k_)
        ln = rg.LineCurve(rg.Point3d(CX + band.r(k_, 'stripE') * math.cos(th), CY + band.r(k_, 'stripE') * math.sin(th), 0),
                          rg.Point3d(CX + (RW + 60000) * math.cos(th), CY + (RW + 60000) * math.sin(th), 0))
        xs = rg.Intersect.Intersection.CurveCurve(ln, ol, TOL, TOL)
        if not xs or xs.Count == 0:
            continue
        a = ln.PointAtStart
        if ol.Contains(a, rg.Plane.WorldXY, TOL) != rg.PointContainment.Inside:
            # 南北の端の外：屋根の縁の内の部分だけ
            pts = sorted([x.PointA for x in xs], key=lambda q: q.DistanceTo(a))
            if len(pts) < 2:
                continue
            a, b = pts[0], pts[1]
        else:
            b = min([x.PointA for x in xs], key=lambda q: q.DistanceTo(a))
        rf = rafter(roof, a, b, P['rW'], P['rH'], P['tIns'])
        if rf:
            res['rafters'].append(rf)
    log.append('屋根の層：断熱 %d・通気垂木 %d・野地板 %d・屋根材 %d・光の筋のガラス %d' % (
        len(res['ins']), len(res['rafters']), len(res['noji']), len(res['roofing']), len(res['hikari'])))
    return res, log


def _geo(x, name, kind):
    x = getattr(x, 'Value', x)
    if isinstance(x, kind):
        return x
    try:
        for p_ in ghenv.Component.Params.Input:      # noqa: F821
            if p_.NickName == name:
                for g_ in p_.VolatileData.AllData(True):
                    v_ = getattr(g_, 'Value', None)
                    if isinstance(v_, kind):
                        return v_
    except Exception:
        pass
    raise ValueError('%s が %s でない（%s）' % (name, kind.__name__, type(x).__name__))


def _nums(v):
    out = []
    for x in (list(v) if (v is not None and not isinstance(v, str)) else [v]):
        if x is None:
            continue
        x = getattr(x, 'Value', x)
        if isinstance(x, str):
            out += [float(q) for q in x.replace(',', ' ').split()]
        else:
            out.append(float(x))
    return out


globals().update(locals())
log = VERSION + '\n入力 roof・outer・outline が見えない'
if _RHINO and all(globals().get(n_) is not None for n_ in ('roof', 'outer', 'outline')):
    try:
        _P = {}
        for _n, _d in DEF.items():
            _v = globals().get(_n)
            _P[_n] = float(getattr(_v, 'Value', _v)) if _v is not None else _d
        _ks = _nums(globals().get('k')) or [float(x) for x in range(8, 19)]
        _res, _log = run(_geo(roof, 'roof', rg.Brep), _geo(outer, 'outer', rg.Curve), _geo(outline, 'outline', rg.Curve), _ks, _P)
        ins, rafters, noji, roofing, hikari = _res['ins'], _res['rafters'], _res['noji'], _res['roofing'], _res['hikari']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
