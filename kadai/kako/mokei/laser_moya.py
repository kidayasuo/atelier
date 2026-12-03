# -*- coding: utf-8 -*-
VERSION = 'laser_moya 2026-12-03 16:45'     # 版（直すたびに、そのときの時刻に）
"""
母屋をメープル1 mmの帯で切る（ユーザー 12-03：1×3のヒノキ角材が無い）。
母屋は60×150 → 1.2×3。メープルの厚さ1.0で代える（0.2薄い）。模型で付けるのはスパン14〜17だけ（11-27、層の重ね方）。
形は data/purlins.json（Rhino の tenjo の母屋と kakou の架構の線、12-03に書き出し）。母屋はどれも、長さの向きに水平でまっすぐ、
端は梁の面で垂直なので、横から見た形は長方形（長さ×3）。
番号は部品の外（上の残りの板）に彫る：「スパン-東からの順」。母屋の側面は見えるので、部品には彫らない。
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


def sheet():
    d, P = load()
    W, Hs = 585.0, 95.0
    m_end, m_side = lk.END_MARGIN, 1.5
    gap, lab_h = 1.2, 2.4                          # 部品どうしのあき、番号の帯
    pitch = H + 0.8 + lab_h
    s = lk.Sheet('11_母屋_スパン14〜17_メープル1', round(W), round(Hs),
                 VERSION + f'。メープル1 mm（M 95×585、または高さ{0}以上の残り）。母屋（スパン14〜17）を幅3の帯に。'
                 '番号は部品の上の残りに彫った：スパン-東からの順。厚さは1.0（決まりの1.2より0.2薄い）。', 'maple1')
    s.add(box(0, 0, W, Hs), 'ref')
    y = Hs - m_side - lab_h - H
    x = m_end
    n = 0
    rows = []
    for span in SPANS:
        for i, (_, L) in enumerate(P[span]):
            if x + L > W - m_end:
                x = m_end
                y -= pitch
            if y < m_side:
                raise SystemExit('板に入らない')
            g = box(x, y, x + L, y + H)
            s.add(lk.outline(g), 'cut', tabs=True)
            lab = f'{span}-{i + 1}'
            s.add(unary_union(lk.label(lab, x + 0.3, y + H + 0.5, 1.6)), 'eng')
            rows.append((lab, round(L, 2)))
            x += L + gap
            n += 1
        x = W        # スパンごとに行を変える
    used = Hs - y
    s.note = s.note.replace('USED', str(round(used + 2)))
    s.save()
    return rows, used


if __name__ == '__main__':
    rows, used = sheet()
    print(VERSION, '母屋', len(rows), '本、使う高さ', round(used, 1))
    with open(os.path.join(HERE, 'moya_nagasa.md'), 'w', encoding='utf-8') as f:
        f.write(f'# 母屋の長さ（スパン14〜17、{VERSION}）\n\n番号はスパン-東からの順。長さはmm（模型）。メープル1 mm×幅3。\n\n| 番号 | 長さ |\n|---|---|\n')
        for lab, L in rows:
            f.write(f'| {lab} | {L} |\n')
