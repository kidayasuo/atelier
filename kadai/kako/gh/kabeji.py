# -*- coding: utf-8 -*-
#! python 3
VERSION = 'kabeji 2026-12-04 00:30'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「壁の下地」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。単位は mm、z＝0 が FL。

壁の内の面の線（kabe の inner）・屋根の面（yane の roof）・架構の部材（kakou の plates・floors・girders・cols）・
架構の表（kakou の table）から、外壁の下地を作る（kettei.md の壁の節、ユーザー 11-27〜11-29）。

層（壁の内の面から外へ、kettei.md）：胴縁・間柱（0〜eD）／構造用合板 t12（eD〜eD＋tPly）／連続の断熱ネオマ66（112〜178）／
縦の通気胴縁15×45@455（178〜193）／横の胴縁15×45@455（193〜208）／大和張り（208〜238、一つの層で）。
外の層（断熱から大和張りまで）は東の壁には作らない（東は本館とのすき間に面する、壁150）。大和張りは FL より CLAD_BOT
下まで下げ（胴縁は FL から、11-30）、基礎の板金の外を覆う。上は屋根の面（梁の上端の面）まで。
断熱と大和張りは全周で一続き（ユーザー 11-30：スパンごとにやり直さない）：東の壁を除く外周を一枚の層で作り、開口と、
壁を貫く架構の部材（梁の延長など、入力 obst）の形を抜く。
衝突（11-30）：どの層も、入力 obst の部材と重なる所を抜く（obst には架構の部材と、天井の合板・縁の材をつなぐ）。

支えと力の流れ（11-29、ユーザー：材を置くときは力がどこへ流れるかを常に意識する）：
  ・胴縁（gH×eD）：平らで柱の間隔が3 m前後の壁（北・南の妻、西のまっすぐな部分、東の帯の下）。柱の外の面の外を、
    柱から柱へ水平に渡る。壁に直角の風は、合板→胴縁→柱（縦の梁）→下は基礎・上は屋根の水平構面
  ・間柱（sW×eD @sP）：曲線の壁（西の曲がり・南西と北西の角）、北西の斜めの壁、東の帯の上。下は一番下の胴縁、
    上は壁の頂部の材に載る。風は、合板→間柱→一番下の胴縁（基礎）と頂部の材（屋根の縁の材→梁）
  ・一番下の胴縁（z 0〜gH）：どの壁にも。立ち上がりの上に、埋め込みインサートで留める（土台の役）。扉の所で切る
  ・頂部の材（gH）：壁ぎわの縁の材の下面（屋根の面から tTop 下）に沿って、どの壁にも。間柱の上を受け、縁の材に留める。
    屋根の構造用合板は母屋と梁の上（11-30）で、その縁は縁の材の上に釘で留め、縁の材→頂部の材→壁の合板へ力を渡す
  ・開口：胴縁と間柱を切り、開口の上下に、柱から柱へ渡る胴縁（まぐさ・窓台）を足す。両脇に縦材（扉は一番下の胴縁の
    切った端の上にL字に立てる）。東の高窓の帯は、帯の上下の胴縁が帯の枠（柱にL形鋼で留める）
  ・架構の部材（梁・頭・桁・柱）が壁の層を通る所では、胴縁・間柱・合板を切る（北と南の妻では、外の梁が胴縁を兼ねる）

入力  inner（Crv、Item、kabe の inner）・roof（Brep、Item、yane の roof）・obst（Brep、List：kakou の plates・floors・
      girders・cols をまとめてつなぐ）・table（kakou の table、架構ごとの柱の位置）・k（架構の番号、List）
      openings（開口の表の文字、無ければ既定の表 OPEN_DEF）：一行に「面 a b z0 z1 名前」
        面 W・E：a b は架構の番号（k、小数）。その k の放射の線が壁に当たる所（W は西、E は東）
        面 N・S：a b は東の柱の芯からの距離 s（mm）で、北の妻（k の最大）・南の面（k の最小）の上
      eD（胴縁・間柱の奥行き、100）・gH（胴縁の高さ、60）・gP（胴縁の間隔、455）・sW（間柱の幅、60）・sP（間柱の間隔、455）
      tPly（合板の厚さ、12）・tTop（屋根の面から縁の材の下面まで、150。11-30 に174から）
出力  out（使わない）・girts（胴縁）・studs（間柱と開口の縦材）・ply（構造用合板）・ins（断熱）・battens（通気胴縁と横の胴縁）・
      clad（大和張り）・log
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
R_ECOL = RW + 1200.0        # 東の柱の芯（v−1.2）
TOL = 0.1
STEP = 50.0                 # 壁に沿って見る間隔（mm）。胴縁の端は、架構の部材からこの半分まで近づく
DEF = dict(eD=100.0, gH=60.0, gP=455.0, sW=60.0, sP=455.0, tPly=12.0, tTop=150.0)
# 開口の既定（11-29、kettei.md の西の窓の取捨。位置は育ち舎のモデル sodachiya.3dm の建具。東の帯の下は倉庫の扉と
# 遊戯室への出入り口だけ。キャットウォークの高さの東の窓は無くす、ユーザー 11-28）
OPEN_DEF = """
W 8.59 8.96 1000 2000 キッチン
W 9.04 9.96 1000 2000 キッチン
W 10.15 10.35 1000 2000 便所
W 10.50 10.77 0 2090 調理の職員の出入口（育ち舎 u28.5〜29.3、sodachiya/kettei/nishikan.md）
W 11.2 11.8 1800 2500 スパン11の明かり取り
W 8.59 8.96 3650 4050 2階の横長の窓
W 9.04 9.96 3650 4050 2階の横長の窓
W 10.04 10.96 3650 4050 2階の横長の窓
W 11.04 11.97 3650 4050 2階の横長の窓
W 12.40 12.60 350 750 椅子の窓
W 13.40 13.60 350 750 椅子の窓
W 14.40 14.60 350 750 椅子の窓
W 15.16 15.56 350 750 椅子の窓（読書）
W 16.10 16.90 0 2930 搬入の大戸（スパン16、北西の斜めの面、幅約3.6×高さ2.93（胴差の下、ユーザー 12-01）、外付けの上吊りの引き戸2枚、sodachiya/kettei/yugishitsu.md）
W 12.85 12.95 110 450 床に座った子ども用の低い窓（下端は土台105の上、ユーザー 12-01）
W 13.05 13.15 110 450 床に座った子ども用の低い窓（下端は土台105の上、ユーザー 12-01）
W 13.85 13.95 110 450 床に座った子ども用の低い窓（下端は土台105の上、ユーザー 12-01）
W 14.05 14.15 110 450 床に座った子ども用の低い窓（下端は土台105の上、ユーザー 12-01）
N 200 2050 350 750 椅子の窓（北の妻、内の柱の東の面まで）
S -300 2050 0 2185 南の入口（左は内の柱の面まで。上端は2185：無目が南東の角の柱の床梁の頭の膨らみの下を通る、ユーザー 12-03）
S -300 2050 2245 3170 南の入口の欄間（扉の上。上は南の外の床梁の先を南東の角の柱まで延ばしたもの、ユーザー 12-03）
S 3400 8400 800 2135 南の窓（まぐさ100×105を2階の床梁の頭の膨らみの下に通し、柱から柱へ、ユーザー 12-03）
S 1700 7800 4050 4460 2階の南の窓（上端は2本目の胴差の下、ユーザー 12-01）
E 8 18 4700 5950 東の高窓の帯（下端は2本目の胴差の上端、ユーザー 12-01）
E 8.06 12.0 0 4460 東の大きな開口（スパン8〜11、上端は2本目の胴差の下端で、胴差がまぐさを兼ねる、ユーザー 12-01。スパン11の階段への出入り口も含む）
E 14.50 14.80 0 2090 倉庫の扉（スパン14、幅0.9、ユーザー 12-01）
E 15.35 15.65 0 2090 倉庫の扉（スパン15、幅0.9、ユーザー 12-01）
E 16.18 16.88 0 2400 遊戯室への出入り口（スパン16）
E 17.60 17.90 0 2090 倉庫の扉（スパン17）
"""
CLAD_BOT = -250.0          # 大和張りの下の端（FL から）
OUT_LAYERS = [('ins', 112.0, 178.0), ('vb', 178.0, 193.0), ('hb', 193.0, 208.0), ('clad', 208.0, 238.0)]
E_BAND_TOP = 5950.0         # 東の帯の上は間柱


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
    return max(p.Z for p in ps) if ok and ps and len(ps) else None


