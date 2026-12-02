# -*- coding: utf-8 -*-
#! python 3
VERSION = 'yuka 2026-12-02 14:50'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「床」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm、z＝0 が FL。

1階の床（kettei.md、ユーザー 11-29：大引と床束）：
  ・大引 oW×oH：架構の線に直角（南北）に、架構のあいだを地中梁から地中梁へ渡す（ユーザー 12-01：直角に。前は架構の線に
    平行で、荷重が全部床束へ下りていた）。間隔は oP（910）以下。機械的な割りにせず、両端が確実に支えに載る所だけに置く
    （ユーザー 12-01）：全スパンで910の格子（東の柱の芯 s＝0 から）にそろえ、端の1〜2本だけで調整する（ユーザー 12-01：
    合板910×1820の継ぎ目が大引に載り、隣のスパンの大引と地中梁の上で突き合わせになる）。格子の所に置けなければ
    （柱の台・浅い角度）、いちばん近い置ける所へ（oShift 以内）。東と西の端は、格子の最後の大引から置ける端まで
    oEdge（300）を超えて残れば、置ける端に1本足す（隣とは oEdge 以上あくので隣り合わない）。
    長さ oMin（600）未満の大引は置かない（架構の線と斜めの壁のあいだの切れ端）
    支え＝地中梁（架構の線の上）か、外周の立ち上がりの内に足す大引受け（下）。柱の台に当たる所・壁に浅い角度で
    当たる所・立ち上がりにめり込む所（大引の幅の両側の線で見る）は置かない
  ・大引受け（コンクリート、ukeW×底板の上面〜大引の下）：外周の立ち上がりの内の面に沿って、大引の端が立ち上がりに
    当たる所だけに足す（ユーザー 12-01：必要分だけ壁沿いに、細切れにしない）。ukeGap 以内の端はまとめて一続きに
    （地中梁の上端は FL−仕上げ15−合板28−大引105＝−148、ユーザー 12-01：地中梁の上端を下げる、大引は105角）。柱の台の所では切る
  ・床束 tW 角：大引のスパンの真ん中に1本、底板の上面（zTop）から大引の下まで（長さ tMin 未満の大引には立てない）
  ・構造用合板 t24・仕上げ t15：立ち上がりの内の面の内、柱の台と内の壁の下の地中梁を除く。上面 FL
  ・力の道：床→合板→大引→地中梁（両端）と床束（真ん中）→底板
2階の床（ユーザー 11-29：会議室と休憩室、大人だけ）：
  ・小梁 jW×jH @jP：架構のあいだ（k8〜k12）を、対の梁の外の面から外の面へ南北に渡す。上端は床梁の上端 zF（3170）
  ・壁ぎわの縁の材 jW×jH：西の壁の内の面に沿って、梁の側面から梁の側面へ（小梁の端と合板の縁を受ける）
  ・構造用合板 t24（zF〜zF＋24、4周釘打ちで剛床、ユーザー 11-30）と仕上げ（〜2FL 3260）
  ・東の縁は東の柱の芯から sE2（1300）。階段の箱（k11〜12、s 1450〜5262）は抜く
  ・力の道：床→合板→小梁→床梁（対の梁の側面）→柱

入力  inner（Crv、kabe の inner）・lines（Crv、List、kiso の lines：外の面・内の面）・pads（Brep、List、kiso の pads）・
      wl（Crv、List、naiheki の lines）
      oW・oH・oP（大引、105・105・910）・tW・tMin（床束、60・1500）・zTop（底板の上面、−600）・zBeam（地中梁の上端、−120）
      jW・jH・jP（小梁、105・150・910）・zF（3170）・sE2（1300）・bOut（250）
出力  out（使わない）・ohbiki（大引）・tsuka（床束）・ply1・fin1（1階の合板・仕上げ）・joists（小梁と縁の材）・
      ply2・fin2（2階の合板・仕上げ）・log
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
DEF = dict(oW=105.0, oH=105.0, oP=910.0, oMin=600.0, oShift=400.0, oEdge=300.0, tW=60.0, tMin=1500.0, ukeW=120.0, ukeGap=2500.0, ukeExt=200.0, zTop=-600.0, zBeam=-148.0,
           jW=105.0, jH=150.0, jP=910.0, zF=3170.0, sE2=1300.0, bOut=250.0)
