VERSION = 'zu_img 2026-12-06 22:25'     # 版
"""概要の図：架構を上から見た線（梁の対と東の桁、木の色）。zu/img/架構_上から.pdf（Illustrator に置く）。12-06、ユーザー：低解像度の画像の代わりに"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from zu_sheets import col_rows, CX, CY, theta

FILL, EDGE = '#e7c98f', '#b08a4e'
rows = col_rows()
fig = plt.figure(figsize=(60 / 25.4, 100 / 25.4))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_aspect('equal'); ax.axis('off')
allp = []
east = []
for k, rs in sorted(rows.items()):
    th = theta(k)
    u = np.array([math.cos(th), math.sin(th)]); n = np.array([-u[1], u[0]])
    r0, r1 = rs[0][0] - 300.0, rs[-1][0] + 1100.0              # 東の柱の外から西の軒先まで
    for sgn in (-1, 1):
        a = np.array([CX, CY]) + u * r0 + n * sgn * 170.0
        b = np.array([CX, CY]) + u * r1 + n * sgn * 170.0
        P = [a - n * 80, b - n * 80, b + n * 80, a + n * 80]
        ax.add_patch(MPoly(P, closed=True, fc=FILL, ec=EDGE, lw=0.4))
        allp += P
    east.append(np.array([CX, CY]) + u * rs[0][0])
E = np.array(east)
# 内の桁（2階の 2B1、K8〜K12 だけ、ユーザー 12-06）
I = np.array([np.array([CX, CY]) + np.array([math.cos(theta(k)), math.sin(theta(k))]) * rs[1][0] for k, rs in sorted(rows.items()) if k <= 12])
ax.plot(I[:, 0], I[:, 1], color=EDGE, lw=3.2, solid_capstyle='butt')
ax.plot(I[:, 0], I[:, 1], color=FILL, lw=2.4, solid_capstyle='butt')
for d in (-90, 90):                                          # 東の桁（梁の外の面に沿う二本の線で幅を見せる）
    pass
ax.plot(E[:, 0], E[:, 1], color=EDGE, lw=3.2, solid_capstyle='butt')
ax.plot(E[:, 0], E[:, 1], color=FILL, lw=2.4, solid_capstyle='butt')
A = np.array(allp)
pad = 800
ax.set_xlim(A[:, 0].min() - pad, A[:, 0].max() + pad); ax.set_ylim(A[:, 1].min() - pad, A[:, 1].max() + pad)
w = A[:, 0].max() - A[:, 0].min() + 2 * pad; h = A[:, 1].max() - A[:, 1].min() + 2 * pad
fig.set_size_inches(60 / 25.4, 60 / 25.4 * h / w)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'img', '架構_上から.pdf')
fig.savefig(out, transparent=True); fig.savefig(out.replace('.pdf', '.png'), dpi=200, transparent=False, facecolor='white')
print(out, round(w), round(h))
