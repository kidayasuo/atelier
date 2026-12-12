# -*- coding: utf-8 -*-
"""略算：k15の梁を重ね合わせ法（余力法）で手計算と同じ手順で解く（2026-12-06）。

手順と式はkasaneawase_k15.md。kakou.pyのframe_check（マトリックス変位法）と比と数が合うことの確かめにも使う。
使い方：python3 kasaneawase_k15.py 415（梁のせいD（mm）、一様）
前提：E105-F300（E＝10,500・長期fb＝11.0 N/mm²）、幅160×2、ピン接合、水平投影で解く（EIにcos²α）。
座標sは東の柱から。支点＝東0・内2.2・西13.48 m、西の先の片持ち0.93 m、吊り荷重8.5 kN（s＝6.2）。
"""
import math
import sys

E = 10.5e6                 # kN/m²
FB = 11e3                  # kN/m²（長期）
GAM = 5.5                  # kN/m³
B = 0.32                   # 160×2
ROOF = 0.84 * 3.0          # kN/m（屋根の固定0.84 kN/m²×間隔3 m）
L, C, XB = 13.48, 0.93, 2.2
P, AP = 8.5, 6.2
TOPE, TOPW = 8.10, 4.90


def solve(D):
    m = (TOPW - TOPE) / L
    cos2 = 1 / (1 + m * m)
    sec = math.sqrt(1 + m * m)
    EI = E * B * D ** 3 / 12 * cos2
    Z = B * D * D / 6
    w = ROOF + GAM * B * D * sec
    MC = -w * C * C / 2

    def y_w(x):
        return w * x * (L ** 3 - 2 * L * x * x + x ** 3) / (24 * EI)

    def y_P(x, a=AP, p=P):
        b = L - a
        if x <= a:
            return p * b * x * (L * L - b * b - x * x) / (6 * EI * L)
        return p * a * (L - x) * (2 * L * x - x * x - a * a) / (6 * EI * L)

    def y_M(x):
        return MC * x * (L * L - x * x) / (6 * EI * L)

    dB0 = y_w(XB) + y_P(XB) + y_M(XB)
    dBB = y_P(XB, XB, 1.0)
    RB = dB0 / dBB
    RA0 = w * L / 2 + P * (L - AP) / L
    M0B = RA0 * XB - w * XB ** 2 / 2 + MC * XB / L
    MB = M0B - RB * XB * (L - XB) / L

    def M(x):
        m0 = RA0 * x - w * x * x / 2 - (P * (x - AP) if x > AP else 0) + MC * x / L
        r = (L - XB) / L * x if x <= XB else XB * (L - x) / L
        return m0 - RB * r

    xs = [i * 0.01 for i in range(int(XB * 100), int(L * 100) + 1)]
    Mpos = max(M(x) for x in xs)
    yf = lambda x: y_w(x) + y_P(x) + y_M(x) - RB * y_P(x, XB, 1.0)
    xd = max(xs, key=yf)
    dmax = yf(xd)
    Lm = L - XB
    return dict(D=D, Z=Z, EI=EI, w=w, MC=MC, dB0=dB0 * 1e3, dBB=dBB * 1e3, RB=RB, RA0=RA0, M0B=M0B, MB=MB,
                Mpos=Mpos, sig=abs(MB) / Z / 1e3, r_bend=abs(MB) / Z / FB, xd=xd, dmax=dmax * 1e3,
                lim=Lm / 250 * 1e3, r_defl=2 * dmax * 1e3 / (Lm / 250 * 1e3),
                parts=(y_w(xd) * 1e3, y_P(xd) * 1e3, y_M(xd) * 1e3, -RB * y_P(xd, XB, 1.0) * 1e3))


if __name__ == '__main__':
    for d in (sys.argv[1:] or ['400', '415', '425']):
        r = solve(float(d) / 1000.0)
        print('せい%s mm：w=%.3f kN/m、M_C=%.2f、δ_B0=%.2f mm、δ_BB=%.4f mm/kN、R_B=%.1f kN、M_B=%.1f kN·m（M0(B)=%.2f）、'
              '正の最大%.1f kN·m' % (d, r['w'], r['MC'], r['dB0'], r['dBB'], r['RB'], r['MB'], r['M0B'], r['Mpos']))
        print('曲げσ=%.2f N/mm²比%.3f／たわみ最大%.1f mm（s=%.2f）×2→比%.3f（限界%.1f mm）'
              % (r['sig'], r['r_bend'], r['dmax'], r['xd'], r['r_defl'], r['lim']))