K_FLOOR = (8.0, 12.0)
T_PLY1, T_FIN1 = 28.0, 15.0     # 1階の合板 t28（ユーザー 12-01：着地や走ったときの安心感）
T_PLY2, FL2 = 24.0, 3260.0
STAIR = (11.0, 1450.0, 5262.0)      # 階段の箱：k11〜12 の、s 1450〜5262（西の壁の外の面）


def frame(k):
    th = TH_S - PITCH * (k - 1.0) / RW
    d = (math.cos(th), math.sin(th))
    return d, (-d[1], d[0])


def P(k, s, off=0.0, z=0.0):
    d, p = frame(k)
    return rg.Point3d(CX + (R_ECOL + s) * d[0] + off * p[0], CY + (R_ECOL + s) * d[1] + off * p[1], z)


def k_of(x, y):
    t = math.atan2(y - CY, x - CX)
    t += 2 * math.pi * round((TH_S - t) / (2 * math.pi))
    return 1.0 + (TH_S - t) * RW / PITCH


def slab(curves, z0, z1):
    br = rg.Brep.CreatePlanarBreps(curves, TOL)
    out = []
    for b in br or []:
        for f in b.Faces:
            f2 = f.DuplicateFace(False)
            f2.Translate(rg.Vector3d(0, 0, z0 - f2.GetBoundingBox(True).Min.Z))
            s = f2.Faces[0].CreateExtrusion(rg.LineCurve(rg.Point3d(0, 0, z0), rg.Point3d(0, 0, z1)), True)
            if s and s.IsSolid:
                if s.SolidOrientation == rg.BrepSolidOrientation.Inward:
                    s.Flip()
                out.append(s)
    return out


def bar(a, b, w, z0, z1):
    """平面の線 a→b に沿う幅 w の角材、z0〜z1"""
    t = rg.Vector3d(b - a)
    L = t.Length
    if L < 10.0:
        return None
    t.Unitize()
    n = rg.Vector3d(-t.Y, t.X, 0) * (w / 2.0)
    a0, b0 = rg.Point3d(a.X, a.Y, z0), rg.Point3d(b.X, b.Y, z0)
    c = rg.PolylineCurve([a0 - n, b0 - n, b0 + n, a0 + n, a0 - n])
    r = slab([c], z0, z1)
    return r[0] if r else None


def rect_around(a, b, w, ext=0.0):
    t = rg.Vector3d(b - a)
    t.Unitize()
    n = rg.Vector3d(-t.Y, t.X, 0) * (w / 2.0)
    e = t * ext
    a, b = rg.Point3d(a.X, a.Y, 0), rg.Point3d(b.X, b.Y, 0)
    return rg.PolylineCurve([a - e - n, b + e - n, b + e + n, a - e + n, a - e - n])


def clip_line(c, keep, cutters):
    """線 c を keep（閉じた線）の内に切り、cutters（閉じた線）の内を除く。残った線の列"""
    ts = []
    for cu in [keep] + cutters:
        xs = rg.Intersect.Intersection.CurveCurve(c, cu, TOL, TOL)
        ts += [x.ParameterA for x in xs] if xs else []
    pcs = c.Split(sorted(set(ts))) if ts else [c]
    out = []
    for pc in pcs or [c]:
        m = pc.PointAtNormalizedLength(0.5)
        if keep.Contains(m, rg.Plane.WorldXY, TOL) != rg.PointContainment.Inside:
            continue
        if any(cu.Contains(m, rg.Plane.WorldXY, TOL) == rg.PointContainment.Inside for cu in cutters):
            continue
        out.append(pc)
    return out