def parse_table(txt):
    """kakou の table（CSV）から、架構ごとの柱の s（mm、東の柱の芯から）"""
    sup = {}
    lines = [l for l in str(txt).strip().splitlines() if l.strip()]
    if not lines:
        return sup
    head = lines[0].split(',')
    ik, isup = head.index('k'), head.index('sup')
    for l in lines[1:]:
        c = l.split(',')
        sup[float(c[ik])] = [float(x) for x in c[isup].split(';')]
    return sup


class Wall:
    """壁の内の面の線に沿った長さ s（mm）で、点・外向きの向き・区間の種類を引く"""

    def __init__(self, inner, seam=None):
        # ProjectToPlane は区間（直線・円弧）を一つの NURBS にまとめてしまう（11-29）。z を 0 へ移すだけにする
        c = inner.DuplicateCurve()
        c.Translate(rg.Vector3d(0, 0, -c.PointAtStart.Z))
        if not c.IsClosed:
            raise ValueError('inner（壁の内の面）が閉じていない')
        # 線の始まり（継ぎ目）を、開口の無い北西の斜めの壁の真ん中へ移す（開口が継ぎ目をまたがないように）。
        # seam（点）を渡されたら、そこへ（11-30：北西の斜めの壁にも搬入の大戸があった。run が開口の無い柱の所を選ぶ）
        if seam is not None:
            ok, t_ = c.ClosestPoint(seam)
            c = c.DuplicateCurve()
            c.ChangeClosedCurveSeam(t_)
        for sg in ([] if seam is not None else self._pieces(c)):
            if sg.IsLinear(1.0) and self._kind(sg) == 'stud':
                ok, t_ = c.ClosestPoint(sg.PointAtNormalizedLength(0.5))
                c = c.DuplicateCurve()
                c.ChangeClosedCurveSeam(t_)
                break
        self.c = c
        self.L = c.GetLength()
        self.ccw = c.ClosedCurveOrientation(rg.Plane.WorldXY) == rg.CurveOrientation.CounterClockwise
        self.segs = []
        s0 = 0.0
        pcs = list(self._pieces(c))
        for sg in pcs:
            ln = sg.GetLength()
            self.segs.append((s0, s0 + ln, self._kind(sg)))
            s0 += ln
        # 角（壁の線が45°より大きく折れる所）。東の壁（大きな円弧）と出会う角では、東でない側（南北の妻）が勝つ：
        # 妻の層を角の外まで延ばし、東の層は角から始める（ユーザー 11-30：角で材が斜めに結ばれていた）
        def _east(sg):
            ok, arc = sg.TryGetArc(1.0)
            return ok and arc.Radius > 100000.0
        self.corners = []
        s0 = 0.0
        for i_, sg in enumerate(pcs):
            s0 += sg.GetLength()
            nx = pcs[(i_ + 1) % len(pcs)]
            t1, t2 = sg.TangentAtEnd, nx.TangentAtStart
            if rg.Vector3d.VectorAngle(t1, t2) > math.radians(45.0):
                win = 'before' if _east(nx) else ('after' if _east(sg) else None)
                if win:
                    self.corners.append((s0 % self.L, win))

    @staticmethod
    def _pieces(c):
        if isinstance(c, rg.PolyCurve):
            d = c.DuplicatePolyCurve()
            d.RemoveNesting()
            return [d.SegmentCurve(i) for i in range(d.SegmentCount)]
        return list(c.DuplicateSegments()) or [c]

    def _kind(self, sg):
        """'girt'（胴縁）か 'stud'（間柱）。半径50 m より小さい弧と、架構に斜め（20〜70°）の直線は間柱"""
        ok, arc = sg.TryGetArc(TOL * 10)
        if ok and arc.Radius < 50000.0:
            return 'stud'
        a, b = sg.PointAtStart, sg.PointAtEnd
        m = sg.PointAtNormalizedLength(0.5)
        th = _th(m.X, m.Y)
        d = (math.cos(th), math.sin(th))
        u = (b.X - a.X, b.Y - a.Y)
        L = math.hypot(*u)
        if L < 1.0:
            return 'girt'
        ang = math.degrees(math.acos(min(1.0, abs(u[0] * d[0] + u[1] * d[1]) / L)))
        return 'stud' if 20.0 < ang < 70.0 else 'girt'

    def t(self, s):
        s = s % self.L
        ok, t_ = self.c.LengthParameter(s)
        return t_

    def s_of(self, t):
        return self.c.GetLength(rg.Interval(self.c.Domain.Min, t))

    def kind(self, s):
        s = s % self.L
        for a, b, k_ in self.segs:
            if a - 1e-6 <= s <= b + 1e-6:
                return k_
        return 'girt'

    def frame(self, s):
        """点・接線・外向き（平面）"""
        t_ = self.t(s)
        p = self.c.PointAt(t_)
        T = self.c.TangentAt(t_)
        n = rg.Vector3d(T.Y, -T.X, 0) if self.ccw else rg.Vector3d(-T.Y, T.X, 0)
        n.Unitize()
        return rg.Point3d(p.X, p.Y, 0), T, n

    def at(self, s, off):
        p, T, n = self.frame(s)
        return p + n * off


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


