# -*- coding: utf-8 -*-
#! python 3
VERSION = 'tsuppari 2026-12-02 10:30'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
柱と柱のあいだのツッパリ（12-02の試み。ユーザー：胴差を柱とツラにして、柱と胴差でラーメンを成り立たせたい。
エスキスで「柱の間に金具で留めたツッパリ」と説明してある。無理がないなら）。
単位は mm、z＝0 が FL。run.py から走らせる。

置き方：
  東と西の壁の、柱と柱のあいだ（同じ妻の上の柱どうしは除く：妻は2階の床梁・耐風梁がもうラーメンを組んでいる）。
  外の面を、二本の柱の外の面の真ん中（壁の内の面の上の点）を結ぶ直線に置き、そこから室内へ奥行き tD。
  曲がった壁でも弦（まっすぐ）に通す（ユーザー案：外に沿う曲線は、別に曲がった副胴差で作る）。
  柱の芯から柱の芯までの箱を作り、架構の部材（柱・床梁・梁）を引いて、柱の側面（か床梁の側面）で止める。
  その高さに開口が掛かるあいだには作らない。

  胴差（dosa）           上端 3170、高さ 240：東と西
  2本目の胴差（dosa2）   上端 4700、高さ 240：東
  東の帯のまぐさ（obi）  5950〜6190：東
  低い帯の横材（band）   750〜990：西の、椅子の窓のあるあいだ

