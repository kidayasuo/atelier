# -*- coding: utf-8 -*-
#! python 3
VERSION = 'kiso 2026-12-02 15:10'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「基礎」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm、z＝0 が FL（GL＋300）。

壁の内の面の線（kabe の inner）と架構の番号から、ベタ基礎を作る（kettei.md 7節、ユーザー 11-29）。
  ・外周の立ち上がり：外の面は壁の内の面から outC（既定100、西・北・南）、東は東の壁の外の面（v−0.9）。
    内の面は壁の内の面から inC（既定400）。上面 z0（磨いて床に現す）、下面は底板の下面
  ・底板：立ち上がりの内の面の内、上面 zTop（既定−600）、厚さ tSlab（既定200）
  ・地中梁：架構の線ごとに幅 bW（既定400）、立ち上がりの内の面の内だけ。上面 zBeam（既定−148＝FL−仕上げ15−合板28−大引105。大引の両端が載る、ユーザー 12-01）
  ・柱の台：内の柱（東の柱の芯から sIn、既定2200）の下に pad（既定500）角、上面 z0。南と北の端の架構（k の最小・最大）の
    柱は外周の立ち上がりの上に載るので作らない（11-29：南の壁の内の面は架構の線から150、立ち上がりはそこから400内まで）
  ・内の耐力壁の下の地中梁（11-29）：wl（壁の線）に沿って幅 bW、上端 z0（壁の一番下の材をインサートで留める）、下は底板の上面
  ・セルラーガラス（西・北・南）：立ち上がりの外に tG（既定100）、底板の上面から z0 まで。
    底板の下の外周の帯（幅 band、既定1000）は厚さ tG で底板の下
  ・保護の板金（西・北・南）：セルラーガラスの外に厚さ1、GL（−300）から z0 まで（材は銅を検討中、ユーザー 11-29）
東は本館とのすき間が室内とつながるので断熱しない（ユーザー 11-29）。

入力  inner（Crv、Item、kabe の inner）・k（架構の番号、List）・wl（Crv、List、naiheki の lines。無くてもよい）
      outC・inC・zTop・tSlab・zBeam・bW・pad・sIn・tG・band（いずれも省略で既定）
出力  out（使わない。Python 3 の部品は一番目の出力を特別に扱うので置く）・
      upstand（立ち上がり）・slab（底板）・beams（地中梁、内の耐力壁の下を含む）・pads（柱の台）・glass（セルラーガラス）・cover（保護の板金）・
      lines（立ち上がりの外の面・内の面の線、z0）・log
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
V_U = 0.0
V_EAST_FACE = 1050.0       # 東の壁の内の面 v−1.05
V_EAST_OUT = 900.0         # 東の壁の外の面 v−0.9
Z_GL = -300.0
TOL = 0.1
DEF = dict(outC=100.0, inC=400.0, zTop=-600.0, tSlab=200.0, zBeam=-148.0, bW=400.0, pad=500.0, sIn=2200.0,
           tG=100.0, band=1000.0, colPlane=1.0)   # colPlane：東と西の壁を柱の面で組む（12-02）。立ち上がりの外の面を壁の下地の外の面に


def _area(c):
    return rg.AreaMassProperties.Compute(c).Area


def _off(c, d):
    """閉じた線を d（＋は外＝面積が増える方、−は内）"""
    a0 = _area(c)
    for sg in (1, -1):
        oc = c.Offset(rg.Plane.WorldXY, sg * abs(d), TOL, rg.CurveOffsetCornerStyle.Sharp)
        if oc and len(oc) == 1 and oc[0].IsClosed:
            a1 = _area(oc[0])
            if (d > 0 and a1 > a0) or (d < 0 and a1 < a0):
                return oc[0]
    raise ValueError('線を %.0f ずらせない' % d)


def _circle(r):
    return rg.ArcCurve(rg.Circle(rg.Point3d(CX, CY, 0), r))


def _diff(a, bs):
    r = rg.Curve.CreateBooleanDifference(a, bs, TOL)
    return list(r) if r else []


def _union(cs):
    r = rg.Curve.CreateBooleanUnion(cs, TOL)
    return list(r) if r else []


