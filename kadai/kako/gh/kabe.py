# -*- coding: utf-8 -*-
#! python 3
VERSION = 'kabe 2026-11-29 15:37'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「壁の線」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm、z＝0 の平面の曲線。

西館の外壁の内の面（＝西・東の柱の外の面）を、閉じた一本の線にする（11-28）。
  ・西：入力 west（今の内壁の基準線。北西の斜め・スパン15の曲線・西の直線を含む一本の線）
  ・東：東の壁の内の面 v−1.05（本館の背骨の円の中心からの円弧）
  ・北：北の妻の内の面＝いちばん北の架構（k の最大）の柱の北の面（架構の線から北へ offN、既定150、ユーザー 11-29）
  ・南：南の面の内の面＝いちばん南の架構（k の最小）の柱の南の面（架構の線から南へ offS、既定150、ユーザー 11-29）
  ・南西・北西の角は円弧で丸める（半径 RS・RN、無ければ R）。東の二つの角（本館とのつなぎ）は直角（ユーザー 11-11）
  ・角の円弧は、角のそばの西の線を直線として作る。円弧の端が西の線から外れたら（R が大きすぎて、西の線の
    曲がった所まで円弧がかかる）、繕わずにエラーにする。

入力  site（敷地の境、閉じた平面の曲線、Item。11-29：西の壁の線を敷地の決まりから作る）・setback（敷地の境から外壁の外の面まで、既定1000、ユーザー 11-11）
          site があれば、敷地の境を setback＋t だけ内へ出し、いちばん南の架構の線と北の架構の線が西で当たる辺
          （西のまっすぐな辺と北西の斜めの辺）を壁の内の面にする。west は使わない
      west（Crv、Item。site が無いときだけ使う、描いた壁の内の面の線）・k（架構の番号、List、例 8〜18）
      R（角の半径、内の面で、既定 300）・RN（北西の角だけ）・RS（南西の角だけ）
      RC（西の曲がり＝スパン15の、北西の斜めの線から西のまっすぐな線へ移る所の半径、内の面で。11-29。
          つなげば、west の最初と最後の直線を、この半径の円弧でつなぎ直す。無ければ west の曲線のまま）
      offN・offS（架構の線から北・南の壁の内の面まで、既定 150・150）
      t（壁の厚さ、既定 240、ユーザー 11-29：外の面は後退の線のまま内へ厚く。外装が基礎より外に出て、基礎の断熱100が外装の内に収まる）
      eaveOut（壁の外の面から屋根の縁まで＝軒の出、既定 780。屋根の輪郭は壁の内の面から t＋eaveOut）
出力  inner（内の面、閉じた線）・outer（外の面、閉じた線）・corners（角の点：南東・南西の角・北西の角・北東）・
      westR（西の曲がりを円弧にした west、架構の部品の west に渡せる、開いた線）・
      roofB（屋根の輪郭＝案B：壁の内の面を eav だけ外へ、角は壁と同じ中心で丸い。東は屋根の東の縁 v−0.9 の円弧で閉じる。
             屋根の部品の outline と架構の部品の eave へ、11-29 ユーザー）・
      eaveA（屋根の面を作るための補助の軒先の線：westR を eav だけ外へ。屋根の部品の eave へ）・log
      （屋根の縁は壁の内の面から t＋eaveOut。妻も同じ、ユーザー 11-29）
