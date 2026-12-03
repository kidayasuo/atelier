# -*- coding: utf-8 -*-
VERSION = 'laser_moya 2026-12-03 17:00'     # 版（直すたびに、そのときの時刻に）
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


if __name__ == '__main__':
    rows, n, nmax = sheet()
    print(VERSION, '母屋', len(rows), '本、行', n, '／', nmax)
    with open(os.path.join(HERE, 'moya_nagasa.md'), 'w', encoding='utf-8') as f:
        f.write(f'# 母屋の長さ（スパン14〜17、{VERSION}）\n\n番号はスパン-東からの順。長さはmm（模型）。メープル1 mm×幅3。\n\n| 番号 | 長さ |\n|---|---|\n')
        for lab, L in rows:
            f.write(f'| {lab} | {L} |\n')