def _rounds(W):
    """壁の線の、短い曲がりの区間（角の丸み）の (s の始め, 終わり)。一度だけ作って W に持たせる"""
    r_ = getattr(W, '_rounds_', None)
    if r_ is None:
        r_ = []
        s0 = 0.0
        for sg in Wall._pieces(W.c):
            ln = sg.GetLength()
            if not sg.IsLinear(0.5) and ln < 6000.0:
                r_.append((s0, s0 + ln))
            s0 += ln
        try:
            W._rounds_ = r_
        except Exception:
            pass
    return r_


def _frame_ss(W, sa, sb):
    """sa〜sb の中で、架構の線（k が整数）を横切る所の s"""
    kf = lambda sx: k_of(W.at(sx, 0.0).X, W.at(sx, 0.0).Y)
    ka_, kb_ = kf(sa), kf(sb)
    out = []
    for kk in range(int(math.floor(min(ka_, kb_))) + 1, int(math.ceil(max(ka_, kb_)))):
        lo_, hi_ = sa, sb
        for _i in range(40):
            mid_ = (lo_ + hi_) / 2.0
            if (kf(mid_) - kk) * (ka_ - kk) > 0:
                lo_ = mid_
            else:
                hi_ = mid_
        out.append((lo_ + hi_) / 2.0)
    return sorted(out)


def _east_chord(W, s0, s1):
    """東の壁（半径100 mより大きい円弧）なら、柱と柱のあいだをまっすぐにした点の関数 (s, o)→点。ほかは None"""
    if s1 - s0 < 300.0:
        return None
    sub = W.c.Trim(W.t(s0), W.t(s1))
    if sub is None or sub.IsLinear(0.5):
        return None
    ch_ = rg.Line(sub.PointAtStart, sub.PointAtEnd)
    dev_ = ch_.DistanceTo(sub.PointAt(sub.Domain.Mid), True)
    if dev_ < 1e-6 or (s1 - s0) ** 2 / (8.0 * dev_) < 100000.0:
        return None
    ss_ = [s0] + _frame_ss(W, s0, s1) + [s1]
    ss_ = [x for i, x in enumerate(ss_) if i == 0 or x - ss_[i - 1] > 1.0]

    def f(s, o):
        for i in range(len(ss_) - 1):
            if s <= ss_[i + 1] + 1e-6 or i == len(ss_) - 2:
                a_, b_ = ss_[i], ss_[i + 1]
                t_ = (s - a_) / (b_ - a_) if b_ > a_ else 0.0
                pa, pb = W.at(a_, o), W.at(b_, o)
                return pa + (pb - pa) * t_
    f.ss = ss_
    return f


def _band_exact(W, s0, s1, o0, o1, zz, ext0, ext1):
    """band_solid の高さが一定のとき：壁の線の s0〜s1 を o0・o1 だけずらした2本の線で平面の形を作り、鉛直に押し出す"""
    z0, z1 = zz
    if z1 - z0 < 1.0:
        return None
    pl = rg.Plane.WorldXY
    # 壁の線の区切り（直線・円弧の継ぎ目）で分ける
    cuts = [s0, s1]
    for a_, b_, k_ in W.segs:
        for x_ in (a_, b_):
            for sh in (0.0, W.L, -W.L, 2 * W.L):
                if s0 + 1.0 < x_ + sh < s1 - 1.0:
                    cuts.append(x_ + sh)
    cuts = sorted(cuts)

    def piece(sa, sb, o):
        """sa〜sb の、層の内の面から o の線。壁の線をずらした線で合えばそれ（直線は直線、円弧は円弧）、
        合わなければ（ずれが変わる角の丸み）W.at を細かく通る滑らかな線"""
        # 確かめの点は両端の少し内側で（ちょうど角の s では、W.at が角の向こうの壁の向きになる、12-04）
        samp = [min(max(sa + (sb - sa) * i / 6.0, sa + 0.5), sb - 0.5) for i in range(7)]
        sub = W.c.Trim(W.t(sa), W.t(sb))
        ms = (sa + sb) / 2.0
        c = None
        if sub is not None and sub.IsLinear(0.5):
            # 壁の線がまっすぐな所：W.at の点がまっすぐ並べば、そのまま線（12-04：南の妻の材の外の面が、ずらした線の
            # 確かめに通らず細かい曲線になっていた）
            qa_, qb_ = W.at(samp[0], o), W.at(samp[-1], o)
            ln_ = rg.Line(rg.Point3d(qa_.X, qa_.Y, 0.0), rg.Point3d(qb_.X, qb_.Y, 0.0))
            if ln_.Length > 1.0 and all(ln_.DistanceTo(rg.Point3d(W.at(sx, o).X, W.at(sx, o).Y, 0.0), True) < 0.5 for sx in samp):
                ln_.Extend(samp[0] - sa, sb - samp[-1])     # 両端の0.5を延ばして、sa〜sb いっぱいに
                return rg.LineCurve(ln_)
        if sub is not None and not sub.IsLinear(0.5) and sb - sa > 300.0:
            # 東の壁（半径約206 mの円弧）は、柱と柱のあいだをまっすぐに：架構の線（柱の芯）の所で折れる折れ線
            # （ユーザー 12-03：直線であって欲しい。3 mで円弧とのずれ約4.5。前は細かい曲線で、面が細かく見えた）
            pa_, pb_, pm_ = sub.PointAtStart, sub.PointAtEnd, sub.PointAt(sub.Domain.Mid)
            ch_ = rg.Line(pa_, pb_)
            dev_ = ch_.DistanceTo(pm_, True)
            if dev_ > 1e-6 and (sb - sa) ** 2 / (8.0 * dev_) > 100000.0:
                kf = lambda sx: k_of(W.at(sx, 0.0).X, W.at(sx, 0.0).Y)
                ka_, kb_ = kf(sa), kf(sb)
                ss_ = [sa]
                for kk in range(int(math.floor(min(ka_, kb_))) + 1, int(math.ceil(max(ka_, kb_)))):
                    lo_, hi_ = sa, sb
                    for _i in range(40):
                        mid_ = (lo_ + hi_) / 2.0
                        if (kf(mid_) - kk) * (ka_ - kk) > 0:
                            lo_ = mid_
                        else:
                            hi_ = mid_
                    ss_.append((lo_ + hi_) / 2.0)
                ss_.append(sb)
                pts_ = [W.at(sx, o) for sx in sorted(ss_)]
                return rg.PolylineCurve([rg.Point3d(q.X, q.Y, 0.0) for q in pts_])
        if sub is not None and abs(sub.GetLength() - (sb - sa)) < 1.0:
            p_, T_, n_ = Wall.frame(W, ms)
            d = (W.at(ms, o) - p_) * n_
            cands = [sub.DuplicateCurve()] if abs(d) < 1e-6 else \
                [r[0] for r in (sub.Offset(pl, sg * d, TOL / 10.0, rg.CurveOffsetCornerStyle.Sharp) for sg in (1.0, -1.0))
                 if r and len(r) == 1]
            for c_ in cands:
                if all(c_.PointAt(c_.ClosestPoint(W.at(sx, o))[1]).DistanceTo(W.at(sx, o)) < 0.5 for sx in samp):
                    c = c_
                    break
        if c is None and sb - sa > 1500.0 and globals().get('DBG_FILE'):
            try:
                with open(DBG_FILE, 'a') as f_:
                    f_.write('interp sa %.1f sb %.1f o %.1f lin %s pa %s pb %s\n' % (sa, sb, o, sub.IsLinear(0.5) if sub else None,
                             W.at(sa, o), W.at(sb, o)))
            except Exception:
                pass
        if c is None:
            n_ = max(3, int(math.ceil((sb - sa) / 25.0)) + 1)
            pts = [W.at(sa + (sb - sa) * i / (n_ - 1.0), o) for i in range(n_)]
            pts = [rg.Point3d(q.X, q.Y, 0.0) for q in pts]
            t0_ = W.frame(sa + 0.5)[1]
            t1_ = W.frame(sb - 0.5)[1]
            c = rg.Curve.CreateInterpolatedCurve(pts, 3, rg.CurveKnotStyle.ChordSquareRoot, t0_, t1_)
            if c is None:
                return None
        return c

    def off(o):
        cs = [piece(cuts[i], cuts[i + 1], o) for i in range(len(cuts) - 1) if cuts[i + 1] - cuts[i] > 0.5]
        if not cs or any(x is None for x in cs):
            return None
        if len(cs) == 1:
            c = cs[0]
        else:
            j = rg.Curve.JoinCurves(cs, 0.5)
            if not j or len(j) != 1:
                return None
            c = j[0]
        for e_, end in ((ext0, rg.CurveEnd.Start), (ext1, rg.CurveEnd.End)):
            if e_ > 0.0:
                c2 = c.Extend(end, e_, rg.CurveExtensionStyle.Line)
                if c2 is None:
                    return None
                c = c2
        return c
    a, b = off(o0), off(o1)
    if a is None or b is None:
        return None
    for c in (a, b):
        c.Translate(rg.Vector3d(0, 0, z0 - c.PointAtStart.Z))
    b.Reverse()
    pc = rg.PolyCurve()
    for c in (a, rg.LineCurve(a.PointAtEnd, b.PointAtStart), b, rg.LineCurve(b.PointAtEnd, a.PointAtStart)):
        pc.Append(c)
    if not pc.IsClosed:
        return None
    fl = rg.Brep.CreatePlanarBreps(pc, TOL)
    if not fl or len(fl) != 1:
        return None
    x = fl[0].Faces[0].CreateExtrusion(rg.LineCurve(rg.Point3d(0, 0, z0), rg.Point3d(0, 0, z1)), True)
    if x is None or not x.IsSolid:
        return None
    if x.SolidOrientation == rg.BrepSolidOrientation.Inward:
        x.Flip()
    x.MergeCoplanarFaces(TOL)
    return x


