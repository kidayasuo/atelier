# -*- coding: utf-8 -*-
#! python 3
VERSION = 'naiheki 2026-11-29 19:24'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「内の耐力壁」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm、z＝0 が FL。

階段の箱の4面と、1階の間仕切り（k10〜11）を作る（kettei.md、ユーザー 11-29）。
  ・階段の箱（k11〜12、東の柱の芯から s 1450〜5200）：
    南と北の壁は、k11 の南の梁・k12 の北の梁の外の面（架構の線から250外）に置く（案B）。下地は柱の面から梁の外の面までの
    層（100）、合板は梁の外の面の外。光の筋と内の柱・梁は箱の中。東西の向きの耐力壁
    西の壁（s 約5200）は南北の向きの耐力壁、両面張り。東の壁（s 約1450）は上を明かり取りの窓、下は倉庫の扉と階段の入口
    4面とも上は屋根（天井の合板の下面）まで
  ・1階の間仕切り（k10〜11、s 約9900、両面張り）：南北の向きの耐力壁、上は2階の床の小梁の下まで
下地：間柱（sW×eD @sP）、下の材（一番下、扉で切る）・上の材（上の端に沿う）、開口の上下の材と両脇の縦材。
架構の部材（梁・頭・桁・柱）が壁を通る所は、壁に沿って STEP ごとに鉛直の線を当てて調べ、間柱・合板を切る。
出力 lines（壁の線）は基礎の部品の wl へつなぎ、壁の下に地中梁（上端は FL）を作る。

入力  roof（Brep、yane の roof）・obst（Brep、List、kakou の plates・floors・girders・cols）
      eD・gH・sW・sP・tPly・tTop（kabeji と同じ）・zFl（2階の床の小梁の下端、2990）
出力  out（使わない）・studs・plates（下・上・開口の上下の材）・ply（合板）・lines（壁の線、z0）・log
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
R_ECOL = RW + 1200.0
TOL = 0.1
STEP = 50.0
DEF = dict(eD=100.0, gH=60.0, sW=60.0, sP=455.0, tPly=12.0, tTop=174.0, zFl=2990.0)


def frame(k):
    th = TH_S - PITCH * (k - 1.0) / RW
    d = (math.cos(th), math.sin(th))
    return d, (-d[1], d[0])        # d：西へ、p：k の小さい側（南）へ


def P(k, s, off=0.0):
    d, p = frame(k)
    return rg.Point3d(CX + (R_ECOL + s) * d[0] + off * p[0], CY + (R_ECOL + s) * d[1] + off * p[1], 0)


def wall_defs():
    """壁：(名前, 始点, 終点, 下地の向き（単位ベクトル）, 下地の層 (o0, o1), 合板の層 [(o0, o1)], 上端の決め方, 開口 [(u0, u1, z0, z1)])
    u は始点からの長さ（mm）。上端 'roof'＝屋根の面−tTop、数＝その高さ"""
    d11, p11 = frame(11.0)
    d12, p12 = frame(12.0)
    out = []
    # 南の壁：k11 の南の梁の外の面（+p に250）。下地は北へ（柱の面まで）100、合板は南の外
    out.append(('階段の箱の南の壁', P(11, 1450, 250), P(11, 5200, 250), (-p11[0], -p11[1]), (0.0, 100.0),
                [(-12.0, 0.0)], 'roof', [(100.0, 600.0, 3260.0, 5360.0)]))
    out.append(('階段の箱の北の壁', P(12, 1450, -250), P(12, 5200, -250), p12, (0.0, 100.0),
                [(-12.0, 0.0)], 'roof', []))
    # 西の壁：s 5150 の線、下地は西へ100、合板は両面
    a, b = P(11, 5150, 250), P(12, 5150, -250)
    dW = ((frame(11.5)[0][0]), (frame(11.5)[0][1]))
    out.append(('階段の箱の西の壁', a, b, dW, (0.0, 100.0), [(-12.0, 0.0), (100.0, 112.0)], 'roof', []))
    # 東の壁：s 1450 の線、下地は西へ100、合板は箱の内の側。下は倉庫の扉と階段の入口、上は明かり取りの窓
    a, b = P(11, 1450, 250), P(12, 1450, -250)
    L = a.DistanceTo(b)
    out.append(('階段の箱の東の壁', a, b, dW, (0.0, 100.0), [(100.0, 112.0)], 'roof',
                [(610.0, 1390.0, 0.0, 2280.0), (1750.0, L - 250.0, 0.0, 2400.0), (300.0, L - 300.0, 3600.0, -300.0)]))
    # 1階の間仕切り：k10〜11、s 9850 の線（梁の外の面から梁の外の面へ）、両面張り、上は2階の床の小梁の下
    a, b = P(10, 9850, -250), P(11, 9850, 250)
    out.append(('1階の間仕切り（k10〜11）', a, b, (frame(10.5)[0][0], frame(10.5)[0][1]), (0.0, 100.0),
                [(-12.0, 0.0), (100.0, 112.0)], 'zFl', []))
    return out


