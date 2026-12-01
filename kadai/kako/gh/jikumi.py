# -*- coding: utf-8 -*-
#! python 3
VERSION = 'jikumi 2026-12-01 21:10'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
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
  （このあと：間柱@455・開口の縦材とまぐさ・窓台）

壁の線・開口の表・角の納め・部材の通る所の見方は、前の部品 kabeji.py の道具を使う（同じフォルダから読む）。

入力  inner（kabe の inner）・roof（yane の roof）・obst（kakou の plates・floors・girders・cols と tenjo の ply・edge）・
      table（kakou の table）・k・openings（無ければ kabeji の OPEN_DEF）
出力  dodai（土台）・log
"""
import io
import math
import os

HERE_DEF = '/Users/kida/Developer/atelier/kadai/kako/gh'
DEF = dict(eD=100.0, dH=105.0, dsTop=3170.0, dsH=240.0, dsMin=600.0, ds2Top=4700.0, obiTop=5950.0, nkH=150.0)     # 土台の奥行き（壁の下地の層）・高さ（一般的な土台の105、ユーザー 12-01）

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
    eD, dH = P['eD'], P['dH']
    STEP = KB['STEP']
    opens, wraps, s_on_radial, s_on_face = place_openings(KB, W, ks, opens_txt, log)
    if wraps and seam is None:
        # 継ぎ目をまたぐ開口があれば、どの開口にも掛からない所へ継ぎ目を移して作り直す
        iv = [(a, b) for a, b, z0, z1, nm in opens] + [(a, b) for a, b, z0, z1, nm in wraps]
        for i in range(400):
            s_ = W.L * i / 400.0
            if all(not (a - 300 <= s_ + sh <= b + 300) for a, b in iv for sh in (0.0, W.L)):
                return run(inner, roof, obst, sup, ks, opens_txt, P, seam=W.c.PointAtLength(s_))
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
    for s0, s1 in rr:
        b = KB['band_solid'](W, s0, s1, 0.0, eD, lambda s: (0.0, dH))
        if b:
            dodai.append(b)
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
        p_ = W.at(s_, 0.0)
        return math.hypot(p_.X - KB['CX'], p_.Y - KB['CY']) < R_E

    def member(name, where, z0, z1, zfn=None):
        """壁の層に沿う横の材：where(s) の所で、開口に当たらない所。部材とは欠き込む。返す：立体の列。
        zfn(s)→(z0, z1) を渡すと高さは壁に沿って変わる（屋根の面に沿う軒桁）。開口の判定は z0・z1 で"""
        def in_open(s_):
            return any(a - 1 <= s_ <= b + 1 and o0 < z1 - 0.5 and o1 > z0 + 0.5 for a, b, o0, o1, nm in opens)
        out, n_op = [], 0
        ok = []
        for i in range(n_s):
            w_ = where(S[i])
            op_ = in_open(S[i])
            if w_ and op_:
                n_op += 1
            ok.append(w_ and not op_)
        rd = runs(ok)
        if len(rd) > 1 and ok[0] and ok[-1]:
            rd[0] = (rd[-1][0], rd[0][1] + W.L)      # 壁の線の始まり（継ぎ目）をまたいで一続きに
            rd.pop()
        rd = [r_ for r_ in rd if r_[1] - r_[0] >= P['dsMin']]      # 角と開口のあいだの切れ端は作らない
        cnt[0] = 0
        for s0, s1 in rd:
            b0 = KB['band_solid'](W, s0, s1, 0.0, eD, zfn or (lambda s: (z0, z1)))
            if not b0:
                log.append('%s：s %.0f〜%.0f が作れない' % (name, s0, s1))
                continue
            # 角（北東・南東、妻が勝つ）をまたぐと、和が取れずに塊が二つ以上の一つの物になる。欠き込みの差が一つの塊しか
            # 返さず、東と北の分が落ちていた（12-01）。塊ごとに分ける
            lumps = list(b0.GetConnectedComponents() or []) or [b0]
            for b in lumps:
                out.append(notch(b, s0, s1))
        hz = ('%d×%d、上端 %d' % (eD, z1 - z0, z1)) if zfn is None else ('%d×%d、上端は屋根の面' % (eD, zfn(rd[0][0])[1] - zfn(rd[0][0])[0] if rd else 0))
        log.append('%s %d 本（%s）、長さの計 %.1f m。開口で切った所 %.1f m。部材の欠き込み %d' % (
            name, len(out), hz, sum(b - a for a, b in rd) / 1000.0, n_op * STEP / 1000.0, cnt[0]))
        return out

    cnt = [0]

    def notch(b, s0, s1, name='横の材'):
        if True:
            bb = b.GetBoundingBox(True)          # 架構の部材と重なる所を欠き込む
            for o_, ob_ in zip(obst, boxes):
                if not rg.BoundingBox.Intersection(bb, ob_).IsValid:
                    continue
                x_ = rg.Brep.CreateBooleanIntersection(b, o_, TOL)
                if not x_ or not any(q.IsSolid for q in x_):
                    continue
                d_ = rg.Brep.CreateBooleanDifference(b, o_, TOL)
                if d_ and len(d_) == 1:
                    b = d_[0]
                    cnt[0] += 1
                else:
                    log.append('%s：部材との重なりを欠き込めない（s %.0f〜%.0f）' % (name, s0, s1))
            if not b.IsValid:
                b.Repair(TOL)      # 欠き込みのあとの継ぎ目のずれで不正な立体になり、焼き付けで落ちた（12-01）
            if not b.IsValid:
                log.append('%s：s %.0f〜%.0f が不正な立体（直せない）' % (name, s0, s1))
            return b
    dosa = member('胴差', lambda s_: not in_gable(s_), P['dsTop'] - P['dsH'], P['dsTop'])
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
    noki = member('東の軒桁', east_only, 7800.0, 8200.0, zfn=_nk)
    return dict(dodai=dodai, dosa=dosa, dosa2=dosa2, obi=obi, noki=noki), log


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
if _RHINO and all(globals().get(n_) is not None for n_ in ('inner', 'roof', 'table')):
    try:
        _KB = _kabeji()
        _P = {n: float(globals().get(n, d)) for n, d in DEF.items()}
        _ks = _KB['_nums'](globals().get('k')) or [float(x) for x in range(8, 19)]
        _op = globals().get('openings') or _KB['OPEN_DEF']
        _res, _log = run(globals()['inner'], globals()['roof'], _breps(globals().get('obst')),
                         _KB['parse_table'](str(globals()['table'])), _ks, _op, _P)
        dodai, dosa, dosa2, obi, noki = _res['dodai'], _res['dosa'], _res['dosa2'], _res['obi'], _res['noki']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
