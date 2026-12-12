# -*- coding: utf-8 -*-
#! python 3
VERSION = 'yamatobari 2026-12-06 14:20'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
外壁の大和張り（杉）を、本当の板の立体で作る（12-06）。

前は大和張りが kabeji の一つの層（208〜238）だけで、立面図では板の線と裏の板のグレーを紙の上で作っていた。
軒の下で板の上端がそろわない、梁の脇にグレーの三角が残る、梁が外壁を抜ける所の線が無い、が起きた（ユーザー 12-06）。
ここで板を立体にして、立面図は Rhino の隠れ線から描く。

層（kettei.md の壁の層、ユーザー 11-29）：大和張り＝下の板15（208〜223）＋上の板15（223〜238）、壁の内の面から外へ。
上板 135、割り 240（裏の板の見え 105）。裏の板も 135 で、上板と両側 15 ずつ重なる（上板のあいだの真ん中に）。
南の妻から北の妻まで一続き（ユーザー 11-30）：東の壁（本館とのすき間に面する）を除く外周を、南東の角から北東の角まで
240 の割りで貼る。角では妻が勝ち、東の壁の下地と合板の外の面（eD＋tPly＝112）まで、まっすぐ延ばす（kettei 11-30）。
下端は FL−250（kabeji の CLAD_BOT）。上端は屋根の面（梁の上端の面、kabeji の大和張りと同じ）。
開口（kabeji の OPEN_DEF の四角）で切る。架構の部材（梁の延長など）と天井の合板・縁の材（入力 obst）が板を通る所は抜く
（梁が外壁を抜ける所の穴）。

入力  inner（Crv、kabe の inner）・roof（Brep、yane の roof）・obst（Brep の並び：kakou の plates・floors・girders・cols と
      tenjo の ply・edge、kabeji と同じ）・openings（開口の表、無ければ kabeji の OPEN_DEF）