def roof_z(roof, x, y):
    ln = rg.LineCurve(rg.Point3d(x, y, -1e4), rg.Point3d(x, y, 3e4))
    ok, cs, ps = rg.Intersect.Intersection.CurveBrep(ln, roof, TOL)
    return max(p.Z for p in ps) if ok and ps and len(ps) else None


def blocked_at(obst, boxes, x, y):
    out = []
    ln = None
    for b, bb in zip(obst, boxes):
        if not (bb.Min.X - 1 <= x <= bb.Max.X + 1 and bb.Min.Y - 1 <= y <= bb.Max.Y + 1):
            continue
        if ln is None:
            ln = rg.LineCurve(rg.Point3d(x, y, -2000), rg.Point3d(x, y, 20000))
        ok, cs, ps = rg.Intersect.Intersection.CurveBrep(ln, b, TOL)
        if not ok:
            continue
        zs = sorted(p.Z for p in ps)
        for i in range(0, len(zs) - 1, 2):
            out.append((zs[i], zs[i + 1]))
    return out


def _loft(secs):
    if len(secs) < 2:
        return None
    lf = rg.Brep.CreateFromLoft(secs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not lf or len(lf) != 1:
        return None
    b = lf[0].CapPlanarHoles(TOL)
    if b is None or not b.IsSolid:
        return None
    if b.SolidOrientation == rg.BrepSolidOrientation.Inward:
        b.Flip()
    return b


def run(roof, obst, P_):
    log = []
    boxes = [b.GetBoundingBox(True) for b in obst]
    studs, plates, ply, lines = [], [], [], []
    eD, gH = P_['eD'], P_['gH']
    for name, a, b, vf, (f0, f1), plys, topk, opens in wall_defs():
        L = a.DistanceTo(b)
        t = rg.Vector3d(b - a)
        t.Unitize()
        v = rg.Vector3d(vf[0], vf[1], 0)
        v.Unitize()
        lines.append(rg.LineCurve(a, b))
        n_s = int(L // STEP) + 1
        U = [min(L, i * STEP) for i in range(n_s)]

        def at(u, o):
            return a + t * u + v * o

        top = []
        for u in U:
            q = at(u, (f0 + f1) / 2)
            if topk == 'roof':
                z = roof_z(roof, q.X, q.Y)
                top.append(z - P_['tTop'] if z is not None else None)
            else:
                top.append(P_[topk])
        if any(z is None for z in top):
            log.append('%s：屋根の面が無い所がある' % name)
            continue
        ops = [(u0, u1, z0, (z1 if z1 > 0 else None)) for u0, u1, z0, z1 in opens]

        def topu(u):
            return top[min(n_s - 1, max(0, int(round(u / STEP))))]

        def opz(o, u):
            """開口の上端。表で負の値は「上の端から300下」"""
            return o[3] if o[3] is not None else topu(u) - 300.0

        def in_open(u, z0, z1):
            return any(o[0] - 1 <= u <= o[1] + 1 and o[2] < z1 - 0.5 and opz(o, u) > z0 + 0.5 for o in ops)

        blk = [blocked_at(obst, boxes, *(lambda q: (q.X, q.Y))(at(u, (f0 + f1) / 2))) for u in U]
        blkP = [[blocked_at(obst, boxes, *(lambda q: (q.X, q.Y))(at(u, (p0 + p1) / 2))) for u in U] for p0, p1 in plys]

        def ov(iv, z0, z1):
            return any(x0 < z1 - 0.5 and x1 > z0 + 0.5 for x0, x1 in iv)

        def runs(ok):
            out, i = [], 0
            while i < n_s:
                if ok[i]:
                    j = i
                    while j + 1 < n_s and ok[j + 1]:
                        j += 1
                    out.append((max(0.0, U[i] - STEP / 2), min(L, U[j] + STEP / 2)))
                    i = j + 1
                else:
                    i += 1
            return out

        def band(u0, u1, o0, o1, zfn):
            if u1 - u0 < 5.0:
                return None
            m = max(2, int(math.ceil((u1 - u0) / 200.0)) + 1)
            secs = []
            for i in range(m):
                u = u0 + (u1 - u0) * i / (m - 1.0)
                z0, z1 = zfn(u)
                if z1 - z0 < 1.0:
                    return None
                p0, p1 = at(u, o0), at(u, o1)
                secs.append(rg.PolylineCurve([p0 + rg.Vector3d(0, 0, z0), p1 + rg.Vector3d(0, 0, z0),
                                              p1 + rg.Vector3d(0, 0, z1), p0 + rg.Vector3d(0, 0, z1), p0 + rg.Vector3d(0, 0, z0)]))
            return _loft(secs)

        # 下の材・上の材
        for s0, s1 in runs([not in_open(U[i], 0, gH) and not ov(blk[i], 0, gH) for i in range(n_s)]):
            x = band(s0, s1, f0, f1, lambda u: (0.0, gH))
            if x:
                plates.append(x)
        for s0, s1 in runs([not ov(blk[i], top[i] - gH, top[i]) for i in range(n_s)]):
            x = band(s0, s1, f0, f1, lambda u: (topu(u) - gH, topu(u)))
            if x:
                plates.append(x)
        # 開口の上下の材と両脇の縦材
        jamb_u = []
        for o in ops:
            for zz in ([opz(o, (o[0] + o[1]) / 2)] + ([o[2] - gH] if o[2] >= gH else [])):
                ok = [o[0] - 300 <= U[i] <= o[1] + 300 and zz + gH <= top[i] - gH and not ov(blk[i], zz, zz + gH)
                      and not in_open(U[i], zz, zz + gH) for i in range(n_s)]
                for s0, s1 in runs(ok):
                    x = band(s0, s1, f0, f1, lambda u, zz=zz: (zz, zz + gH))
                    if x:
                        plates.append(x)
            jamb_u += [(o[0] - P_['sW'] / 2, o), (o[1] + P_['sW'] / 2, o)]
        # 間柱：sP ごと、両端も
        m = max(1, int(round(L / P_['sP'])))
        us = [min(L - P_['sW'] / 2, max(P_['sW'] / 2, L * i / m)) for i in range(m + 1)]
        for u, o in [(u_, None) for u_ in us] + jamb_u:
            i = min(n_s - 1, max(0, int(round(u / STEP))))
            segs = [(gH, top[i] - gH)]
            cuts = list(blk[i])
            if o is None:
                cuts += [(o_[2] - (gH if o_[2] >= gH else 0), opz(o_, u) + gH) for o_ in ops if o_[0] - 30 <= u <= o_[1] + 30]
            else:
                segs = [(max(o[2], gH), opz(o, u))]
            for c0, c1 in sorted(cuts):
                nxt = []
                for x0, x1 in segs:
                    if c1 <= x0 or c0 >= x1:
                        nxt.append((x0, x1))
                    else:
                        if c0 > x0:
                            nxt.append((x0, c0))
                        if c1 < x1:
                            nxt.append((c1, x1))
                segs = nxt
            for z0, z1 in segs:
                if z1 - z0 < 5.0:
                    continue
                x = band(max(0.0, u - P_['sW'] / 2), min(L, u + P_['sW'] / 2), f0, f1, lambda uu, z0=z0, z1=z1: (z0, z1))
                if x:
                    studs.append(x)
        # 合板：上は top か、架構の部材の下まで。開口は抜く
        for k_, (p0, p1) in enumerate(plys):
            his = []
            for i in range(n_s):
                lows = [x0 for x0, x1 in blkP[k_][i] if x1 > 0]
                his.append(min([top[i]] + lows))
            cut = [band(o[0], o[1], p0 - 5, p1 + 5, lambda u, o=o: (o[2], opz(o, u))) for o in ops]
            cut = [c for c in cut if c]
            i = 0
            while i < n_s:
                j = i
                while j + 1 < n_s and abs(his[j + 1] - his[j]) < 150.0:
                    j += 1
                s0, s1 = max(0.0, U[i] - STEP / 2) if i > 0 else 0.0, min(L, U[j] + STEP / 2) if j < n_s - 1 else L
                x = band(s0, s1, p0, p1, lambda u, i=i, j=j: (0.0, his[min(j, max(i, int(round(u / STEP))))]))
                if x:
                    hit = [c for c in cut if rg.BoundingBox.Intersection(x.GetBoundingBox(True), c.GetBoundingBox(True)).IsValid]
                    r_ = rg.Brep.CreateBooleanDifference([x], hit, TOL) if hit else None
                    ply += list(r_) if r_ else [x]
                i = j + 1
        log.append('%s：長さ %.2f m、開口 %d' % (name, L / 1000.0, len(ops)))
    log.append('間柱と縦材 %d・下と上の材 %d・合板 %d' % (len(studs), len(plates), len(ply)))
    return dict(studs=studs, plates=plates, ply=ply, lines=lines), log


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


def _breps(v):
    out = []
    for x in (list(v) if v is not None else []):
        x = getattr(x, 'Value', x)
        if isinstance(x, rg.Brep):
            out.append(x)
    return out


globals().update(locals())
log = VERSION + '\n入力 roof が見えない'
if _RHINO and globals().get('roof') is not None:
    try:
        _P = {}
        for _n, _d in DEF.items():
            _v = globals().get(_n)
            _P[_n] = float(getattr(_v, 'Value', _v)) if _v is not None else _d
        _res, _log = run(_geo(roof, 'roof', rg.Brep), _breps(globals().get('obst')), _P)
        studs, plates, ply, lines = _res['studs'], _res['plates'], _res['ply'], _res['lines']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
