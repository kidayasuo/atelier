# -*- coding: utf-8 -*-
#! python 3
VERSION = 'tenjo 2026-11-29 16:19'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「天井」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm。

屋根の面（梁の上端の面、yane の roof）と壁の内の面の線（kabe の inner）から、母屋と天井の構造用合板を作る
（kettei.md 4節、ユーザー 11-16・11-17・11-27）。
  ・母屋：杉60×150。上面が梁の上端とツラ（屋根の面の上）。屋根の面の等高線（水平の線）に沿い、架構のあいだに
    梁の外の面から外の面まで渡す（スパン15は平面で曲がる一本の母屋になる）。断面は屋根の面に直角。
    間隔は勾配のいちばんゆるい架構で水平に455（高さの刻みはどこも同じ。勾配の急な架構では水平の間隔が狭い）。
  ・天井の構造用合板 t24：母屋の下面（屋根の面から150下）に張る。架構のあいだごとに、梁の外の面から外の面まで。
  ・どちらも壁の枠まで：壁の内の面から wallIn（既定100＝胴縁の層）外の線で止める。軒の出には入れない。
    南北の端の架構の外（妻の壁の厚さの中）にも入れない。

入力  roof（Brep、yane の roof）・inner（Crv、Item、kabe の inner）・k（架構の番号、List）
      bOut（架構の線から梁の外の面まで、既定250＝梁のあいだ180の半分＋梁の幅160）
      pW・pH（母屋の幅・せい、既定60・150）・pitch（母屋の水平の間隔、勾配のいちばんゆるい架構で、既定455）
      tPly（合板の厚さ、既定24）・wallIn（既定100）
出力  out（使わない。Python 3 の部品は一番目の出力を特別に扱うので置く）・purlins（母屋）・ply（天井の合板）・
      lines（母屋の上面の芯の線）・log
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
DEF = dict(bOut=250.0, pW=60.0, pH=150.0, pitch=455.0, tPly=24.0, wallIn=100.0)


def theta(k):
    return TH_S - PITCH * (k - 1.0) / RW


def _th(x, y):
    t = math.atan2(y - CY, x - CX)
    return t + 2 * math.pi * round((TH_S - t) / (2 * math.pi))


def span_of(x, y, ks, bOut):
    """平面の点が、どの架構のあいだ（i：ks[i]〜ks[i+1]）の、梁の外の面の内にあるか。無ければ None"""
    t = _th(x, y)
    r = math.hypot(x - CX, y - CY)
    k = 1.0 + (TH_S - t) * RW / PITCH
    for i in range(len(ks) - 1):
        if ks[i] < k < ks[i + 1]:
            d0 = r * math.sin(theta(ks[i]) - t)          # 架構 ks[i] の線からの距離（北へ＋）
            d1 = r * math.sin(t - theta(ks[i + 1]))      # 架構 ks[i+1] の線からの距離（南へ＋）
            return i if (d0 > bOut and d1 > bOut) else None
    return None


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