inner を「架構」部品の west につなげば、k8・k18 の西の柱は丸みに合わせて内へ寄る。
"""
import math

try:
    import Rhino.Geometry as rg
    _RHINO = True
except Exception:
    _RHINO = False

# 本館の背骨の円（kakou.py と同じ）
CX, CY, RW = 194662.93237, -41348.26335, 205017.7
TH_S = math.atan2(-65173.47495 - CY, -8965.4788 - CX) % (2 * math.pi)
PITCH = 3000.0
V_U = 0.0
V_EAST_FACE = 1050.0       # 東の壁の内の面 v−1.05
TOL = 0.01


def frame(k):
    """架構 k の向き：th、d（西へ）、p（k の小さい側＝南へ）"""
    th = TH_S - PITCH * (k - 1.0) / (RW + V_U)
    c, s = math.cos(th), math.sin(th)
    return th, (c, s), (-s, c)


def face_line(k, off):
    """架構 k の線を p の向きへ off ずらした直線（東の円の内から西の遠くまで）"""
    th, d, p = frame(k)
    a = rg.Point3d(CX + (RW - 2000) * d[0] + off * p[0], CY + (RW - 2000) * d[1] + off * p[1], 0)
    b = rg.Point3d(CX + (RW + 60000) * d[0] + off * p[0], CY + (RW + 60000) * d[1] + off * p[1], 0)
    return rg.LineCurve(a, b), d


def circle_hit(line, d):
    """直線と東の壁の内の面の円の交点（西へ向かう向き d で、円の外へ出る所）"""
    r = RW + V_EAST_FACE
    a = line.PointAtStart
    ox, oy = a.X - CX, a.Y - CY
    # |o + t d| = r、t の大きい方
    b = ox * d[0] + oy * d[1]
    c = ox * ox + oy * oy - r * r
    t = -b + math.sqrt(b * b - c)
    return rg.Point3d(a.X + t * d[0], a.Y + t * d[1], 0)


def _u(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n)


def fillet(P, u1, u2, R):
    """角の点 P、角から離れる二本の向き u1（端の面に沿って東へ）・u2（西の線に沿って）、半径 R の円弧。
    返す：円弧、u1 側の接点、u2 側の接点"""
    cosa = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
    a = math.acos(cosa)                      # 内の角
    T = R / math.tan(a / 2)
    A = rg.Point3d(P.X + T * u1[0], P.Y + T * u1[1], 0)
    B = rg.Point3d(P.X + T * u2[0], P.Y + T * u2[1], 0)
    bi = _u((u1[0] + u2[0], u1[1] + u2[1]))
    h = R / math.sin(a / 2)
    C = (P.X + h * bi[0], P.Y + h * bi[1])
    M = rg.Point3d(C[0] - R * bi[0], C[1] - R * bi[1], 0)
    return rg.Arc(A, M, B), A, B, math.degrees(a), T


def bend(w, RC, log):
    """west の最初と最後の直線（北西の斜め・西のまっすぐ）を、半径 RC の円弧でつなぎ直す（あいだの曲線は捨てる）"""
    segs = list(w.DuplicateSegments()) if hasattr(w, 'DuplicateSegments') else [w]
    if len(segs) < 2 or not segs[0].IsLinear() or not segs[-1].IsLinear():
        raise ValueError('西の曲がり：west の最初と最後が直線でない（%d 本の区切り）' % len(segs))
    a, b = segs[0], segs[-1]
    la = rg.Line(a.PointAtStart, a.PointAtEnd)
    lb = rg.Line(b.PointAtStart, b.PointAtEnd)
    ok, ta, tb = rg.Intersect.Intersection.LineLine(la, lb)
    if not ok:
        raise ValueError('西の曲がり：二本の直線が交わらない')
    P = la.PointAt(ta)
    u1 = _u((a.PointAtStart.X - P.X, a.PointAtStart.Y - P.Y))      # 角から北西の斜めの線の先（北）へ
    u2 = _u((b.PointAtEnd.X - P.X, b.PointAtEnd.Y - P.Y))          # 角から西の線の先（南）へ
    arc, A, B, ang, T = fillet(P, u1, u2, RC)
    if T > P.DistanceTo(a.PointAtStart) or T > P.DistanceTo(b.PointAtEnd):
        raise ValueError('西の曲がり：R%g の円弧が直線より長い' % RC)
    j = rg.Curve.JoinCurves([rg.LineCurve(a.PointAtStart, A), rg.ArcCurve(arc), rg.LineCurve(B, b.PointAtEnd)], 0.1)
    if len(j) != 1:
        raise ValueError('西の曲がり：つながらない')
    log.append('西の曲がり：曲がる角度 %.1f°、R%g、角から円弧の端まで %.0f' % (180.0 - ang, RC, T))
    return j[0]


def _curve(x, name):
    """入力を曲線に。型の指定（Type hint）が Curve でないと、Rhino の物の Guid が来るので、文書から曲線を取り出す（yane.py と同じ）"""
    x = getattr(x, 'Value', x) if not isinstance(x, rg.Curve) else x
    if isinstance(x, rg.Curve):
        return x
    try:
        import System
        import Rhino
        if isinstance(x, System.Guid):
            o = Rhino.RhinoDoc.ActiveDoc.Objects.FindId(x)
            if o is not None and isinstance(o.Geometry, rg.Curve):
                return o.Geometry
    except Exception:
        pass
    # 部品の入力の中身（GH の曲線）から直接取る（11-29：Guid から文書の物を引けないことがあった）
    try:
        for p_ in ghenv.Component.Params.Input:      # noqa: F821
            if p_.NickName == name:
                for g_ in p_.VolatileData.AllData(True):
                    v_ = getattr(g_, 'Value', None)
                    if isinstance(v_, rg.Curve):
                        return v_
    except Exception:
        pass
    raise ValueError('%s が曲線でない（%s）。入力の型（Type hint）を Curve に' % (name, type(x).__name__))


def _offset_out(crv, d):
    """閉じた線を外へ d（面積が増える方）"""
    a0 = rg.AreaMassProperties.Compute(crv).Area
    for sg in (1, -1):
        oc = crv.Offset(rg.Plane.WorldXY, sg * d, TOL, rg.CurveOffsetCornerStyle.Sharp)
        if oc and len(oc) == 1 and oc[0].IsClosed and rg.AreaMassProperties.Compute(oc[0]).Area > a0:
            return oc[0]
    return None


def roof_outline(inner, west, eav, log):
    """案B の屋根の輪郭：inner を eav だけ外へ出し、東は屋根の東の縁（v−0.9 の円弧）で閉じる。
    もう一つ、屋根の面を作る補助の軒先の線：west（角を丸めない）を eav だけ西へ"""
    big = _offset_out(inner, eav)
    if big is None:
        raise ValueError('屋根の輪郭：壁の内の面を外へ出せない')
    rE = RW + 900.0
    circ = rg.ArcCurve(rg.Circle(rg.Point3d(CX, CY, 0), rE))
    xs = rg.Intersect.Intersection.CurveCurve(big, circ, TOL, TOL)
    if xs is None or xs.Count != 2:
        raise ValueError('屋根の輪郭：東の縁の円と2か所で交わらない（%d）' % (xs.Count if xs else 0))
    ta, tb = xs[0].ParameterA, xs[1].ParameterA
    # 西の側（中心から遠い側）を残す
    seg1 = big.Trim(ta, tb)
    seg2 = big.Trim(tb, ta)
    def far(c_):
        q = c_.PointAtNormalizedLength(0.5)
        return math.hypot(q.X - CX, q.Y - CY)
    wpart = seg1 if far(seg1) > far(seg2) else seg2
    pa, pb = wpart.PointAtStart, wpart.PointAtEnd
    a1, a2 = math.atan2(pa.Y - CY, pa.X - CX), math.atan2(pb.Y - CY, pb.X - CX)
    am = a1 + 0.5 * math.remainder(a2 - a1, 2 * math.pi)
    arc = rg.ArcCurve(rg.Arc(pb, rg.Point3d(CX + rE * math.cos(am), CY + rE * math.sin(am), 0), pa))
    j = rg.Curve.JoinCurves([wpart, arc], 0.1)
    if len(j) != 1 or not j[0].IsClosed:
        raise ValueError('屋根の輪郭が閉じない')
    roofB = j[0]
    if isinstance(roofB, rg.PolyCurve):
        roofB.RemoveNesting()
    # 補助の軒先の線：west を西へ eav（中心から遠ざかる方）
    eaveA = None
    for sg in (1, -1):
        oc = west.Offset(rg.Plane.WorldXY, sg * eav, TOL, rg.CurveOffsetCornerStyle.Sharp)
        if oc and len(oc) == 1:
            q0 = west.PointAtNormalizedLength(0.5)
            q1 = oc[0].PointAtNormalizedLength(0.5)
            if math.hypot(q1.X - CX, q1.Y - CY) > math.hypot(q0.X - CX, q0.Y - CY):
                eaveA = oc[0]
                break
    if eaveA is None:
        raise ValueError('補助の軒先の線ができない')
    if isinstance(eaveA, rg.PolyCurve):
        eaveA.RemoveNesting()
    log.append('屋根の輪郭（案B）：壁の内の面から %.0f、面積 %.1f m²' % (eav, rg.AreaMassProperties.Compute(roofB).Area / 1e6))
    return roofB, eaveA


def west_from_site(site, ks, setback, t, log):
    """敷地の境を setback＋t 内へ出し、南の端と北の端の架構の線が西で当たる辺を、その交わる頂点でつないだ折れ線"""
    sc = site.DuplicateCurve()
    sc.Transform(rg.Transform.PlanarProjection(rg.Plane.WorldXY))
    if not sc.IsClosed:
        raise ValueError('site（敷地の境）が閉じていない')
    a0 = rg.AreaMassProperties.Compute(sc).Area
    inn = None
    for sg in (1, -1):
        oc = sc.Offset(rg.Plane.WorldXY, sg * (setback + t), TOL, rg.CurveOffsetCornerStyle.Sharp)
        if oc and len(oc) == 1 and oc[0].IsClosed and rg.AreaMassProperties.Compute(oc[0]).Area < a0:
            inn = oc[0]
            break
    if inn is None:
        raise ValueError('敷地の境を内へ出せない')
    segs = list(inn.DuplicateSegments())
    picks = []
    for k_ in (min(ks), max(ks)):
        L, d = face_line(k_, 0.0)
        best = None
        for i_, sg_ in enumerate(segs):
            for e in rg.Intersect.Intersection.CurveCurve(L, sg_, TOL, TOL) or []:
                if best is None or e.ParameterA > best[0]:
                    best = (e.ParameterA, i_)      # いちばん西で当たる辺
        if best is None:
            raise ValueError('k%g の架構の線が、内へ出した敷地の線と交わらない' % k_)
        picks.append(best[1])
    iS, iN = picks
    a, b = segs[iN], segs[iS]                       # 北西の斜めの辺、西の辺
    if iS == iN:
        log.append('西の壁の線：敷地の境から %.0f 内の一つの辺' % (setback + t))
        return a.DuplicateCurve()
    x = rg.Intersect.Intersection.CurveCurve(rg.LineCurve(a.PointAtStart, a.PointAtEnd).Extend(rg.CurveEnd.Both, 50000, rg.CurveExtensionStyle.Line),
                                             rg.LineCurve(b.PointAtStart, b.PointAtEnd).Extend(rg.CurveEnd.Both, 50000, rg.CurveExtensionStyle.Line), TOL, TOL)
    if not x or x.Count == 0:
        raise ValueError('北西の辺と西の辺が交わらない')
    V = x[0].PointA
    pa = a.PointAtStart if a.PointAtStart.DistanceTo(V) > a.PointAtEnd.DistanceTo(V) else a.PointAtEnd
    pb = b.PointAtStart if b.PointAtStart.DistanceTo(V) > b.PointAtEnd.DistanceTo(V) else b.PointAtEnd
    log.append('西の壁の線：敷地の境から %.0f 内（外壁の外の面が %.0f 内、ユーザー 11-11）の北西の辺と西の辺' % (setback + t, setback))
    return rg.PolylineCurve([pa, V, pb])


def run(west, ks, R, RN, RS, offS, offN, t, RC=None, eav=None, site=None, setback=1000.0, eaveOut=780.0):
    eav = t + eaveOut if eav is None else eav
    log = []
    if site is not None:
        w = west_from_site(_curve(site, 'site'), ks, setback, t, log)
    else:
        w = _curve(west, 'west').DuplicateCurve()
    w.Transform(rg.Transform.PlanarProjection(rg.Plane.WorldXY))
    if RC:
        w = bend(w, RC, log)
    res = {'west': w}
    # 両端を直線で延ばす：west が角の手前（柱の面など）で切ってあっても、端の梁の外の面と交わるように
    we = w.Extend(rg.CurveEnd.Both, 5000.0, rg.CurveExtensionStyle.Line)
    if we is not None:
        w = we
    kS, kN = min(ks), max(ks)
    pts = {}
    for side, k, o, Rc in (('南', kS, offS, RS), ('北', kN, -offN, RN)):
        L, d = face_line(k, o)
        x = rg.Intersect.Intersection.CurveCurve(L, w, TOL, TOL)
        if x.Count == 0:
            raise ValueError('%sの面（k%g の梁の外の面）が west と交わらない' % (side, k))
        # 東の円からいちばん近い交点
        e = min(x, key=lambda e: e.ParameterA)
        P = e.PointA
        E = circle_hit(L, d)
        u1 = _u((E.X - P.X, E.Y - P.Y))
        tg = w.TangentAt(e.ParameterB)
        pts[side] = dict(P=P, E=E, u1=u1, tw=e.ParameterB, tg=(tg.X, tg.Y), R=Rc, k=k)
    # 西の線の向き：南の角から北の角へ進む向きを +
    sgn = 1.0 if pts['北']['tw'] > pts['南']['tw'] else -1.0
    for side in ('南', '北'):
        q = pts[side]
        s = sgn if side == '南' else -sgn        # 角から西の線の内側（もう一方の角の方）へ
        u2 = _u((q['tg'][0] * s, q['tg'][1] * s))
        if q['R'] > 0:
            arc, A, B, ang, T = fillet(q['P'], q['u1'], u2, q['R'])
            ok, tB = w.ClosestPoint(B)
            dev = w.PointAt(tB).DistanceTo(B)
            if dev > 0.1:
                raise ValueError('%s西の角：R%g の円弧の端が西の線から %.1f mm 外れる（角のそばの西の線が直線でない所まで円弧がかかる）。R を小さく'
                                 % (side, q['R'], dev))
            if T > q['P'].DistanceTo(q['E']):
                raise ValueError('%s西の角：R%g の円弧が東の角まで届く' % (side, q['R']))
            q.update(arc=rg.ArcCurve(arc), A=A, tB=tB)
            log.append('%s西の角：内の角 %.1f°、R%g、角から円弧の端まで %.0f' % (side, ang, q['R'], T))
        else:
            q.update(arc=None, A=q['P'], tB=q['tw'])
            log.append('%s西の角：丸めない（R 0）' % side)
    # 組み立て：東の円弧（南東→北東）、北の面、北西の円弧、西の線（北→南）、南西の円弧、南の面
    S, N = pts['南'], pts['北']
    thE_S = math.atan2(S['E'].Y - CY, S['E'].X - CX)
    thE_N = math.atan2(N['E'].Y - CY, N['E'].X - CX)
    thM = thE_S + 0.5 * math.remainder(thE_N - thE_S, 2 * math.pi)
    r = RW + V_EAST_FACE
    east = rg.ArcCurve(rg.Arc(S['E'], rg.Point3d(CX + r * math.cos(thM), CY + r * math.sin(thM), 0), N['E']))
    t0, t1 = sorted((S['tB'], N['tB']))
    mid = w.Trim(t0, t1)
    if mid is None:
        raise ValueError('西の線を角と角のあいだで切れない')
    parts = [east, rg.LineCurve(N['E'], N['A'])]
    if N['arc']:
        parts.append(N['arc'])
    parts.append(mid)
    if S['arc']:
        parts.append(S['arc'])
    parts.append(rg.LineCurve(S['A'], S['E']))
    j = rg.Curve.JoinCurves(parts, 0.1)
    if len(j) != 1 or not j[0].IsClosed:
        raise ValueError('内の面の線が一本の閉じた線にならない（%d 本）' % len(j))
    inner = j[0]
    # 入れ子の PolyCurve（西の線を切った中身が PolyCurve のまま入る）は、部品の出力に出ない（11-29：inner が空になった）
    if isinstance(inner, rg.PolyCurve):
        inner.RemoveNesting()
    if inner.ClosedCurveOrientation(rg.Plane.WorldXY) != rg.CurveOrientation.CounterClockwise:
        inner.Reverse()
    res['inner'] = inner
    # 外の面：外へ t。反時計回りの閉じた線の外は右側
    outer = None
    for sg in (1, -1):
        oc = inner.Offset(rg.Plane.WorldXY, sg * t, TOL, rg.CurveOffsetCornerStyle.Sharp)
        if oc and len(oc) == 1 and oc[0].IsClosed:
            a0 = rg.AreaMassProperties.Compute(inner).Area
            a1 = rg.AreaMassProperties.Compute(oc[0]).Area
            if a1 > a0:
                outer = oc[0]
                break
    if outer is None:
        log.append('外の面の線ができない（Offset が閉じた一本にならない）')
    res['outer'] = outer
    # 屋根の輪郭（案B）と、屋根の面を作る補助の軒先の線（11-29）
    res['roofB'], res['eaveA'] = roof_outline(inner, res['west'], eav, log)
    res['corners'] = [S['E'], S['P'], N['P'], N['E']]
    if site is not None and outer is not None:
        sc = _curve(site, 'site')
        dmin, qmin = 1e9, None
        for i_ in range(801):
            q = outer.PointAtNormalizedLength(i_ / 800.0)
            if math.hypot(q.X - CX, q.Y - CY) < RW + 900.0 + 1.0:
                continue                      # 東の壁（本館の側）は数えない
            ok_, tt = sc.ClosestPoint(q)
            dd = q.DistanceTo(sc.PointAt(tt))
            if dd < dmin:
                dmin, qmin = dd, q
        log.append('壁の外の面と敷地の境の、いちばん近い距離 %.0f（後退 %.0f 以上のこと）%s' % (
            dmin, setback, '' if dmin >= setback - 1.0 else '　※足りない'))
    # 遊戯室の壁芯の面積：スパン11〜17（架構 k11 の線より北、北の妻まで、育ち舎 u30〜51）。壁芯は西・北が内の面＋t/2、東は東の壁150の芯
    try:
        ctr = _offset_out(inner, t / 2.0)
        rC = RW + V_EAST_FACE - 75.0
        th11 = TH_S - PITCH * (11.0 - 1.0) / (RW + V_U)
        thN = TH_S - PITCH * (max(ks) + 2.0 - 1.0) / (RW + V_U)
        def P_(r_, th_):
            return rg.Point3d(CX + r_ * math.cos(th_), CY + r_ * math.sin(th_), 0)
        n_ = 24
        ring = [P_(rC, th11)] + [P_(RW + 60000, th11)] + [P_(RW + 60000, thN)] + [P_(rC, th11 + (thN - th11) * i_ / n_) for i_ in range(n_, -1, -1)]
        clip = rg.PolylineCurve(ring)
        reg = rg.Curve.CreateBooleanIntersection(ctr, clip, TOL)
        if reg and len(reg) == 1:
            log.append('遊戯室の壁芯の面積（k11 の線より北）%.1f m²（240 以上のこと）' % (rg.AreaMassProperties.Compute(reg[0]).Area / 1e6))
    except Exception as ex:
        log.append('遊戯室の面積を測れない：%s' % ex)
    a = rg.AreaMassProperties.Compute(inner).Area / 1e6
    log.append('内の面：長さ %.0f mm、囲む面積 %.1f m²' % (inner.GetLength(), a))
    return res, log


def _num(v, d):
    try:
        return d if v is None else float(v)
    except Exception:
        return d


globals().update(locals())
log = VERSION
if _RHINO and ((globals().get('west') is not None) or (globals().get('site') is not None)):
    try:
        # k はパネルから一つの文字（改行で並んだ数）で来ることもある（架構の部品の _nums と同じ扱い）
        _ks = []
        for _x in (list(k) if ('k' in globals() and k is not None and not isinstance(k, str)) else [globals().get('k')]):
            if _x is None:
                continue
            _x = getattr(_x, 'Value', _x)
            if isinstance(_x, str):
                _ks += [float(q) for q in _x.replace(',', ' ').split()]
            else:
                _ks.append(float(_x))
        _ks = _ks or [8.0, 18.0]
        _R = _num(globals().get('R'), 300.0)
        _res, _log = run(globals().get('west'), _ks, _R, _num(globals().get('RN'), _R), _num(globals().get('RS'), _R),
                         _num(globals().get('offS'), 150.0), _num(globals().get('offN'), 150.0), _num(globals().get('t'), 240.0),
                         _num(globals().get('RC'), None), _num(globals().get('eav'), None),
                         globals().get('site'), _num(globals().get('setback'), 1000.0), _num(globals().get('eaveOut'), 780.0))
        inner, outer, corners, westR = _res['inner'], _res['outer'], _res['corners'], _res['west']
        roofB, eaveA = _res['roofB'], _res['eaveA']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        log = VERSION + '\nエラー：%s' % ex
else:
    log = VERSION + '\n入力 site（か west）が見えない'
