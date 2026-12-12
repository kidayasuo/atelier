# -*- coding: utf-8 -*-
#! python 3
VERSION = 'jikumi 2026-12-04 10:50'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
外壁の軸組（12-01から。kettei.md「次に直すこと」11-30、ユーザー：胴縁と間柱を全部消して組み直す。全部を間柱にそろえる）。
単位は mm、z＝0 が FL。run.py から走らせる（Grasshopper は使わない、ユーザー 12-01）。

作るもの（順に足していく）：
  1. 土台（dodai）：立ち上がりの上を一周。壁の内の面から外へ 0〜eD、高さ 0〜dH。扉など床からの開口（下端 z＝0）で切る。
     立ち上がりには、壁の線に沿って @455 で並べた埋め込みインサートで留める（模型・モデルには表さない）。
     南北の妻と東の壁の出会う角（北東・南東）は妻が勝つ（ユーザー 11-30）。
  2. 胴差（dosa）：上端 dsTop（3170）、断面 eD×dsH（100×240、ユーザー 12-01）。東と西の壁（北西の斜めの壁・曲がり・
     南西と北西の角を含む）。南北の妻のまっすぐな壁には作らない（2階の床梁と耐風梁の外の梁がこの役）。
     開口（東の大きな開口など）の所で切る。架構の部材（2階の床梁の頭が壁の層へ58出る所、角の柱の角）とは、切らずに
     部材の形を欠き込む（12-01）。北西の大戸は胴差の下に入るよう高さ2.93（ユーザー 12-01）
  3. 2本目の胴差（dosa2）：上端 ds2Top（4700、ユーザー 12-01：k8の西の柱の所の屋根の梁の頭（下端4708）を欠き込まないよう4750から下げた）、断面は胴差と同じ（ユーザー 12-01）。南・東・北の三面：南北の妻の
     まっすぐな壁（西の柱の西の面から東の角まで）と東の壁。東では高窓の帯の窓台を兼ねる。西の壁は軒が低く回らない。
     南の2階の窓の上端は 4460、東の高窓の帯の下端は 4700（胴差の下と上、ユーザー 12-01）
  4. 東の高窓の帯のまぐさ（obi）：5950〜5950＋dsH、断面は胴差と同じ。東の壁で、壁の層の中を柱の外に通す（ユーザー 12-01：
     東の壁の横の材は全部、壁の層で柱の外を通し、柱の面にボルトで留める。11-30 の「柱のあいだに鋼板挿入」は東の帯ではやめる）
  5. 東の軒桁（noki）：100×150、上端は屋根の面。東の壁の層の中を途切れずに通し、四角にした東の柱の頭の面にボルトで留める
     （ユーザー 12-01）。西の軒桁は壁ぎわの縁の材（屋根の部品 tenjo）が兼ねる
  6. 開口のまぐさ（head）と窓台（sill）：開口の上と下に、上下の材がすでに接していなければ足す。開口の両脇の縦材（60）に
     載るよう、開口の幅＋両側60。高さは開口の幅 1200 以下で105、それより広ければ240（胴差と同じ）。上（下）の材まで
     300 以内なら、その隙間を埋める高さに（かい木を兼ねる）。決まり：南の妻の窓台は240、1階の窓のまぐさは60（ユーザー 12-01）。
     開口の下端が下の材から 60 以内なら窓台は作らない（床に座った子ども用の低い窓は土台の上）。
     西の低い窓の帯（椅子の窓のあるスパンと北の妻の東のスパン）は、椅子の窓の上 z750 に柱から柱の横材（240）を通す（ユーザー 11-29・11-30）
  7. 柱の面の受け材（ukezai）：柱の外の面の幅 300 に、上下の横の材のあいだを埋める（合板の縦の端と継ぎ目を受ける）
  8. 間柱（studs、sW×eD＝60×100）：柱と柱のあいだに、受け材の縁から @455 の格子。最後の残りが 150 未満なら、最後の
     間柱を残りの真ん中へ寄せる。開口の両脇には縦材（60）。どの縦の材も、下と上がどちらも横の材（土台・胴差・窓台・
     まぐさ・軒桁・縁の材・梁）に接する区間だけを作る（両端が支えに載らない区間は作らず log に出す）

壁の線・開口の表・角の納め・部材の通る所の見方は、前の部品 kabeji.py の道具を使う（同じフォルダから読む）。

入力  inner（kabe の inner）・roof（yane の roof）・obst（kakou の plates・floors・girders・cols と tenjo の ply・edge）・
      table（kakou の table）・k・openings（無ければ kabeji の OPEN_DEF）
