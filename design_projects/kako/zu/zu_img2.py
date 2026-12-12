VERSION = 'zu_img2 2026-12-06 21:55'     # 版
"""概要の図：K15 の門型を横から（南から）見た図、木の色。mokei/data/kakou_flat.json の板（梁）と柱の外形から。
zu/img/架構_横から.pdf。12-06、ユーザー：色付きで、吊る位置の表示は要らない"""
import os, json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, '..', 'mokei', 'data', 'kakou_flat.json')))
FILL, EDGE = '#e7c98f', '#b08a4e'
YK15 = -22560.0
pl = min(D['plates'], key=lambda p: abs(p['c'][1] - YK15))
yc = pl['c'][1]
n_ = np.array(pl['n'], float); c_ = np.array(pl['c'], float)
parts = [p for p in D['cols'] if abs((np.array(p['c'], float) - c_) @ n_) < 450 and abs(np.array(p['n']) @ n_) > 0.99] + [pl]
fig = plt.figure(figsize=(4, 3)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_aspect('equal'); ax.axis('off')
P = []
for p in parts:
    for lp in sorted(p['loops'], key=lambda l: not l['outer']):
        q = np.array(lp['p'], float)
        ax.add_patch(MPoly(q, closed=True, fc=FILL if lp['outer'] else 'white', ec=EDGE, lw=0.5))
        P.append(q)
A = np.vstack(P)
ax.plot([A[:, 0].min() - 300, A[:, 0].max() + 300], [0, 0], color='#888888', lw=0.6)
pad = 300
ax.set_xlim(A[:, 0].min() - pad, A[:, 0].max() + pad); ax.set_ylim(min(A[:, 1].min(), 0) - pad, A[:, 1].max() + pad)
w = A[:, 0].max() - A[:, 0].min() + 2 * pad; h = A[:, 1].max() - min(A[:, 1].min(), 0) + 2 * pad
fig.set_size_inches(80 / 25.4, 80 / 25.4 * h / w)
out = os.path.join(HERE, 'img', '架構_横から.pdf')
fig.savefig(out, transparent=True); fig.savefig(out.replace('.pdf', '.png'), dpi=200, facecolor='white')
print(len(parts), round(w), round(h))
