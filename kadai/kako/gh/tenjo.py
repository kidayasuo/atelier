# -*- coding: utf-8 -*-
#! python 3
VERSION = 'tenjo 2026-12-04 12:00'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「天井」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm。

屋根の面（梁の上端の面、yane の roof）と壁の内の面の線（kabe の inner）から、屋根の下の構造を作る
（kettei.md 4節、ユーザー 11-16・11-17・11-27・11-29）。

支え（11-29、ユーザー：母屋は両端を支えられる場所を決めてから作る。力がどこへ流れるかを意識する）：
  ・梁の側面：対の梁の外の面（架構の線から bOut）。母屋・天井の合板・縁の材・鋼板の帯は、ここで梁に留める
  ・壁ぎわの縁の材：壁の線に沿って、架構のあいだに梁の側面から梁の側面へ渡す材（幅 eW×せい pH、上面は屋根の面）。
    壁の内の面から eW の層（壁の枠の層）に収める。壁の線で切れる母屋の端は、この材の内の面に突き当てて受ける。
    天井の合板の縁と壁の構造用合板の上の端もここに留め、南北の力を集めて耐力壁へ運ぶ材と、水平構面の縁の弦を兼ねる
    （西の桁をやめた代わり、kettei.md）。力の道：母屋→縁の材→梁
  ・棟の側の縁の材：排気のスリットの西の縁に沿って、梁の側面から梁の側面へ渡す木の材（幅 eW×せい pH、上面は屋根の面）
    （ユーザー 11-29）。母屋の東の端と天井の合板の東の縁を受け、水平構面の東の縁の弦。排気の窓・開閉装置・樋・ガラスを
    受ける腕もここに付ける（kettei.md の鋼板の帯の役。梁の所の継ぎは鋼の板、部品では作らない）
  ・母屋は、両端がこれらに載るものだけを作る（両端を確かめ、載らないものは作らずに log に出す）

棟の側（kettei.md、ユーザー 11-16）：東の縁（v−0.9）から屋根の面に沿って bandW のガラスの帯、その西に排気のスリット
  （水平に slit）、スリットの西の縁に棟の側の縁の材。母屋は縁の材より西、天井の合板はスリットの西の縁（縁の材の東の面）まで。
  ガラスは架構の線から架構の線まで、区間ごとに一枚（対の梁の上で受ける）、屋根の面から glZ 上に厚さ glT。

  ・母屋：杉60×150。上面が梁の上端とツラ（屋根の面の上）。断面は屋根の面に直角。
    平面で直線（ユーザー 11-29）：両端は等高線が支えに当たる点（端の高さは等高線の高さ）で、そのあいだは平面でまっすぐ、
    上面は屋根の面に沿う。双一次の面（スパン8〜14・16・17）ではもともと面の上の水平な直線なので形は変わらず、
    スパン15では上に緩く凸の曲線になる（11-18の「山形」は上に凸の意味だった）。入力 straight＝0 で前の形（等高線）。
    高さの刻みは架構のあいだごとに、勾配のゆるい方の架構で水平に pitch（ユーザー 11-29。前はどこも k15 の刻みで、
    勾配の急な北のスパンで間隔が213まで詰まった）。梁の両側で母屋の高さはそろわない（対の梁の外の面に別々に留める）。
  ・屋根の構造用合板 t24：母屋と梁の上（屋根の面から0〜24、ユーザー 11-30：母屋の下に張るのは施工が大変、上から釘打ち）。
    架構のあいだごとに、光の筋の縁から縁まで（梁の上も通す）、壁ぎわは縁の材の外の面（壁の内の面から eW）まで、
    東は棟の側の縁の材の東の面まで。軒の出には入れない。天井は母屋の下に木の羽目板（部品には無い）。
    出力の名前 ply は前のまま。焼き付けのレイヤーは「屋根::屋根の構造用合板」。

