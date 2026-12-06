# -*- coding: utf-8 -*-
"""略算：k15の梁をたわみ角法で、手計算と同じ手順で解く（2026-12-06）。

手順と式は tawamikaku_k15.md。kasaneawase_k15.py（重ね合わせ法）・kakou.py の frame_check と数が合うことの確かめにも使う。
使い方：python3 tawamikaku_k15.py 415   （梁のせい D（mm）、一様）
前提は kasaneawase_k15.md と同じ（E105-F300、幅160×2、ピン接合、水平投影で解く）。
符号：材端モーメントは時計回りを正。梁の曲げ（下端引張りを正）は、左の端で M＝M_材端、右の端で M＝−M_材端。
"""
import math
import sys

E = 10.5e6
FB = 11e3
GAM = 5.5
B = 0.32
ROOF = 0.84 * 3.0
L1, L2, C = 2.2, 11.28, 0.93     # A-B、B-C、西の先の片持ち
P, A, BB = 8.5, 4.0, 7.28        # 吊り荷重とBからの距離（a）・Cからの距離（b）
TOPE, TOPW, LTOT = 8.10, 4.90, 13.48


def solve(D):
    m = (TOPW - TOPE) / LTOT
    cos2 = 1 / (1 + m * m)
    sec = math.sqrt(1 + m * m)
    EI = E * B * D ** 3 / 12 * cos2
    Z = B * D * D / 6
    w = ROOF + GAM * B * D * sec
    # 1. 固定端モーメント（時計回り正）
    C_BC = -w * L2 ** 2 / 12 - P * A * BB ** 2 / L2 ** 2
    C_CB = w * L2 ** 2 / 12 + P * A ** 2 * BB / L2 ** 2
    H1 = w * L1 ** 2 / 8                       # A端がピン：C_BA−C_AB/2
    MC_end = w * C * C / 2                     # 片持ちが節点Cへ与える材端モーメント（M_CB の値）
    # 2-3. φ＝EIθ（kN·m）で、節点Bと節点Cのつり合いを解く
    a11 = 3 / L1 + 4 / L2
    a12 = 2 / L2
    a22 = 4 / L2
    r1 = -(H1 + C_BC)
    r2 = MC_end - C_CB
    det = a11 * a22 - a12 * a12
    phiB = (r1 * a22 - a12 * r2) / det
    phiC = (a11 * r2 - a12 * r1) / det
    # 4. 材端モーメント
    M_BA = 3 / L1 * phiB + H1
    M_BC = 2 / L2 * (2 * phiB + phiC) + C_BC
    M_CB = 2 / L2 * (2 * phiC + phiB) + C_CB
    MB = M_BC                                  # 梁の曲げ（内の柱の上、負＝上端引張り）
    # 5. 検定の曲げ
    sig = abs(MB) / Z / 1e3
    # 6. 確かめ：θ_B を、単純梁の公式（荷重＋端モーメント）で出して比べる
    MCb = -MC_end                              # 梁の曲げ（Cの上）
    thB_formula = (w * L2 ** 3 / 24 + P * BB * (L2 ** 2 - BB ** 2) / (6 * L2) + (2 * MB + MCb) * L2 / 6) / EI
    # 7. たわみ（弦に対して、Bから x）：荷重の項＋端モーメントの項
    def y(x):
        yw = w * x * (L2 ** 3 - 2 * L2 * x * x + x ** 3) / (24 * EI)
        if x <= A:
            yp = P * BB * x * (L2 * L2 - BB * BB - x * x) / (6 * EI * L2)
        else:
            yp = P * A * (L2 - x) * (2 * L2 * x - x * x - A * A) / (6 * EI * L2)
        ym = (MB * x * (L2 - x) * (2 * L2 - x) + MCb * x * (L2 * L2 - x * x)) / (6 * EI * L2)
        return yw, yp, ym
    xs = [i * 0.01 for i in range(1, int(L2 * 100))]
    xd = max(xs, key=lambda x: sum(y(x)))
    parts = y(xd)
    dmax = sum(parts)
    lim = L2 / 250
    return dict(D=D, Z=Z, EI=EI, w=w, C_BC=C_BC, C_CB=C_CB, H1=H1, MC_end=MC_end, phiB=phiB, phiC=phiC,
                thB=phiB / EI, thB_formula=thB_formula, M_BA=M_BA, M_BC=M_BC, M_CB=M_CB, MB=MB, sig=sig,
                r_bend=sig / (FB / 1e3), xd=xd, parts=[v * 1e3 for v in parts], dmax=dmax * 1e3, lim=lim * 1e3,
                r_defl=2 * dmax / lim)


if __name__ == '__main__':
    for d in (sys.argv[1:] or ['400', '415', '425']):
        r = solve(float(d) / 1000.0)
        print('せい%s mm：C_BC=%.2f・C_CB=%.2f・H1=%.3f、φ_B=%.2f・φ_C=%.2f（kN·m）、M_BA=%.2f・M_BC=%.2f・M_CB=%.2f'
              % (d, r['C_BC'], r['C_CB'], r['H1'], r['phiB'], r['phiC'], r['M_BA'], r['M_BC'], r['M_CB']))
        print('  θ_B＝%.3e rad（公式で確かめ %.3e）、曲げ σ=%.2f N/mm² 比%.3f、たわみ %.1f mm（Bから%.2f m）→比%.3f'
              % (r['thB'], r['thB_formula'], r['sig'], r['r_bend'], r['dmax'], r['xd'], r['r_defl']))