def _solid(curves, z0, z1, name, log):
    """平らな閉じた線（外と穴）を z0〜z1 の立体に"""
    cs = []
    for c in curves:
        c2 = c.DuplicateCurve()
        c2.Translate(rg.Vector3d(0, 0, z0 - c2.PointAtStart.Z))
        cs.append(c2)
    br = rg.Brep.CreatePlanarBreps(cs, TOL)
    out = []
    for b in br or []:
        for f in b.Faces:
            s = f.CreateExtrusion(rg.LineCurve(rg.Point3d(0, 0, z0), rg.Point3d(0, 0, z1)), True)
            if s is None or not s.IsSolid:
                log.append('%s：閉じた立体にならない' % name)
                continue
            if s.SolidOrientation == rg.BrepSolidOrientation.Inward:
                s.Flip()
            out.append(s)
    if not out:
        log.append('%s：形ができない' % name)
    return out


def _ring(outer, inner):
    """outer の内で inner の外の部分の閉じた線（外と穴の組）"""
    return _diff(outer, [inner])


def _east_strip(c_ref, vout=None):
    """東の壁の下の帯：半径 RW+vout（既定 V_EAST_OUT）〜RW+V_EAST_FACE+50、c_ref が東の帯の円と交わる角度のあいだ"""
    vout = V_EAST_OUT if vout is None else vout
    xs = rg.Intersect.Intersection.CurveCurve(c_ref, _circle(RW + V_EAST_FACE - 50.0), TOL, TOL)
    if xs is None or xs.Count != 2:
        raise ValueError('東の帯：壁の線が東の円と2か所で交わらない')
    ths = [math.atan2(x.PointA.Y - CY, x.PointA.X - CX) for x in xs]
    a, b = ths[0], ths[0] + math.remainder(ths[1] - ths[0], 2 * math.pi)
    n = 24
    pts = []
    for r_ in (RW + vout, RW + V_EAST_FACE + 50.0):
        seq = [a + (b - a) * i / n for i in range(n + 1)]
        if r_ > RW + vout:
            seq = seq[::-1]
        pts += [rg.Point3d(CX + r_ * math.cos(t), CY + r_ * math.sin(t), 0) for t in seq]
    pts.append(pts[0])
    return rg.PolylineCurve(pts)