出力  ue（上板）・ura（裏の板）・log
"""
import io
import math
import os
import Rhino.Geometry as rg

KB = {'__name__': '__kabeji__'}
exec(compile(io.open(os.path.join(globals().get('HERE', '.'), 'kabeji.py'), encoding='utf-8').read(), 'kabeji.py', 'exec'), KB)
Wall, band_solid, roof_z, theta = KB['Wall'], KB['band_solid'], KB['roof_z'], KB['theta']
CX, CY, RW, R_ECOL, TOL = KB['CX'], KB['CY'], KB['RW'], KB['R_ECOL'], KB['TOL']
CLAD_BOT = KB['CLAD_BOT']
O_URA, O_UE = (208.0, 223.0), (223.0, 238.0)
BOARD, PITCH = 135.0, 240.0
EXT = 112.0                         # 角で妻の板を延ばす長さ（東の壁の下地と合板の外の面まで、kabeji の xe）
STEP = 50.0


def run(inner, roof, obst, opens_txt):
    log = []
    th13 = theta(13.0)
    W = Wall(inner, seam=rg.Point3d(CX + (RW + 1050) * math.cos(th13), CY + (RW + 1050) * math.sin(th13), 0))

    def in_east(s):
        p = W.at(s % W.L, 0.0)
        return math.hypot(p.X - CX, p.Y - CY) < RW + 1100.0

    # 貼る区間：継ぎ目（東の壁）から一周して、東でない所の一続き
    n_s = int(W.L // STEP)
    ok = [not in_east(i * STEP) for i in range(n_s)]
    if ok[0] or ok[-1] or sum(1 for i in range(1, n_s) if ok[i] != ok[i - 1]) != 2:
        raise ValueError('東の壁を除く外周が一続きにならない')
    i0 = ok.index(True)
    i1 = n_s - 1 - ok[::-1].index(True)

    def edge(a, b):                                  # in_east が変わる所（二分）
        for _ in range(40):
            m = (a + b) / 2.0
            if in_east(m) == in_east(a):
                a = m
            else:
                b = m
        return (a + b) / 2.0
    sA, sB = edge((i0 - 1) * STEP, i0 * STEP), edge(i1 * STEP, (i1 + 1) * STEP)
    for c_, win in W.corners:                        # 角（妻が勝つ）にそろえる
        if abs(c_ - sA) < 200.0:
            sA = c_
        if abs(c_ - sB) < 200.0:
            sB = c_
    log.append('貼る区間 %.1f〜%.1f m（%.1f m）' % (sA / 1000, sB / 1000, (sB - sA) / 1000))

    # 開口
    def s_on_radial(k_, side):
        th = theta(k_)
        ln = rg.LineCurve(rg.Point3d(CX + (RW - 5000) * math.cos(th), CY + (RW - 5000) * math.sin(th), 0),
                          rg.Point3d(CX + (RW + 60000) * math.cos(th), CY + (RW + 60000) * math.sin(th), 0))
        xs = rg.Intersect.Intersection.CurveCurve(W.c, ln, TOL, TOL)
        if not xs or xs.Count == 0:
            return None
        pick = (max if side == 'W' else min)(list(xs), key=lambda x: math.hypot(x.PointA.X - CX, x.PointA.Y - CY))
        return W.s_of(pick.ParameterA)

    def s_on_face(k_, s_):
        th = theta(k_)
        p = rg.Point3d(CX + (R_ECOL + s_) * math.cos(th), CY + (R_ECOL + s_) * math.sin(th), 0)
        ok_, t_ = W.c.ClosestPoint(p)
        if not ok_ or W.c.PointAt(t_).DistanceTo(p) > 400.0:
            return None
        return W.s_of(t_)

    kS, kN = 8, 18
    cut_o = []                                       # (sa, sb, z0, z1, 立体)
    for l in str(opens_txt).strip().splitlines():
        c = l.split()
        if len(c) < 5 or c[0] not in ('W', 'E', 'N', 'S'):
            continue
        a, b, z0, z1 = (float(x) for x in c[1:5])
        if c[0] in ('W', 'E'):
            sa, sb = s_on_radial(a, c[0]), s_on_radial(b, c[0])
        else:
            sa, sb = s_on_face(kN if c[0] == 'N' else kS, a), s_on_face(kN if c[0] == 'N' else kS, b)
        if sa is None or sb is None:
            continue
        sa, sb = min(sa, sb), max(sa, sb)
        if sb - sa > W.L / 2 or sb < sA or sa > sB:
            continue
        x = band_solid(W, sa, sb, O_URA[0] - 5.0, O_UE[1] + 5.0, lambda s, z0=z0, z1=z1: (z0, z1))
        if x is not None:
            cut_o.append((sa, sb, z0, z1, x))
    log.append('開口 %d' % len(cut_o))

    mp_ = rg.MeshingParameters.FastRenderMesh

    def _mesh(b):
        m = rg.Mesh()
        for x in rg.Mesh.CreateFromBrep(b, mp_) or []:
            m.Append(x)
        return m
    obB = [(b, b.GetBoundingBox(True)) for b in obst]
    obM = {}

    def overlap(p_, c_):
        """本当に重なるか（kabeji の _overlap と同じ）。箱が重なるだけで抜くと、屋根の面で板の上端と梁の上面が
        触れる所で、Rhino の差が空を返し、板が消えた（12-06：南と北の妻の板が軒の下で丸ごと無かった）"""
        if id(c_) not in obM:
            obM[id(c_)] = _mesh(c_)
        cm, pm = obM[id(c_)], _mesh(p_)
        if any(cm.IsPointInside(q, 0.5, True) for q in pm.Vertices.ToPoint3dArray()) or \
                any(pm.IsPointInside(q, 0.5, True) for q in cm.Vertices.ToPoint3dArray()):
            return True
        x = rg.Intersect.Intersection.MeshMeshFast(pm, cm)
        return bool(x) and len(x) > 0
    zcache = {}

    def top(s, oc):
        k_ = (round(s, 1), oc)
        if k_ not in zcache:
            q = W.at(min(max(s, sA + 0.5), sB - 0.5), oc)
            zcache[k_] = roof_z(roof, q.X, q.Y)
        return zcache[k_]

    n_fail, n_none, where = [0], [0], []

    def board(s0, s1, o):
        """s0〜s1（sA〜sB の外は角からまっすぐ延ばす）の板。開口と obst を抜いた立体の並び"""
        e0, e1 = max(0.0, sA - s0), max(0.0, s1 - sB)
        a_, b_ = max(s0, sA), min(s1, sB)
        if b_ - a_ < 1.0:
            return []
        oc = (o[0] + o[1]) / 2.0
        if top(a_, oc) is None or top(b_, oc) is None:
            n_none[0] += 1
            return []
        x = band_solid(W, a_, b_, o[0], o[1], lambda s: (CLAD_BOT, top(s, oc)), e0, e1)
        if x is None:
            n_fail[0] += 1
            where.append('板 %.2f m' % (s0 / 1000))
            return []
        pieces = [x]
        bb = x.GetBoundingBox(True)
        hit = [c[4] for c in cut_o if c[0] < s1 + 1 and c[1] > s0 - 1]
        hit += [b for b, ob in obB if rg.BoundingBox.Intersection(bb, ob).IsValid]
        for c_ in hit:
            nxt = []
            for p_ in pieces:
                if not rg.BoundingBox.Intersection(p_.GetBoundingBox(True), c_.GetBoundingBox(True)).IsValid:
                    nxt.append(p_)
                    continue
                if not overlap(p_, c_):
                    nxt.append(p_)
                    continue
                v0 = p_.GetVolume()
                d_ = rg.Brep.CreateBooleanDifference([p_], [c_], TOL)
                if d_ is None or len(d_) == 0:
                    if d_ is not None:
                        n_fail[0] += 1
                        where.append('抜くと空 %.2f m' % (s0 / 1000))
                    nxt.append(p_)                   # 触れているだけ（重ならない）か、抜けない
                    continue
                d_ = [q for q in d_ if q.IsValid and q.IsSolid and abs(q.GetVolume()) > 1000.0]   # 抜いた残りのごく小さなかけら（1 cm³ 未満）は捨てる
                if sum(abs(q.GetVolume()) for q in d_) > v0 * 1.001:
                    n_fail[0] += 1
                    where.append('抜き %.2f m' % (s0 / 1000))
                    nxt.append(p_)
                    continue
                nxt += d_
            pieces = nxt
        return pieces

    ue, ura = [], []
    g0 = sA - EXT                                    # 割りの始まり（南東の角の外の端）
    i = 0
    while g0 + i * PITCH < sB + EXT:
        a = g0 + i * PITCH
        ue += board(a, min(a + BOARD, sB + EXT), O_UE)
        b0 = a + BOARD - 15.0                        # 裏の板：上板のあいだの真ん中に 135、両側 15 重なる
        if b0 < sB + EXT:
            ura += board(max(b0, g0), min(b0 + BOARD, sB + EXT), O_URA)
        i += 1
    log.append('上板 %d・裏の板 %d（作れなかった %d、屋根の面の無い所 %d）' % (len(ue), len(ura), n_fail[0], n_none[0]))
    if where:
        log.append('作れなかった所：' + '・'.join(where))
    return ue, ura, log


log = VERSION + '\n入力 inner・roof・obst が見えない'
ue, ura = [], []
if all(globals().get(n_) is not None for n_ in ('inner', 'roof', 'obst')):
    try:
        _op = globals().get('openings')
        _op = str(_op) if _op is not None else KB['OPEN_DEF']
        _ob = []
        for x in list(obst):
            x = getattr(x, 'Value', x)
            if isinstance(x, rg.Extrusion):
                x = x.ToBrep()
            if isinstance(x, rg.Brep):
                _ob.append(x)
        ue, ura, _log = run(getattr(inner, 'Value', inner), getattr(roof, 'Value', roof), _ob, _op)
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
