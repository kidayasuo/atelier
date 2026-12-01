# -*- coding: utf-8 -*-
#! python 3
VERSION = 'yane 2026-12-01 09:12'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
屋根（Rhino 8 Mac、Grasshopper の Python 3 スクリプト部品）。

屋根の面（梁の上端の面）を、案の名前と高さから作る。出力 roof を「架構」部品の roof につなぐ。
架構は本館の背骨の円の中心からの放射の線（kakou.py と同じ：架構kは u＝3(k−1) m、u は v＝0 の円弧の上で測る）。

架構の線ごとに、東の縁（v−0.9 の円弧）から軒先の線（eave）までの直線を引き、その両端の高さを案で決め、
直線を順に「直線でつなぐ」Loft で面にする。南北の端の架構の外へも gable だけ延ばす（端の梁の外の1本を覆う）。

案（kettei.md「A案・B案・C案」）：
  A：東の縁と軒をどれも水平（東 zE、軒 zW）。勾配は架構ごとに違い、架構のあいだは双一次（ねじれた）面。
  B：南西の辺（西の直線の軒）にかかる架構は A と同じく軒の高さ zW。それより北は、その境の架構の勾配のまま一定。
     境の架構 kB は入力で決めるか、無ければ軒の線の向きが k の最小の架構から3°以上変わる手前の架構。
  C：どこも勾配一定（円錐の面）。架構のあいだは平らな面（合板がねじれない）。勾配は入力 slope（°）か、
     kRef の架構で A と同じ勾配。どちらも無ければ、南西の辺の軒がどこも zW 以下になるいちばんゆるい勾配
     （気にするのは南西の辺の軒の高さだけ。北は上がってよい、ユーザー 11-11）。

入力  k（架構の番号、List）・eave（軒先の線＝屋根の面の縁、平面の曲線、Item）
      plan（'A'・'B'・'C'、Item、既定 'A'）
      zE（東の縁の梁の上端、8150）・zW（軒の梁の上端、4650）・vE（東の縁の v、m、0.9）
      kB（B案の境の架構）・slope（C案の勾配、°）・kRef（C案の勾配を取る架構）・gable（南北の端の外へ、mm、1000）
      outline（屋根の輪郭、閉じた平面の曲線、Item。11-29：案B、kabe.py の roofB）。渡すと、面を輪郭より一回り大きく作り
          （軒先の外へ MARGIN、南北は輪郭の外へ MARGIN の線を足す。gable は使わない）、輪郭で切り抜く。丸い角も屋根の縁になる
      band（棟のガラスの帯の作り方：'0'・'1'・'2'、Item。無ければ帯を作らない）・bandW（帯の幅、面に沿って mm、1600）
      bandK（案1・案2の基準の勾配を取る架構。無ければいちばんゆるい架構）
      sub（A案で、架構のあいだに足す放射の線の割り、既定 6。1 で前の形＝架構のあいだごとの双一次の面）：
          足す線も東の縁 zE から軒先の線 zW へ引く（kettei.md 11-18「試す」、11-30 に入れた）。軒先の線が曲がる所
          （スパン15）でも軒が水平になり、面は軒の膨らみへなめらかに持ち上がる。架構の線（梁の上端）は変わらない。
          出力 lines と table は架構の線だけ
      南北の端の架構より外（妻の軒の出・丸い角）は、端の架構の勾配のまま延ばす（12-01、ユーザー：軒の面は屋根の面の
          自然な延長に。前は外の線も軒先の線の延長まで引いていたので、北西では軒先の線が東の縁に近づき、k18の外で
          勾配が26.8°→38.9°に急になって反り上がって見えた）
出力  roof（屋根の面、Brep）・lines（架構ごとの線）・table（架構ごとの数、CSV の文字）・log
      bandSrf（帯の面、Brep）・bandEdge（帯の下の縁＝スリットの線、Curve）

棟のガラスの帯（11-25、見比べるための切り替え）：
  0（今）：帯の幅は面に沿って bandW で一定。勾配の急な北ほど下の縁が下がる。
  1：帯の下の縁を等高線にする（高さ zE − bandW·sin(基準の勾配) で水平）。屋根の面は変えない。勾配の急な架構ほど帯は狭い。
  2：帯の部分だけ、どの架構も基準の勾配の平面にする（幅 bandW で一定、下の縁は水平）。下の縁（スリット）で
     屋根の面が折れ、そこから西は軒まで直線。roof も折れた面になるので、架構の部品の梁の上端も折れる。