def run(inner, ks, P, wl=()):
    log = []
    c0 = inner.DuplicateCurve()
    c0.Transform(rg.Transform.PlanarProjection(rg.Plane.WorldXY))
    if not c0.IsClosed:
        raise ValueError('inner（壁の内の面）が閉じていない')
    res = {}
    zB = P['zTop'] - P['tSlab']                     # 底板の下面
    # ①立ち上がりの外の面：西・北・南は外へ outC、東は東の壁の外の面まで
    if P.get('colPlane', 0) > 0.5:
        # 東と西の壁は柱の面で組む（12-02）：壁の下地の層の外の面＝壁の内の面の線。立ち上がりの外の面もそこへ
        # （外装が内へ寄ったので、立ち上がりの外の断熱を外装の内に収める、11-29の決まり）。南北の妻は今のまま外へ outC
        import io as _io, os as _os
        _here = globals().get('HERE') or '/Users/kida/Developer/atelier/kadai/kako/gh'
        _jk = {'__name__': '__jikumi__', 'HERE': _here}
        exec(compile(_io.open(_os.path.join(_here, 'jikumi.py'), encoding='utf-8').read(), 'jikumi.py', 'exec'), _jk)
        o1 = _jk['frame_curve'](c0, list(ks), P['outC'])
        u = _union([o1, _east_strip(_off(c0, P['outC']), V_EAST_OUT + P['outC'])])     # 東の帯の角度の範囲は前の線で取る
    else:
        o1 = _off(c0, P['outC'])
        u = _union([o1, _east_strip(o1)])
    if len(u) != 1:
        raise ValueError('立ち上がりの外の面が一つにならない（%d）' % len(u))
    L1 = u[0]
    # ②立ち上がりの内の面
    L2 = _off(c0, -P['inC'])
    res['lines'] = [L1, L2]
    res['upstand'] = _solid(_ring(L1, L2) or [L1, L2], zB, 0.0, '立ち上がり', log)
    res['slab'] = _solid([L2], zB, P['zTop'], '底板', log)
    # 東を除く：東の帯の円より内（中心に近い側）を消す
    disk = _circle(RW + V_EAST_FACE - 50.0)
    # セルラーガラス（立ち上がりの外、底板の上面から z0）と、底板の下の外周の帯
    L3 = _off(L1, P['tG'])
    gl = _diff(L3, [L1, disk])
    res['glass'] = _solid(gl, P['zTop'], 0.0, 'セルラーガラス（立ち上がりの外）', log)
    bandIn = _off(L1, -P['band'])
    gb = _diff(L3, [bandIn, disk])
    res['glass'] += _solid(gb, zB - P['tG'], zB, 'セルラーガラス（底板の下の帯）', log)
    # 保護の板金（GL から z0、厚さ1）
    L4 = _off(L3, 1.0)
    cv = _diff(L4, [L3, disk])
    res['cover'] = _solid(cv, Z_GL, 0.0, '保護の板金', log)
    # 地中梁と柱の台
    beams, pads = [], []
    for k_ in ks:
        th = TH_S - PITCH * (k_ - 1.0) / (RW + V_U)
        d = (math.cos(th), math.sin(th))
        p = (-d[1], d[0])
        def P_(r_, o_):
            return rg.Point3d(CX + r_ * d[0] + o_ * p[0], CY + r_ * d[1] + o_ * p[1], 0)
        h = P['bW'] / 2.0
        rect = rg.PolylineCurve([P_(RW, -h), P_(RW + 40000, -h), P_(RW + 40000, h), P_(RW, h), P_(RW, -h)])
        bi = rg.Curve.CreateBooleanIntersection(rect, L2, TOL)
        if bi:
            beams += _solid(list(bi), P['zTop'], P['zBeam'], '地中梁 k%g' % k_, log)
        rc = RW + V_EAST_FACE + 150.0 + P['sIn']      # 内の柱の芯（東の柱の芯から sIn）
        q = P['pad'] / 2.0
        sq = rg.PolylineCurve([P_(rc - q, -q), P_(rc + q, -q), P_(rc + q, q), P_(rc - q, q), P_(rc - q, -q)])
        if k_ not in (min(ks), max(ks)) and L2.Contains(P_(rc, 0), rg.Plane.WorldXY, TOL) == rg.PointContainment.Inside:
            pads += _solid([sq], P['zTop'], 0.0, '柱の台 k%g' % k_, log)
    # 内の耐力壁の下の地中梁：上端 z0
    nw = 0
    for c in wl or []:
        a, b = c.PointAtStart, c.PointAtEnd
        a, b = rg.Point3d(a.X, a.Y, 0), rg.Point3d(b.X, b.Y, 0)
        t = rg.Vector3d(b - a)
        t.Unitize()
        n = rg.Vector3d(-t.Y, t.X, 0) * (P['bW'] / 2.0)
        e = t * (P['bW'] / 2.0)
        rect = rg.PolylineCurve([a - e - n, b + e - n, b + e + n, a - e + n, a - e - n])
        beams += _solid([rect], P['zTop'], 0.0, '内の壁の下の地中梁', log)
        nw += 1
    res['beams'], res['pads'] = beams, pads
    if nw:
        log.append('内の耐力壁の下の地中梁 %d（幅%.0f、上端 FL）' % (nw, P['bW']))
    log.append('立ち上がり %d・底板 %d・地中梁 %d・柱の台 %d・セルラーガラス %d・板金 %d' % (
        len(res['upstand']), len(res['slab']), len(beams), len(pads), len(res['glass']), len(res['cover'])))
    log.append('底板の上面 %.0f・下面 %.0f、地中梁の上端 %.0f、立ち上がりの外 %.0f・内 %.0f（壁の内の面から）' % (
        P['zTop'], zB, P['zBeam'], P['outC'], P['inC']))
    return res, log


def _curve(x, name):
    x = getattr(x, 'Value', x) if not isinstance(x, rg.Curve) else x
    if isinstance(x, rg.Curve):
        return x
    try:
        for p_ in ghenv.Component.Params.Input:      # noqa: F821
            if p_.NickName == name:
                for g_ in p_.VolatileData.AllData(True):
                    v_ = getattr(g_, 'Value', None)
                    if isinstance(v_, rg.Curve):
                        return v_
    except Exception:
        pass
    raise ValueError('%s が曲線でない（%s）' % (name, type(x).__name__))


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
log = VERSION + '\n入力 inner が見えない'
if _RHINO and globals().get('inner') is not None:
    try:
        _P = {}
        for _n, _d in DEF.items():
            _v = globals().get(_n)
            _P[_n] = float(getattr(_v, 'Value', _v)) if _v is not None else _d
        _ks = _nums(globals().get('k')) or [float(x) for x in range(8, 19)]
        _wl = []
        for _x in (globals().get('wl') or []):
            _x = getattr(_x, 'Value', _x)
            if isinstance(_x, rg.Curve):
                _wl.append(_x)
        _res, _log = run(_curve(inner, 'inner'), _ks, _P, _wl)
        upstand, slab, beams, pads = _res['upstand'], _res['slab'], _res['beams'], _res['pads']
        glass, cover, lines = _res['glass'], _res['cover'], _res['lines']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        log = VERSION + '\nエラー：%s' % ex