def run(inner, L2, pad_breps, wl, P_):
    log = []
    res = dict(ohbiki=[], tsuka=[], ply1=[], fin1=[], joists=[], ply2=[], fin2=[], uke=[])
    # ---- 1階
    # 柱の台は架構の向きに回っているので、外接の長方形ではなく実際の外形に近い線にする（下の面の輪郭）
    holes = []
    for b in pad_breps:
        low = min(b.Faces, key=lambda f: f.GetBoundingBox(True).Max.Z)
        holes.append(low.OuterLoop.To3dCurve())
        holes[-1].Translate(rg.Vector3d(0, 0, -holes[-1].PointAtStart.Z))
    wrect = [rect_around(c.PointAtStart, c.PointAtEnd, 400.0, 200.0) for c in wl]
    region = rg.Curve.CreateBooleanDifference(L2, holes + wrect, TOL)
    region = list(region) if region else [L2]
    res['ply1'] = slab(region, -(T_PLY1 + T_FIN1), -T_FIN1)
    res['fin1'] = slab(region, -T_FIN1, 0.0)
    zo1 = -(T_PLY1 + T_FIN1)
    zo0 = zo1 - P_['oH']
    ks = [x for x in range(8, 19)]
    n_o = n_t = 0
    hw = P_['oW'] / 2.0
    cutters = holes + wrect
    L2c = L2.DuplicateCurve()
    L2c.Translate(rg.Vector3d(0, 0, -L2c.PointAtStart.Z))

    def intervals(k_, s_, off):
        """架構 k と k+1 のあいだ、s の所の大引の線（幅の中心から off ずらした線）の、床の内で柱の台の外にある区間（0〜1）"""
        a, b = P(k_, s_, 0.0), P(k_ + 1, s_, 0.0)
        d = rg.Vector3d(b - a)
        n = rg.Vector3d(-d.Y, d.X, 0)
        n.Unitize()
        a, b = a + n * off, b + n * off
        ln = rg.LineCurve(a, b)
        L = a.DistanceTo(b)
        out = []
        for pc in clip_line(ln, L2c, cutters):
            t0 = pc.PointAtStart.DistanceTo(a) / L
            t1 = pc.PointAtEnd.DistanceTo(a) / L
            out.append((min(t0, t1), max(t0, t1)))
        return out, a, b

    def inter(A, B):
        out = []
        for a0, a1 in A:
            for b0, b1 in B:
                lo, hi = max(a0, b0), min(a1, b1)
                if hi - lo > 1e-6:
                    out.append((lo, hi))
        return out

    def end_kind(t, a, b, L):
        """端の支え：'beam'（架構の線の上＝地中梁）・'wall'（外周の立ち上がり、深い角度で当たる）・None（載らない）"""
        if t < 1e-4 or t > 1 - 1e-4:
            return 'beam'
        q = a + (b - a) * t
        ok, tt = L2c.ClosestPoint(q)
        if not ok or L2c.PointAt(tt).DistanceTo(q) > hw + 5.0:
            return None                         # 柱の台など、立ち上がりでない所で止まる
        tg = L2c.TangentAt(tt)
        d = rg.Vector3d(b - a)
        ang = rg.Vector3d.VectorAngle(tg, d)
        ang = min(ang, math.pi - ang)
        return 'wall' if ang > math.radians(25.0) else None

    def pieces_at(k_, s_):
        """s の所に置ける大引の区間：[(t0, t1, 端の支え0, 端の支え1)]。置けない区間があれば None"""
        c0, a, b = intervals(k_, s_, 0.0)
        if not c0:
            return []
        l_, _, _ = intervals(k_, s_, -hw)
        r_, _, _ = intervals(k_, s_, hw)
        both = inter(inter(c0, l_), r_)
        L = a.DistanceTo(b)
        out = []
        for c_ in c0:
            sub = [x for x in both if x[0] >= c_[0] - 1e-6 and x[1] <= c_[1] + 1e-6]
            if len(sub) != 1 or (c_[1] - c_[0]) * L < P_['oMin']:
                if (c_[1] - c_[0]) * L < P_['oMin']:
                    continue                    # 短い切れ端は置かない
                return None                     # 幅の中でめり込むか、途中で切れる
            t0, t1 = sub[0]
            e0, e1 = end_kind(t0, a, b, L), end_kind(t1, a, b, L)
            if e0 is None or e1 is None:
                return None
            out.append((t0, t1, e0, e1))
        return out

    wall_ends = []                              # 大引受けを足す所（L2 の上の点）
    for k_ in ks[:-1]:
        # この架構のあいだの床の s の範囲
        smin, smax = 1e9, -1e9
        for t_ in range(0, 201):
            q = L2c.PointAtNormalizedLength(t_ / 200.0)
            kq = k_of(q.X, q.Y)
            if k_ - 0.05 <= kq <= k_ + 1.05:
                th = TH_S - PITCH * (kq - 1.0) / RW
                sq = (q.X - CX) * math.cos(th) + (q.Y - CY) * math.sin(th) - R_ECOL
                smin, smax = min(smin, sq), max(smax, sq)
        if smin > smax:
            continue
        step = 20.0
        cand = []
        s_ = smin + hw
        while s_ <= smax - hw:
            pc = pieces_at(k_, s_)
            if pc:
                cand.append((s_, pc))
            s_ += step
        if not cand:
            continue
        # 910 の格子（s＝0 から）にそろえる。置けない格子の所は、いちばん近い置ける所へ（oShift 以内）
        lo_, hi_ = cand[0][0], cand[-1][0]
        chosen = []
        g_ = math.ceil((lo_ - P_['oShift']) / P_['oP']) * P_['oP']
        while g_ <= hi_ + P_['oShift']:
            pg = pieces_at(k_, g_) if lo_ - 1.0 <= g_ <= hi_ + 1.0 else None
            if pg:
                near = [(g_, pg)]               # 格子の所にそのまま置ける
            else:
                near = [c for c in cand if abs(c[0] - g_) <= P_['oShift']]
            if near:
                c_ = min(near, key=lambda c: abs(c[0] - g_))
                if not chosen or c_[0] - chosen[-1][0] >= P_['oEdge']:
                    chosen.append(c_)
                    if abs(c_[0] - g_) > 1.0:
                        log.append('大引：k%d〜%d の格子 s%.0f は置けず、s%.0f へ' % (k_, k_ + 1, g_, c_[0]))
            g_ += P_['oP']
        if not chosen:
            chosen = [cand[0]]
        # 端の調整：置ける端まで oEdge を超えて残れば、端に1本足す
        if chosen[0][0] - lo_ > P_['oEdge']:
            chosen.insert(0, cand[0])
        if hi_ - chosen[-1][0] > P_['oEdge']:
            chosen.append(cand[-1])
        gaps = [chosen[i + 1][0] - chosen[i][0] for i in range(len(chosen) - 1)]
        if gaps and max(gaps) > P_['oP'] + 1.0:
            log.append('大引：k%d〜%d で間隔が %.0f（910 を超える）' % (k_, k_ + 1, max(gaps)))
        for s_, pcs in chosen:
            a, b = P(k_, s_), P(k_ + 1, s_)
            for t0, t1, e0, e1 in pcs:
                pa, pb = a + (b - a) * t0, a + (b - a) * t1
                ob = bar(pa, pb, P_['oW'], zo0, zo1)
                if ob:
                    res['ohbiki'].append(ob)
                    n_o += 1
                for e_, pe in ((e0, pa), (e1, pb)):
                    if e_ == 'wall':
                        wall_ends.append(pe)
                L = pa.DistanceTo(pb)
                if L >= P_['tMin']:
                    q = pa + (pb - pa) * 0.5
                    u = (pb - pa) / L * (P_['tW'] / 2.0)
                    tb = bar(q - u, q + u, P_['tW'], P_['zTop'], zo0)
                    if tb:
                        res['tsuka'].append(tb)
                        n_t += 1
    # 大引受け：外周の立ち上がりの内の面に沿って、大引の端の所だけ。近い端はまとめる
    res['uke'] = []
    ts = []
    for pe in wall_ends:
        ok, tt = L2c.ClosestPoint(pe)
        ts.append(L2c.GetLength(rg.Interval(L2c.Domain.Min, tt)))
    ts.sort()
    Ltot = L2c.GetLength()
    groups = []
    for x in ts:
        if groups and x - groups[-1][1] <= P_['ukeGap']:
            groups[-1][1] = x
        else:
            groups.append([x, x])
    if len(groups) > 1 and groups[0][0] + Ltot - groups[-1][1] <= P_['ukeGap']:
        groups[0][0] = groups[-1][0] - Ltot          # 線の始まりをまたいでつながる
        groups.pop()
    n_u = 0
    for g0, g1 in groups:
        g0 -= P_['ukeExt']
        g1 += P_['ukeExt']
        sub = []
        for lo, hi in ([(g0 + Ltot, Ltot), (0.0, g1)] if g0 < 0 else [(g0, g1)]):
            ok0, t0 = L2c.LengthParameter(max(0.0, lo))
            ok1, t1 = L2c.LengthParameter(min(Ltot, hi))
            sc = L2c.Trim(t0, t1)
            if sc:
                sub.append(sc)
        jn = rg.Curve.JoinCurves(sub) if len(sub) > 1 else sub
        for sc in jn or []:
            offs = []
            for sg in (1.0, -1.0):
                o_ = sc.Offset(rg.Plane.WorldXY, sg * P_['ukeW'], TOL, rg.CurveOffsetCornerStyle.Sharp)
                if o_ and len(o_) == 1:
                    m_ = o_[0].PointAtNormalizedLength(0.5)
                    if L2c.Contains(m_, rg.Plane.WorldXY, TOL) == rg.PointContainment.Inside:
                        offs.append(o_[0])
            if not offs:
                log.append('大引受け：壁ぎわの線を内へずらせない')
                continue
            oc = offs[0]
            loop = rg.Curve.JoinCurves([sc, rg.LineCurve(sc.PointAtEnd, oc.PointAtEnd), oc,
                                        rg.LineCurve(oc.PointAtStart, sc.PointAtStart)], 1.0)
            if not loop or not loop[0].IsClosed:
                log.append('大引受け：輪が閉じない')
                continue
            sl = slab([loop[0]], P_['zTop'], zo0)
            res['uke'] += sl
            n_u += len(sl)
    log.append('大引受け %d（幅%.0f、上端 %.0f、壁ぎわの端 %d か所）' % (n_u, P_['ukeW'], zo0, len(wall_ends)))
    log.append('1階の床：大引 %d・床束 %d・合板と仕上げ %d枚（上面 FL、合板 t%.0f＋仕上げ t%.0f）' % (
        n_o, n_t, len(res['ply1']), T_PLY1, T_FIN1))
    # ---- 2階
    zF = P_['zF']
    inner0 = inner.DuplicateCurve()
    inner0.Translate(rg.Vector3d(0, 0, -inner0.PointAtStart.Z))
    if P_.get('colPlane', 1.0) > 0.5:
        # 東と西の壁を柱の面で組む（12-02）：2階の床は壁の下地の層の内の面まで（壁の内の面の線から100内）
        import io as _io, os as _os
        _here = globals().get('HERE') or '/Users/kida/Developer/atelier/kadai/kako/gh'
        _jk = {'__name__': '__jikumi__', 'HERE': _here}
        exec(compile(_io.open(_os.path.join(_here, 'jikumi.py'), encoding='utf-8').read(), 'jikumi.py', 'exec'), _jk)
        inner0 = _jk['frame_curve'](inner0, [float(x) for x in range(8, 19)], 0.0)
    k0, k1 = K_FLOOR
    regs = []
    for kk in range(int(k0), int(k1)):
        a_off, b_off = -P_['bOut'], P_['bOut']          # k の北の梁の外の面（−p）から、k+1 の南の梁の外の面（+p）
        s0 = P_['sE2']
        if abs(kk - STAIR[0]) < 1e-6:
            s0 = STAIR[2]
        pts = [P(kk, s0, a_off), P(kk, 30000, a_off), P(kk + 1, 30000, b_off), P(kk + 1, s0, b_off)]
        pts.append(pts[0])
        rect = rg.PolylineCurve(pts)
        r_ = rg.Curve.CreateBooleanIntersection(rect, inner0, TOL)
        regs += list(r_) if r_ else []
        # 小梁：東の縁から jP ごと、架構の線に平行な向き（南北）
        s = s0 + P_['jW'] / 2.0
        while True:
            a, b = P(kk, s, a_off), P(kk + 1, s, b_off)
            m = rg.Point3d((a.X + b.X) / 2, (a.Y + b.Y) / 2, 0)
            if inner0.Contains(m, rg.Plane.WorldXY, TOL) != rg.PointContainment.Inside or \
                    inner0.Contains(a, rg.Plane.WorldXY, TOL) != rg.PointContainment.Inside or \
                    inner0.Contains(b, rg.Plane.WorldXY, TOL) != rg.PointContainment.Inside:
                break
            j = bar(a, b, P_['jW'], zF - P_['jH'], zF)
            if j:
                res['joists'].append(j)
            s += P_['jP']
        # 壁ぎわの縁の材：西の壁の内の面に沿って、梁の外の面から外の面へ
        # 縁の材の道：inner のうち、この区間の長方形の内にある部分を、内へ jW/2 ずらした線
        io = inner0.Offset(rg.Plane.WorldXY, P_['jW'] / 2.0, TOL, rg.CurveOffsetCornerStyle.Sharp)
        if io:
            c_in = max(io, key=lambda c: rg.AreaMassProperties.Compute(c).Area if c.IsClosed else 0)
            if rg.AreaMassProperties.Compute(c_in).Area > rg.AreaMassProperties.Compute(inner0).Area:
                io = inner0.Offset(rg.Plane.WorldXY, -P_['jW'] / 2.0, TOL, rg.CurveOffsetCornerStyle.Sharp)
                c_in = max(io, key=lambda c: rg.AreaMassProperties.Compute(c).Area if c.IsClosed else 0)
            ts = [x.ParameterA for x in (rg.Intersect.Intersection.CurveCurve(c_in, rect, TOL, TOL) or [])]
            for pc in (c_in.Split(sorted(ts)) if ts else []):
                mm = pc.PointAtNormalizedLength(0.5)
                if rect.Contains(mm, rg.Plane.WorldXY, TOL) == rg.PointContainment.Inside and \
                        math.hypot(mm.X - CX, mm.Y - CY) > R_ECOL + 5000:
                    n_ = max(2, int(pc.GetLength() / 200) + 1)
                    secs = []
                    for q in range(n_):
                        t_ = pc.Domain.ParameterAt(q / (n_ - 1.0))
                        p_ = pc.PointAt(t_)
                        T = pc.TangentAt(t_)
                        nn = rg.Vector3d(-T.Y, T.X, 0) * (P_['jW'] / 2.0)
                        a3, b3 = rg.Point3d(p_.X, p_.Y, zF - P_['jH']) - nn, rg.Point3d(p_.X, p_.Y, zF - P_['jH']) + nn
                        secs.append(rg.PolylineCurve([a3, b3, b3 + rg.Vector3d(0, 0, P_['jH']), a3 + rg.Vector3d(0, 0, P_['jH']), a3]))
                    lf = rg.Brep.CreateFromLoft(secs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
                    if lf:
                        e = lf[0].CapPlanarHoles(TOL)
                        if e and e.IsSolid:
                            if e.SolidOrientation == rg.BrepSolidOrientation.Inward:
                                e.Flip()
                            res['joists'].append(e)
    res['ply2'] = slab(regs, zF, zF + T_PLY2)
    res['fin2'] = slab(regs, zF + T_PLY2, FL2)
    log.append('2階の床：小梁と縁の材 %d・合板 %d枚（k%g〜k%g、東の縁 s%.0f、階段の箱を抜く）' % (
        len(res['joists']), len(res['ply2']), k0, k1, P_['sE2']))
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


def _list(v, kind):
    out = []
    for x in (list(v) if v is not None else []):
        x = getattr(x, 'Value', x)
        if isinstance(x, kind):
            out.append(x)
    return out


globals().update(locals())
log = VERSION + '\n入力 inner・lines が見えない'
if _RHINO and globals().get('inner') is not None and globals().get('lines') is not None:
    try:
        _P = {}
        for _n, _d in DEF.items():
            _v = globals().get(_n)
            _P[_n] = float(getattr(_v, 'Value', _v)) if _v is not None else _d
        _ls = _list(globals().get('lines'), rg.Curve)
        _L2 = min(_ls, key=lambda c: rg.AreaMassProperties.Compute(c).Area)
        _res, _log = run(_geo(inner, 'inner', rg.Curve), _L2, _list(globals().get('pads'), rg.Brep),
                         _list(globals().get('wl'), rg.Curve), _P)
        ohbiki, tsuka, ply1, fin1, uke = _res['ohbiki'], _res['tsuka'], _res['ply1'], _res['fin1'], _res['uke']
        joists, ply2, fin2 = _res['joists'], _res['ply2'], _res['fin2']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