入力  roof（Brep、yane の roof）・inner（Crv、Item、kabe の inner）・k（架構の番号、List）
      bOut（架構の線から梁の外の面まで、既定250）・pW・pH（母屋の幅・せい、60・150）・pitch（455）・tPly（24）
      eW（縁の材の幅＝壁の枠の層、100）・straight（1＝母屋は平面で直線（既定）、0＝等高線に沿う）
      bandW（ガラスの帯の幅、面に沿って、1600）・slit（スリットの幅、水平、300）
      glZ・glT（ガラスの下面の屋根の面からの高さ・厚さ、96・28：上面を断熱の上面124にそろえる、11-30）
出力  out（使わない。Python 3 の部品は一番目の出力を特別に扱うので置く）・purlins（母屋）・edge（壁ぎわと棟の側の縁の材）・
      ply（天井の合板）・glass（棟のガラスの帯）・lines（母屋の上面の芯の線）・log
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
V_EAST_OUT = 900.0          # 屋根の東の縁 v−0.9
TOL = 0.1
DEF = dict(bOut=250.0, pW=60.0, pH=150.0, pitch=455.0, tPly=24.0, eW=100.0,
           bandW=1600.0, slit=300.0, glZ=96.0, glT=28.0, straight=1.0, eIn=1.0)   # eIn：壁ぎわの縁の材を壁の内の面の線（柱の外の面）より内に（1）、外に（0）。12-02、壁を柱の面で組む
K_STRAIGHT_RIDGE = (8.0, 15.0)   # 棟の側の線を架構のあいだごとに直線にする k の範囲（ユーザー 12-04：スパン14まで）
END_TOL = 2.0               # 母屋の端が支えの面に載っているとみなすずれ（mm）


def theta(k):
    return TH_S - PITCH * (k - 1.0) / RW


def _th(x, y):
    t = math.atan2(y - CY, x - CX)
    return t + 2 * math.pi * round((TH_S - t) / (2 * math.pi))


def k_of(x, y):
    return 1.0 + (TH_S - _th(x, y)) * RW / PITCH


def span_of(x, y, ks, bOut):
    """平面の点が、どの架構のあいだ（i：ks[i]〜ks[i+1]）の、梁の外の面の内にあるか。無ければ None"""
    t = _th(x, y)
    r = math.hypot(x - CX, y - CY)
    k = k_of(x, y)
    for i in range(len(ks) - 1):
        if ks[i] < k < ks[i + 1]:
            d0 = r * math.sin(theta(ks[i]) - t)
            d1 = r * math.sin(t - theta(ks[i + 1]))
            return i if (d0 > bOut and d1 > bOut) else None
    return None


def face_dist(x, y, ks, bOut):
    """いちばん近い梁の外の面までの距離（平面）"""
    t = _th(x, y)
    r = math.hypot(x - CX, y - CY)
    return min(abs(abs(r * math.sin(theta(k_) - t)) - bOut) for k_ in ks)


def _off(c, d):
    a0 = rg.AreaMassProperties.Compute(c).Area
    for sg in (1, -1):
        oc = c.Offset(rg.Plane.WorldXY, sg * abs(d), TOL, rg.CurveOffsetCornerStyle.Sharp)
        if oc and len(oc) == 1 and oc[0].IsClosed:
            a1 = rg.AreaMassProperties.Compute(oc[0]).Area
            if (d > 0) == (a1 > a0):
                return oc[0]
    raise ValueError('線を %.0f ずらせない' % d)


def _normal(roof, p):
    ok, cp, ci, s, t, n = roof.ClosestPoint(p, 2000.0)
    if not ok:
        raise ValueError('屋根の面の上に点が無い（%.0f, %.0f, %.0f）' % (p.X, p.Y, p.Z))
    n.Unitize()
    return n if n.Z > 0 else -n