def band_solid(W, s0, s1, o0, o1, zfn, ext0=0.0, ext1=0.0):
    """壁に沿って s0〜s1、壁の内の面から o0〜o1、高さは zfn(s)→(z0, z1)。断面は鉛直の長方形。
    角をまたぐときは角で二つに分け、勝つ側（南北の妻）を角の外へ o1 だけまっすぐ延ばす（11-30）。
    ext0・ext1：始め・終わりをその向きへまっすぐ延ばす長さ"""
    if s1 - s0 < 5.0:
        return None
    for c_, win in getattr(W, 'corners', []):      # 端が角の近く（STEP 以内）なら、端を角へそろえる
        for sh in (0.0, W.L, -W.L, 2 * W.L):
            cc = c_ + sh
            if abs(cc - s0) < STEP:
                s0 = cc
            if abs(cc - s1) < STEP:
                s1 = cc
    for c_, win in getattr(W, 'corners', []):
        for sh in (0.0, W.L, -W.L, 2 * W.L):
            cc = c_ + sh
            if s0 + 1.0 < cc < s1 - 1.0:
                # 勝つ側を角の外へ延ばす長さ：負ける側（東）の層の外の面まで。東の層が壁の線の内にある（jikumi の層、
                # 東は −eD）ときは延ばさない（12-03：南の妻の材が東の壁の外へ96出ていた）
                oth_ = getattr(W, 'off', None)
                ew_ = max(0.0, o1 + (oth_(cc + (1.0 if win == 'before' else -1.0)) if oth_ else 0.0))
                a_ = band_solid(W, s0, cc, o0, o1, zfn, ext0, ew_ if win == 'before' else 0.0)
                b_ = band_solid(W, cc, s1, o0, o1, zfn, ew_ if win == 'after' else 0.0, ext1)
                r_ = [x for x in (a_, b_) if x is not None]
                if len(r_) == 2:
                    u = rg.Brep.CreateBooleanUnion(r_, TOL)
                    if u and len(u) == 1:
                        return u[0]
                    m = r_[0].DuplicateBrep()       # 和が取れなければ、二つの塊を一つの物に
                    m.Append(r_[1])
                    return m
                return r_[0] if r_ else None
    # 端が角の丸み（短い曲がりの区間）に300より短く入るだけなら、丸みの始まりで止めて、その先はまっすぐ延ばす
    # （12-04、ユーザー：南の妻の材は直線であるべき。端の柱が丸みに84かかり、材の長い面が曲面になっていた）
    for ra_, rb_ in _rounds(W):
        for sh in (0.0, W.L, -W.L):
            a_, b_ = ra_ + sh, rb_ + sh
            if a_ < s0 < b_ and b_ - s0 < 300.0 and s1 > b_ + 300.0:
                ext0, s0 = ext0 + (b_ - s0), b_
            if a_ < s1 < b_ and s1 - a_ < 300.0 and s0 < a_ - 300.0:
                ext1, s1 = ext1 + (s1 - a_), a_
    zs_ = set()
    for i in range(7):
        z_ = zfn(s0 + (s1 - s0) * i / 6.0)
        zs_.add((round(z_[0], 1), round(z_[1], 1)))
    if len(zs_) == 1:                                # 高さが一定なら、壁の線そのもの（直線は直線、円弧は円弧）から作る（12-03：直線の材が細かい面の集まりだった）
        b_ = _band_exact(W, s0, s1, o0, o1, list(zs_)[0], ext0, ext1)
        if b_ is not None:
            return b_
    n_ = max(2, int(math.ceil((s1 - s0) / 200.0)) + 1)
    chord_ = _east_chord(W, s0, s1)
    sl_ = list(chord_.ss) if chord_ else [s0 + (s1 - s0) * i / (n_ - 1.0) for i in range(n_)]
    n_ = len(sl_)     # 東のまっすぐな材は、柱の所（折れ）と両端だけに断面：上下の面も平らに（12-04）
    secs = []
    for i in range(n_):
        s = sl_[i]
        p, T, n = W.frame(s)
        # 端の断面の向きは、端の少し内側の向きで（端が角にあると、角の向こうの壁の向きになり、端が斜めに切れた、11-30）
        if i == 0 or i == n_ - 1:
            _, T, n = W.frame(s + (0.5 if i == 0 else -0.5))
        z0, z1 = zfn(s)
        if z1 - z0 < 1.0:
            return None
        a, b = (chord_(s, o0), chord_(s, o1)) if chord_ else (p + n * o0, p + n * o1)
        secs.append(rg.PolylineCurve([a + rg.Vector3d(0, 0, z0), b + rg.Vector3d(0, 0, z0),
                                      b + rg.Vector3d(0, 0, z1), a + rg.Vector3d(0, 0, z1), a + rg.Vector3d(0, 0, z0)]))
    for e_, s_, first in ((ext0, s0, True), (ext1, s1, False)):
        if e_ > 0.0:
            sec = secs[0] if first else secs[-1]
            p, T, n = W.frame(s_ + (0.5 if first else -0.5))
            T.Unitize()
            mv = rg.Vector3d(T) * (-e_ if first else e_)
            sec2 = sec.DuplicateCurve()
            sec2.Translate(mv)
            if first:
                secs.insert(0, sec2)
            else:
                secs.append(sec2)
    return _loft(secs)


