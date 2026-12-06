# -*- coding: utf-8 -*-
"""略算：k15の梁と柱の頭を剛接合にしたときの結果（2026-12-06）。ピンの場合（kasaneawase_k15.md）との比較。

平面の骨組み（マトリックス変位法）。hikaku_1109.py のFrame を使う。
使い方：python3 gosetsu_k15.py 425   （梁のせいD（mm）、一様）
前提：E105-F300（梁も柱もE＝10,500 N/mm²）、梁の幅160×2、柱300角、荷重はkasaneawase_k15.md と同じ（長期）。
  梁の軸線は、上端（東8.10→西4.90 m）からD/2 下。柱はFL から梁の軸線まで。支点＝東0・内2.2・西13.48 m。
ケース（柱頭の梁との接合、柱脚、水平移動）：
  ピン：梁と柱の頭はピン。東・西の柱は柱脚固定、内の柱は両端ピンの棒（hikaku_1109 と同じ）
  剛・脚ピン：梁と柱の頭は剛。3本とも柱脚ピン
  剛・脚固定：梁と柱の頭は剛。3本とも柱脚固定
  水平移動は、既定で自由。拘束（屋根の水平構面が止める想定）は、東の柱頭の水平移動を止める。
"""
import math
import sys
import numpy as np
import hikaku_1109 as H

H.E = 10.5e6
COL = 0.30
GAM = 5.5
B = 0.32
ROOF = 0.84 * 3.0
P, SP_ = 8.5, 6.2
TOPE, TOPW, SW, SI = 8.10, 4.90, 13.48, 2.20
SPOT = 14.41     # 西の先
FB = 11e3


def build(D, case, restrain):
    H.E = 10.5e6
    m = (TOPW - TOPE) / SW
    sec = math.sqrt(1 + m * m)
    zc = lambda s: TOPE + m * s - D / 2
    F = H.Frame()
    stops = sorted({0.0, SI, SP_, SW, SPOT})
    xs = []
    for a, b in zip(stops[:-1], stops[1:]):
        n = max(2, int(math.ceil((b - a) / 0.25)))
        xs += [a + (b - a) * i / n for i in range(n)]
    xs.append(SPOT)
    ids = [F.node(x, zc(x)) for x in xs]
    w = ROOF + GAM * B * D * sec
    for (a, ia), (b, ib) in zip(zip(xs[:-1], ids[:-1]), zip(xs[1:], ids[1:])):
        F.elem(ia, ib, B * D, B * D ** 3 / 12, tag='beam')
        for q in (ia, ib):
            F.P.setdefault(q, np.zeros(3)); F.P[q][1] -= w * (b - a) / 2
    q = ids[xs.index(min(xs, key=lambda x: abs(x - SP_)))]
    F.P.setdefault(q, np.zeros(3)); F.P[q][1] -= P
    A, I = COL * COL, COL ** 4 / 12
    tags = {}
    for s, kind in ((0.0, 'E'), (SI, 'I'), (SW, 'W')):
        top = ids[xs.index(min(xs, key=lambda x: abs(x - s)))]
        x, z = F.N[top]
        base = F.node(x, 0.0)
        if case == 'pin':
            if kind == 'I':
                F.fix[base] = [0, 1]
                F.elem(base, top, A, I, hinge=(True, True), tag='post')
            else:
                F.fix[base] = [0, 1, 2]
                F.elem(base, top, A, I, hinge=(False, True), tag='col')
        elif case == 'rigid_pin':
            F.fix[base] = [0, 1]
            F.elem(base, top, A, I, hinge=(True, False), tag='col')
        else:
            F.fix[base] = [0, 1, 2]
            F.elem(base, top, A, I, hinge=(False, False), tag='col')
        tags[kind] = (len(F.el) - 1, top, base)
    if restrain:
        F.fix[tags['E'][1]] = [0]
    return F, xs, ids, tags


def run(D, case, restrain=False):
    F, xs, ids, tags = build(D, case, restrain)
    F.solve()
    Z = B * D * D / 6
    Zc = COL ** 3 / 6
    mb = []
    for e in F.el:
        if e['tag'] == 'beam':
            mb += [(e['i'], -e['f'][2]), (e['j'], e['f'][5])]    # 梁の曲げ（下端引張り正）：左端は−f、右端は＋f
    # 内の柱の上の梁の曲げ（右側の要素の左端）
    iI = tags['I'][1]
    MB = min(v for i, v in mb if i == iI)
    Mpos = max(v for i, v in mb)
    Mneg = min(v for i, v in mb)
    sig = max(abs(v) for i, v in mb) / Z / 1e3
    i0, i1 = tags['I'][1], tags['W'][1]
    x0, x1 = xs[ids.index(i0)], xs[ids.index(i1)]
    w0, w1 = F.u[3 * i0 + 1], F.u[3 * i1 + 1]
    dmax = max(-(F.u[3 * i + 1] - (w0 + (x - x0) / (x1 - x0) * (w1 - w0))) for x, i in zip(xs, ids) if x0 <= x <= x1)
    L = x1 - x0
    col = {}
    for k, (t, top, base) in tags.items():
        f = F.el[t]['f']
        col[k] = dict(N=-f[0], Mbase=f[2], Mtop=f[5], sway=F.u[3 * top], h=F.N[top][1])
    cmax = max(max(abs(c['Mbase']), abs(c['Mtop'])) for c in col.values())
    return dict(MB=MB, Mpos=Mpos, Mneg=Mneg, sig=sig, r_bend=sig / (FB / 1e3), dmax=dmax * 1e3, lim=L / 250 * 1e3,
                r_defl=2 * dmax / (L / 250), col=col, cmax=cmax, r_col=cmax / Zc / FB)


NAMES = {'pin': 'ピン', 'rigid_pin': '剛・脚ピン', 'rigid_fix': '剛・脚固定'}

if __name__ == '__main__':
    D = float(sys.argv[1] if len(sys.argv) > 1 else 425) / 1000
    for restrain in (False, True):
        print('水平移動：%s' % ('拘束（東の柱頭）' if restrain else '自由'))
        for case in ('pin', 'rigid_pin', 'rigid_fix'):
            r = run(D, case, restrain)
            print('  %-8s M_B=%7.1f 正の最大%6.1f 曲げ比%.3f たわみ%5.1f mm 比%.3f ｜柱N東%+.0f内%+.0f西%+.0f kN、柱の最大M%.1f kN·m（M/Z／fb＝%.2f）、柱頭の水平移動東%.1f 西%.1f mm'
                  % (NAMES[case], r['MB'], r['Mpos'], r['r_bend'], r['dmax'], r['r_defl'],
                     r['col']['E']['N'], r['col']['I']['N'], r['col']['W']['N'], r['cmax'], r['r_col'],
                     r['col']['E']['sway'] * 1e3, r['col']['W']['sway'] * 1e3))