def roof_z(roof, x, y):
    ln = rg.LineCurve(rg.Point3d(x, y, -1e4), rg.Point3d(x, y, 3e4))
    ok, cs, ps = rg.Intersect.Intersection.CurveBrep(ln, roof, TOL)
    return ps[0].Z if ok and ps and len(ps) else None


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

    def r_raw(self, k_, which):
        b = RW + V_EAST_OUT + self.hb(k_)
        e = b + self.P['slit']                     # スリットの西の縁＝棟の側の縁の材の東の面
        return {'band': b, 'stripE': e, 'stripM': e + self.P['eW'] / 2.0, 'stripW': e + self.P['eW']}[which]

    def r(self, k_, which):
        # スパン14（k15）までは、架構の線と架構の線のあいだを平面でまっすぐに（ユーザー 12-04：棟の側の縁の材は
        # スパン14まで直線、それより北は曲線。前は円弧で、弦から3.9〜4.6）。ガラスの帯・スリット・天井の合板の縁も同じ線
        k0_ = math.floor(k_)
        if not (K_STRAIGHT_RIDGE[0] <= k_ < K_STRAIGHT_RIDGE[1]):
            return self.r_raw(k_, which)
        pts = []
        for kk in (k0_, k0_ + 1.0):
            th = theta(kk)
            r_ = self.r_raw(kk, which)
            pts.append((r_ * math.cos(th), r_ * math.sin(th)))
        th = theta(k_)
        dx, dy = math.cos(th), math.sin(th)
        (x0, y0), (x1, y1) = pts
        ex, ey = x1 - x0, y1 - y0
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            return self.r_raw(k_, which)
        return (x0 * ey - y0 * ex) / den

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