"""
import math

PITCH = 3000.0
CX, CY, RW = 194662.93237, -41348.26335, 205017.7
TH_S = math.atan2(-65173.47495 - CY, -8965.4788 - CX) % (2 * math.pi)
DEF = dict(zE=8150.0, zW=4650.0, vE=0.9, gable=1000.0)
MARGIN = 1500.0       # outline で切り抜くとき、面を輪郭より大きく作る量（mm）
TURN_DEG = 3.0        # B案の境：軒の線の向きが、最初の架構からこれ以上変わったら南西の辺の外


# ================================================================== 核（Rhino を使わない）
def theta(k):
    """架構kの向き（本館の背骨の円の中心から、u は v＝0 の円弧の上で測る）"""
    return TH_S - PITCH * (k - 1.0) / RW


def sw_frames(fr):
    """南西の辺（西の直線の軒）にかかる架構：南から、軒の線の向きが TURN_DEG 変わる手前まで"""
    out = []
    for f in fr:
        if f.get('ext'):
            continue                       # 南北の外へ延ばすための線は数えない
        if abs(f['turn']) < TURN_DEG:
            out.append(f)
        else:
            break
    return out or fr[:1]


def plan_heights(plan, fr, zE, zW, kRef=None, kB=None, slope=None):
    """架構ごとの両端の高さ。fr：k の小さい順の [dict(k, L, turn)]（L：東の縁から軒までの長さ mm、turn：軒の線の向きの
    最初の架構からの変化 °）。返す：[(zE_k, zW_k)] と、決めたこと（文字）"""
    note = ''
    if plan == 'A':
        return [(zE, zW) for _ in fr], 'A：東%.0f・軒%.0f（どれも水平）' % (zE, zW)
    if plan == 'C':
        if slope is not None:
            i = math.tan(math.radians(slope))
            note = '勾配%.2f°（入力）' % slope
        elif kRef is not None:
            ref = min([f for f in fr if not f.get('ext')], key=lambda f: abs(f['k'] - kRef))
            i = (zE - zW) / ref['L']
            note = '勾配%.2f°（k%g で A と同じ）' % (math.degrees(math.atan(i)), ref['k'])
        else:
            # 南西の辺の軒がどこも zW 以下になる、いちばんゆるい勾配（気にするのは南西の辺の軒の高さだけ。
            # 北は上がってよい：北の道は広く、向かいは大学、ユーザー 11-11）
            sw = sw_frames(fr)
            ref = min(sw, key=lambda f: f['L'])
            i = (zE - zW) / ref['L']
            note = '勾配%.2f°（南西の辺の軒がどこも%.0f以下：決めたのは k%g）' % (math.degrees(math.atan(i)), zW, ref['k'])
        return [(zE, zE - i * f['L']) for f in fr], 'C：東%.0f・' % zE + note
    if plan == 'B':
        if kB is None:
            kB = sw_frames(fr)[-1]['k']
            note = '（軒の線の向きから）'
        else:
            note = '（入力）'
        fb = min([f for f in fr if not f.get('ext')], key=lambda f: abs(f['k'] - kB))
        i = (zE - zW) / fb['L']
        out = [(zE, zW) if f['k'] <= fb['k'] + 1e-9 else (zE, zE - i * f['L']) for f in fr]
        return out, 'B：k%g までは軒%.0f、その北は勾配%.2f°一定%s' % (fb['k'], zW, math.degrees(math.atan(i)), note)
    raise ValueError('plan は A・B・C のどれか：%r' % plan)


def band_point(L, a, b, mode, W, sr):
    """架構の線（東の縁の高さ a、軒の高さ b、水平の長さ L）の上の帯の下の縁：(水平の距離 s、高さ z、面に沿った幅)。
    sr：基準の勾配（tan）。mode：'0'・'1'・'2'"""
    t = (a - b) / L
    if mode == '0':
        c = 1.0 / math.sqrt(1 + t * t)
        s = W * c
        return s, a - s * t, W
    cr = 1.0 / math.sqrt(1 + sr * sr)
    if mode == '1':
        drop = W * cr * sr
        s = drop / t
        return s, a - drop, math.hypot(s, drop)
    if mode == '2':
        s = W * cr
        return s, a - s * sr, W
    raise ValueError("band は '0'・'1'・'2' のどれか：%r" % mode)


# ================================================================== Rhino
try:
    import Rhino.Geometry as rg
    from Rhino.Geometry.Intersect import Intersection as _X
    _RHINO = True
except ImportError:
    _RHINO = False


def _in(name, default=None):
    v = globals().get(name)
    if v is None:
        return default
    if isinstance(v, (list, tuple)) and len(v) == 0:
        return default
    return v


def _raw(x):
    for _ in range(3):
        if hasattr(x, 'Value') and not isinstance(x, (str, int, float)):
            try:
                x = x.Value
                continue
            except Exception:
                pass
        break
    return x


def _f(x):
    x = _raw(x)
    try:
        return float(x)
    except Exception:
        return float(str(x).strip())


def _nums(v):
    if v is None:
        return []
    if isinstance(_raw(v), str):
        v = [_raw(v)]
    try:
        items = [_raw(x) for x in v]
    except TypeError:
        items = [_raw(v)]
    out = []
    for x in items:
        if isinstance(x, str):
            out += [float(q) for q in x.replace(',', ' ').replace(';', ' ').split()]
        else:
            out.append(_f(x))
    return out


def _num(name):
    v = _in(name)
    return _f(v) if v is not None else DEF[name]


def _curve(x, name):
    """入力を曲線に。型の指定（Type hint）が Curve でないと、Rhino の物の Guid が来るので、文書から曲線を取り出す"""
    x = _raw(x)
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
    raise ValueError('%s が曲線でない（%s）。入力の型（Type hint）を Curve に' % (name, type(x).__name__))


def _eave_hit(eave, th, rE):
    """架構の向き th の線（東の縁 rE から外へ）と軒の線の交わる所：(長さ L、点、交わる所の軒の線の向き)"""
    c, s = math.cos(th), math.sin(th)
    E = rg.Point3d(CX + rE * c, CY + rE * s, 0)
    F = rg.Point3d(CX + (rE + 40000) * c, CY + (rE + 40000) * s, 0)
    ev = _X.CurveCurve(rg.LineCurve(E, F), eave, 0.1, 0.1)
    best = None
    for x in ev or []:
        L = E.DistanceTo(x.PointA)
        if L > 1000 and (best is None or L < best[0]):
            tg = eave.TangentAt(x.ParameterB)
            best = (L, x.PointA, math.degrees(math.atan2(tg.Y, tg.X)))
    return E, best


def run():
    ks = sorted(_nums(_in('k')))
    eave = _in('eave')
    if not ks or eave is None:
        return None, '入力 k（架構の番号）と eave（軒先の線）が要る'
    plan = str(_raw(_in('plan', 'A'))).strip().upper()
    zE, zW, vE, gable = (_num(n) for n in ('zE', 'zW', 'vE', 'gable'))
    kRef = _in('kRef')
    kRef = _f(kRef) if kRef is not None else None
    kB = _in('kB')
    kB = _f(kB) if kB is not None else None
    slope = _in('slope')
    slope = _f(slope) if slope is not None else None
    rE = RW + vE * 1000.0
    flat = rg.Curve.ProjectToPlane(_curve(eave, 'eave'), rg.Plane.WorldXY)
    ext = flat.Extend(rg.CurveEnd.Both, 20000.0, rg.CurveExtensionStyle.Line)
    if ext is not None:
        flat = ext
    log = []
    outline = _in('outline')
    outline = rg.Curve.ProjectToPlane(_curve(outline, 'outline'), rg.Plane.WorldXY) if outline is not None else None
    if outline is not None and not outline.IsClosed:
        return None, 'outline（屋根の輪郭）が閉じていない'
    # 架構の線（南北の端の外に1本ずつ足す）：outline が無ければ端の架構から gable、あれば輪郭の外へ MARGIN
    if outline is None:
        dk = gable / PITCH * (RW / rE)          # 東の縁で gable 離れる k の差
        kk = [ks[0] - dk] + ks + [ks[-1] + dk]
    else:
        kq = []
        for i_ in range(401):
            q = outline.PointAtNormalizedLength(i_ / 400.0)
            th_ = math.atan2(q.Y - CY, q.X - CX)
            th_ += 2 * math.pi * round((TH_S - th_) / (2 * math.pi))
            kq.append(1.0 + (TH_S - th_) * RW / PITCH)
        mk = MARGIN / PITCH * (RW / rE)
        kk = [min(kq) - mk] + ks + [max(kq) + mk]
    fr = []
    turn0 = None
    for k_ in kk:
        E, hit = _eave_hit(flat, theta(k_), rE)
        if hit is None:
            return None, 'k%.2f：架構の線が軒先の線と交わらない' % k_
        L, W, ang = hit
        if turn0 is None and k_ >= ks[0]:
            turn0 = ang
        fr.append(dict(k=k_, L=L, E=E, W=W, ang=ang, ext=not (ks[0] <= k_ <= ks[-1])))
    for f in fr:
        d = (f['ang'] - (turn0 if turn0 is not None else f['ang']) + 90) % 180 - 90
        f['turn'] = d
    hs, note = plan_heights(plan, fr, zE, zW, kRef, kB, slope)
    log.append(note)
    # 南北の端の架構より外は、端の架構の勾配のまま（12-01）。長さは端の架構の長さ＋MARGIN（輪郭より大きく）
    real_ = [(f, h) for f, h in zip(fr, hs) if not f.get('ext')]
    endS = (real_[0][0]['L'], (real_[0][1][0] - real_[0][1][1]) / real_[0][0]['L'])
    endN = (real_[-1][0]['L'], (real_[-1][1][0] - real_[-1][1][1]) / real_[-1][0]['L'])

    def _out_line(kq, a_):
        """端の架構より外の放射の線（東の縁 a_ から端の架構の勾配で）。外でなければ None"""
        if outline is None or ks[0] <= kq <= ks[-1]:
            return None
        Le, ie = endS if kq < ks[0] else endN
        th_ = theta(kq)
        E_ = rg.Point3d(CX + rE * math.cos(th_), CY + rE * math.sin(th_), a_)
        Lr = Le + MARGIN
        return rg.LineCurve(E_, rg.Point3d(E_.X + Lr * math.cos(th_), E_.Y + Lr * math.sin(th_), a_ - ie * Lr)), ie
    band = _in('band')
    band = str(_raw(band)).strip() if band is not None else None
    if band is not None and band not in ('0', '1', '2'):
        return None, "band は '0'・'1'・'2' のどれか：%r" % band
    bW = _f(_in('bandW')) if _in('bandW') is not None else 1600.0
    sr = None
    if band in ('1', '2'):
        real = [(f, h) for f, h in zip(fr, hs) if not f.get('ext')]
        bK = _in('bandK')
        if bK is not None:
            f0, h0 = min(real, key=lambda q: abs(q[0]['k'] - _f(bK)))
        else:
            f0, h0 = min(real, key=lambda q: (q[1][0] - q[1][1]) / q[0]['L'])
        sr = (h0[0] - h0[1]) / f0['L']
        log.append('帯 案%s：基準の勾配 %.2f°（k%g）、幅 %.0f' % (band, math.degrees(math.atan(sr)), f0['k'], bW))
    elif band == '0':
        log.append('帯 案0（今）：面に沿って幅 %.0f で一定' % bW)
    lines, blines, bpts = [], [], []
    rows = ['k,L,zE,zW,slope_deg,eave_turn_deg' + (',band_s,band_z,band_w,band_drop' if band else '')]
    for f, (a, b) in zip(fr, hs):
        pE = rg.Point3d(f['E'].X, f['E'].Y, a)
        pW = rg.Point3d(f['W'].X, f['W'].Y, b)
        if outline is not None:
            # 軒先の外へ MARGIN だけ同じ勾配で延ばす（輪郭と面の縁が重ならないように。軒の高さは軒先の線の所で変わらない）
            r_ = (f['L'] + MARGIN) / f['L']
            pW = rg.Point3d(pE.X + (pW.X - pE.X) * r_, pE.Y + (pW.Y - pE.Y) * r_, a + (b - a) * r_)
        ol_ = _out_line(f['k'], a)
        if ol_ is not None:
            pW = ol_[0].PointAtEnd
            b = a - ol_[1] * f['L']          # table には軒先の線の所の高さ（端の架構の勾配で）
        row = '%.3f,%.0f,%.0f,%.0f,%.3f,%.2f' % (f['k'], f['L'], a, b, math.degrees(math.atan((a - b) / f['L'])), f['turn'])
        if band:
            bs, bz, bw = band_point(f['L'], a, b, band, bW, sr)
            if bs >= f['L']:
                return None, 'k%.2f：帯が軒まで届いてしまう（s %.0f ≥ L %.0f）' % (f['k'], bs, f['L'])
            r = bs / f['L']
            pB = rg.Point3d(pE.X + (pW.X - pE.X) * r, pE.Y + (pW.Y - pE.Y) * r, bz)
            bpts.append(pB)
            blines.append(rg.LineCurve(pE, pB))
            row += ',%.0f,%.0f,%.0f,%.0f' % (bs, bz, bw, a - bz)
            if band == '2':
                lines.append(rg.PolylineCurve([pE, pB, pW]))
            else:
                lines.append(rg.LineCurve(pE, pW))
        else:
            lines.append(rg.LineCurve(pE, pW))
        rows.append(row)
    # A案：架構のあいだに放射の線を足して Loft する（11-30）
    sub = int(round(_f(_in('sub')))) if _in('sub') is not None else 6
    llines = list(lines)
    if plan == 'A' and sub > 1:
        llines, n_add = [], 0
        for i_, (f, ln_) in enumerate(zip(fr, lines)):
            llines.append(ln_)
            if i_ + 1 >= len(fr):
                break
            k0, k1 = f['k'], fr[i_ + 1]['k']
            for m_ in range(1, sub):
                kq_ = k0 + (k1 - k0) * m_ / float(sub)
                ol_ = _out_line(kq_, zE)
                if ol_ is not None:
                    llines.append(ol_[0])
                    n_add += 1
                    continue
                E_, hit_ = _eave_hit(flat, theta(kq_), rE)
                if hit_ is None:
                    continue
                L_, W_, ang_ = hit_
                pE = rg.Point3d(E_.X, E_.Y, zE)
                pW = rg.Point3d(W_.X, W_.Y, zW)
                if outline is not None:
                    r_ = (L_ + MARGIN) / L_
                    pW = rg.Point3d(pE.X + (pW.X - pE.X) * r_, pE.Y + (pW.Y - pE.Y) * r_, zE + (zW - zE) * r_)
                llines.append(rg.LineCurve(pE, pW))
                n_add += 1
        log.append('A案：架構のあいだに放射の線を %d 本足した（割り %d）。軒先の線の上で軒は水平' % (n_add, sub))
    lofts = rg.Brep.CreateFromLoft(llines, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not lofts or len(lofts) != 1:
        return None, 'Loft ができない（%d）' % (len(lofts) if lofts else 0)
    roof = lofts[0]
    if outline is not None:
        # 輪郭で切り抜く：輪郭を鉛直に押し出した面で割り、輪郭の内の一枚を残す
        lo = outline.DuplicateCurve()
        lo.Translate(rg.Vector3d(0, 0, -10000))
        cutter = rg.Surface.CreateExtrusion(lo, rg.Vector3d(0, 0, 40000)).ToBrep()
        parts = roof.Split(cutter, 0.1)
        keep = []
        for pc in parts or []:
            am = rg.AreaMassProperties.Compute(pc)
            if am is None:
                continue
            c_ = am.Centroid
            if outline.Contains(rg.Point3d(c_.X, c_.Y, 0), rg.Plane.WorldXY, 0.1) == rg.PointContainment.Inside:
                keep.append(pc)
        # Loft の面が架構のあいだごとの面からなるので、内の部分は何枚かに分かれる。つなぎ直して一つに
        jn = rg.Brep.JoinBreps(keep, 0.1) if keep else None
        if not jn or len(jn) != 1:
            return None, '屋根を輪郭で切り抜けない（分かれた %d 枚、内に %d 枚、つないで %d）' % (
                len(parts) if parts else 0, len(keep), len(jn) if jn else 0)
        roof = jn[0]
        log.append('屋根を輪郭（outline）で切り抜いた：面積（斜めの面）%.1f m²' % (rg.AreaMassProperties.Compute(roof).Area / 1e6))
    bandSrf, bandEdge = None, None
    if band:
        bl = rg.Brep.CreateFromLoft(blines, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
        if bl and len(bl) == 1:
            bandSrf = bl[0]
        else:
            log.append('帯の面の Loft ができない')
        bandEdge = rg.PolylineCurve(bpts)
        drops = [a - p.Z for (a, b), p in zip(hs[1:-1], bpts[1:-1])]
        log.append('帯の下の縁の下がり：%.0f〜%.0f（南北の差 %.0f）' % (min(drops), max(drops), max(drops) - min(drops)))
    zs = [b for a, b in hs[1:-1]]
    log.append('軒の梁の上端：%.0f〜%.0f（架構 k%g〜k%g）。%s' % (min(zs), max(zs), ks[0], ks[-1],
               '南北の端の外へ %.0f' % gable if outline is None else '南北と軒先は輪郭で切る'))
    return dict(roof=roof, lines=lines, table='\n'.join(rows), bandSrf=bandSrf, bandEdge=bandEdge), '\n'.join(log)


globals().update(locals())
log = VERSION + '\n部品は動いたが、入力 k が見えない'
bandSrf, bandEdge = None, None      # 帯を作らないとき・途中で返るときも出力の名前は残す
if _RHINO and 'k' in globals():
    _res, _log = run()
    log = VERSION + '\n' + _log
    if _res:
        roof, lines, table = _res['roof'], _res['lines'], _res['table']
        bandSrf, bandEdge = _res['bandSrf'], _res['bandEdge']