def frame_slopes(roof, ks):
    """架構の線ごとの勾配（tan）：東の縁の少し西と、もっと西の2点で屋根の面の高さを取る"""
    out = []
    for k_ in ks:
        th = theta(k_)
        d = (math.cos(th), math.sin(th))
        zs = []
        for r_ in (RW + V_EAST_OUT + 1500.0, RW + V_EAST_OUT + 5500.0):
            ln = rg.LineCurve(rg.Point3d(CX + r_ * d[0], CY + r_ * d[1], -1e4), rg.Point3d(CX + r_ * d[0], CY + r_ * d[1], 3e4))
            ok, cs, ps = rg.Intersect.Intersection.CurveBrep(ln, roof, TOL)
            zs.append(ps[0].Z if ok and ps and len(ps) else None)
        if None not in zs:
            out.append((k_, (zs[0] - zs[1]) / 4000.0))
    if not out:
        raise ValueError('架構の線で屋根の面の高さが取れない')
    return out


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
    lf = rg.Brep.CreateFromLoft(secs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not lf or len(lf) != 1:
        return None
    b = lf[0].CapPlanarHoles(TOL)
    if b is None or not b.IsSolid:
        return None
    if b.SolidOrientation == rg.BrepSolidOrientation.Inward:
        b.Flip()
    return b


def run(roof, inner, ks, P):
    log = []
    ks = sorted(ks)
    clip = _off(rg.Curve.ProjectToPlane(inner, rg.Plane.WorldXY), P['wallIn'])
    bb = roof.GetBoundingBox(True)
    # 母屋の高さの刻み：勾配のいちばんゆるい架構で水平に pitch
    sl = frame_slopes(roof, ks)
    kmin, smin = min(sl, key=lambda q: q[1])
    dz = P['pitch'] * smin
    log.append('勾配のいちばんゆるい架構 k%g（%.2f°）、母屋の高さの刻み %.1f（水平の間隔：k%g で %.0f〜k%g で %.0f）' % (
        kmin, math.degrees(math.atan(smin)), dz, kmin, P['pitch'],
        max(sl, key=lambda q: q[1])[0], dz / max(q[1] for q in sl)))
    # 平面で切る線：架構ごとの梁の外の面の線（南北）と、壁の枠の線
    cutters2d = []
    for k_ in ks:
        th = theta(k_)
        d = (math.cos(th), math.sin(th))
        p = (-d[1], d[0])
        for o in (-P['bOut'], P['bOut']):
            cutters2d.append(rg.LineCurve(rg.Point3d(CX + RW * 0.95 * d[0] + o * p[0], CY + RW * 0.95 * d[1] + o * p[1], 0),
                                          rg.Point3d(CX + (RW + 60000) * d[0] + o * p[0], CY + (RW + 60000) * d[1] + o * p[1], 0)))
    cutters2d.append(clip)

    def keep_pt(x, y):
        if clip.Contains(rg.Point3d(x, y, 0), rg.Plane.WorldXY, TOL) != rg.PointContainment.Inside:
            return None
        return span_of(x, y, ks, P['bOut'])

    # ① 母屋
    purl, lines, n_fail = [], [], 0
    per = [0] * (len(ks) - 1)
    z = bb.Max.Z - dz
    while z > bb.Min.Z:
        cs = rg.Intersect.Intersection.BrepPlane(roof, rg.Plane(rg.Point3d(0, 0, z), rg.Vector3d.ZAxis), TOL)
        ok, crvs, pts = cs if isinstance(cs, tuple) else (True, cs, None)
        jn = rg.Curve.JoinCurves(crvs, 1.0) if crvs else []
        for c in jn or []:
            c2 = c.DuplicateCurve()
            c2.Translate(rg.Vector3d(0, 0, -z))
            ts = []
            for cu in cutters2d:
                xs = rg.Intersect.Intersection.CurveCurve(c2, cu, TOL, TOL)
                ts += [x.ParameterA for x in xs] if xs else []
            pieces = c2.Split(sorted(set(ts))) if ts else [c2]
            for pc in pieces or []:
                if pc.GetLength() < 50.0:
                    continue
                m = pc.PointAtNormalizedLength(0.5)
                i = keep_pt(m.X, m.Y)
                if i is None:
                    continue
                pc.Translate(rg.Vector3d(0, 0, z))
                b = purlin_brep(roof, pc, P['pW'], P['pH'])
                if b is None:
                    n_fail += 1
                    continue
                purl.append(b)
                lines.append(pc)
                per[i] += 1
        z -= dz
    if n_fail:
        log.append('母屋：閉じた立体にならないもの %d' % n_fail)
    L = sum(c.GetLength() for c in lines)
    log.append('母屋 %d本（架構のあいだごと：%s）、長さの計 %.0f m' % (
        len(purl), '・'.join('%g-%g:%d' % (ks[i], ks[i + 1], per[i]) for i in range(len(per))), L / 1000.0))
    # ② 天井の合板：屋根の面を平面の線で割り、架構のあいだの、壁の枠の内のものを、150下・厚さ24に
    cut3 = []
    for cu in cutters2d:
        c_ = cu.DuplicateCurve()
        c_.Translate(rg.Vector3d(0, 0, bb.Min.Z - 1000))
        cut3.append(rg.Surface.CreateExtrusion(c_, rg.Vector3d(0, 0, bb.Max.Z - bb.Min.Z + 2000)).ToBrep())
    parts = roof.Split(cut3, TOL) or []
    ply, area = [], 0.0
    for pc in parts:
        am = rg.AreaMassProperties.Compute(pc)
        if am is None or keep_pt(am.Centroid.X, am.Centroid.Y) is None:
            continue
        n0 = _normal(roof, am.Centroid)
        res = []
        for sg in (1, -1):
            o = rg.Brep.CreateOffsetBrep(pc, sg * P['pH'], False, False, TOL)
            ob = o[0] if isinstance(o, tuple) else o
            if ob and len(ob) == 1:
                c1 = rg.AreaMassProperties.Compute(ob[0]).Centroid
                if (c1 - am.Centroid) * n0 < 0:
                    res = [ob[0], sg]
                    break
        if not res:
            log.append('天井の合板：面を下へずらせない')
            continue
        o = rg.Brep.CreateOffsetBrep(res[0], res[1] * P['tPly'], True, False, TOL)
        sb = o[0] if isinstance(o, tuple) else o
        if not sb or len(sb) != 1 or not sb[0].IsSolid:
            log.append('天井の合板：閉じた立体にならない')
            continue
        ply.append(sb[0])
        area += am.Area
    log.append('天井の合板 %d枚（架構のあいだごと）、面積（斜めの面）%.1f m²' % (len(ply), area / 1e6))
    return dict(purlins=purl, ply=ply, lines=lines), log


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
        purlins, ply, lines = _res['purlins'], _res['ply'], _res['lines']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        log = VERSION + '\nエラー：%s' % ex