def stud_solid(W, s, w, o0, o1, z0, z1):
    """鉛直の材：壁に沿って幅 w、壁の内の面から o0〜o1、z0〜z1（箱で作る。押し出しは向きが下になることがあった、11-29）"""
    if z1 - z0 < 5.0:
        return None
    p, T, n = W.frame(s)
    T.Unitize()
    pl = rg.Plane(rg.Point3d(p.X, p.Y, 0), T, n)
    sz = 1.0 if pl.ZAxis.Z > 0 else -1.0
    a, b = sorted((sz * z0, sz * z1))
    return rg.Box(pl, rg.Interval(-w / 2, w / 2), rg.Interval(o0, o1), rg.Interval(a, b)).ToBrep()


def blocked_at(obst, boxes, x, y):
    """点 (x, y) の鉛直の線が架構の部材を通る高さの区間"""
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
        for c in cs or []:
            zs += [c.PointAtStart.Z, c.PointAtEnd.Z]
            zs.sort()
        for i in range(0, len(zs) - 1, 2):
            out.append((zs[i], zs[i + 1]))
    return out


def overlaps(iv, z0, z1):
    return any(a < z1 - 0.5 and b > z0 + 0.5 for a, b in iv)


def run(inner, roof, obst, sup, ks, opens_txt, P, seam=None):
    log = []
    W = Wall(inner, seam)
    ks = sorted(ks)
    kS, kN = ks[0], ks[-1]
    eD, gH = P['eD'], P['gH']
    log.append('壁の長さ %.1f m、区間 %d（間柱の区間 %.1f m）' % (
        W.L / 1000.0, len(W.segs), sum(b - a for a, b, k_ in W.segs if k_ == 'stud') / 1000.0))
    # 壁に沿って STEP ごとに：上の高さ（天井の合板の下面）・架構の部材の通る高さ（胴縁の芯・合板の芯で）
    n_s = int(W.L // STEP)
    S = [i * STEP for i in range(n_s)]
    boxes = [b.GetBoundingBox(True) for b in obst]
    top, blkG, blkP = [], [], []
    for s in S:
        q = W.at(s, eD / 2.0)
        z = roof_z(roof, q.X, q.Y)
        top.append((z - P['tTop']) if z is not None else None)
        blkG.append(blocked_at(obst, boxes, q.X, q.Y))
        qp = W.at(s, eD + P['tPly'] / 2.0)
        blkP.append(blocked_at(obst, boxes, qp.X, qp.Y))
    if any(t_ is None for t_ in top):
        log.append('屋根の面の無い所が %d（そこは壁を作らない）' % sum(1 for t_ in top if t_ is None))

    def top_at(s):
        i = int(round(s / STEP)) % n_s
        return top[i]

    # 開口（s0, s1, z0, z1, 名前）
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
        ok, t_ = W.c.ClosestPoint(p)
        if not ok or W.c.PointAt(t_).DistanceTo(p) > 400.0:
            return None
        return W.s_of(t_)

    opens, wraps = [], []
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
            log.append('開口「%s」：壁の上に置けない' % l.strip())
            continue
        sa, sb = min(sa, sb), max(sa, sb)
        if sb - sa > W.L / 2:
            wraps.append((sb, sa + W.L))
            log.append('開口「%s」：壁の線の始まりをまたぐ（作らない）' % l.strip())
            continue
        opens.append((sa, sb, z0, z1, ' '.join(c[5:]) or c[0]))
    log.append('開口 %d' % len(opens))

    def in_open(s, z0, z1):
        return any(a - 1 <= s <= b + 1 and o0 < z1 - 0.5 and o1 > z0 + 0.5 for a, b, o0, o1, nm in opens)

    # 柱の位置（壁に沿った s）：西・東は架構の線が壁に当たる所、北・南は表の柱の s
    cols = []
    for k_ in ks:
        for side in ('W', 'E'):
            if side == 'W' and k_ in (kS, kN):
                continue        # 南北の端の西の柱は、架構の線が壁に当たる所ではなく妻の上（表の柱の s、11-30 案A）
            s_ = s_on_radial(k_, side)
            if s_ is not None:
                cols.append(s_)
    for k_ in (kS, kN):
        for s_ in sup.get(k_, []):
            v = s_on_face(k_, s_)
            if v is not None:
                cols.append(v)
    cols = sorted(set(round(c_, 0) for c_ in cols))
    # 継ぎ目をまたぐ開口があれば、開口に掛からない柱の所（どの高さにも開口の無い所）へ継ぎ目を移して作り直す（11-30）
    if wraps and seam is None:
        iv = [(a, b) for a, b, z0, z1, nm in opens] + wraps
        def free(s_):
            return all(not (a - 300 <= s_ + sh <= b + 300) for a, b in iv for sh in (0.0, W.L))
        cand = [c_ for c_ in cols if free(c_)]
        if cand:
            pick = max(cand, key=lambda c_: (W.kind(c_) == 'girt', -abs(c_ - W.L / 2)))
            return run(inner, roof, obst, sup, ks, opens_txt, P, seam=W.c.PointAtLength(pick))
        log.append('継ぎ目を置ける柱が無い')

    # 下地の方式は柱と柱のあいだ（ベイ）ごとに一つ（ユーザー 11-30）：北と南の妻は直線なので全部胴縁（角の丸みが少し
    # 掛かっても、胴縁が壁の線に沿う）。それ以外は、ベイに曲線か斜めの区間が少しでもあれば全部間柱、無ければ胴縁
    bays = []
    cs_ = sorted(cols)
    for i_, a_ in enumerate(cs_):
        b_ = cs_[i_ + 1] if i_ + 1 < len(cs_) else cs_[0] + W.L
        if b_ - a_ < 1.0:
            continue
        m_ = W.c.PointAtLength(((a_ + b_) / 2.0) % W.L)
        km_ = k_of(m_.X, m_.Y)
        gable = abs(km_ - kS) < 0.2 or abs(km_ - kN) < 0.2
        n_ = 40
        has_stud = any(W.kind((a_ + (b_ - a_) * q_ / n_) % W.L) == 'stud' for q_ in range(1, n_))
        bays.append((a_, b_, 'girt' if gable or not has_stud else 'stud'))

    def bay_kind(s_):
        for a_, b_, k_ in bays:
            if a_ <= s_ <= b_ or a_ <= s_ + W.L <= b_:
                return k_
        return W.kind(s_)
    log.append('下地の方式（ベイごと）：胴縁 %d・間柱 %d' % (sum(1 for x in bays if x[2] == 'girt'),
                                                       sum(1 for x in bays if x[2] == 'stud')))

    def bay(sa, sb):
        lo = [c_ for c_ in cols if c_ <= sa + 1]
        hi = [c_ for c_ in cols if c_ >= sb - 1]
        a = lo[-1] if lo and sa - lo[-1] < 4500 else sa - 300
        b = hi[0] if hi and hi[0] - sb < 4500 else sb + 300
        return a, b

    def runs(ok):
        """ok の並び（S の番号ごと）から、続く区間の (s0, s1)"""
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

    girts, studs, ply = [], [], []
    smeta = []
    # ①胴縁：胴縁の区間に、一番下から gP ごと。東の帯より上は胴縁にしない
    zmax = max(t_ for t_ in top if t_ is not None)
    levels = []
    z = 0.0
    while z + gH < zmax:
        levels.append(z)
        z += P['gP']

    def girt_ok(i, z0, z1, any_kind=False):
        s = S[i]
        t_ = top[i]
        if t_ is None or z1 > t_ - gH:
            return False
        if not any_kind:
            if bay_kind(s) != 'girt':
                return False
            if in_east(s) and z0 >= E_BAND_TOP:
                return False        # 東の帯の上は間柱
        return not in_open(s, z0, z1) and not overlaps(blkG[i], z0, z1)

    east_s = [(a, b) for a, b, z0, z1, nm in opens if z0 == 4700.0 and z1 == E_BAND_TOP]

    def in_east(s):
        p = W.at(s, 0)
        return math.hypot(p.X - CX, p.Y - CY) < RW + 1100.0

    gmeta = []                              # 胴縁の区間（s0, s1, z0, z1）：端が支えに載るかを後で確かめる（11-30）
    for z in levels:
        for s0, s1 in runs([girt_ok(i, z, z + gH, any_kind=(z == 0.0)) for i in range(n_s)]):
            b = band_solid(W, s0, s1, 0.0, eD, lambda s, z=z: (z, z + gH))
            if b:
                girts.append(b)
                gmeta.append((s0, s1, z, z + gH))
    # 頂部の材：天井の合板の下面に沿って
    for s0, s1 in runs([top[i] is not None and not overlaps(blkG[i], top[i] - gH, top[i]) for i in range(n_s)]):
        b = band_solid(W, s0, s1, 0.0, eD, lambda s: (top_at(s) - gH, top_at(s)))
        if b:
            girts.append(b)
    # 開口のまぐさ・窓台：柱から柱へ（区間の種類によらず）
    for sa, sb, z0, z1, nm in opens:
        ba, bb_ = bay(sa, sb)
        for zz in ([z1] + ([z0 - gH] if z0 >= gH else [])):
            ok = [ba <= S[i] <= bb_ and top[i] is not None and zz + gH <= top[i] - gH and
                  not overlaps(blkG[i], zz, zz + gH) and not in_open(S[i], zz, zz + gH) for i in range(n_s)]
            for s0, s1 in runs(ok):
                b = band_solid(W, max(s0, ba), min(s1, bb_), 0.0, eD, lambda s, zz=zz: (zz, zz + gH))
                if b:
                    girts.append(b)
                    gmeta.append((max(s0, ba), min(s1, bb_), zz, zz + gH))
    # ②間柱：間柱の区間に sP ごと、東の帯の上も
    stud_s = []
    for a, b, k_ in bays:
        if k_ == 'stud':
            n_ = max(1, int(round((b - a) / P['sP'])))
            stud_s += [((a + (b - a) * i / n_) % W.L, 'all') for i in range(1, n_)]   # 柱の所には置かない
    for a, b in east_s:
        n_ = max(1, int(round((b - a) / P['sP'])))
        stud_s += [(a + (b - a) * i / n_, 'east') for i in range(n_ + 1)]
    # 開口の両脇の縦材
    jambs = []
    for sa, sb, z0, z1, nm in opens:
        if (sa, sb) in east_s:
            continue
        jambs += [(sa - P['sW'] / 2.0, max(z0, gH), z1), (sb + P['sW'] / 2.0, max(z0, gH), z1)]
    for s, mode in stud_s:
        i = int(round(s / STEP)) % n_s
        t_ = top[i]
        if t_ is None:
            continue
        z_lo = (E_BAND_TOP + gH) if mode == 'east' else gH
        z_hi = t_ - gH
        # 開口と架構の部材で切る
        cuts = [(o0 - (gH if o0 >= gH else 0), o1 + gH) for a, b, o0, o1, nm in opens if a - 30 <= s <= b + 30]
        cuts += blkG[i]
        segs = [(z_lo, z_hi)]
        for c0, c1 in sorted(cuts):
            nxt = []
            for a, b in segs:
                if c1 <= a or c0 >= b:
                    nxt.append((a, b))
                else:
                    if c0 > a:
                        nxt.append((a, c0))
                    if c1 < b:
                        nxt.append((c1, b))
            segs = nxt
        for a, b in segs:
            st = stud_solid(W, s, P['sW'], 0.0, eD, a, b)
            if st:
                studs.append(st)
                smeta.append((s - P['sW'] / 2.0, s + P['sW'] / 2.0, a, b))
    for s, z0, z1 in jambs:
        i = int(round(s / STEP)) % n_s
        if overlaps(blkG[i], z0, z1):
            continue
        st = stud_solid(W, s, P['sW'], 0.0, eD, z0, z1)
        if st:
            studs.append(st)
            smeta.append((s - P['sW'] / 2.0, s + P['sW'] / 2.0, z0, z1))
    # 胴縁の端の支え（11-30、ユーザー：両端が柱などに留まっていない胴縁が散見される）：端が柱・梁などの架構の部材か
    # 間柱・縦材に載っていなければ、端に縦材を足す（一番下の胴縁の上から頂部の材の下まで、開口と架構の部材で切る）。
    # 縦材は下は一番下の胴縁、上は頂部の材（または梁の側面）に留まり、胴縁の端を受ける
    supS = []
    for b_, bb_ in zip(obst, boxes):
        if bb_.Min.Z > zmax + 2000:
            continue
        ss_ = []
        for v_ in b_.Vertices:
            q_ = v_.Location
            ok_, t_ = W.c.ClosestPoint(rg.Point3d(q_.X, q_.Y, 0))
            if ok_ and W.c.PointAt(t_).DistanceTo(rg.Point3d(q_.X, q_.Y, 0)) < 700.0:
                ss_.append(W.s_of(t_))
        if ss_:
            ss_.sort()
            if ss_[-1] - ss_[0] > W.L / 2:
                ss_ = sorted(x if x > W.L / 2 else x + W.L for x in ss_)
            supS.append((ss_[0], ss_[-1], bb_.Min.Z, bb_.Max.Z))

    def supported(e, z0, z1):
        for a, b, za, zb in supS + smeta:
            if za <= z1 + 5 and zb >= z0 - 5:
                for sh in (0.0, W.L, -W.L):
                    if a - 15.0 <= e + sh <= b + 15.0:
                        return True
        return False
    n_add = 0
    for s0, s1, z0, z1 in gmeta:
        for e, inward in ((s0, 1.0), (s1, -1.0)):
            if supported(e, z0, z1):
                continue
            sc_ = e + inward * P['sW'] / 2.0
            i = int(round(sc_ / STEP)) % n_s
            t_ = top[i]
            if t_ is None:
                continue
            cuts = [(o0, o1) for a, b, o0, o1, nm in opens if a <= sc_ <= b] + blkG[i]
            segs = [(0.0 if z0 < gH else gH, t_ - gH)]
            for c0, c1 in sorted(cuts):
                nxt = []
                for a, b in segs:
                    if c1 <= a or c0 >= b:
                        nxt.append((a, b))
                    else:
                        if c0 > a:
                            nxt.append((a, c0))
                        if c1 < b:
                            nxt.append((c1, b))
                segs = nxt
            for a, b in segs:
                if not (a - 5 <= z0 and b + 5 >= z1):
                    continue                    # 胴縁の高さを含む区間だけ
                st = stud_solid(W, sc_, P['sW'], 0.0, eD, a, b)
                if st:
                    studs.append(st)
                    smeta.append((sc_ - P['sW'] / 2.0, sc_ + P['sW'] / 2.0, a, b))
                    n_add += 1
    n_left = sum(1 for s0, s1, z0, z1 in gmeta for e in (s0, s1) if not supported(e, z0, z1))
    log.append('胴縁の端の支え：縦材を %d 本足した（まだ支えの無い端 %d）' % (n_add, n_left))
    # ③構造用合板：上は天井の合板の下面、架構の部材が通る所はその下まで。開口は抜く
    def ply_hi(i):
        t_ = top[i]
        if t_ is None:
            return None
        lows = [a for a, b in blkP[i] if b > 0]
        return min([t_] + lows)

    his = [ply_hi(i) for i in range(n_s)]
    state = [None if h is None else round(h / 50.0) for h in his]
    i = 0
    cutters = []
    for sa, sb, z0, z1, nm in opens:
        c = band_solid(W, sa, sb, eD - 10.0, eD + P['tPly'] + 10.0, lambda s, z0=z0, z1=z1: (z0, z1))
        if c:
            cutters.append(c)
    while i < n_s:
        if state[i] is None:
            i += 1
            continue
        j = i
        while j + 1 < n_s and state[j + 1] is not None and abs(his[j + 1] - his[j]) < 150.0:
            j += 1
        s0 = S[i] - (STEP / 2 if i > 0 else 0)
        s1 = S[j] + (STEP / 2 if j < n_s - 1 else 0)
        b = band_solid(W, s0, s1, eD, eD + P['tPly'], lambda s: (0.0, his[min(n_s - 1, max(i, min(j, int(round(s / STEP)))))]))
        if b:
            hit = [c for c in cutters if rg.BoundingBox.Intersection(b.GetBoundingBox(True), c.GetBoundingBox(True)).IsValid]
            if hit:
                r_ = rg.Brep.CreateBooleanDifference([b], hit, TOL)
                if not r_:
                    # 一度に抜けないときは、一つずつ抜く（11-30：継ぎ目を移したら長い一枚になり、まとめては抜けなかった）
                    r_, miss = [b], 0
                    for c_ in hit:
                        nxt = []
                        for x_ in r_:
                            if not rg.BoundingBox.Intersection(x_.GetBoundingBox(True), c_.GetBoundingBox(True)).IsValid:
                                nxt.append(x_)
                                continue
                            d_ = rg.Brep.CreateBooleanDifference([x_], [c_], TOL)
                            if d_ is None:
                                nxt.append(x_)
                                miss += 1
                            else:
                                nxt += list(d_)
                        r_ = nxt
                    if miss:
                        log.append('合板：開口を %d 抜けない（%.1f〜%.1f m）' % (miss, s0 / 1000, s1 / 1000))
                ply += list(r_)
            else:
                ply.append(b)
        i = j + 1
    # ④外の層：東の壁を除く。断熱と大和張りは開口を抜いた層、通気胴縁は縦、横の胴縁は横に@455
    ins_, bat_, clad_ = [], [], []
    for nm_, o0, o1 in OUT_LAYERS:
        oc = (o0 + o1) / 2.0
        topL, blkL = [], []
        for i_s, s in enumerate(S):
            q = W.at(s, oc)
            z = roof_z(roof, q.X, q.Y)
            topL.append(z)
            blkL.append(blocked_at(obst, boxes, q.X, q.Y))
        okL = [topL[i] is not None and not in_east(S[i]) for i in range(n_s)]
        zb = CLAD_BOT if nm_ == 'clad' else 0.0     # 胴縁は FL から（11-30：FL より下は基礎のセルラーガラスと重なった）
        if nm_ in ('ins', 'clad'):
            cut_o = []
            for sa, sb, z0, z1, nm in opens:
                c = band_solid(W, sa, sb, o0 - 5.0, o1 + 5.0, lambda s, z0=z0, z1=z1: (z0, z1))
                if c:
                    cut_o.append(c)
            # 壁の線の始まり（北西の斜めの壁の中ほど）で切れないよう、作らない所（東の壁）から一周たどる
            i0 = next((m for m in range(n_s) if not okL[m]), 0)
            i = 0
            while i < n_s:
                if not okL[(i0 + i) % n_s]:
                    i += 1
                    continue
                j = i
                while j + 1 < n_s and okL[(i0 + j + 1) % n_s]:
                    j += 1
                s0 = S[i0] + i * STEP - STEP / 2
                s1 = S[i0] + j * STEP + STEP / 2
                xe = P['eD'] + P['tPly']     # 東の壁の下地と合板の外の面まで延ばして、東の壁の小口を覆う（妻が勝つ、11-30）
                b = band_solid(W, s0, s1, o0, o1, lambda s, i=i, j=j: (
                    zb, topL[(i0 + min(j, max(i, int(round((s - S[i0]) / STEP))))) % n_s]), xe, xe)
                if b:
                    hit = [c for c in cut_o if rg.BoundingBox.Intersection(b.GetBoundingBox(True), c.GetBoundingBox(True)).IsValid]
                    r_ = rg.Brep.CreateBooleanDifference([b], hit, TOL) if hit else None
                    (ins_ if nm_ == 'ins' else clad_).extend(list(r_) if r_ else [b])
                i = j + 1
        elif nm_ == 'vb':
            m_ = int(W.L // P['sP'])
            for q_ in range(m_):
                s = q_ * P['sP']
                i = int(round(s / STEP)) % n_s
                if not okL[i]:
                    continue
                segs = [(zb, topL[i])]
                for c0, c1 in sorted(blkL[i] + [(o_[2], o_[3]) for o_ in opens if o_[0] <= s <= o_[1]]):
                    nxt = []
                    for a, b in segs:
                        if c1 <= a or c0 >= b:
                            nxt.append((a, b))
                        else:
                            if c0 > a:
                                nxt.append((a, c0))
                            if c1 < b:
                                nxt.append((c1, b))
                    segs = nxt
                for a, b in segs:
                    st = stud_solid(W, s, 45.0, o0, o1, a, b)
                    if st:
                        bat_.append(st)
        else:
            z = zb
            while z + 45.0 < zmax + 600.0:
                ok = [okL[i] and z + 45.0 <= topL[i] and not overlaps(blkL[i], z, z + 45.0) and
                      not in_open(S[i], z, z + 45.0) for i in range(n_s)]
                for s0, s1 in runs(ok):
                    b = band_solid(W, s0, s1, o0, o1, lambda s, z=z: (z, z + 45.0))
                    if b:
                        bat_.append(b)
                z += P['gP']
    # ⑤衝突：どの層も、obst の部材と重なる所を抜く（11-30）
    mp_ = rg.MeshingParameters.FastRenderMesh

    def _mesh(b):
        m = rg.Mesh()
        for x in rg.Mesh.CreateFromBrep(b, mp_) or []:
            m.Append(x)
        return m
    obB = [(b, bb, _mesh(b)) for b, bb in zip(obst, boxes)]
    n_cut, n_fail = [0], []

    def _inside_any(m, pts):
        return any(m.IsPointInside(q, 0.5, True) for q in pts)

    def _overlap(mb, ob_m):
        # 重なり：片方の頂点が他方の中にある（触れているだけは数えない）
        # 貫くだけ（梁の延長が薄い層を通る）も拾うため、面どうしの交わりも見る（触れているだけなら、抜いても体積が減らない）
        if _inside_any(ob_m, list(mb.Vertices.ToPoint3dArray())) or _inside_any(mb, list(ob_m.Vertices.ToPoint3dArray())):
            return True
        x = rg.Intersect.Intersection.MeshMeshFast(mb, ob_m)
        return bool(x) and len(x) > 0

    def cut_all(lst, what):
        out = []
        for b in lst:
            bb = b.GetBoundingBox(True)
            bb2 = rg.BoundingBox(bb.Min + rg.Vector3d(1, 1, 1), bb.Max - rg.Vector3d(1, 1, 1))
            cand = [(o, om) for o, ob, om in obB if rg.BoundingBox.Intersection(bb2, ob).IsValid]
            hit = []
            if cand:
                mb = _mesh(b)
                hit = [o for o, om in cand if _overlap(mb, om)]
            if not hit:
                out.append(b)
                continue
            v0 = b.GetVolume()
            r_ = rg.Brep.CreateBooleanDifference([b], hit, TOL)
            if r_ is None:
                out.append(b)                  # 重ならない（触れているだけ）か、抜けない
                continue
            r_ = [x for x in r_ if x.IsSolid and abs(x.GetVolume()) > 1.0]
            v1 = sum(abs(x.GetVolume()) for x in r_)
            if not r_ or v1 > v0 * 1.001:
                n_fail.append(what)
                out.append(b)
                continue
            if v1 < v0 - 1.0:
                n_cut[0] += 1
            out += r_
        return out
    girts, studs, ply = cut_all(girts, '胴縁'), cut_all(studs, '間柱'), cut_all(ply, '合板')
    ins_, bat_, clad_ = cut_all(ins_, '断熱'), cut_all(bat_, '胴縁（外）'), cut_all(clad_, '大和張り')
    log.append('衝突：obst の部材と重なる所を抜いた %d（抜けなかった %d%s）' % (
        n_cut[0], len(n_fail), ('：' + '・'.join(sorted(set(n_fail)))) if n_fail else ''))
    log.append('胴縁 %d・間柱と縦材 %d・合板 %d・断熱 %d・通気胴縁と横の胴縁 %d・大和張り %d' % (
        len(girts), len(studs), len(ply), len(ins_), len(bat_), len(clad_)))
    return dict(girts=girts, studs=studs, ply=ply, ins=ins_, battens=bat_, clad=clad_), log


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
        elif isinstance(x, rg.Extrusion):
            out.append(x.ToBrep())
    return out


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
log = VERSION + '\n入力 inner・roof・obst・table が見えない'
if _RHINO and all(globals().get(n_) is not None for n_ in ('inner', 'roof', 'table')):
    try:
        _P = {}
        for _n, _d in DEF.items():
            _v = globals().get(_n)
            _P[_n] = float(getattr(_v, 'Value', _v)) if _v is not None else _d
        _ks = _nums(globals().get('k')) or [float(x) for x in range(8, 19)]
        _op = globals().get('openings')
        _op = str(getattr(_op, 'Value', _op)) if _op is not None else OPEN_DEF
        _tb = globals().get('table')
        _tb = str(getattr(_tb, 'Value', _tb))
        _res, _log = run(_geo(inner, 'inner', rg.Curve), _geo(roof, 'roof', rg.Brep), _breps(globals().get('obst')),
                         parse_table(_tb), _ks, _op, _P)
        girts, studs, ply = _res['girts'], _res['studs'], _res['ply']
        ins, battens, clad = _res['ins'], _res['battens'], _res['clad']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