def _loft_solid(secs):
    lf = rg.Brep.CreateFromLoft(secs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not lf or len(lf) != 1:
        return None
    b = lf[0].CapPlanarHoles(TOL)
    if b is None or not b.IsSolid:
        return None
    if b.SolidOrientation == rg.BrepSolidOrientation.Inward:
        b.Flip()
    return b


def drape(roof, a, b, step=200.0):
    """平面で a→b の直線を屋根の面に載せた線（両端は a・b のまま、あいだの高さは屋根の面）。取れなければ None"""
    L = math.hypot(b.X - a.X, b.Y - a.Y)
    n_ = max(2, int(L / step) + 1)
    pts = []
    for i in range(n_):
        t = i / (n_ - 1.0)
        x, y = a.X + (b.X - a.X) * t, a.Y + (b.Y - a.Y) * t
        if i == 0 or i == n_ - 1:
            pts.append(rg.Point3d(x, y, a.Z if i == 0 else b.Z))
            continue
        z = roof_z(roof, x, y)
        if z is None:
            return None
        pts.append(rg.Point3d(x, y, z))
    c = rg.Curve.CreateInterpolatedCurve(pts, 3)
    return c


def _straighten(secs, tol=2.0):
    """断面の中心がまっすぐ（ずれ tol 以下）に並ぶなら、始めの断面をそのまま終わりの中心へ平行に移した2枚に：
    材は直線で、面は平ら（12-04、ユーザー：母屋や西の縁の材の直線の部分は直線に）。曲がっていれば secs のまま"""
    if len(secs) < 3:
        return secs, False
    cs = []
    for c in secs:
        ok, pl = c.TryGetPolyline()
        q = list(pl)[:-1]
        cs.append(rg.Point3d(sum(v.X for v in q) / len(q), sum(v.Y for v in q) / len(q), sum(v.Z for v in q) / len(q)))
    ln = rg.Line(cs[0], cs[-1])
    if max(ln.DistanceTo(c, True) for c in cs) > tol:
        return secs, False
    last = secs[0].DuplicateCurve()
    last.Translate(cs[-1] - cs[0])
    return [secs[0], last], True


def purlin_brep(roof, seg, w, h):
    n_ = max(2, int(seg.GetLength() / 400.0) + 1)
    secs = []
    for i in range(n_):
        t = seg.Domain.ParameterAt(i / (n_ - 1.0))
        p = seg.PointAt(t)
        T = seg.TangentAt(t)
        n = _normal(roof, p)
        g = rg.Vector3d.CrossProduct(n, T)
        g.Unitize()
        a, b = p + g * (w / 2), p - g * (w / 2)
        secs.append(rg.PolylineCurve([a, b, b - n * h, a - n * h, a]))
    secs, _ = _straighten(secs)
    return _loft_solid(secs)


def edge_brep(roof, path, w, h):
    """壁ぎわの縁の材：平面の道 path（材の芯、z＝0）に沿い、幅 w（平面で道に直角）、上面は屋根の面、せい h（鉛直）"""
    n_ = max(2, int(path.GetLength() / 200.0) + 1)
    secs = []
    for i in range(n_):
        t = path.Domain.ParameterAt(i / (n_ - 1.0))
        p = path.PointAt(t)
        T = path.TangentAt(t)
        g = rg.Vector3d(-T.Y, T.X, 0)
        g.Unitize()
        q = []
        for sg in (1, -1):
            x, y = p.X + g.X * sg * w / 2, p.Y + g.Y * sg * w / 2
            z = roof_z(roof, x, y)
            if z is None:
                return None
            q.append(rg.Point3d(x, y, z))
        a, b = q
        secs.append(rg.PolylineCurve([a, b, b - rg.Vector3d(0, 0, h), a - rg.Vector3d(0, 0, h), a]))
    secs, _ = _straighten(secs)
    return _loft_solid(secs)


def _split_plan(c2, cutters):
    ts = []
    for cu in cutters:
        xs = rg.Intersect.Intersection.CurveCurve(c2, cu, TOL, TOL)
        ts += [x.ParameterA for x in xs] if xs else []
    return (c2.Split(sorted(set(ts))) or [c2]) if ts else [c2]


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


SHALLOW = 10.0       # 母屋が縁の材に当たる角の下限（度）


def run(roof, inner, ks, P):
    log = []
    ks = sorted(ks)
    in0 = rg.Curve.ProjectToPlane(inner, rg.Plane.WorldXY)
    if P.get('eIn', 1.0) > 0.5:
        inW = in0                                # 縁の材の外の面＝柱の外の面（12-02、壁を柱の面で組む）
        inM = _off(in0, -P['eW'] / 2.0)
    else:
        inW = _off(in0, P['eW'])                 # 壁の枠の層の外の縁（縁の材の外の面）
        inM = _off(in0, P['eW'] / 2.0)           # 縁の材の芯
    bb = roof.GetBoundingBox(True)
    band = Band(roof, ks, P)
    stripW_c = band.curve('stripW', ks[0] - 0.5, ks[-1] + 0.5)
    log.append('棟の側：ガラスの帯 面に沿って%.0f（水平 %.0f〜%.0f）・スリット%.0f・縁の材%.0f×%.0f' % (
        P['bandW'], min(band.h), max(band.h), P['slit'], P['eW'], P['pH']))
    # 母屋の高さの刻み：架構のあいだごとに、勾配のゆるい方の架構で水平に pitch（ユーザー 11-29）
    slp = {k_: slope_at(roof, k_) for k_ in ks}
    if None in slp.values():
        raise ValueError('架構の線で屋根の面の勾配が取れない（%s）' % [k_ for k_, v in slp.items() if v is None])
    dzs = [P['pitch'] * min(slp[ks[i]], slp[ks[i + 1]]) for i in range(len(ks) - 1)]
    log.append('母屋の高さの刻み（架構のあいだごと、ゆるい方の架構で水平%.0f）：%s' % (P['pitch'], '・'.join(
        '%g-%g:%.0f（%.0f〜%.0f）' % (ks[i], ks[i + 1], dzs[i], dzs[i] / max(slp[ks[i]], slp[ks[i + 1]]), P['pitch'])
        for i in range(len(ks) - 1))))
    faces = []
    for k_ in ks:
        th = theta(k_)
        d = (math.cos(th), math.sin(th))
        p = (-d[1], d[0])
        for o in (-P['bOut'], P['bOut']):
            faces.append(rg.LineCurve(rg.Point3d(CX + RW * 0.95 * d[0] + o * p[0], CY + RW * 0.95 * d[1] + o * p[1], 0),
                                      rg.Point3d(CX + (RW + 60000) * d[0] + o * p[0], CY + (RW + 60000) * d[1] + o * p[1], 0)))

    def inside(c, x, y):
        return c.Contains(rg.Point3d(x, y, 0), rg.Plane.WorldXY, TOL) == rg.PointContainment.Inside

    def on_support(p):
        """母屋の端 p が支えに載っているか：'梁'・'縁の材'・None"""
        q = rg.Point3d(p.X, p.Y, 0)
        if face_dist(q.X, q.Y, ks, P['bOut']) < END_TOL:
            return '梁'
        ok, t_ = in0.ClosestPoint(q)
        if ok and in0.PointAt(t_).DistanceTo(q) < END_TOL:
            return '縁の材'
        if abs(math.hypot(q.X - CX, q.Y - CY) - band.r(k_of(q.X, q.Y), 'stripW')) < END_TOL:
            return '棟の縁の材'
        return None

    # ①壁ぎわの縁の材：縁の材の芯の線を梁の外の面と鋼板の帯で切り、架構のあいだの、鋼板の帯より西のもの
    edge = []
    paths = [p_ for p_ in _split_plan(inM.DuplicateCurve(), faces + [stripW_c])
             if p_.GetLength() >= 50.0 and band.side(*(lambda m: (m.X, m.Y))(p_.PointAtNormalizedLength(0.5)), 'stripW') > 0]
    stripM_c = band.curve('stripM', ks[0] - 0.5, ks[-1] + 0.5)
    paths += [p_ for p_ in _split_plan(stripM_c, faces + [in0]) if p_.GetLength() >= 50.0 and
              inside(in0, *(lambda m: (m.X, m.Y))(p_.PointAtNormalizedLength(0.5)))]
    for pc in paths:
        m = pc.PointAtNormalizedLength(0.5)
        if span_of(m.X, m.Y, ks, P['bOut']) is None:
            continue
        b = edge_brep(roof, pc, P['eW'], P['pH'])
        if b is None:
            log.append('縁の材：形ができない（k%.2f あたり）' % k_of(m.X, m.Y))
            continue
        edge.append(b)
    # 縁の材の端は、梁の外の面の線で芯を切ったので、斜めの所では材の幅の半分だけ梁の中へ入る。対の梁の外形（外の面から
    # 外の面まで）の柱状の立体で切り落とす
    cut_faces = []
    for k_ in ks:
        th = theta(k_)
        d = (math.cos(th), math.sin(th))
        p = (-d[1], d[0])
        q = [(RW * 0.95, -P['bOut']), (RW + 60000, -P['bOut']), (RW + 60000, P['bOut']), (RW * 0.95, P['bOut'])]
        pts = [rg.Point3d(CX + a * d[0] + o * p[0], CY + a * d[1] + o * p[1], bb.Min.Z - 2000) for a, o in q]
        pts.append(pts[0])
        ex = rg.Extrusion.Create(rg.PolylineCurve(pts), -(bb.Max.Z - bb.Min.Z + 4000), True)
        cut_faces.append(ex.ToBrep())
    edge2 = []
    for b in edge:
        r_ = rg.Brep.CreateBooleanDifference([b], cut_faces, TOL)
        edge2 += [x for x in (r_ if r_ else [b]) if x.GetVolume() > 1e5]
    edge = edge2
    log.append('縁の材 %d本（壁ぎわと棟の側、%.0f×%.0f、梁の側面から梁の側面へ。母屋の端・天井の合板の縁を受ける）' % (
        len(edge), P['eW'], P['pH']))
    # ②母屋：両端が支え（梁の側面・縁の材）に載るものだけ
    purl, lines, skipped = [], [], []
    rise_max = [0.0]
    per = [0] * (len(ks) - 1)
    for i_s in range(len(ks) - 1):
      z = bb.Max.Z - dzs[i_s]
      while z > bb.Min.Z:
        cs = rg.Intersect.Intersection.BrepPlane(roof, rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis), TOL)
        ok, crvs, pts = cs if isinstance(cs, tuple) else (True, cs, None)
        jn = rg.Curve.JoinCurves(crvs, 1.0) if crvs else []
        for c in jn or []:
            c2 = c.DuplicateCurve()
            c2.Translate(rg.Vector3d(0, 0, -z))
            for pc in _split_plan(c2, faces + [in0, stripW_c]):
                if pc.GetLength() < 50.0:
                    continue
                m = pc.PointAtNormalizedLength(0.5)
                if not inside(in0, m.X, m.Y) or band.side(m.X, m.Y, 'stripW') < 0:
                    continue
                i = span_of(m.X, m.Y, ks, P['bOut'])
                if i != i_s:
                    continue
                sup = [on_support(pc.PointAtStart), on_support(pc.PointAtEnd)]
                if None in sup:
                    skipped.append('k%.2f（%s）' % (k_of(m.X, m.Y), '・'.join(s_ or '支え無し' for s_ in sup)))
                    continue
                # 壁ぎわの縁の材にほぼ平行に当たる母屋は作らない（12-04、ユーザー：スパン16・17のいちばん西の母屋が
                # 縁の材と斜めに交わり、壁の外へ突き出していた）。当たる角が SHALLOW 度より浅いもの
                shallow = None
                for p_, s_ in ((pc.PointAtStart, sup[0]), (pc.PointAtEnd, sup[1])):
                    if s_ != '縁の材':
                        continue
                    ok, t_ = in0.ClosestPoint(rg.Point3d(p_.X, p_.Y, 0))
                    tw = in0.TangentAt(t_)
                    tp = rg.Vector3d(pc.PointAtEnd - pc.PointAtStart)
                    tw.Z = tp.Z = 0.0
                    tw.Unitize(); tp.Unitize()
                    ang = math.degrees(math.acos(min(1.0, abs(tw * tp))))
                    if ang < SHALLOW:
                        shallow = ang
                if shallow is not None:
                    skipped.append('k%.2f（縁の材に%.0f°で当たる）' % (k_of(m.X, m.Y), shallow))
                    continue
                pc.Translate(rg.Vector3d(0, 0, z))
                if P['straight'] > 0.5:
                    pc2 = drape(roof, pc.PointAtStart, pc.PointAtEnd)
                    if pc2 is not None:
                        rise = max(pc2.PointAtNormalizedLength(t / 20.0).Z for t in range(21)) - z
                        rise_max[0] = max(rise_max[0], rise)
                        pc = pc2
                b = purlin_brep(roof, pc, P['pW'], P['pH'])
                if b is None:
                    skipped.append('k%.2f（立体にならない）' % k_of(m.X, m.Y))
                    continue
                purl.append(b)
                lines.append(pc)
                per[i] += 1
        z -= dzs[i_s]
    L = sum(c.GetLength() for c in lines)
    log.append('母屋 %d本（架構のあいだごと：%s）、長さの計 %.0f m。両端が梁の側面か縁の材に載るものだけ' % (
        len(purl), '・'.join('%g-%g:%d' % (ks[i], ks[i + 1], per[i]) for i in range(len(per))), L / 1000.0))
    if P['straight'] > 0.5:
        log.append('母屋は平面で直線。上面の持ち上がり（両端の高さから）の最大 %.1f mm' % rise_max[0])
    if skipped:
        log.append('作らなかった母屋 %d（端が支えに載らない）：%s' % (len(skipped), '、'.join(skipped[:12])))
    # ③屋根の面を平面の線で割る：梁の外の面・架構の線・壁の枠の層の外の縁・ガラスの帯の西の縁・鋼板の帯の東と西
    band_c = band.curve('band', ks[0] - 0.5, ks[-1] + 0.5)
    stripE_c = band.curve('stripE', ks[0] - 0.5, ks[-1] + 0.5)
    frame_lines = []
    for k_ in ks:
        th = theta(k_)
        d = (math.cos(th), math.sin(th))
        frame_lines.append(rg.LineCurve(rg.Point3d(CX + RW * 0.95 * d[0], CY + RW * 0.95 * d[1], 0),
                                        rg.Point3d(CX + (RW + 60000) * d[0], CY + (RW + 60000) * d[1], 0)))
    def cutters(cs):
        out = []
        for cu in cs:
            c_ = cu.DuplicateCurve()
            c_.Translate(rg.Vector3d(0, 0, bb.Min.Z - 1000))
            out.append(rg.Surface.CreateExtrusion(c_, rg.Vector3d(0, 0, bb.Max.Z - bb.Min.Z + 2000)).ToBrep())
        return out

    # 天井の合板（11-30）：屋根の面を割らずに、架構のあいだ（梁の外の面から外の面）ごとに、棟の側の少し東から壁の少し外まで
    # 屋根の面の高さを拾って面を作り、その一枚の面を棟の側の縁の材の東の面と壁の枠の層の外の縁で切る。
    # （屋根の面を刃で割るやり方は、屋根の面が架構のあいだでも細かく分かれると、合板が閉じた立体にならず遅かった）
    ply, glass = [], []
    a_ply = 0.0
    GAP2 = 90.0      # 光の筋（対の梁のあいだ 180）の半分：合板は梁の上も通して張り、光の筋の縁で切る（11-30）
    cut_c = cutters([inW, stripE_c])
    for i in range(len(ks) - 1):
        edges_ = []
        for k_, o in ((ks[i], -GAP2), (ks[i + 1], GAP2)):
            th = theta(k_)
            d = (math.cos(th), math.sin(th))
            pp = (-d[1], d[0])
            edges_.append((d, pp, o))
        rA = min(band.r(ks[i], 'stripE'), band.r(ks[i + 1], 'stripE')) - 400.0
        # 西の端：壁の枠の層の外の縁より外まで（両方の縁の線で、遠い方＋500）
        rB = 0.0
        for d, pp, o in edges_:
            ln = rg.LineCurve(rg.Point3d(CX + RW * 0.95 * d[0] + o * pp[0], CY + RW * 0.95 * d[1] + o * pp[1], 0),
                              rg.Point3d(CX + (RW + 60000) * d[0] + o * pp[0], CY + (RW + 60000) * d[1] + o * pp[1], 0))
            xs = rg.Intersect.Intersection.CurveCurve(ln, inW, TOL, TOL)
            for x in xs or []:
                rB = max(rB, math.hypot(x.PointA.X - CX, x.PointA.Y - CY))
        if rB <= rA:
            log.append('天井の合板：k%g〜k%g の西の端が見つからない' % (ks[i], ks[i + 1]))
            continue
        rB += 500.0
        nu, nv = 7, max(9, int((rB - rA) / 400.0) + 1)
        pts, ok = [], True
        for a_ in range(nu):
            f = a_ / (nu - 1.0)
            for b_ in range(nv):
                r_ = rA + (rB - rA) * b_ / (nv - 1.0)
                (d0, p0, o0), (d1, p1, o1) = edges_
                x0, y0 = CX + r_ * d0[0] + o0 * p0[0], CY + r_ * d0[1] + o0 * p0[1]
                x1, y1 = CX + r_ * d1[0] + o1 * p1[0], CY + r_ * d1[1] + o1 * p1[1]
                x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                z = roof_z(roof, x, y)
                if z is None:
                    # 屋根の面の外（軒の外の西の端）：同じ列の一つ手前の勾配で延ばす
                    if b_ >= 2:
                        q1, q2 = pts[-1], pts[-2]
                        z = q1.Z + (q1.Z - q2.Z)
                    else:
                        ok = False
                        break
                pts.append(rg.Point3d(x, y, z))
            if not ok:
                break
        if not ok:
            log.append('天井の合板：k%g〜k%g の面の高さが取れない' % (ks[i], ks[i + 1]))
            continue
        sf = rg.NurbsSurface.CreateFromPoints(pts, nu, nv, 3, 3)
        if sf is None:
            continue
        pcs = sf.ToBrep().Split(cut_c, TOL) or [sf.ToBrep()]
        for pc in pcs:
            am = rg.AreaMassProperties.Compute(pc)
            if am is None:
                continue
            c0 = am.Centroid
            if band.side(c0.X, c0.Y, 'stripE') > 0 and inside(inW, c0.X, c0.Y):
                n0 = _normal(roof, c0)
                b = _thicken(pc, n0, c0, 0.0, P['tPly'], log, '屋根の構造用合板')
                if b:
                    ply.append((k_of(c0.X, c0.Y), b))
                    a_ply += am.Area
    # ガラス：架構の線から架構の線まで一枚（対の梁の上で受ける）。屋根の面を割らずに、架構の線のあいだと東の縁から帯の
    # 西の縁までで屋根の面の高さを拾って面を作る（11-29：割るやり方は刃を一つ取りこぼし、k8〜9 のガラスが無かった）
    for i in range(len(ks) - 1):
        rows = []
        for a in range(9):
            k_ = ks[i] + (ks[i + 1] - ks[i]) * a / 8.0
            th = theta(k_)
            r0, r1 = RW + V_EAST_OUT + 1.0, band.r(k_, 'band')
            row = []
            for b_ in range(5):
                r_ = r0 + (r1 - r0) * b_ / 4.0
                x, y = CX + r_ * math.cos(th), CY + r_ * math.sin(th)
                z_ = roof_z(roof, x, y)
                if z_ is None:
                    break
                row.append(rg.Point3d(x, y, z_))
            if len(row) < 5:
                break
            rows += row
        if len(rows) < 45:
            log.append('ガラスの帯 k%g〜k%g：屋根の面の高さが取れない' % (ks[i], ks[i + 1]))
            continue
        srf = rg.NurbsSurface.CreateFromPoints(rows, 9, 5, 3, 3)
        pc = srf.ToBrep() if srf else None
        if pc is None:
            log.append('ガラスの帯 k%g〜k%g：面ができない' % (ks[i], ks[i + 1]))
            continue
        c0 = rg.AreaMassProperties.Compute(pc).Centroid
        b = _thicken(pc, _normal(roof, c0), c0, P['glZ'], P['glT'], log, 'ガラスの帯')
        if b:
            glass.append((k_of(c0.X, c0.Y), b))
    # 合板とガラスは、架構のあいだごとに一枚へ（架構の線と梁の外の面の線でも割れている）
    def join_by_span(lst):
        out = []
        for i in range(len(ks) - 1):
            grp = [b for kc, b in lst if ks[i] < kc < ks[i + 1]]
            if not grp:
                continue
            u = rg.Brep.CreateBooleanUnion(grp, TOL) if len(grp) > 1 else grp
            out += list(u) if u else grp
        return out
    ply, glass = join_by_span(ply), join_by_span(glass)
    log.append('天井の合板 %d枚、面積（斜めの面）%.1f m²。ガラスの帯 %d枚' % (len(ply), a_ply / 1e6, len(glass)))
    return dict(purlins=purl, edge=edge, ply=ply, glass=glass, lines=lines), log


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
log = VERSION + '\n入力 roof・inner が見えない'
if _RHINO and globals().get('roof') is not None and globals().get('inner') is not None:
    try:
        _P = {}
        for _n, _d in DEF.items():
            _v = globals().get(_n)
            _P[_n] = float(getattr(_v, 'Value', _v)) if _v is not None else _d
        _ks = _nums(globals().get('k')) or [float(x) for x in range(8, 19)]
        _res, _log = run(_geo(roof, 'roof', rg.Brep), _geo(inner, 'inner', rg.Curve), _ks, _P)
        purlins, edge, ply, lines = _res['purlins'], _res['edge'], _res['ply'], _res['lines']
        glass = _res['glass']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-600:])
