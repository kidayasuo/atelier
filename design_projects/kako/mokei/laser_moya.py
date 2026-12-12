# -*- coding: utf-8 -*-
VERSION = 'laser_moya 2026-12-04 01:00'     # 版（直すたびに、そのときの時刻に）
"""
母屋をメープル1 mmの帯で切る（ユーザー 12-03：1×3のヒノキ角材が無い）。
母屋は60×150 → 1.2×3。メープルの厚さ1.0で代える（0.2薄い）。模型で付けるのはスパン14〜17だけ（11-27、層の重ね方）。
形は data/purlins.json（Rhino の tenjo の母屋と kakou の架構の線、12-03に書き出し）。母屋はどれも、長さの向きに水平でまっすぐ、
端は梁の面で垂直なので、横から見た形は長方形（長さ×3）。
番号は部品の中に彫る：「スパン-東からの順」（ユーザー 12-03）。
板はメープルの残り95×225（ユーザー 12-03）。長い材から順に、いちばん詰まる行へ入れる（best fit）。部品のあき0.6、縁1.5（板の端をあける決まりは入りきらないので使わない）。
"""
import os, json, sys
import numpy as np
from shapely.geometry import box
from shapely.ops import unary_union
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import laser_kako as lk

S = 1 / 50.0
H = 150 * S          # 3.0
SPANS = (14, 15, 16, 17)


def load():
    d = json.load(open(os.path.join(HERE, 'data', 'purlins.json')))
    R = [np.array(r) for r in d['rays']]

    def side(p, r):
        a, b = r
        v = b - a
        w = p - a
        return v[0] * w[1] - v[1] * w[0]
    out = {s: [] for s in SPANS}
    for pp in d['purlins']:
        a = np.array(pp['a']); b = np.array(pp['b'])
        m = (a[:2] + b[:2]) / 2
        sg = [np.sign(side(m, r)) for r in R]
        span = [8 + j for j in range(10) if sg[j] != sg[j + 1]][0]
        if span in out:
            out[span].append((m[0], float(np.linalg.norm(b - a)) * S))
    for s in out:
        out[s].sort(key=lambda q: -q[0])          # 東（xが大きい）から西へ
    return d, out