出力  dodai（土台）・log
"""
import io
import math
import os

HERE_DEF = '/Users/kida/Developer/atelier/kadai/kako/gh'
DEF = dict(eD=100.0, dH=105.0, dsTop=3170.0, dsH=240.0, dsMin=600.0, ds2Top=4700.0, obiTop=5950.0, nkH=150.0,
           sW=60.0, sP=455.0, colW=300.0, ukeW=240.0, colPlane=1.0, dsHs=105.0)   # colPlane：東と西の壁を柱の面で組む（1、ユーザー 12-02）     # 土台の奥行き（壁の下地の層）・高さ（一般的な土台の105、ユーザー 12-01）

try:
    import Rhino.Geometry as rg
    _RHINO = True
except Exception:
    _RHINO = False


def _kabeji():
    """kabeji.py の道具（Wall・band_solid・blocked_at など）を読み込む。入力を渡さないので kabeji 自身は走らない"""
    here = globals().get('HERE') or HERE_DEF
    g = {'__name__': '__kabeji__'}
    exec(compile(io.open(os.path.join(here, 'kabeji.py'), encoding='utf-8').read(), 'kabeji.py', 'exec'), g)
    return g


def _col_plane(KB, W, ks, eD, wface=False, colgeo=None):
    """東と西の壁を柱の面で組む（12-02、ユーザー：胴差を柱とツラにし、合板は柱の外の面に張る）。
    壁の線（壁の内の面＝柱の外の面）から、層を eD だけ内へずらす。南北の妻（架構の面に沿うまっすぐな壁）はずらさない
    （妻は対の梁の外の梁が柱の面から外へ出る。層は柱の外のまま）。妻と西の壁をつなぐ角の丸み（R2000）では、ずらしを
    0→eD へ少しずつ変える"""
    kof = KB['k_of']
    kS, kN = ks[0], ks[-1]
    segs = []
    for a, b, kind in W.segs:
        pa, pb = W.c.PointAt(W.t(a + 1.0)), W.c.PointAt(W.t(b - 1.0))
        ka, kb = kof(pa.X, pa.Y), kof(pb.X, pb.Y)
        gable = abs(ka - kb) < 0.1 and (abs(ka - kS) < 0.2 or abs(ka - kN) < 0.2)
        segs.append([a, b, gable, ka, kb])
    off = []
    n_ = len(segs)
    for i_, (a, b, gable, ka, kb) in enumerate(segs):
        if gable:
            off.append((a, b, 0.0, 0.0))
            continue
        pv, nx = segs[(i_ - 1) % n_], segs[(i_ + 1) % n_]
        sg = W.c.PointAt(W.t((a + b) / 2.0))
        o0 = o1 = -eD
        if b - a < 4000.0 and pv[2] and not nx[2]:
            o0 = 0.0                          # 妻から始まる角の丸み
        if b - a < 4000.0 and nx[2] and not pv[2]:
            o1 = 0.0                          # 妻で終わる角の丸み
        # 東の壁（大きな円弧）と妻の角は直角で、妻が勝つ：東はずっと −eD
        off.append((a, b, o0, o1))

    def f(s):
        s = s % W.L
        for a, b, o0, o1 in off:
            if a - 1e-6 <= s <= b + 1e-6:
                return o0 + (o1 - o0) * (s - a) / max(1.0, b - a)
        return -eD

    # 柱の外の面に沿わせる（12-02、ユーザー：胴差の両端が柱の面とツラになるように。西は柱が壁に4〜8°斜めなので、
    # 柱と柱のあいだは壁の線でなく、二本の柱の外の面の角を結ぶ弦に、柱の所は柱の外の面に沿う）
    th_, CX, CY = KB['theta'], KB['CX'], KB['CY']
    knots = []                                   # (s, 点, 柱の所か)
    colsP = []
    wcl_ = []                                    # 西の柱だけ
    for k_ in ks:
        th = th_(k_)
        d_ = (math.cos(th), math.sin(th))
        ln = rg.LineCurve(rg.Point3d(CX, CY, 0), rg.Point3d(CX + 400000 * d_[0], CY + 400000 * d_[1], 0))
        xs = rg.Intersect.Intersection.CurveCurve(W.c, ln, KB['TOL'], KB['TOL'])
        if not xs or xs.Count == 0:
            continue
        pts_ = sorted(list(xs), key=lambda x: math.hypot(x.PointA.X - CX, x.PointA.Y - CY))
        for side, x in (('E', pts_[0]), ('W', pts_[-1])):
            if side == 'W' and k_ in (kS, kN):
                continue
            pc = rg.Point3d(x.PointA.X, x.PointA.Y, 0)
            u = rg.Vector3d(-d_[1], d_[0], 0)
            if side == 'W' and wface:
                # 西の柱の外の面は、柱の両側の面の線が壁の線に当たる手前の方にそろえてある（kakou の sW）。
                # 架構の線が壁の線に当たる所では、壁が斜めの分だけ柱の面より外になり、横の材が柱の面から
                # 10〜30 出ていた（12-02、ユーザー：ちょっと段差？）
                rr_ = [math.hypot(pc.X - CX, pc.Y - CY)]
                for o_ in (-150.0, 150.0):
                    q0 = rg.Point3d(CX + u.X * o_, CY + u.Y * o_, 0)
                    ln_o = rg.LineCurve(q0, q0 + rg.Vector3d(400000 * d_[0], 400000 * d_[1], 0))
                    xo = rg.Intersect.Intersection.CurveCurve(W.c, ln_o, KB['TOL'], KB['TOL'])
                    if xo and xo.Count:
                        po = max(list(xo), key=lambda x: (x.PointA - q0).Length).PointA
                        rr_.append((po - q0) * rg.Vector3d(d_[0], d_[1], 0))
                rmin = min(rr_)
                pc = rg.Point3d(CX + rmin * d_[0], CY + rmin * d_[1], 0)
            ca, cb = pc + u * 150.0, pc - u * 150.0
            if side == 'W' and wface and colgeo:
                # 本当の柱の形から外の面の角を取る（12-03：架構の線の向きの差で、角が約30ずれていた）
                dv_ = rg.Vector3d(d_[0], d_[1], 0)
                vs_ = []
                for b_, bb_ in colgeo:
                    if bb_.Max.Z - bb_.Min.Z < 800.0 or bb_.Min.Z > 500.0:
                        continue
                    cc_ = bb_.Center
                    if math.hypot(cc_.X - pc.X, cc_.Y - pc.Y) > 700.0:
                        continue
                    vs_ += [v_.Location for v_ in b_.Vertices if v_.Location.Z < 2000.0]
                if vs_:
                    C0 = rg.Point3d(CX, CY, 0)
                    r_out = max((rg.Point3d(q_.X, q_.Y, 0) - C0) * dv_ for q_ in vs_)
                    us_ = [(rg.Point3d(q_.X, q_.Y, 0) - C0) * u for q_ in vs_]
                    ca = C0 + dv_ * r_out + u * max(us_)
                    cb = C0 + dv_ * r_out + u * min(us_)
            sa, sb = W.s_of(W.c.ClosestPoint(ca)[1]), W.s_of(W.c.ClosestPoint(cb)[1])
            if abs(sa - sb) > 1000.0:
                continue                         # 継ぎ目をまたぐ柱は使わない
            if sa > sb:
                sa, sb, ca, cb = sb, sa, cb, ca
            if side == 'W' and wface:
                # 西（12-03、ユーザー）：材の外の面は、柱の外の角を通る線（壁の線。軒桁＝壁ぎわの縁の材もこの線）にツラ。
                # 柱は壁の線の内にあり、いちばん外の角で壁の線に接する（kakou の柱の外の面の決め方）。層は壁の線のまま
                wcl_.append((sa, sb, ca, cb))
                continue
            colsP.append((sa, sb, ca, cb))
    colsP.sort()
    segs2 = []                                   # (s0, s1, p0, p1)
    segs3 = []                                   # 曲がり：(s0, s1, 端のずれ0, 端のずれ1)
    segs4 = []                                   # 曲がり：(s0, s1, 曲線)
    curv_ = []
    # 壁の線のまっすぐな区間（線分）：(s0, s1)
    lines_ = []
    _sg = W.c.DuplicateSegments() if hasattr(W.c, 'DuplicateSegments') else None
    if _sg:
        s_acc = 0.0
        for sg in _sg:
            L_sg = sg.GetLength()
            if sg.IsLinear(1.0):
                q0_ = sg.PointAtStart
                s0_ = W.s_of(W.c.ClosestPoint(q0_)[1])
                lines_.append((s0_, s0_ + L_sg))
            s_acc += L_sg

    def _in_line(a_, b_):
        return any(l0 - 1.0 <= a_ and b_ <= l1 + 1.0 for l0, l1 in lines_)

    def _line_of(s_):
        for l0, l1 in lines_:
            if l0 - 1.0 <= s_ <= l1 + 1.0:
                return (l0, l1)
        return None

    wset_ = set((round(c_[0], 3), round(c_[1], 3)) for c_ in wcl_) if wface else set()
    for i_, (sa, sb, ca, cb) in enumerate(colsP):
        segs2.append((sa, sb, ca, cb))           # 柱の外の面
        if i_ + 1 < len(colsP):
            sa2, sb2, ca2, cb2 = colsP[i_ + 1]
            if (round(sa, 3), round(sb, 3)) in wset_ and (round(sa2, 3), round(sb2, 3)) in wset_:
                continue                         # 西の柱どうしは下でまとめて
            if sa2 - sb < 6000.0 and f((sb + sa2) / 2.0) < -1.0:
                dev = 0.0
                for j_ in range(1, 10):
                    q_ = W.c.PointAt(W.t(sb + (sa2 - sb) * j_ / 10.0))
                    q_ = rg.Point3d(q_.X, q_.Y, 0)
                    dev = max(dev, rg.Line(cb, ca2).DistanceTo(q_, True))
                if dev < 40.0:                   # まっすぐな壁のあいだだけ弦に（曲がり・角は壁の線のまま）
                    segs2.append((sb, sa2, cb, ca2))

    if False:
        # 西の柱のあいだ（12-03、ユーザー、やめた：壁の線のままにする）：壁の線がまっすぐなら、柱の外の面の角と角を結ぶまっすぐな材。曲がりなら、
        # 壁の線を忘れて、柱の外の面にツラになる曲線（端の向きは、隣がまっすぐならその向き、でなければ柱の外の面の向き）。
        # 継ぎ目をまたぐあいだも同じに扱う
        wl = sorted(wcl_)
        n_w = len(wl)

        def _wpt(s_):
            q_ = W.c.PointAt(W.t(s_ % W.L))
            return rg.Point3d(q_.X, q_.Y, 0)

        def _gap(i_):
            sa, sb, ca, cb = wl[i_]
            sa2, sb2, ca2, cb2 = wl[(i_ + 1) % n_w]
            s1_ = sa2 + (W.L if i_ + 1 >= n_w else 0.0)
            if not (0.0 < s1_ - sb < 6000.0) or f(((sb + s1_) / 2.0) % W.L) > -1.0:
                return None
            ln_w = rg.Line(_wpt(sb), _wpt(s1_))
            dev_w = max(ln_w.DistanceTo(_wpt(sb + (s1_ - sb) * j_ / 12.0), True) for j_ in range(1, 12))
            return (sb, s1_, cb, ca2, dev_w < 10.0)

        gaps_ = [_gap(i_) for i_ in range(n_w)]

        def _dir(p0_, p1_):
            v_ = rg.Vector3d(p1_ - p0_)
            v_.Unitize()
            return v_

        for i_ in range(n_w):
            g_ = gaps_[i_]
            sa, sb, ca, cb = wl[i_]
            if g_ is None:
                # 西の端の柱：その先の壁がまっすぐなら、柱の角から線分の終わりまで弦に（k17の北、k9の南）
                ln_ = _line_of(sb + 10.0)
                if ln_ and ln_[1] - sb > 50.0:
                    segs2.append((sb, ln_[1], cb, _wpt(ln_[1])))
                continue
            s0_, s1_, p0_, p1_, st_ = g_
            if st_:
                segs2.append((s0_, s1_, p0_, p1_))
                continue
            gp_, gn_ = gaps_[(i_ - 1) % n_w], gaps_[(i_ + 1) % n_w]
            T0 = _dir(gp_[2], gp_[3]) if (gp_ and gp_[4]) else _dir(ca, cb)
            sa2, sb2, ca2, cb2 = wl[(i_ + 1) % n_w]
            T1 = _dir(gn_[2], gn_[3]) if (gn_ and gn_[4]) else _dir(ca2, cb2)
            L_ = p0_.DistanceTo(p1_)
            crv = rg.NurbsCurve.Create(False, 3, [p0_, p0_ + T0 * (L_ / 3.0), p1_ - T1 * (L_ / 3.0), p1_])
            segs4.append((s0_, s1_, crv))
        for i_ in range(n_w):
            if gaps_[(i_ - 1) % n_w] is None:
                sa, sb, ca, cb = wl[i_]
                ln_ = _line_of(sa - 10.0)
                if ln_ and sa - ln_[0] > 50.0:
                    segs2.append((ln_[0], sa, _wpt(ln_[0]), ca))

    def frame2(s):
        s = s % W.L
        for s0, s1, crv in segs4:
            sw = s if s0 - 1e-6 <= s <= s1 + 1e-6 else s + W.L
            if s0 - 1e-6 <= sw <= s1 + 1e-6 and s1 - s0 > 1.0:
                ok_, t_ = crv.NormalizedLengthParameter((sw - s0) / (s1 - s0))
                p = crv.PointAt(t_)
                T = crv.TangentAt(t_)
                _, T0, n0 = KB['Wall'].frame(W, s)
                n = rg.Vector3d(T.Y, -T.X, 0)
                if n * n0 < 0:
                    n = -n
                if T * T0 < 0:
                    T = -T
                return rg.Point3d(p.X, p.Y, 0), T, n
        for s0, s1, p0, p1 in segs2:
            sw = s if s0 - 1e-6 <= s <= s1 + 1e-6 else s + W.L
            if s0 - 1e-6 <= sw <= s1 + 1e-6 and s1 - s0 > 1.0:
                t_ = (sw - s0) / (s1 - s0)
                p = p0 + (p1 - p0) * t_
                T = rg.Vector3d(p1 - p0)
                T.Unitize()
                _, T0, n0 = KB['Wall'].frame(W, s)
                n = rg.Vector3d(T.Y, -T.X, 0)
                if n * n0 < 0:
                    n = -n
                if T * T0 < 0:
                    T = -T
                return p, T, n
        for s0, s1, d0, d1 in segs3:
            if s0 - 1e-6 <= s <= s1 + 1e-6 and s1 - s0 > 1.0:
                t_ = (s - s0) / (s1 - s0)
                p, T, n = KB['Wall'].frame(W, s)
                return p + n * (d0 + (d1 - d0) * t_), T, n
        return None

    class _WC(KB['Wall']):
        def __init__(self, base):
            self.__dict__.update(base.__dict__)

        def frame(self, s):
            r_ = frame2(s) if f(s) < -1.0 else None
            p, T, n = r_ if r_ else KB['Wall'].frame(self, s)
            return p + n * f(s), T, n
    w2 = _WC(W)
    w2.off = f
    w2.wcols = sorted(wcl_) if (wface and colgeo) else []   # 西の柱の外の面の角 (sa, sb, ca, cb)（端の小口を切る面に使う）
    return w2


def frame_curve(inner, ks, d, eD=100.0, step=50.0):
    """柱の面で組んだ壁の下地の層の、壁の内の面の線から d の所の閉じた線（d＝0 が層の内の面、eD が外の面）。
    基礎（kiso）と2階の床（yuka）が使う（12-02）。
    西は壁の材と同じく壁の線のまま（wface、12-04、ユーザー：基礎の西の外の線が柱の所で折れていた。12-03の案Bに合わせる）"""
    KB = _kabeji()
    W = _col_plane(KB, KB['Wall'](inner), sorted(ks), eD, wface=True)
    n_ = max(8, int(W.L // step))
    pts = [W.at(W.L * i / n_, d) for i in range(n_)]
    pts = [rg.Point3d(q.X, q.Y, 0.0) for q in pts]
    pts.append(pts[0])
    return rg.PolylineCurve(pts)


def place_openings(KB, W, ks, txt, log):
    """開口の表を壁の上の (s0, s1, z0, z1, 名前) に。継ぎ目をまたぐものは wraps に。kabeji.run の中と同じ置き方"""
    theta, rg_ = KB['theta'], rg
    CX, CY, RW, R_ECOL, TOL = KB['CX'], KB['CY'], KB['RW'], KB['R_ECOL'], KB['TOL']
    kS, kN = ks[0], ks[-1]

    def s_on_radial(k_, side):
        th = theta(k_)
        ln = rg_.LineCurve(rg_.Point3d(CX + (RW - 5000) * math.cos(th), CY + (RW - 5000) * math.sin(th), 0),
                           rg_.Point3d(CX + (RW + 60000) * math.cos(th), CY + (RW + 60000) * math.sin(th), 0))
        xs = rg_.Intersect.Intersection.CurveCurve(W.c, ln, TOL, TOL)
        if not xs or xs.Count == 0:
            return None
        pick = (max if side == 'W' else min)(list(xs), key=lambda x: math.hypot(x.PointA.X - CX, x.PointA.Y - CY))
        return W.s_of(pick.ParameterA)

    def s_on_face(k_, s_):
        th = theta(k_)
        p = rg_.Point3d(CX + (R_ECOL + s_) * math.cos(th), CY + (R_ECOL + s_) * math.sin(th), 0)
        ok, t_ = W.c.ClosestPoint(p)
        if not ok or W.c.PointAt(t_).DistanceTo(p) > 400.0:
            return None
        return W.s_of(t_)

    opens, wraps = [], []
    for l in str(txt).strip().splitlines():
        c = l.split()
        if len(c) < 5 or c[0] not in ('W', 'E', 'N', 'S'):
            continue
        a, b, z0, z1 = (float(x) for x in c[1:5])
        if c[0] in ('W', 'E'):
            sa, sb = s_on_radial(a, c[0]), s_on_radial(b, c[0])
        else:
            sa, sb = s_on_face(kN if c[0] == 'N' else kS, a), s_on_face(kN if c[0] == 'N' else kS, b)
        if sa is None or sb is None:
            log.append('開口「%s」：壁の上に置けない' % l.strip())
            continue
        sa, sb = min(sa, sb), max(sa, sb)
        if sb - sa > W.L / 2:
            wraps.append((sb, sa + W.L, z0, z1, ' '.join(c[5:]) or c[0]))
            continue
        opens.append((sa, sb, z0, z1, ' '.join(c[5:]) or c[0]))
    return opens, wraps, s_on_radial, s_on_face


def run(inner, roof, obst, sup, ks, opens_txt, P, seam=None):
    KB = _kabeji()
    log = []
    W = KB['Wall'](inner, seam)
    ks = sorted(ks)
    if P.get('colPlane', 0) > 0.5:
        W = _col_plane(KB, W, ks, P['eD'], wface=True,
                       colgeo=[(b_, b_.GetBoundingBox(True)) for b_ in obst])   # 基礎・床（frame_curve）も西は壁の線（12-04）
    eD, dH = P['eD'], P['dH']
    STEP = KB['STEP']
    opens, wraps, s_on_radial, s_on_face = place_openings(KB, W, ks, opens_txt, log)
    _cs0 = []                                     # 柱の s（継ぎ目を柱から離すため）
    for k_ in ks:
        for sd_ in ('W', 'E'):
            if sd_ == 'W' and k_ in (ks[0], ks[-1]):
                continue
            v_ = s_on_radial(k_, sd_)
            if v_ is not None:
                _cs0.append(v_)
    for k_ in (ks[0], ks[-1]):
        for v0 in sup.get(k_, []):
            v_ = s_on_face(k_, v0)
            if v_ is not None:
                _cs0.append(v_)
    # 継ぎ目が柱にかかると、柱の所で横の材が柱を見落として突き抜けた（k16の土台と低い帯、12-03）
    near_seam = any(min(c_ % W.L, W.L - c_ % W.L) < 700.0 for c_ in _cs0)
    if (wraps or near_seam) and seam is None:
        # 継ぎ目をまたぐ開口があるか、継ぎ目が柱にかかれば、開口にも柱にも掛からない所へ継ぎ目を移して作り直す
        iv = [(a, b) for a, b, z0, z1, nm in opens] + [(a, b) for a, b, z0, z1, nm in wraps] + \
             [(c_ - 400.0, c_ + 400.0) for c_ in _cs0]
        # いちばん開口と柱から遠い所（区間の真ん中）に置く。前は最初に見つかった所で、柱のすぐ脇に来た
        best_, bs_ = None, -1.0
        for i in range(800):
            s_ = W.L * i / 800.0
            dmin = 1e9
            for a, b in iv:
                for sh in (0.0, W.L, -W.L):
                    a2, b2 = a + sh, b + sh
                    dmin = min(dmin, 0.0 if a2 - 300 <= s_ <= b2 + 300 else min(abs(s_ - (a2 - 300)), abs(s_ - (b2 + 300))))
            if dmin > bs_:
                best_, bs_ = s_, dmin
        if best_ is not None and bs_ > 0.0:
            return run(inner, roof, obst, sup, ks, opens_txt, P, seam=W.c.PointAtLength(best_))
        log.append('継ぎ目を置ける所が無い')
    log.append('壁の長さ %.1f m、開口 %d（床からの開口 %d）' % (
        W.L / 1000.0, len(opens), sum(1 for o in opens if o[2] <= 0.5)))

    n_s = int(W.L // STEP)
    S = [i * STEP for i in range(n_s)]
    boxes = [b.GetBoundingBox(True) for b in obst]
    blk = []
    for s in S:
        q = W.at(s, eD / 2.0)
        blk.append(KB['blocked_at'](obst, boxes, q.X, q.Y))

    # 柱（床から立つ部材）とそれ以外（梁・床梁・桁・縁の材など）。横の材は、梁などの丸い頭の手前では四角に止め、
    # 柱には柱の側面の形で突き当てる（西の柱は壁に4〜8°斜めなので、小口を柱の面に合わせて斜めに切る。鋼板挿入のため、12-02）
    def _is_col(bb_):
        # 柱：平面で小さく（1.5 m 未満）、高さが 0.8 m 以上。柱は2階の床梁の所で層が上下に分かれ、上の片は床から立たない（12-02）
        return (bb_.Max.X - bb_.Min.X) < 1500.0 and (bb_.Max.Y - bb_.Min.Y) < 1500.0 and (bb_.Max.Z - bb_.Min.Z) >= 800.0
    colsB = [(b_, bb_) for b_, bb_ in zip(obst, boxes) if _is_col(bb_)]
    nonc = [(b_, bb_) for b_, bb_ in zip(obst, boxes) if not _is_col(bb_)]
    nonc_b, nonc_bb = [x[0] for x in nonc], [x[1] for x in nonc]
    # 屋根の梁（長く、高い所にある）。東の軒桁はその上端に載る（下端が梁の上端に約10〜50かかる）ので、軒桁では
    # 梁を止めの相手にせず、柱の頭まで延ばしてから梁の形で欠く（12-02、ユーザー：軒桁が支えられていない）
    def _is_roofbeam(bb_):
        return bb_.Max.Z > 7000.0 and bb_.Min.Z > 3000.0 and max(bb_.Max.X - bb_.Min.X, bb_.Max.Y - bb_.Min.Y) > 3000.0
    soft_b = [x for x in nonc if _is_roofbeam(x[1])]
    hard = [x for x in nonc if not _is_roofbeam(x[1])]
    hard_b, hard_bb = [x[0] for x in hard], [x[1] for x in hard]
    SOFT = [False]

    def hit(s_, za, zb):
        """s の所で、壁の層（奥・真ん中・手前）を高さ za〜zb の材が通れば、柱でない架構の部材に当たる。
        柱は芯（層の真ん中）で見る"""
        q_ = W.at(s_, eD / 2.0)
        if KB['overlaps'](KB['blocked_at']([c_[0] for c_ in colsB], [c_[1] for c_ in colsB], q_.X, q_.Y), za + 1.0, zb - 1.0):
            return True
        nb_, nbb_ = (hard_b, hard_bb) if SOFT[0] else (nonc_b, nonc_bb)
        for d_ in (3.0, eD / 2.0, eD - 3.0):
            q_ = W.at(s_, d_)
            if KB['overlaps'](KB['blocked_at'](nb_, nbb_, q_.X, q_.Y), za + 1.0, zb - 1.0):
                return True
        return False

    def free_runs(s0, s1, zfn_):
        """s0〜s1 のうち、架構の部材に当たらない区間。端は部材の面で四角に止める（柱の面で組むとき、部材を架構に
        めり込ませず、欠き込みもしない、ユーザー 12-02）。区間の端は 2 mm まで詰める"""
        n_ = max(2, int((s1 - s0) / 25.0) + 1)
        xs = [s0 + (s1 - s0) * i_ / (n_ - 1.0) for i_ in range(n_)]
        ok_ = [not hit(x, *zfn_(x)) for x in xs]
        out_, i_ = [], 0
        while i_ < n_:
            if not ok_[i_]:
                i_ += 1
                continue
            j_ = i_
            while j_ + 1 < n_ and ok_[j_ + 1]:
                j_ += 1
            a_, b_ = xs[i_], xs[j_]
            if i_ > 0:                                   # 左の端を詰める
                lo, hi = xs[i_ - 1], xs[i_]
                while hi - lo > 2.0:
                    m_ = (lo + hi) / 2.0
                    lo, hi = (lo, m_) if not hit(m_, *zfn_(m_)) else (m_, hi)
                a_ = hi
            if j_ < n_ - 1:
                lo, hi = xs[j_], xs[j_ + 1]
                while hi - lo > 2.0:
                    m_ = (lo + hi) / 2.0
                    lo, hi = (m_, hi) if not hit(m_, *zfn_(m_)) else (lo, m_)
                b_ = lo
            if b_ - a_ >= 100.0:
                out_.append((a_, b_))
            i_ = j_ + 1
        return out_

    colk = []                               # 柱（東・西）の (s, k)
    for k_ in ks:
        for side_ in ('W', 'E'):
            if side_ == 'W' and k_ in (ks[0], ks[-1]):
                continue
            v_ = s_on_radial(k_, side_)
            if v_ is not None:
                colk.append((v_, k_))
    for k_ in (ks[0], ks[-1]):                # 南北の妻の柱（角の柱を含む）
        for v0 in sup.get(k_, []):
            v_ = s_on_face(k_, v0)
            if v_ is not None:
                colk.append((v_, k_))

    def sq_band(s0, s1, zfn_):
        """柱の面で組むとき：架構に当たらない区間ごとの、端の四角い横の材。そうでなければ今までどおり一本"""
        if P.get('colPlane', 0) <= 0.5:
            b_ = KB['band_solid'](W, s0, s1, 0.0, eD, zfn_)
            return [b_] if b_ else []
        res_ = []
        _fr = free_runs(s0, s1, zfn_)

        def _near_col(s_, lim):
            if not colk:
                return None
            kc_ = min(colk, key=lambda t_: abs(((t_[0] - s_) + W.L / 2.0) % W.L - W.L / 2.0))
            dd_ = ((kc_[0] - s_) + W.L / 2.0) % W.L - W.L / 2.0
            return (kc_, dd_) if abs(dd_) < lim else None

        def _wend(e_, sg_):
            """西の柱に当たる端（12-03、ユーザー：材の外の面は柱の外の角を通る壁の線にツラ。柱の角度にまっすぐ一回で切る）。
            材が当たる柱の面（材の側の側面か、柱の外の面）を選ぶ。返す：(切る面（法線は柱の側）, まっすぐ延ばす長さ, 0) か None"""
            wc_ = getattr(W, 'wcols', None) or []
            best = None
            for sa_, sb_, ca_, cb_ in wc_:
                for sh in (0.0, W.L, -W.L):
                    dd = (e_ - (sb_ + sh)) if sg_ < 0 else ((sa_ + sh) - e_)
                    if -400.0 < dd < 900.0 and (best is None or abs(dd) < abs(best[0])):
                        best = (dd, ca_, cb_)
            if best is None:
                return None
            dd, ca_, cb_ = best
            uv = rg.Vector3d(cb_ - ca_)
            uv.Unitize()
            _, T0_, n0_ = W.frame(e_ % W.L)
            dout = rg.Vector3d(-uv.Y, uv.X, 0.0)
            if dout * rg.Vector3d(n0_.X, n0_.Y, 0.0) < 0:
                dout = -dout
            T_ = rg.Vector3d(T0_.X * sg_, T0_.Y * sg_, 0.0)
            T_.Unitize()
            po = W.at(e_ % W.L, eD)
            pi = W.at(e_ % W.L, 0.0)
            po = rg.Point3d(po.X, po.Y, 0.0)
            pi = rg.Point3d(pi.X, pi.Y, 0.0)

            def _hitpl(org_, nrm_):
                den = T_ * nrm_
                if abs(den) < 1e-6:
                    return None
                to_ = ((org_ - po) * nrm_) / den
                ti_ = ((org_ - pi) * nrm_) / den
                return to_, ti_, po + T_ * to_, pi + T_ * ti_
            cands = []
            # 材の側の側面（小さい角度の柱）：法線は柱の側
            sc_ = cb_ if sg_ < 0 else ca_
            ns_ = -uv if sg_ < 0 else uv
            r_ = _hitpl(sc_, ns_)
            if r_:
                to_, ti_, qo_, qi_ = r_
                vo, vi = (qo_ - sc_) * dout, (qi_ - sc_) * dout
                if to_ > -60.0 and ti_ > -60.0 and -305.0 <= min(vo, vi) and max(vo, vi) <= 80.0:   # 柱の角より外の分は楔の付け柱に当たる（12-03、案B）
                    cands.append((rg.Plane(sc_, ns_), max(to_, ti_)))
            # 柱の外の面（大きな角度の柱）：法線は柱の内へ
            r_ = _hitpl(ca_, -dout)
            if r_:
                to_, ti_, qo_, qi_ = r_
                wo, wi = (qo_ - ca_) * uv, (qi_ - ca_) * uv
                if to_ > -60.0 and ti_ > -60.0 and -35.0 <= min(wo, wi) and max(wo, wi) <= 335.0:
                    cands.append((rg.Plane(ca_, -dout), max(to_, ti_)))
            if not cands:
                return None
            pl_, ext_ = cands[0]
            return pl_, max(0.0, ext_) + 30.0, 0.0
        # 斜めの柱の角が層の片側だけにかかって、柱の中に短い切れ端の区間ができる：作らない（12-03、ユーザー：k16の土台）
        _fr = [(a_, b_) for a_, b_ in _fr if not (b_ - a_ < 250.0 and _near_col((a_ + b_) / 2.0, 450.0))]
        for a_, b_ in _fr:
            # 柱の側にある端は、柱の芯の手前まで延ばしてから柱の形で引く（小口が柱の側面と合う）
            ea = 200.0 if hit(a_ - 150.0, *zfn_(a_)) and not any(
                KB['overlaps'](KB['blocked_at'](*((hard_b, hard_bb) if SOFT[0] else (nonc_b, nonc_bb)), W.at(a_ - 20.0, d_).X, W.at(a_ - 20.0, d_).Y), *zfn_(a_))
                for d_ in (3.0, eD - 3.0)) else 0.0
            eb = 200.0 if hit(b_ + 150.0, *zfn_(b_)) and not any(
                KB['overlaps'](KB['blocked_at'](*((hard_b, hard_bb) if SOFT[0] else (nonc_b, nonc_bb)), W.at(b_ + 20.0, d_).X, W.at(b_ + 20.0, d_).Y), *zfn_(b_))
                for d_ in (3.0, eD - 3.0)) else 0.0
            # 西の柱：柱の外の面の角を通る柱の側面で切る（延ばす先に柱があり、梁などに当たっていない端だけ）
            def _free_nc(e_):
                return not any(KB['overlaps'](KB['blocked_at'](*((hard_b, hard_bb) if SOFT[0] else (nonc_b, nonc_bb)),
                                                              W.at(e_, d_).X, W.at(e_, d_).Y), *zfn_(e_))
                               for d_ in (3.0, eD - 3.0))
            wa, wb = _wend(a_, -1.0), _wend(b_, 1.0)
            if wa and _free_nc(a_ - 20.0) and any(hit(a_ - d_, *zfn_(a_)) for d_ in (30.0, 100.0, 200.0, 300.0, 450.0, 600.0)):
                ea = wa[1]
            else:
                wa = None
            if wb and _free_nc(b_ + 20.0) and any(hit(b_ + d_, *zfn_(b_)) for d_ in (30.0, 100.0, 200.0, 300.0, 450.0, 600.0)):
                eb = wb[1]
            else:
                wb = None
            # 妻（壁が架構に沿う）で柱に当たる端は、架構に平行な側面で切れない（材を縦に割ってしまう）：延ばさず四角に止める
            # （12-03：北の妻からk17までの土台が切れずに四角に戻っていた）
            def _along_frame(e_):
                if not colk:
                    return False
                kc_ = min(colk, key=lambda t_: abs(((t_[0] - e_) + W.L / 2.0) % W.L - W.L / 2.0))
                th__ = KB['theta'](kc_[1])
                _, T__, _ = W.frame(e_ % W.L)
                T__ = rg.Vector3d(T__.X, T__.Y, 0.0)
                T__.Unitize()
                return abs(T__.X * math.cos(th__) + T__.Y * math.sin(th__)) > 0.8
            if ea and not wa and _along_frame(a_):
                ea = 0.0
            if eb and not wb and _along_frame(b_):
                eb = 0.0
            # 西の柱の角へは、層に沿わず端の向きへまっすぐ延ばす（層は柱の所で柱の面の向きに折れ、小口の近くがねじれていた、12-03）
            # 柱の角までは層に沿って延ばし（曲がりで端の向きへまっすぐ延ばすと、柱の所で外へ約30出た、12-03 k15の窓台）、
            # 角から先だけまっすぐ
            # 角のちょうど上では層が柱の面の向きに折れるので、角の3 mm手前まで（12-03：斜めの柱で小口がねじれて外へ51出た）
            x_ = KB['band_solid'](W, a_ - (max(0.0, wa[2] - 3.0) if wa else ea), b_ + (max(0.0, wb[2] - 3.0) if wb else eb), 0.0, eD,
                                  lambda q_, a_=a_, b_=b_: zfn_(min(max(q_, a_), b_)),     # 延ばした所の高さは端の高さのまま
                                  wa[1] if wa else 0.0, wb[1] if wb else 0.0)
            if not x_:
                continue
            pcs_ = list(x_.GetConnectedComponents() or []) or [x_]
            if ea or eb:
                # 柱の側面の平らな面（架構の線から柱の幅の半分、架構の線に平行）で切る。柱の芯と両面の層は外の角の形が
                # 少しずつ違い、柱の形で引くと小口に段（薄い舌）が付いた（12-02）。鋼板挿入の小口は一枚の平らな面
                for end_, sg_ in ((a_, -1.0) if ea else (None, 0), (b_, 1.0) if eb else (None, 0)):
                    if end_ is None:
                        continue
                    wpl_ = wa if sg_ < 0 else wb
                    kc = min(colk, key=lambda t_: abs(((t_[0] - end_) + W.L / 2.0) % W.L - W.L / 2.0))
                    th_ = KB['theta'](kc[1])
                    fd = rg.Vector3d(math.cos(th_), math.sin(th_), 0.0)          # 架構の線の向き
                    nrm = rg.Vector3d(-fd.Y, fd.X, 0.0)
                    pc_ = W.at(kc[0], eD / 2.0)                                   # 柱の芯の線の上の点（壁の層の真ん中）
                    pm_ = W.at((a_ + b_) / 2.0, eD / 2.0)
                    if (pm_ - pc_) * nrm < 0:
                        nrm = -nrm                                                # 材の側へ
                    org = rg.Point3d(pc_.X, pc_.Y, 0.0) + nrm * (P['colW'] / 2.0)
                    cutpl = rg.Plane(org, -nrm)                                   # 法線は柱の側：材の側が残る
                    if wpl_:
                        cutpl = wpl_[0]
                    nx_ = []
                    for p_ in pcs_:
                        # 切る面に掛からない塊（角で分かれた材の、もう一方の塊）はそのまま残す（12-03：北の妻から
                        # k17までの土台が、角で二つの塊になり、切れずに四角に戻っていた）
                        sd_ = [cutpl.DistanceTo(v__.Location) for v__ in p_.Vertices]
                        if sd_ and max(sd_) <= 0.5:
                            nx_.append(p_)
                            continue
                        if sd_ and min(sd_) >= -0.5:
                            continue
                        # 柱の側の大きな箱を引く。前は平面で Trim して蓋をしていたが、曲がった壁の材で、柱の側の切れ端の方が
                        # 残ることがあった（12-02、ユーザー：ちょっと段差？ k10 の西の曲がりの胴差）
                        bx_ = rg.Box(cutpl, rg.Interval(-20000.0, 20000.0), rg.Interval(-20000.0, 20000.0),
                                     rg.Interval(0.0, 3000.0)).ToBrep()
                        df_ = rg.Brep.CreateBooleanDifference(p_, bx_, KB['TOL'])
                        caps_ = list(df_) if df_ and all(q_.IsSolid for q_ in df_) else []
                        if not caps_:
                            for q_ in (p_.Trim(cutpl, KB['TOL']) or []):
                                cq = q_.CapPlanarHoles(KB['TOL'])
                                caps_.append(cq if cq else q_)
                        if caps_:
                            nx_ += caps_
                        else:
                            # 切る面が材に当たらない（もう柱の手前で終わっている）か、切れなかった：延ばした分を戻す
                            nx_.append(None)
                    if any(x_ is None for x_ in nx_):
                        pcs_ = []
                        break
                    pcs_ = nx_
                mid_ = W.at((a_ + b_) / 2.0, eD / 2.0)
                zm0 = sum(zfn_((a_ + b_) / 2.0)) / 2.0
                pm3 = rg.Point3d(mid_.X, mid_.Y, zm0)
                # 真ん中を含む塊を残す。無いか短すぎれば（小口を切る面を取り違えた）四角に止めた材に戻す
                keep_ = [q_ for q_ in pcs_ if q_ is not None and q_.IsSolid and q_.IsPointInside(pm3, 1.0, False)]
                big_ = [q_ for q_ in pcs_ if q_ is not None and q_.IsSolid and q_.GetBoundingBox(True).Diagonal.Length > 400.0]
                if keep_ and keep_[0].GetBoundingBox(True).Diagonal.Length > 0.6 * (b_ - a_):
                    pcs_ = keep_[:1]
                elif len(big_) >= 2 and len(big_) == len([q_ for q_ in pcs_ if q_ is not None]):
                    pcs_ = big_                          # 角で分かれた材（妻と斜めの壁など）：塊をみな残す
                else:
                    _kq = lambda s__: KB['k_of'](W.at(s__, eD / 2.0).X, W.at(s__, eD / 2.0).Y)
                    log.append('小口を柱の側面で切れず、四角に止めた s%.0f〜%.0f z%.0f（k%.2f〜%.2f、中の柱 %s、ea%d eb%d wa%s wb%s pcs%s）' % (a_, b_, zfn_(a_)[0], _kq(a_), _kq(b_),
                               [round(c_[1]) for c_ in colk if a_ < c_[0] < b_ or a_ < c_[0] + W.L < b_], ea, eb, bool(wa), bool(wb), [(q_ is not None and q_.IsSolid, round(q_.GetBoundingBox(True).Diagonal.Length) if q_ is not None else 0) for q_ in pcs_]))
                    y_ = KB['band_solid'](W, a_, b_, 0.0, eD, zfn_)
                    pcs_ = [y_] if y_ else []
                for q_ in pcs_:
                    if not q_.IsValid:
                        q_.Repair(KB['TOL'])
                if not pcs_ or not all(q_.IsValid for q_ in pcs_):
                    # 柱で引くと不正な立体になった（土台の一部、12-02）：四角に止めた材に戻す
                    y_ = KB['band_solid'](W, a_, b_, 0.0, eD, zfn_)
                    pcs_ = [y_] if y_ else []
            # まだ柱に重なる所（曲がりと角の、柱が壁に斜めに当たる所）は柱の形で引く
            out2 = []
            for p_ in pcs_:
                bbp = p_.GetBoundingBox(True)
                for c_, cb_ in colsB:
                    if not rg.BoundingBox.Intersection(bbp, cb_).IsValid:
                        continue
                    x2 = rg.Brep.CreateBooleanIntersection(p_, c_, KB['TOL'])
                    if not x2 or not any(q_.IsSolid for q_ in x2):
                        continue
                    d2 = rg.Brep.CreateBooleanDifference(p_, c_, KB['TOL'])
                    if d2:
                        q2 = max(d2, key=lambda q_: abs(q_.GetVolume()))
                        q2.Repair(KB['TOL'])
                        if q2.IsValid:
                            p_ = q2
                out2.append(p_)
            if SOFT[0]:
                out3 = []
                for p_ in out2:
                    bbp = p_.GetBoundingBox(True)
                    for c_, cb_ in soft_b:
                        if not rg.BoundingBox.Intersection(bbp, cb_).IsValid:
                            continue
                        d2 = rg.Brep.CreateBooleanDifference(p_, c_, KB['TOL'])
                        if d2:
                            q2 = max(d2, key=lambda q_: abs(q_.GetVolume()))
                            q2.Repair(KB['TOL'])
                            if q2.IsValid:
                                p_ = q2
                    out3.append(p_)
                out2 = out3
            res_ += out2
        return res_

    def runs(ok):
        out, i = [], 0
        while i < n_s:
            if ok[i]:
                j = i
                while j + 1 < n_s and ok[j + 1]:
                    j += 1
                out.append((S[i] - (STEP / 2 if i > 0 else 0), S[j] + (STEP / 2 if j < n_s - 1 else 0)))
                i = j + 1
            else:
                i += 1
        return out

    # 1. 土台：床からの開口（下端 z＝0）と、架構の部材の通る所で切る
    def door(s):
        return any(a - 1 <= s <= b + 1 and z0 < dH - 0.5 for a, b, z0, z1, nm in opens)
    dodai, cuts = [], []
    rr = runs([not door(S[i]) and not KB['overlaps'](blk[i], 0.0, dH) for i in range(n_s)])
    if len(rr) > 1 and rr[0][0] <= 0.0 + 1e-6 and rr[-1][1] >= S[-1] - 1e-6:
        rr[0] = (rr[-1][0], rr[0][1] + W.L)      # 継ぎ目をまたいで一続きに（12-03：継ぎ目で土台が二つに分かれていた）
        rr.pop()
    for s0, s1 in rr:
        bs_ = sq_band(s0 - STEP, s1 + STEP, lambda s: (0.0, dH)) if P.get('colPlane', 0) > 0.5 else \
            [x for x in [KB['band_solid'](W, s0, s1, 0.0, eD, lambda s: (0.0, dH))] if x]
        if bs_:
            dodai += bs_
        else:
            log.append('土台：s %.0f〜%.0f が作れない' % (s0, s1))
    for a, b, z0, z1, nm in opens:
        if z0 < dH - 0.5:
            cuts.append('%s（%.2f m）' % (nm, (b - a) / 1000.0))
    log.append('土台 %d 本（%d×%d）、長さの計 %.1f m。切る開口：%s' % (
        len(dodai), eD, dH, sum(s1 - s0 for s0, s1 in rr) / 1000.0,
        '・'.join(cuts) or '無し'))
    blocked = [S[i] for i in range(n_s) if KB['overlaps'](blk[i], 0.0, dH) and not door(S[i])]
    if blocked:
        log.append('土台：架構の部材に当たって切った所 %d（s %s）' % (len(blocked), ', '.join('%.0f' % x for x in blocked[:10])))
    # 2. 胴差：南北の妻のまっすぐな壁（架構の線 kS・kN のそばの直線の区間）を除く
    k_of = KB['k_of']
    gable = []
    s0_ = 0.0
    for sg in KB['Wall']._pieces(W.c):
        ln_ = sg.GetLength()
        m_ = sg.PointAtNormalizedLength(0.5)
        km_ = k_of(m_.X, m_.Y)
        if sg.IsLinear(1.0) and (abs(km_ - ks[0]) < 0.12 or abs(km_ - ks[-1]) < 0.12):
            gable.append((s0_, s0_ + ln_))
        s0_ += ln_

    def in_gable(s_):
        return any(a - 1.0 <= s_ <= b + 1.0 for a, b in gable)
    TOL = KB['TOL']
    R_E = KB['RW'] + 1100.0

    def in_east(s_):
        p_ = W.at(s_, -W.off(s_) if hasattr(W, 'off') else 0.0)     # 壁の内の面の線の上で見る（柱の面で組むとずれる）
        return math.hypot(p_.X - KB['CX'], p_.Y - KB['CY']) < R_E

    _ds_fixed_marker = [None]

    def member(name, where, z0, z1, zfn=None):
        """壁の層に沿う横の材：where(s) の所で、開口に当たらない所。部材とは欠き込む。返す：立体の列。
        zfn(s)→(z0, z1) を渡すと高さは壁に沿って変わる（屋根の面に沿う軒桁）。開口の判定は z0・z1 で"""
        def in_open(s_, za=None, zb=None):
            # 高さはその所の材の高さで（12-04：胴差の高さをスパンで変えたら、上端3170の大戸で胴差が切れた）
            za = z0 if za is None else za
            zb = z1 if zb is None else zb
            return any(a - 1 <= s_ <= b + 1 and o0 < zb - 0.5 and o1 > za + 0.5 for a, b, o0, o1, nm in opens)
        out, n_op = [], 0
        ok = []
        cpm = P.get('colPlane', 0) > 0.5
        for i in range(n_s):
            w_ = where(S[i])
            za_, zb_ = zfn(S[i]) if zfn else (z0, z1)
            op_ = in_open(S[i], za_, zb_)
            if w_ and op_:
                n_op += 1
            # 柱の面で組むと、柱（と梁）が層を通る：そこで切って、柱と柱のあいだの材にする（12-02）
            bl_ = cpm and W.off(S[i]) < -1.0 and KB['overlaps'](blk[i], za_, zb_)
            ok.append(w_ and not op_ and not bl_)
        rd = runs(ok)
        if len(rd) > 1 and ok[0] and ok[-1]:
            rd[0] = (rd[-1][0], rd[0][1] + W.L)      # 壁の線の始まり（継ぎ目）をまたいで一続きに
            rd.pop()
        rd = [r_ for r_ in rd if r_[1] - r_[0] >= P['dsMin']]      # 角と開口のあいだの切れ端は作らない
        cnt[0] = 0
        for s0, s1 in rd:
            if cpm:
                if zfn is _ds_fixed_marker[0]:
                    zm_ = zfn((s0 + s1) / 2.0)                   # 胴差の高さは柱と柱のあいだ（一本）ごとに一つ
                    out += sq_band(s0 - STEP, s1 + STEP, lambda s, zm_=zm_: zm_)
                else:
                    out += sq_band(s0 - STEP, s1 + STEP, zfn or (lambda s: (z0, z1)))
                continue
            b0 = KB['band_solid'](W, s0, s1, 0.0, eD, zfn or (lambda s: (z0, z1)))
            if not b0:
                log.append('%s：s %.0f〜%.0f が作れない' % (name, s0, s1))
                continue
            # 角（北東・南東、妻が勝つ）をまたぐと、和が取れずに塊が二つ以上の一つの物になる。欠き込みの差が一つの塊しか
            # 返さず、東と北の分が落ちていた（12-01）。塊ごとに分ける
            lumps = list(b0.GetConnectedComponents() or []) or [b0]
            for b in lumps:
                out += [x for x in notch(b, s0, s1) if abs(x.GetVolume()) > 600.0 * eD * 50.0 or not x.IsSolid]
        hz = ('%d×%d、上端 %d' % (eD, z1 - z0, z1)) if zfn is None else ('%d×%d、上端は屋根の面' % (eD, zfn(rd[0][0])[1] - zfn(rd[0][0])[0] if rd else 0))
        log.append('%s %d 本（%s）、長さの計 %.1f m。開口で切った所 %.1f m。部材の欠き込み %d' % (
            name, len(out), hz, sum(b - a for a, b in rd) / 1000.0, n_op * STEP / 1000.0, cnt[0]))
        return out

    cnt = [0]

    def notch(b, s0, s1, name='横の材'):
        """架構の部材と重なる所を欠き込む。柱の面で組むと柱が材を切るので、いくつかに分かれる（12-02）。返す：立体の列"""
        pcs = [b]
        for o_, ob_ in zip(obst, boxes):
            nxt = []
            for b in pcs:
                bb = b.GetBoundingBox(True)
                if not rg.BoundingBox.Intersection(bb, ob_).IsValid:
                    nxt.append(b)
                    continue
                x_ = rg.Brep.CreateBooleanIntersection(b, o_, TOL)
                if not x_ or not any(q.IsSolid for q in x_):
                    nxt.append(b)
                    continue
                d_ = rg.Brep.CreateBooleanDifference(b, o_, TOL)
                if d_:
                    cnt[0] += 1
                    for r_ in d_:
                        nxt += list(r_.GetConnectedComponents() or []) or [r_]
                else:
                    log.append('%s：部材との重なりを欠き込めない（s %.0f〜%.0f）' % (name, s0, s1))
                    nxt.append(b)
            pcs = nxt
        out_ = []
        for b in pcs:
            if not b.IsValid:
                b.Repair(TOL)      # 欠き込みのあとの継ぎ目のずれで不正な立体になり、焼き付けで落ちた（12-01）
            if not b.IsValid:
                log.append('%s：s %.0f〜%.0f が不正な立体（直せない）' % (name, s0, s1))
            out_.append(b)
        return out_
    # 西の、2階の床梁（k8〜k12）や北の妻の耐風梁（k18）が柱の両脇を挟む所（k8〜k13、k17〜k18 のあいだ）では、
    # 胴差を床梁の上の 3170〜3410 へ上げる：柱の側面が梁の上（3080〜4200）で空いていて、胴差の小口が柱に全面で付く
    # （ユーザー 12-02：鋼板挿入のため）。ほかは 2930〜3170
    def _ds_z(s_):
        if P.get('colPlane', 0) > 0.5 and not in_east(s_):
            q_ = W.at(s_, -W.off(s_) if hasattr(W, 'off') else 0.0)
            kb_ = math.floor(KB['k_of'](q_.X, q_.Y)) + 0.5        # 柱と柱のあいだ（スパン）ごとに決める
            # 西の胴差は、どのスパンも下端を2階の床梁の上端（3170）にそろえて一直線に（ユーザー 12-04）。k8〜k13は床梁と
            # 耐風梁が柱の両脇を2340〜3080で挟むので、その上で柱の側面に全面で付く（12-02）。ほかのスパンも同じ高さへ
            if 16.0 < kb_ < 17.0:
                # スパン16（北西の斜めの壁）：胴差が搬入の大戸のまぐさを兼ねる（ユーザー 12-03）。大戸は3170まで（ユーザー 12-04）
                return (P['dsTop'], P['dsTop'] + P['dsH'])
            if kb_ > 15.0:
                # 西の曲がりと北西の斜めの壁（k15〜k18）：柱に斜めに当たるのでラーメンにせず、細い100×105（ユーザー 12-02：案a）。
                # 下端をほかとそろえる（セッション 12-04：上端をそろえるより、下の間柱が約3 m以下に収まる）
                return (P['dsTop'], P['dsTop'] + P['dsHs'])
            return (P['dsTop'], P['dsTop'] + P['dsH'])
        return (P['dsTop'] - P['dsH'], P['dsTop'])
    _ds_fixed_marker[0] = _ds_z
    dosa = member('胴差', lambda s_: not in_gable(s_), P['dsTop'] - P['dsH'], P['dsTop'] + P['dsH'], zfn=_ds_z)
    # 3. 2本目の胴差：南北の妻のまっすぐな壁と東の壁
    dosa2 = member('2本目の胴差', lambda s_: in_gable(s_) or in_east(s_), P['ds2Top'] - P['dsH'], P['ds2Top'])
    # 4. 東の高窓の帯のまぐさ
    east_only = lambda s_: in_east(s_) and not in_gable(s_)      # 南東の角で妻の側へ0.2 m の切れ端が出ていた（12-01）
    obi = member('東の帯のまぐさ', east_only, P['obiTop'], P['obiTop'] + P['dsH'])
    # 5. 東の軒桁：上端は屋根の面（壁の層の真ん中で取る）
    def _nk(s_):
        q_ = W.at(s_, eD / 2.0)
        zt_ = KB['roof_z'](roof, q_.X, q_.Y)
        return (zt_ - P['nkH'], zt_) if zt_ is not None else (0.0, 0.0)
    SOFT[0] = True
    noki = member('東の軒桁', east_only, 7800.0, 8200.0, zfn=_nk)
    SOFT[0] = False
    # ---------------------------------------------------------------- 6〜8. 開口の上下・受け材・間柱
    sW, sP = P['sW'], P['sP']
    colW = P.get('ukeW', P['colW'])     # 柱の面の受け材の幅（柱300より少し細く、ユーザー 12-02）
    cp_ = P.get('colPlane', 0) > 0.5
    if cp_:
        colW = P['colW']                # 柱の面で組むので受け材は無い。柱そのもの（300）
    sup_br = [b for b in obst if b.GetBoundingBox(True).Min.Z > 1000.0]      # 梁・床梁・桁・天井の合板・縁の材（柱は除く）
    members = list(dodai) + list(dosa) + list(dosa2) + list(obi) + list(noki)
    _bb = {}

    def bbox(b):
        k_ = id(b)
        if k_ not in _bb:
            _bb[k_] = b.GetBoundingBox(False)       # 外接の箱は一度だけ（毎回取ると遅くて止まった、12-01）
        return _bb[k_]

    def occ(s_, extra=(), only_sup=False):
        """壁の層の真ん中（奥行き eD/2）で、s の所の横の材の高さの区間（下から）"""
        q_ = W.at(s_, eD / 2.0)
        ln_ = rg.LineCurve(rg.Point3d(q_.X, q_.Y, -1000), rg.Point3d(q_.X, q_.Y, 20000))
        cand = []
        for b in (sup_br if only_sup else members + list(extra) + sup_br):
            bb_ = bbox(b)
            if bb_.Min.X - 1 <= q_.X <= bb_.Max.X + 1 and bb_.Min.Y - 1 <= q_.Y <= bb_.Max.Y + 1:
                cand.append(b)
        zs = set()
        for b in cand:
            ok_, cs_, ps_ = rg.Intersect.Intersection.CurveBrep(ln_, b, TOL)
            for p_ in (ps_ or []):
                zs.add(round(p_.Z, 1))
            for c_ in (cs_ or []):
                zs.add(round(c_.PointAtStart.Z, 1))
                zs.add(round(c_.PointAtEnd.Z, 1))
        zs = sorted(zs)
        out = []
        for a_, b_ in zip(zs[:-1], zs[1:]):
            if b_ - a_ < 0.5:
                continue
            m_ = rg.Point3d(q_.X, q_.Y, (a_ + b_) / 2.0)
            if any(b.IsPointInside(m_, TOL, False) for b in cand):
                if out and abs(out[-1][1] - a_) < 0.6:
                    out[-1] = (out[-1][0], b_)
                else:
                    out.append((a_, b_))
        return out

    def open_at(s_):
        return [(o0, o1, nm) for a, b, o0, o1, nm in opens if a - 0.5 <= s_ <= b + 0.5]

    # 柱の位置（壁に沿った s）：西・東は架構の線が壁に当たる所（南北の端の西の柱を除く）、南北の妻は表の柱
    kS, kN = ks[0], ks[-1]
    cols_s = []
    for k_ in ks:
        for side in ('W', 'E'):
            if side == 'W' and k_ in (kS, kN):
                continue
            v_ = s_on_radial(k_, side)
            if v_ is not None:
                cols_s.append(v_)
    for k_ in (kS, kN):
        for v0 in sup.get(k_, []):
            v_ = s_on_face(k_, v0)
            if v_ is not None:
                cols_s.append(v_)
    cols_s = sorted(set(round(c_, 0) for c_ in cols_s))
    gend_s = []                                  # 南北の妻の両端の柱（妻の材はその柱の外の縁まで、12-03）
    for k_ in (kS, kN):
        v_l = sup.get(k_, [])
        for v0 in ([min(v_l), max(v_l)] if v_l else []):
            v_ = s_on_face(k_, v0)
            if v_ is not None:
                gend_s.append(round(v_, 0))

    def near_col(s_, pad=0.0):
        return any(abs(s_ - c_) < colW / 2.0 + pad or abs(s_ + W.L - c_) < colW / 2.0 + pad or abs(s_ - W.L - c_) < colW / 2.0 + pad
                   for c_ in cols_s)

    # 6a. 西の低い窓の帯の上の横材（z750〜990）：椅子の窓のある柱のあいだ
    band = []
    chair = [(a, b) for a, b, o0, o1, nm in opens if abs(o0 - 350.0) < 1 and abs(o1 - 750.0) < 1]
    bays = []
    for i_, c0 in enumerate(cols_s):
        c1 = cols_s[i_ + 1] if i_ + 1 < len(cols_s) else cols_s[0] + W.L
        if any(c0 <= a and b <= c1 for a, b in chair):
            if bays and abs(bays[-1][1] - c0) < 1.0:
                bays[-1] = (bays[-1][0], c1)
            else:
                bays.append((c0, c1))
    for c0, c1 in bays:
        band += sq_band(c0, c1, lambda s_: (750.0, 990.0))
    members += band
    log.append('西の低い窓の帯の上の横材 %d（z750〜990、柱から柱）' % len(band))

    # 6b. 開口の両脇の縦材（先に決める）：隣の開口と近ければ一本にまとめ、受け材の近く（内のり150未満）なら受け材に接して置く
    def col_edge(s_):
        """s の近くの柱の受け材の縁（左の縁、右の縁）。無ければ None"""
        for c_ in cols_s:
            for sh in (0.0, W.L, -W.L):
                if abs(s_ - (c_ + sh)) < colW / 2.0 + sW + 150.0:
                    return (c_ + sh - colW / 2.0, c_ + sh + colW / 2.0)
        return None
    jl = []
    for a, b, o0, o1, nm in opens:
        jl += [a - sW / 2.0, b + sW / 2.0]
    jl.sort()
    jambs = []
    for x in jl:
        if jambs and x - jambs[-1] < sW + 60.0:
            jambs[-1] = (jambs[-1] + x) / 2.0          # 隣の開口と共有
        else:
            jambs.append(x)
    j2 = []
    for x in jambs:
        # 西の柱の外の面の角の近く（柱の面と壁の層が折れる所）に立つ縦材は、柱が縦材を兼ねる（12-03：k16の大戸の脇の
        # 縦材が角をまたいで、足元が45°に折れていた）
        if any(sa_ - sW - 150.0 < (x + sh_) < sb_ + sW + 150.0 for sa_, sb_, ca_, cb_ in (getattr(W, 'wcols', None) or [])
               for sh_ in (0.0, W.L, -W.L)):
            continue
        ce = col_edge(x)
        if ce is not None:
            clear = (ce[0] - (x + sW / 2.0)) if x < ce[0] else ((x - sW / 2.0) - ce[1])
            if clear < 150.0:
                continue                                # 受け材の近く：受け材が縦材を兼ね、まぐさ・窓台は受け材まで延ばす
        j2.append(x)
    jambs = sorted(set(round(x, 1) for x in j2))

    def jamb_span(a, b):
        """開口 a〜b のまぐさ・窓台の長さ：両脇の縦材（か受け材）の外の縁まで"""
        lo = [x for x in jambs if x <= a + 1.0]
        hi = [x for x in jambs if x >= b - 1.0]
        L_ = (max(lo) - sW / 2.0) if lo and a - max(lo) < 400.0 else a - sW
        R_ = (min(hi) + sW / 2.0) if hi and min(hi) - b < 400.0 else b + sW
        ce = col_edge(a)
        if ce is not None and ce[1] <= a + 1.0 and a - ce[1] < 400.0:
            L_ = min(L_, ce[1] - 1.0)
        ce = col_edge(b)
        if ce is not None and ce[0] >= b - 1.0 and ce[0] - b < 400.0:
            R_ = max(R_, ce[0] + 1.0)
        return L_, R_

    def col_span(a, b, z0, z1):
        """柱から柱：開口 a〜b の外の柱の受け材の縁から縁。そのあいだで高さ z0〜z1 にほかの開口があれば None"""
        ext = sorted(cols_s + [c_ + W.L for c_ in cols_s] + [c_ - W.L for c_ in cols_s])
        lo = [c_ for c_ in ext if c_ <= a + 1.0]
        hi = [c_ for c_ in ext if c_ >= b - 1.0]
        if not lo or not hi:
            return None
        L_, R_ = max(lo) + colW / 2.0, min(hi) - colW / 2.0
        if cp_:
            # 柱の面で組むとき：芯から芯を渡し、sq_band が柱（と梁）の面で四角に止める。南北の妻の両端の柱では、
            # 柱の外の縁まで延ばす（12-03、ユーザー：妻の2階の窓の窓台と2本目の胴差の長さが違った。柱の表面に留める）
            L2_, R2_ = max(lo), min(hi)
            crs_ = [c_ + sh for c_, w_ in getattr(W, 'corners', []) for sh in (0.0, W.L, -W.L)]
            if any(abs(((L2_ - g_) + W.L / 2.0) % W.L - W.L / 2.0) < 2.0 for g_ in gend_s):
                n_ = L2_ - colW / 2.0
                L2_ = max([n_] + [c_ for c_ in crs_ if n_ <= c_ <= L2_])     # 妻の角（丸みの始まり）を越えない
            if any(abs(((R2_ - g_) + W.L / 2.0) % W.L - W.L / 2.0) < 2.0 for g_ in gend_s):
                n_ = R2_ + colW / 2.0
                R2_ = min([n_] + [c_ for c_ in crs_ if R2_ <= c_ <= n_])
            return L2_, R2_
        if a < L_ + 1.0:
            L_ = max(lo) - colW / 2.0          # 開口が受け材の下まで来る（南の入口の角の柱）：受け材の下も通す
        if b > R_ - 1.0:
            R_ = min(hi) + colW / 2.0
        if R_ - L_ > 8000.0:
            return None
        for a2, b2, p0, p1, nm2 in opens:
            if (a2, b2, p0, p1) == (a, b, None, None):
                continue
            if a2 < R_ and b2 > L_ and not (a2 == a and b2 == b) and p0 < z1 and p1 > z0:
                return None
        return L_, R_

    # 角の丸み（層のずれが変わる所）。まぐさ・窓台は丸みに入らない（ユーザー 12-03：南西の角の丸みを邪魔しない）
    rounds_ = []
    off_ = getattr(W, 'off', None)
    if off_ is not None:
        for ra_, rb_, k_ in W.segs:
            if rb_ - ra_ > 2.0 and abs(off_(ra_ + 1.0) - off_(rb_ - 1.0)) > 1.0:
                rounds_ += [(ra_ + sh, rb_ + sh) for sh in (0.0, W.L, -W.L)]

    def ext_span(a, b, z0, z1, nm):
        """まぐさ・窓台を、理由のある所まで延ばす（ユーザー 12-03：窓の途中で理由なく止まる材は端まで）。
        左右それぞれ、いちばん近い（柱・角の丸みの始まり・高さ z0〜z1 が重なるほかの開口の縦材の外の縁）まで"""
        if off_ is not None and abs(off_((a + b) / 2.0)) < 1.0:
            return col_span(a, b, z0, z1)              # 南北の妻は前のとおり（端の柱の外の縁まで、ユーザー 12-03）
        cs_ = col_span(a, b, -1e9, -1e9 + 1.0)       # 柱の所（高さの重なりは下で見る）
        if not cs_:
            return None
        L_, R_ = cs_
        rL = rR = False
        for ra_, rb_ in rounds_:
            if rb_ <= a + 1.0 and rb_ > L_:
                L_, rL = rb_, True
            if ra_ >= b - 1.0 and ra_ < R_:
                R_, rR = ra_, True
        for a2, b2, p0, p1, nm2 in opens:
            if (a2, b2) == (a, b) or not (p0 < z1 and p1 > z0):
                continue
            for sh in (0.0, W.L, -W.L):
                if b2 + sh <= a + 1.0 and b2 + sh + sW > L_:
                    L_ = b2 + sh + sW
                if a2 + sh >= b - 1.0 and a2 + sh - sW < R_:
                    R_ = a2 + sh - sW
        if R_ - L_ > 8000.0:
            return None
        L0_, R0_ = jamb_span(a, b)
        if rL:
            L_ = L0_            # 丸みの手前は、開口の脇の縦材で止める（丸みの始まりには支えが無い）
        if rR:
            R_ = R0_
        return min(L_, L0_), max(R_, R0_)

    # 6c. 開口のまぐさと窓台。幅1.2 mを超える開口と東の倉庫の扉は、柱から柱へ渡す（11-30の決まり、ユーザー 12-02：案A）
    heads, sills, hs_log = [], [], []
    for a, b, o0, o1, nm in sorted(opens):
        w_ = b - a
        mid = (a + b) / 2.0
        L0_, R0_ = jamb_span(a, b)
        big = w_ > 1200.0 or '倉庫の扉' in nm
        # 開口の上下の材は、開口の幅の何か所かで見る（柱の面で組むと、真ん中が柱の所に来て材が無く見え、
        # 東の帯で胴差・帯のまぐさと重なる材を足していた、12-02）
        za = zb = None
        for f_ in (0.2, 0.35, 0.5, 0.65, 0.8):
            oc = occ(a + (b - a) * f_, heads + sills)
            above = [z0_ for z0_, z1_ in oc if z0_ >= o1 - 1.0]
            below = [z1_ for z0_, z1_ in oc if z1_ <= o0 + 1.0]
            if above:
                za = min(above) if za is None else min(za, min(above))
            if below:
                zb = max(below) if zb is None else max(zb, max(below))
        if za is None or za - o1 > 1.0:
            hH = 60.0 if (nm.startswith('南の窓') and o1 < 2500.0) else (240.0 if big else 105.0)
            if '南の入口' in nm:
                # 南の入口（ユーザー 12-03）：扉の上は無目60（力を受けない材）。欄間の上は、南の外の床梁の先を
                # 南東の角の柱まで延ばしたもの（kakou）がまぐさを兼ねるので作らない
                hH = 60.0
                if '欄間' in nm:
                    continue
            if cp_ and '2階の横長の窓' in nm:
                hH = 120.0          # 屋根の梁が柱を挟む高さ（k12で4184）の下に収め、柱に全面で付ける（ユーザー 12-02 は150、梁にかかったので120）
            fill = za is not None and za - o1 <= 300.0 and '南の入口' not in nm   # 入口の無目は60のまま（床梁で埋めない）
            if nm.startswith('南の窓') and o1 < 2500.0:
                # 南の妻の1階の窓：まぐさ100×105を床梁の頭の膨らみの下に通し、柱から柱へ（柱の面に留める、ユーザー 12-03。
                # 前は床梁の下にかい木で吊った60）
                hH, fill = 105.0, False
            if fill:
                hH = za - o1
            cs2 = None if fill else ((col_span(a, b, o1, o1 + hH) if big else None) if '南の入口' in nm
                                     else ext_span(a, b, o1, o1 + hH, nm))
            L_, R_ = cs2 if cs2 else (L0_, R0_)
            hbs = sq_band(L_, R_, lambda s_, o1=o1, hH=hH: (o1, o1 + hH))
            heads += hbs
            hb = hbs[0] if hbs else None
            if hb:
                hs_log.append('%s：まぐさ %d×%d（%.2f m%s）' % (nm[:10], eD, hH, (R_ - L_) / 1000.0, '、柱から柱' if cs2 else ''))
        if o0 > 1.0 and (zb is None or o0 - zb > 60.0):
            sH = 240.0 if ('南の窓' in nm or '2階の南の窓' in nm or big) else 105.0
            fill = zb is not None and o0 - zb <= 300.0
            if fill:
                sH = o0 - zb
            cs2 = None if fill else ext_span(a, b, o0 - sH, o0, nm)
            L_, R_ = cs2 if cs2 else (L0_, R0_)
            sbs = sq_band(L_, R_, lambda s_, o0=o0, sH=sH: (o0 - sH, o0))
            sills += sbs
            sb = sbs[0] if sbs else None
            if sb:
                hs_log.append('%s：窓台 %d×%d（%.2f m%s）' % (nm[:10], eD, sH, (R_ - L_) / 1000.0, '、柱から柱' if cs2 else ''))
    members += heads + sills
    log.append('まぐさ %d・窓台 %d・開口の縦材 %d' % (len(heads), len(sills), len(jambs)))

    # 7・8. 縦の材の位置：柱の面（受け材）・開口の両脇（縦材）・柱のあいだの格子（間柱、柱の芯から @455）
    verts = [(c_, colW, '受け材') for c_ in cols_s] + [(x % W.L, sW, '縦材') for x in jambs]
    cs_ = sorted(cols_s)
    for i_, c0 in enumerate(cs_):
        c1 = cs_[i_ + 1] if i_ + 1 < len(cs_) else cs_[0] + W.L
        e0, e1 = c0 + colW / 2.0, c1 - colW / 2.0              # 受け材の縁から縁
        if e1 - e0 < 1.0:
            continue
        xs_ = []
        x = c0 + sP                                           # 合板910の継ぎ目が柱の芯と455の倍数に来る
        while x + sW / 2.0 < e1 - 100.0:
            xs_.append(x)
            x += sP
        last = xs_[-1] + sW / 2.0 if xs_ else e0
        if e1 - last > 395.0:                                 # 最後の残りが広ければ真ん中に一本
            xs_.append((last + e1) / 2.0)
        for x in xs_:
            verts.append((x % W.L, sW, '間柱'))

    def tidy(vs):
        """間柱を整える：ほかの縦の材と内のり100未満なら除き、内のり395を超える所には真ん中に足す"""
        def dist(a_, b_):
            return ((b_ - a_) % W.L)
        for _ in range(4):
            vs = sorted(vs, key=lambda v: v[0])
            keep = []
            for v in vs:
                if v[2] == '間柱' and any(o is not v and o[2] != '間柱' and
                                         min(dist(v[0], o[0]), dist(o[0], v[0])) - (v[1] + o[1]) / 2.0 < 100.0 for o in vs):
                    continue
                if v[2] == '間柱' and keep and keep[-1][2] == '間柱' and dist(keep[-1][0], v[0]) - sW < 100.0:
                    continue
                keep.append(v)
            vs = keep
            add = []
            for i__, v in enumerate(vs):
                w2 = vs[(i__ + 1) % len(vs)]
                clear = dist(v[0], w2[0]) - (v[1] + w2[1]) / 2.0
                if clear > 395.0 and clear < 3000.0 and not (v[2] == '受け材' and w2[2] == '受け材'):
                    n_ = int(clear // 395.0)
                    for m_ in range(1, n_ + 1):
                        add.append(((v[0] + v[1] / 2.0 + clear * m_ / (n_ + 1)) % W.L, sW, '間柱'))
            if not add:
                break
            vs = vs + add
        return vs
    verts = tidy(verts)

    ukezai, studs, bad = [], [], []
    built = []          # (s, 幅, 種類, [(z0, z1)])
    def occ_v(s_, w_, kind):
        if kind == '受け材':
            # 柱の芯の上は光の筋（対の梁のあいだ）なので、梁の芯（芯から±170）でも見て、上の材を取る
            u = {}
            c_iv = occ(s_)
            ctop = max([z1_ for z0_, z1_ in c_iv] or [0.0])
            for z0_, z1_ in c_iv:
                u[(round(z0_), round(z1_))] = (z0_, z1_)
            for d_ in (-170.0, 170.0):
                # 脇（梁の芯）では、芯で見た一番上の材より上の梁だけを取る（受け材を途中で切らない）
                for z0_, z1_ in occ(s_ + d_, only_sup=True):
                    if z0_ >= ctop - 1.0:
                        u[(round(z0_), round(z1_))] = (z0_, z1_)
            iv = sorted(u.values())
            m_ = []
            for z0_, z1_ in iv:
                if m_ and z0_ <= m_[-1][1] + 0.6:
                    m_[-1] = (m_[-1][0], max(m_[-1][1], z1_))
                else:
                    m_.append((z0_, z1_))
            return m_
        return occ(s_)
    def topped(s_):
        t_ = KB['roof_z'](roof, *(lambda q_: (q_.X, q_.Y))(W.at(s_, eD / 2.0)))
        o_ = occ(s_)
        return not (t_ is not None and o_ and t_ - o_[-1][1] > 200.0)

    def unslot(s_):
        """上に横の材が無い（光の筋の中）なら、梁の下へずらした位置。ずらせなければ None"""
        if topped(s_):
            return s_
        for d_ in (60.0, -60.0, 120.0, -120.0, 180.0, -180.0, 240.0, -240.0):
            if topped(s_ + d_):
                return s_ + d_
        return None
    moved = []
    for i_, (s_, w_, kind) in enumerate(list(verts)):
        if kind == '受け材':
            continue
        s2 = unslot(s_)
        if s2 is not None and abs(s2 - s_) > 0.5:
            verts[i_] = (s2 % W.L, w_, kind)
            moved.append('%s s%.0f→%.0f' % (kind, s_, s2))
    if moved:
        log.append('光の筋から梁の下へずらした縦の材 %d：%s' % (len(moved), '・'.join(moved[:6])))
        # ずらした先で近すぎる間柱を除く（足し直しはしない：光の筋の所は合板が梁から梁へ渡る）
        vs2 = sorted(verts, key=lambda v: v[0])
        keep = []
        for v in vs2:
            if v[2] == '間柱' and keep and ((v[0] - keep[-1][0]) % W.L) - (v[1] + keep[-1][1]) / 2.0 < 100.0:
                continue
            keep.append(v)
        verts = keep
        # ずらして広くなった所（内のり395超）に、梁の下に来る間柱を足す
        vs2 = sorted(verts, key=lambda v: v[0])
        add = []
        for i__, v in enumerate(vs2):
            w2 = vs2[(i__ + 1) % len(vs2)]
            clear = ((w2[0] - v[0]) % W.L) - (v[1] + w2[1]) / 2.0
            if 395.0 < clear < 3000.0 and not (v[2] == '受け材' and w2[2] == '受け材'):
                m_ = unslot(v[0] + v[1] / 2.0 + clear / 2.0)
                if m_ is not None and all(abs(((m_ - o[0]) + W.L / 2.0) % W.L - W.L / 2.0) - (sW + o[1]) / 2.0 >= 100.0
                                          for o in vs2 + add):
                    add.append((m_ % W.L, sW, '間柱'))
        if add:
            log.append('ずらして広くなった所に足した間柱 %d' % len(add))
        verts = verts + add
    for s_, w_, kind in verts:
        built.append((s_ % W.L, w_, kind, []))
        if cp_ and kind == '受け材':
            built[-1][3].append((0.0, 20000.0))     # 柱そのもの（作らない）
            continue
        oc = occ_v(s_, w_, kind)
        # 縦材はそれ自身の開口の縁に立つので、開口の内側にはっきり入る所だけ避ける（12-03：2階の南の窓の縦材が、
        # 下の南の入口の欄間の中に立っていた）
        ops = open_at(s_) if kind != '縦材' else [(o0, o1, nm) for a, b, o0, o1, nm in opens if a + sW <= s_ <= b - sW]
        top = KB['roof_z'](roof, *(lambda q_: (q_.X, q_.Y))(W.at(s_, eD / 2.0)))
        # 横の材のあいだ（空き）
        gaps = []
        prev = None
        for z0_, z1_ in oc:
            if prev is not None and z0_ - prev > 1.0:
                gaps.append((prev, z0_))
            prev = z1_ if prev is None else max(prev, z1_)
        if top is not None and prev is not None and top - prev > 200.0:
            bad.append('%s s%.0f：上の空き %.0f〜%.0f に横の材が無い' % (kind, s_, prev, top))
        for g0, g1 in gaps:
            # 開口と重なる空きは、開口の外の部分だけ（開口の上下はまぐさ・窓台で閉じているはず）
            pieces = [(g0, g1)]
            for o0, o1, nm in ops:
                nxt = []
                for p0, p1 in pieces:
                    if o1 <= p0 or o0 >= p1:
                        nxt.append((p0, p1))
                        continue
                    if o0 > p0:
                        nxt.append((p0, o0))
                    if o1 < p1:
                        nxt.append((o1, p1))
                pieces = nxt
            for p0, p1 in pieces:
                if p1 - p0 < 20.0:
                    continue
                # 両端が横の材に接しているか（開口の縁で止まる所は、窓台・まぐさが無い＝支え無し）
                lo_ok = any(abs(z1_ - p0) < 1.5 for z0_, z1_ in oc)
                hi_ok = any(abs(z0_ - p1) < 1.5 for z0_, z1_ in oc)
                if not (lo_ok and hi_ok):
                    bad.append('%s s%.0f：%.0f〜%.0f の%sが支えに接しない' % (kind, s_, p0, p1, '下' if not lo_ok else '上'))
                    continue
                sb = KB['stud_solid'](W, s_, w_, 0.0, eD, p0, p1)
                if sb:
                    (ukezai if kind == '受け材' else studs).append(sb)
                    built[-1][3].append((p0, p1))
    log.append('受け材 %d・間柱と縦材 %d' % (len(ukezai), len(studs)))
    for l_ in bad[:30]:
        log.append('  支え無し：' + l_)
    if len(bad) > 30:
        log.append('  ほか %d' % (len(bad) - 30))
    for l_ in hs_log:
        log.append('  ' + l_)
    # 間隔の確かめ：高さごとに、その高さを通る縦の材の内のりの空き（開口を挟む所は除く）。目安：芯で 455 以下＝内のり 395 以下
    wide, narrow = [], []
    for zc in (300.0, 1200.0, 2600.0, 3600.0, 4300.0, 5300.0, 6600.0, 7600.0):
        rows = sorted((s_, w_, kind) for s_, w_, kind, zz in built if any(z0_ <= zc <= z1_ for z0_, z1_ in zz))
        for (s0, w0, k0), (s1, w1, k1) in zip(rows[:-1], rows[1:]):
            clear = (s1 - w1 / 2.0) - (s0 + w0 / 2.0)
            if clear > 3000.0:
                continue                    # その高さに壁の無い所（大きな開口・帯など）
            if any(a < (s0 + s1) / 2.0 < b and o0 <= zc <= o1 for a, b, o0, o1, nm in opens):
                continue
            if k0 == '受け材' and k1 == '受け材':
                continue                    # 角の柱の二つの面
            if any(z0_ <= zc <= z1_ for d_ in (0.0, -170.0, 170.0) for z0_, z1_ in occ((s0 + s1) / 2.0 + d_)):
                continue                    # その高さは横の材（窓台、柱の所の対の梁・床梁など）で埋まっている
            if clear > 400.0:
                wide.append('z%.0f s%.0f〜%.0f（%s〜%s）：内のり %.0f' % (zc, s0, s1, k0, k1, clear))
            if clear < 100.0:
                narrow.append('z%.0f s%.0f〜%.0f（%s〜%s）：内のり %.0f' % (zc, s0, s1, k0, k1, clear))
    log.append('間隔：内のり400を超える所 %d・100未満の所 %d' % (len(wide), len(narrow)))
    # 横の材の両端の支え（12-02、ユーザー：横材が支えられていないのに気づいていない）。小口のすぐ先（6 mm）の、
    # 壁の厚さの手前・真ん中・奥 × 高さの下・真ん中・上の 9 点のうち、架構の部材かほかの壁の材の中にある点の数
    # 外壁の外の面より外へ出た横の材を、外の面で切る（12-04：南の妻の材が南東の角で東の壁の外へ96出ていた）
    ss_env = sorted(set([W.L * i / 1200.0 for i in range(1200)] +
                        [(c_ + d_) % W.L for c_, w_ in getattr(W, 'corners', []) for d_ in (-0.01, 0.01)]))
    env_pts = [W.at(sx_, eD) for sx_ in ss_env]
    env_ = rg.PolylineCurve([rg.Point3d(q.X, q.Y, 0.0) for q in env_pts + [env_pts[0]]])
    nclip = 0
    if env_.IsClosed:
        exv = rg.Extrusion.Create(env_, 12000.0, True)
        envb = exv.ToBrep() if exv else None
        if envb is not None:
            bbz = envb.GetBoundingBox(True)
            if bbz.Min.Z > -1.0:
                envb.Translate(rg.Vector3d(0, 0, -1000.0))
            else:
                envb.Translate(rg.Vector3d(0, 0, -1000.0 - bbz.Min.Z))
            for lst_ in (dodai, dosa, dosa2, obi, noki, band, heads, sills):
                for i_, x_ in enumerate(lst_):
                    bbx_ = x_.GetBoundingBox(True)
                    outside = False
                    # 材の頂点のどれかが外の面の外にあるか
                    vs_ = [v_.Location for v_ in x_.Vertices]
                    far_ = None
                    for v_ in vs_:
                        q_ = rg.Point3d(v_.X, v_.Y, 0.0)
                        if env_.Contains(q_, rg.Plane.WorldXY, 0.5) == rg.PointContainment.Outside:
                            ok_, t_ = env_.ClosestPoint(q_)
                            d_ = env_.PointAt(t_).DistanceTo(q_)
                            if d_ > 3.0 and (far_ is None or d_ > far_[0]):     # 角の丸みの折れ線の近似の分は見ない
                                far_ = (d_, t_)
                    if far_ is None:
                        continue
                    # いちばん外へ出た頂点が、どの外の面の線（近くの折れ線の辺）のいちばん外にあるかを見て、その線で切る
                    # （一つの平面。角では、越えた側の面で切る。丸みの材を細かく切らない）
                    qv_ = env_.PointAt(far_[1])
                    qf_ = None
                    for v_ in vs_:
                        q_ = rg.Point3d(v_.X, v_.Y, 0.0)
                        if q_.DistanceTo(qv_) < far_[0] + 1.0:
                            qf_ = q_
                            break
                    best_ = None
                    pts_ = [env_.Point(i) for i in range(env_.PointCount)]
                    ccw_ = env_.ClosedCurveOrientation(rg.Plane.WorldXY) == rg.CurveOrientation.CounterClockwise
                    for i in range(len(pts_) - 1):
                        a_, b_ = pts_[i], pts_[i + 1]
                        if a_.DistanceTo(qf_) > 600.0 and b_.DistanceTo(qf_) > 600.0:
                            continue
                        tv = rg.Vector3d(b_ - a_)
                        if tv.Length < 1e-6:
                            continue
                        tv.Unitize()
                        no_ = rg.Vector3d(tv.Y, -tv.X, 0.0) if ccw_ else rg.Vector3d(-tv.Y, tv.X, 0.0)   # 外向き
                        sd_ = (qf_ - a_) * no_
                        if best_ is None or sd_ > best_[0]:
                            best_ = (sd_, a_, tv, no_)
                    if best_ is None or best_[0] < 3.0:
                        continue
                    pl_ = rg.Plane(best_[1], best_[2], rg.Vector3d.ZAxis)
                    if pl_.Normal * best_[3] < 0:
                        pl_ = rg.Plane(best_[1], -best_[2], rg.Vector3d.ZAxis)
                    cut_ = rg.Box(pl_, rg.Interval(-3000, 3000), rg.Interval(-1000, 12000), rg.Interval(0, 3000)).ToBrep()
                    r_ = rg.Brep.CreateBooleanDifference(x_, cut_, TOL)
                    if r_ and len(r_) >= 1:
                        lst_[i_] = max(r_, key=lambda b_: b_.GetVolume())
                        nclip += 1
    log.append('外壁の外の面より外へ出ていて切った横の材 %d' % nclip)
    members = list(dodai) + list(dosa) + list(dosa2) + list(obi) + list(noki)

    # 西の柱の楔形の付け柱（ユーザー 12-03、案B）：柱は架構の向き（扇）に立ち、直線の壁に4〜8°斜め。外の角の一方だけが
    # 壁の線に乗り、もう一方は内に入る（k9で約22→k14で約45）。その三角を付け柱で埋め、付け柱の外の面を壁の線にそろえる。
    # 横材・合板・仕上げは壁の線のまま、材の端は付け柱の外の面とツラになる
    tsuke = []
    C0_ = rg.Point3d(KB['CX'], KB['CY'], 0.0)
    for sa_, sb_, ca_, cb_ in (getattr(W, 'wcols', None) or []):
        ds_ = []
        for p_ in (ca_, cb_):
            ok_, t_ = W.c.ClosestPoint(rg.Point3d(p_.X, p_.Y, 0.0))
            ds_.append(W.c.PointAt(t_).DistanceTo(rg.Point3d(p_.X, p_.Y, 0.0)))
        if max(ds_) < 2.0:
            continue
        pin, pon = (ca_, cb_) if ds_[0] > ds_[1] else (cb_, ca_)
        pin, pon = rg.Point3d(pin.X, pin.Y, 0.0), rg.Point3d(pon.X, pon.Y, 0.0)
        dv_ = rg.Vector3d(pin - C0_)
        dv_.Unitize()
        ln_ = rg.LineCurve(pin - dv_ * 500.0, pin + dv_ * 2000.0)
        xs_ = rg.Intersect.Intersection.CurveCurve(W.c, ln_, KB['TOL'], KB['TOL'])
        if not xs_ or xs_.Count == 0:
            continue
        pw = min((rg.Point3d(x_.PointA.X, x_.PointA.Y, 0.0) for x_ in xs_), key=lambda q_: q_.DistanceTo(pin))
        if pw.DistanceTo(pin) > 80.0:
            continue
        zt_ = None
        for b_ in obst:
            bb_ = b_.GetBoundingBox(True)
            if bb_.Max.Z - bb_.Min.Z < 800.0 or bb_.Min.Z > 500.0:
                continue
            if math.hypot(bb_.Center.X - pin.X, bb_.Center.Y - pin.Y) > 400.0:
                continue
            zt_ = bb_.Max.Z if zt_ is None else max(zt_, bb_.Max.Z)
        if zt_ is None:
            continue
        # 高さは壁の下地の上の端まで（合板が付く所。間柱の頭まで）
        zt_ = min(zt_, max([bb_.Max.Z for x_ in (dosa + dosa2 + band + heads + sills + noki + dodai + studs + ukezai)
                            for bb_ in [x_.GetBoundingBox(True)]
                            if bb_.Min.X - 700 < pin.X < bb_.Max.X + 700 and bb_.Min.Y - 700 < pin.Y < bb_.Max.Y + 700] or [zt_]))
        pl_ = rg.PolylineCurve([pon, pin, pw, pon])
        ex_ = rg.Extrusion.Create(pl_, zt_, True)
        if ex_ is None:
            continue
        bx_ = ex_.ToBrep()
        bbx = bx_.GetBoundingBox(True)
        if bbx.Min.Z < -1.0:
            bx_.Translate(rg.Vector3d(0, 0, -bbx.Min.Z))
        tsuke.append(bx_)
        log.append('  付け柱 k%.2f：厚さ %.0f、高さ 0〜%.0f' % (KB['k_of'](pin.X, pin.Y), pw.DistanceTo(pin), zt_))
    log.append('西の柱の楔形の付け柱 %d' % len(tsuke))

    allw = [(b_, b_.GetBoundingBox(True)) for b_ in list(obst) + members + band + heads + sills + ukezai + studs + tsuke]

    def inside_any(p_, self_):
        for b_, bb_ in allw:
            if b_ is self_:
                continue
            if bb_.Contains(p_) and b_.IsPointInside(p_, 0.5, False):
                return True
        return False
    unsup = []
    # 土台は立ち上がりの上に一面で載るので数えない。小口の先に何も無くても、端の下（縦材・柱など）に載っていれば支えあり
    for nm_, lst_ in (('胴差', dosa), ('2本目の胴差', dosa2), ('東の帯のまぐさ', obi), ('東の軒桁', noki),
                      ('低い帯の横材', band), ('まぐさ', heads), ('窓台', sills)):
        for b_ in lst_:
            vs_ = [v.Location for v in b_.Vertices]
            ss_ = [W.s_of(W.c.ClosestPoint(rg.Point3d(q_.X, q_.Y, 0))[1]) for q_ in vs_]
            if max(ss_) - min(ss_) > W.L / 2:
                ss_ = [x if x > W.L / 2 else x + W.L for x in ss_]
            bbb = b_.GetBoundingBox(True)
            for se_, dn_ in ((min(ss_), -1.0), (max(ss_), 1.0)):
                # 小口の面（材の向きを向いた平らな面）の上の9点を、面の外へ6 mm 出して見る（斜めに切った小口でも
                # 正しく見る、12-03：柱の角で斜めに切ると、壁の層に沿って見た点が柱の外に出ていた）
                _, Te_, _ = W.frame(se_ % W.L)
                Te_ = rg.Vector3d(Te_.X * dn_, Te_.Y * dn_, 0.0)
                Te_.Unitize()
                best_f = None
                dbg_f = ''
                for fi_ in range(b_.Faces.Count):
                    fc_ = b_.Faces[fi_]
                    ok_p, pl_ = fc_.TryGetPlane(0.5)
                    if not ok_p:
                        continue
                    nv_ = rg.Vector3d(pl_.Normal)
                    if fc_.OrientationIsReversed:
                        nv_ = -nv_
                    if nv_ * Te_ < 0.3:
                        continue
                    am_ = rg.AreaMassProperties.Compute(fc_.DuplicateFace(False))
                    if am_ is None:
                        continue
                    cs_ = W.s_of(W.c.ClosestPoint(rg.Point3d(am_.Centroid.X, am_.Centroid.Y, 0))[1])
                    if min(abs(cs_ - se_), abs(cs_ + W.L - se_), abs(cs_ - W.L - se_)) > 500.0:
                        continue
                    if best_f is None or am_.Area > best_f[2]:
                        best_f = (fc_, nv_, am_.Area, am_.Centroid)
                if best_f is not None:
                    fc_, nv_, _, cen_ = best_f
                    nf_in, nf_all = 0, 0
                    # 面の真ん中と、真ん中から角へ7割の点（切った面は大きな面の一部で、面の uv の格子は外に出る）
                    pts_f = [cen_]
                    for e__ in fc_.DuplicateFace(False).Edges:
                        for te in (0.2, 0.5, 0.8):
                            pts_f.append(cen_ + (e__.PointAt(e__.Domain.ParameterAt(te)) - cen_) * 0.7)
                    for pf_ in pts_f:
                        nf_all += 1
                        if inside_any(pf_ + nv_ * 6.0, b_):
                            nf_in += 1
                    dbg_f = ' 小口の面 %d/%d' % (nf_in, nf_all)
                    if nf_all >= 3 and nf_in >= max(3, int(0.6 * nf_all + 0.5)):
                        continue
                n_in = 0
                for d_ in (10.0, eD / 2.0, eD - 10.0):
                    q_ = W.at((se_ + dn_ * 6.0) % W.L, d_)
                    for fz in (0.15, 0.5, 0.85):
                        # 高さはその所の材の高さ（軒桁は屋根に沿う）：小口の少し内の断面の上下から
                        qi = W.at((se_ - dn_ * 20.0) % W.L, d_)
                        ln_ = rg.LineCurve(rg.Point3d(qi.X, qi.Y, bbb.Min.Z - 10), rg.Point3d(qi.X, qi.Y, bbb.Max.Z + 10))
                        ok_, cs_, ps_ = rg.Intersect.Intersection.CurveBrep(ln_, b_, 0.5)
                        zs_ = [p__.Z for p__ in (ps_ or [])]
                        za_, zb_ = (min(zs_), max(zs_)) if len(zs_) >= 2 else (bbb.Min.Z, bbb.Max.Z)
                        if inside_any(rg.Point3d(q_.X, q_.Y, za_ + (zb_ - za_) * fz), b_):
                            n_in += 1
                n_low = 0
                for d_ in (10.0, eD / 2.0, eD - 10.0):
                    q_ = W.at((se_ - dn_ * 30.0) % W.L, d_)
                    if inside_any(rg.Point3d(q_.X, q_.Y, bbb.Min.Z - 5.0), b_):
                        n_low += 1
                # 柱の表面に取り付く材（南北の妻の層は柱の外にあり、材は柱の外の面にボルトで留める、ユーザー 12-02）：
                # 端の近くで、材のすぐ内側（壁の層の内の面から 5 mm 内）に柱か梁がある
                n_back = 0
                for fz in (0.2, 0.5, 0.8):
                    q_ = W.at((se_ - dn_ * 60.0) % W.L, -5.0)
                    if inside_any(rg.Point3d(q_.X, q_.Y, bbb.Min.Z + (bbb.Max.Z - bbb.Min.Z) * fz), b_):
                        n_back += 1
                # 上の部材の下面に留める材（南の妻の1階の窓のまぐさは、2階の床梁の下面にかい木で留める、ユーザー 12-01）
                n_top = 0
                for d_ in (10.0, eD / 2.0, eD - 10.0):
                    q_ = W.at((se_ - dn_ * 30.0) % W.L, d_)
                    if inside_any(rg.Point3d(q_.X, q_.Y, bbb.Max.Z + 5.0), b_):
                        n_top += 1
                if n_in < 6 and n_low < 2 and n_back < 2 and n_top < 2:
                    q0 = W.at(se_ % W.L, 0.0)
                    unsup.append('%s k%.2f z%d〜%d の%s端（9点のうち %d%s、%s）' % (
                        nm_, KB['k_of'](q0.X, q0.Y), bbb.Min.Z, bbb.Max.Z, '左' if dn_ < 0 else '右', n_in, dbg_f,
                        '西' if q0.X < -19000 else '東'))
    log.append('横の材の小口で支えに当たらない所 %d' % len(unsup))
    for l_ in unsup[:30]:
        log.append('  ' + l_)
    for l_ in wide[:20]:
        log.append('  広い：' + l_)
    for l_ in narrow[:20]:
        log.append('  狭い：' + l_)
    # 同じ平面の細かい面をまとめる（12-03：直線のはずの材が、細かい面の集まりに見えていた）
    for l_ in (dodai, dosa, dosa2, obi, noki, band, heads, sills, ukezai, studs, tsuke):
        for x_ in (l_ or []):
            try:
                x_.MergeCoplanarFaces(TOL)
            except Exception:
                pass
    return dict(dodai=dodai, dosa=dosa, dosa2=dosa2, obi=obi, noki=noki, band=band, heads=heads, sills=sills,
                ukezai=ukezai, studs=studs, tsuke=tsuke), log


def _breps(v):
    out = []
    for x in (list(v) if v is not None else []):
        x = getattr(x, 'Value', x)
        if isinstance(x, rg.Brep):
            out.append(x)
        elif isinstance(x, rg.Extrusion):
            out.append(x.ToBrep())
    return out


log = VERSION + '\n入力 inner・roof・table が見えない'
dodai, dosa, dosa2, obi, noki = [], [], [], [], []
band, heads, sills, ukezai, studs = [], [], [], [], []
tsuke = []
if _RHINO and all(globals().get(n_) is not None for n_ in ('inner', 'roof', 'table')):
    try:
        _KB = _kabeji()
        _P = {n: float(globals().get(n, d)) for n, d in DEF.items()}
        _ks = _KB['_nums'](globals().get('k')) or [float(x) for x in range(8, 19)]
        _op = globals().get('openings') or _KB['OPEN_DEF']
        _res, _log = run(globals()['inner'], globals()['roof'], _breps(globals().get('obst')),
                         _KB['parse_table'](str(globals()['table'])), _ks, _op, _P)
        dodai, dosa, dosa2, obi, noki = _res['dodai'], _res['dosa'], _res['dosa2'], _res['obi'], _res['noki']
        band, heads, sills, ukezai, studs = _res['band'], _res['heads'], _res['sills'], _res['ukezai'], _res['studs']
        tsuke = _res['tsuke']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