入力  jikumi と同じ（inner・roof・obst・table・k・openings）
"""
import io
import math
import os

HERE_DEF = '/Users/kida/Developer/atelier/kadai/kako/gh'
DEF = dict(tD=100.0)

try:
    import Rhino.Geometry as rg
    _RHINO = True
except Exception:
    _RHINO = False


def _jikumi():
    here = globals().get('HERE') or HERE_DEF
    g = {'__name__': '__jikumi__', 'HERE': here}
    exec(compile(io.open(os.path.join(here, 'jikumi.py'), encoding='utf-8').read(), 'jikumi.py', 'exec'), g)
    return g


MEMBERS = [('dosa', '胴差', 2930.0, 3170.0, 'EW'),
           ('dosa2', '2本目の胴差', 4460.0, 4700.0, 'E'),
           ('obi', '東の帯のまぐさ', 5950.0, 6190.0, 'E'),
           ('band', '低い帯の横材', 750.0, 990.0, 'Wchair')]


def run(inner, roof, obst, sup, ks, opens_txt, P):
    JK = _jikumi()
    KB = JK['_kabeji']()
    TOL = KB['TOL']
    log = []
    W = KB['Wall'](inner)
    ks = sorted(ks)
    opens, wraps, s_on_radial, s_on_face = JK['place_openings'](KB, W, ks, opens_txt, log)
    allop = opens + [(a, b - W.L, z0, z1, nm) for a, b, z0, z1, nm in wraps] + wraps
    kS, kN = ks[0], ks[-1]
    cols = []
    for k_ in ks:
        for side in ('W', 'E'):
            if side == 'W' and k_ in (kS, kN):
                continue
            v_ = s_on_radial(k_, side)
            if v_ is not None:
                cols.append((v_, k_, side))
    for k_ in (kS, kN):
        for v0 in sup.get(k_, []):
            v_ = s_on_face(k_, v0)
            if v_ is not None:
                cols.append((v_, k_, 'F'))
    cols.sort()
    boxes = [(b, b.GetBoundingBox(True)) for b in obst]
    tD = P['tD']
    out = {m[0]: [] for m in MEMBERS}
    rows = []
    for i_, (sa, ka, ta) in enumerate(cols):
        sb, kb, tb = cols[(i_ + 1) % len(cols)]
        if sb <= sa:
            sb += W.L
        if abs(ka - kb) < 0.05:
            continue                                   # 同じ妻の上（架構の面の中）
        sides = 'E' if 'E' in (ta, tb) else 'W'
        if ta == 'E' and tb == 'E':
            sides = 'E'
        elif ta == 'E' or tb == 'E':
            continue                                   # 東の角の柱から妻の柱へ：妻の側
        pa, pb = W.at(sa % W.L, 0.0), W.at(sb % W.L, 0.0)
        pa = rg.Point3d(pa.X, pa.Y, 0.0)
        pb = rg.Point3d(pb.X, pb.Y, 0.0)
        u = pb - pa
        L = u.Length
        u.Unitize()
        mid = (sa + sb) / 2.0
        qi, qo = W.at(mid % W.L, -10.0), W.at(mid % W.L, 0.0)
        nin = rg.Vector3d(qi.X - qo.X, qi.Y - qo.Y, 0.0)          # 室内の向き
        pl = rg.Plane(pa, u, rg.Vector3d.ZAxis)                     # x＝弦、y＝上、法線＝弦×上
        dz = (0.0, tD) if pl.ZAxis * nin > 0 else (-tD, 0.0)
        # 弦が壁の内の面からどれだけ内に入るか（曲がりの見え）
        sag = 0.0
        for j_ in range(1, 10):
            q_ = W.at((sa + (sb - sa) * j_ / 10.0) % W.L, 0.0)
            t_ = (rg.Point3d(q_.X, q_.Y, 0) - pa) * u
            foot = pa + u * t_
            sag = max(sag, foot.DistanceTo(rg.Point3d(q_.X, q_.Y, 0)))
        ang = math.degrees(math.acos(max(-1.0, min(1.0, abs(u * rg.Vector3d(math.cos(KB['theta'](ka)), math.sin(KB['theta'](ka)), 0))))))
        for key, nm, z0, z1, where in MEMBERS:
            if where == 'E' and sides != 'E':
                continue
            if where == 'Wchair':
                if sides != 'W' or not any(abs(o0 - 350.0) < 1 and abs(o1 - 750.0) < 1 and sa <= a_ and b_ <= sb
                                           for a_, b_, o0, o1, n_ in allop):
                    continue
            if any(a_ < sb - 150.0 and b_ > sa + 150.0 and o0 < z1 - 1.0 and o1 > z0 + 1.0 for a_, b_, o0, o1, n_ in allop):
                continue                               # その高さに開口が掛かる
            bx = rg.Box(pl, rg.Interval(0.0, L), rg.Interval(z0, z1), rg.Interval(*dz)).ToBrep()
            bb = bx.GetBoundingBox(True)
            cand = [b for b, b2 in boxes if bb.Min.X <= b2.Max.X and b2.Min.X <= bb.Max.X and bb.Min.Y <= b2.Max.Y
                    and b2.Min.Y <= bb.Max.Y and bb.Min.Z <= b2.Max.Z and b2.Min.Z <= bb.Max.Z]
            # 一つずつ引く（まとめて引くと、屋根の梁のような大きな部材で失敗した、12-02）。交わらないものは飛ばす
            pcs = [bx]
            skipped = 0
            for c_ in cand:
                nxt = []
                for p_ in pcs:
                    ok_, cv_, pt_ = rg.Intersect.Intersection.BrepBrep(p_, c_, TOL)
                    if not ok_ or (not cv_ and not c_.IsPointInside(p_.GetBoundingBox(True).Center, TOL, False)):
                        nxt.append(p_)
                        continue
                    d_ = rg.Brep.CreateBooleanDifference(p_, c_, TOL)
                    if d_ is None:
                        skipped += 1
                        nxt.append(p_)
                        continue
                    for r_ in d_:
                        nxt += list(r_.GetConnectedComponents() or []) or [r_]
                pcs = nxt
                if not pcs:
                    break
            if not pcs:
                log.append('%s k%.2f〜k%.2f：何も残らなかった' % (nm, ka, kb))
                continue
            if skipped:
                log.append('%s k%.2f〜k%.2f：引けなかった部材 %d' % (nm, ka, kb, skipped))
            big = max(pcs, key=lambda b: (rg.VolumeMassProperties.Compute(b).Volume if rg.VolumeMassProperties.Compute(b) else 0.0))
            big.Repair(TOL)
            vol = rg.VolumeMassProperties.Compute(big).Volume
            out[key].append(big)
            hit = sorted(set('%.0f〜%.0f' % (b2.Min.Z, b2.Max.Z) for b, b2 in boxes if b in cand and b2.Min.Z > 50.0))
            rows.append('%s k%.2f〜k%.2f（%s）：長さ約%.2f m、弦が内へ%.0f、柱に当たる角度%.0f°%s' % (
                nm, ka, kb, sides, vol / (tD * (z1 - z0)) / 1000.0, sag, 90.0 - ang if ang < 90 else 0.0,
                ('、柱のほかに当たる材 ' + '・'.join(hit)) if hit else ''))
    for key, nm, z0, z1, where in MEMBERS:
        log.append('%s %d（%d×%d、上端%d）' % (nm, len(out[key]), tD, z1 - z0, z1))
    log += ['  ' + r_ for r_ in rows]
    return out, log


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
dosa, dosa2, obi, band = [], [], [], []
if _RHINO and all(globals().get(n_) is not None for n_ in ('inner', 'roof', 'table')):
    try:
        _JK = _jikumi()
        _KB = _JK['_kabeji']()
        _P = {n: float(globals().get(n, d)) for n, d in DEF.items()}
        _ks = _KB['_nums'](globals().get('k')) or [float(x) for x in range(8, 19)]
        _op = globals().get('openings') or _KB['OPEN_DEF']
        _res, _log = run(globals()['inner'], globals()['roof'], _breps(globals().get('obst')),
                         _KB['parse_table'](str(globals()['table'])), _ks, _op, _P)
        dosa, dosa2, obi, band = _res['dosa'], _res['dosa2'], _res['obi'], _res['band']
        log = VERSION + '\n' + '\n'.join(_log)
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-800:])
