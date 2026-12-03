# -*- coding: utf-8 -*-
VERSION = 'laser_tsuppari 2026-12-03 17:40'     # 版（直すたびに、そのときの時刻に）
"""
壁のツッパリ（東西の壁の柱と柱のあいだの横材）のうち、まっすぐな材を航空ベニア2 mmで切る（ユーザー 12-03）。
曲がる材（data/tsuppari_flat.json の curved、7本）は明日メープル1 mmを2枚、曲げながら貼る（別に作る）。

形は data/tsuppari_flat.json（gh/run.py の export_tsuppari）。まっすぐな材は立面の外形 elev（弦の向き, z、実物mm）。
板の厚さ2 mm＝壁の厚さの向き100。立面の形をそのまま切る（長さ×高さ）。
小口の平面の角度 ends：西の4〜9°は板の厚さ2 mmで0.3 mm未満なので直角に切る。45°（北西の斜めの壁の胴差）は手で削る。

番号（部品の中に彫る）：向き（E東・W西）＋種類の記号＋スパン（＋同じスパンに2本あれば -1下・-2上）。
種類の記号：D 胴差、DD 2本目の胴差、B 東の帯のまぐさ、A 東の軒桁、C まぐさ、S 窓台、F 西の低い帯の横材。
一覧は tsuppari_nagasa.md。

  python3 kadai/kako/mokei/laser_tsuppari.py [板の幅] [板の高さ]
"""
import os, json, sys
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import laser_kako as lk

S = 1 / 50.0
CODE = {'胴差': 'D', '2本目の胴差': 'DD', '東の帯のまぐさ': 'B', '東の軒桁': 'A', 'まぐさ': 'C', '窓台': 'S',
        '西の低い帯の横材': 'F'}
lk.TAB.setdefault('kokuu2', 0.5)


def load():
    d = json.load(open(os.path.join(HERE, 'data', 'tsuppari_flat.json'), encoding='utf-8'))
    items, curved = [], []
    for it in d['items']:
        if it.get('curved'):
            curved.append(it)
            continue
        side = 'W' if it['origin'][0] < -17000 else 'E'
        g = Polygon([(x * S, z * S) for x, z in it['elev']])
        x0, y0, _, _ = g.bounds
        g = affinity.translate(g, -x0, -y0)
        items.append(dict(it=it, side=side, g=g))
    # 番号：同じ向き・種類・スパンが2本あれば、下から -1・-2
    grp = {}
    for p in items:
        key = (p['side'], CODE[p['it']['name']], int(p['it']['k']))
        grp.setdefault(key, []).append(p)
    for key, ps in grp.items():
        ps.sort(key=lambda p: p['it']['z'][0])
        for i, p in enumerate(ps):
            p['lab'] = '%s%s%d' % key + ('-%d' % (i + 1) if len(ps) > 1 else '')
    return d, items, curved


def sheet(W=300.0, Hs=300.0, margin=lk.MARGIN_SHEET, gap=1.2):
    d, items, curved = load()
    # 高さの順に棚へ（同じ高さの材が同じ行に並ぶ）。長い材から、いちばん詰まる棚へ
    items.sort(key=lambda p: (-p['g'].bounds[3], -p['g'].bounds[2]))
    cap = W - 2 * margin
    shelves = []                                   # [高さ, 使った長さ, [部品]]
    for p in items:
        L, h = p['g'].bounds[2], p['g'].bounds[3]
        best = None
        for sh in shelves:
            if sh[0] + 1e-6 < h or sh[0] - h > 1.0:
                continue
            rem = cap - (sh[1] + gap + L)
            if rem >= 0 and (best is None or rem < best[0]):
                best = (rem, sh)
        if best:
            best[1][1] += gap + L
            best[1][2].append(p)
        else:
            shelves.append([h, L, [p]])
    used_h = sum(sh[0] for sh in shelves) + gap * (len(shelves) - 1)
    if used_h > Hs - 2 * margin:
        raise SystemExit('板に入らない：要る高さ %.1f、板 %.1f' % (used_h + 2 * margin, Hs))
    name = '12_壁のツッパリ_まっすぐ_航空ベニア2'
    s = lk.Sheet(name, round(W), round(Hs),
                 VERSION + '。航空ベニア2 mm（%g×%g）。壁のツッパリのまっすぐな材 %d本（曲がる%d本は別）。番号は部品の中。'
                 '45°の小口（WD16）は外の面を長さにしてあるので、内の側を手で45°に削る。' % (W, Hs, len(items), len(curved)),
                 'kokuu2')
    s.add(box(0, 0, W, Hs), 'ref')
    y = Hs - margin
    rows = []
    for h, L_, ps in shelves:
        y -= h
        x = margin
        for p in ps:
            g = affinity.translate(p['g'], x, y)
            s.add(lk.outline(g), 'cut', tabs=True)
            fl = lk.fit_label(p['lab'], g, hs=(2.0, 1.8, 1.6, 1.4, 1.2, 1.0), inset=0.3)
            if fl is None:
                print('番号が入らない', p['lab'])
            else:
                s.add(unary_union(fl[0]), 'eng')
            x += p['g'].bounds[2] + gap
            it = p['it']
            rows.append((p['lab'], it['name'], it['k'], it['z'], round(p['g'].bounds[2], 2), round(p['g'].bounds[3], 2), it.get('ends', [])))
        y -= gap
    s.save()
    return rows, curved, used_h + 2 * margin


if __name__ == '__main__':
    W = float(sys.argv[1]) if len(sys.argv) > 1 else 300.0
    H = float(sys.argv[2]) if len(sys.argv) > 2 else 300.0
    rows, curved, need = sheet(W, H)
    print(VERSION, 'まっすぐ', len(rows), '本、要る高さ %.1f' % need)
    rows.sort(key=lambda r: r[0])
    with open(os.path.join(HERE, 'tsuppari_nagasa.md'), 'w', encoding='utf-8') as f:
        f.write('# 壁のツッパリの一覧（%s）\n\n' % VERSION)
        f.write('番号：向き（E東・W西）＋種類（D 胴差、DD 2本目の胴差、B 東の帯のまぐさ、A 東の軒桁、C まぐさ、S 窓台、'
                'F 西の低い帯の横材）＋スパン（＋同じスパンに2本なら -1下・-2上）。長さ・高さは模型のmm。航空ベニア2 mm。\n\n')
        f.write('| 番号 | 材 | k | 高さ（実物） | 長さ | 高さ | 小口の平面の角度 |\n|---|---|---|---|---|---|---|\n')
        for lab, nm, k, z, L, h, ends in rows:
            f.write('| %s | %s | %s | %d〜%d | %s | %s | %s |\n' % (lab, nm, k, z[0], z[1], L, h, '・'.join('%g°' % e for e in ends)))
        f.write('\n## 曲がる材（明日、メープル1 mmを2枚、曲げながら貼る）\n\n| 材 | k | 高さ（実物） | 長さ（実物） |\n|---|---|---|---|\n')
        for it in curved:
            f.write('| %s | %s | %d〜%d | %d |\n' % (it['name'], it['k'], it['z'][0], it['z'][1], it['length']))