def sheet(W=225.0, Hs=95.0, margin=1.5, gap=0.6):
    d, P = load()
    items = [(f'{span}-{i + 1}', L) for span in SPANS for i, (_, L) in enumerate(P[span])]
    items.sort(key=lambda q: -q[1])
    cap = W - 2 * margin
    lanes = []                                    # [使った長さ, [(番号, 長さ)]]
    for lab, L in items:
        best = None
        for ln in lanes:
            rem = cap - (ln[0] + gap + L)
            if rem >= 0 and (best is None or rem < best[0]):
                best = (rem, ln)
        if best:
            best[1][0] += gap + L
            best[1][1].append((lab, L))
        else:
            lanes.append([L, [(lab, L)]])
    nmax = int((Hs - 2 * margin - H + gap) // (H + gap)) + 1
    if len(lanes) > nmax:
        raise SystemExit(f'板に入らない：行が {len(lanes)}、入るのは {nmax}')
    s = lk.Sheet('11_母屋_スパン14〜17_メープル1', round(W), round(Hs),
                 VERSION + f'。メープル1 mmの残り（{W:g}×{Hs:g}）。母屋（スパン14〜17）87本を幅3の帯に。番号は部品の中（スパン-東からの順）。'
                 '厚さは1.0（決まりの1.2より0.2薄い）。縁は1.5しかないので、板はクリップかテープで押さえる。', 'maple1')
    s.add(box(0, 0, W, Hs), 'ref')
    rows = []
    # 板の真ん中に置く（ユーザー 12-03：上がぎりぎりで下が空いていた）
    used_h = len(lanes) * H + (len(lanes) - 1) * gap
    used_w = max(ln[0] for ln in lanes)
    y = Hs - (Hs - used_h) / 2 - H
    x0 = (W - used_w) / 2
    for ln in lanes:
        x = x0
        for lab, L in ln[1]:
            g = box(x, y, x + L, y + H)
            s.add(lk.outline(g), 'cut', tabs=True)
            fl = lk.fit_label(lab, g, hs=(2.0, 1.8, 1.6, 1.4), inset=0.4)
            if fl is None:
                print('番号が入らない', lab)
            else:
                s.add(unary_union(fl[0]), 'eng')
            rows.append((lab, round(L, 2)))
            x += L + gap
        y -= H + gap
    s.save()
    rows.sort(key=lambda q: (int(q[0].split('-')[0]), int(q[0].split('-')[1])))
    return rows, len(lanes), nmax


# ---------------------------------------------------------------- 弓形の母屋（12-04）
# スパン15の母屋は平面で直線、立面で上に緩く凸（../kettei.md 11-29）。11の帯はまっすぐに切ったので、
# 上下の辺を弓形にした帯で切り直す（ユーザー 12-04）。tenjo 2026-12-04 00:35 で、スパン14・15の母屋は全部が上に凸（模型で0.1〜1.0 mm）。
# 形：Rhino の母屋の上面の芯の線（tenjo の lines）を、なめらかにつないだ曲線（PCHIP）。下の辺は上の辺を3下げた物。両端は垂直。
def bowed(min_bulge=0.0, spans=(14, 15)):
    d = json.load(open(os.path.join(HERE, 'data', 'purlins.json')))
    R = [np.array(r) for r in d['rays']]
    def side(p, r):
        a, b = r
        v = b - a; w = p - a
        return v[0] * w[1] - v[1] * w[0]
    per = {}
    for pp in d['purlins']:
        a = np.array(pp['a']); b = np.array(pp['b']); m = (a[:2] + b[:2]) / 2
        sg = [np.sign(side(m, r)) for r in R]
        span = [8 + j for j in range(10) if sg[j] != sg[j + 1]][0]
        if span not in spans:
            continue
        V = np.array(pp['v']); u = (b - a)[:2] / np.linalg.norm((b - a)[:2]); nrm = np.array([-u[1], u[0]])
        t = (V[:, :2] - a[:2]) @ u; w = (V[:, :2] - a[:2]) @ nrm
        Lr = float(np.linalg.norm((b - a)[:2]))
        if 'line' in pp:          # 母屋の上面の芯の線（tenjo の lines、12-04 から書き出す）
            Lp = np.array(pp['line'])
            top = np.array(sorted(zip(np.clip((Lp[:, :2] - a[:2]) @ u, 0, Lr), Lp[:, 2])))
        else:
            hi = V[:, 2] > (V[:, 2].min() + V[:, 2].max()) / 2
            polys = []
            for m_ in (hi & (w > w[hi].mean()), hi & (w <= w[hi].mean())):
                polys.append(np.array(sorted(zip(np.clip(t[m_], 0, Lr), V[m_, 2]))))
            ts = np.unique(np.r_[polys[0][:, 0], polys[1][:, 0], 0.0, Lr])
            top = np.c_[ts, np.max([np.interp(ts, p_[:, 0], p_[:, 1]) for p_ in polys], axis=0)]
        per.setdefault(span, []).append((m[0], top))
    out = []
    for span, ps in per.items():
        ps.sort(key=lambda q: -q[0])          # 東から西へ（11と同じ番号）
        for i, (_, top) in enumerate(ps):
            x = (top[:, 0] - top[0, 0]) * S; z = (top[:, 1] - top[0, 1]) * S
            L = x[-1]
            chord = z[0] + (z[-1] - z[0]) * x / L
            if (z - chord).max() < min_bulge - 1e-9:
                continue
            from scipy.interpolate import PchipInterpolator      # 折れ目をなめらかに（行き過ぎない）
            keep = np.r_[True, np.diff(x) > 0.05]
            xs = np.linspace(0, L, 80)
            zt = PchipInterpolator(x[keep], z[keep])(xs)
            out.append((f'{span}-{i + 1}', L, float((z - chord).max()), np.c_[xs, zt]))
    return out


def bowed_sheet():
    from shapely.geometry import Polygon
    items = bowed()
    gap, m = 0.6, 1.5          # 11 と同じ：あき0.6・縁1.5（メープルの95の幅に入れる）
    geo = []
    for lab, L, bul, top in items:
        pts = list(map(tuple, top)) + [tuple(p) for p in (top - [0, H])[::-1]]
        g = Polygon(pts)
        x0, y0, _, _ = g.bounds
        from shapely import affinity
        geo.append((lab, affinity.translate(g, -x0, -y0), bul))
    cols = 3
    colw = max(g.bounds[2] for _, g, _ in geo) + gap
    rowh = max(g.bounds[3] for _, g, _ in geo) + gap
    rows = (len(geo) + cols - 1) // cols
    W = round(2 * m + cols * colw - gap + 0.5); Hs = round(2 * m + rows * rowh - gap + 0.5)
    s = lk.Sheet('17_母屋_弓形_スパン14と15_メープル1', W, Hs,
                 VERSION + f'。メープル1 mmの残り（{W}×{Hs}以上）。上に凸の母屋{len(geo)}本（スパン14・15の全部、tenjo 2026-12-04 00:35）を弓形の帯に。縁は1.5なので、板はクリップかテープで押さえる。'
                 '11で切ったまっすぐな同じ番号の物と置き換える。番号は部品の中（スパン-東からの順、11と同じ）。番号を読む向きで、上の辺が屋根の側、左の端が東（いちばん高い所は真ん中）', 'maple1')
    s.add(box(0, 0, W, Hs), 'ref')
    from shapely import affinity
    for i, (lab, g, bul) in enumerate(geo):
        gg = affinity.translate(g, m + (i % cols) * colw, Hs - m - (i // cols + 1) * rowh + gap)
        s.add(lk.outline(gg), 'cut', tabs=True)
        fl = lk.fit_label(lab, gg, hs=(2.0, 1.8, 1.6, 1.4), inset=0.4)
        if fl is None:
            print('番号が入らない', lab)
        else:
            s.add(unary_union(fl[0]), 'eng')
    s.save()
    return [(lab, round(g.bounds[2], 2), round(bul, 2)) for lab, g, bul in geo], W, Hs


if __name__ == '__main__':
    if '--bowed' in sys.argv:
        r, W, Hs = bowed_sheet()
        print(VERSION, '弓形', len(r), W, Hs, r)
        sys.exit(0)
    rows, n, nmax = sheet()
    print(VERSION, '母屋', len(rows), '本、行', n, '／', nmax)
    with open(os.path.join(HERE, 'moya_nagasa.md'), 'w', encoding='utf-8') as f:
        f.write(f'# 母屋の長さ（スパン14〜17、{VERSION}）\n\n番号はスパン-東からの順。長さはmm（模型）。メープル1 mm×幅3。\n\n| 番号 | 長さ |\n|---|---|\n')
        for lab, L in rows:
            f.write(f'| {lab} | {L} |\n')
