"""構造模型（1/50）：南北の妻の、構造を伝える横材（2本目の胴差・柱から柱の窓台とまぐさ・低い帯の横材）を航空ベニヤ2 mmで切る
（ユーザー 12-04：胴差など構造を伝える横材は南も北も作る）。
形は data/tsuppari_tsuma.json（gh/run.py の export_tsuppari(tsuma=True)、jikumi の妻の層の材）。どれもまっすぐ。
南北の妻の壁は柱の外の層にあるので、材は柱の外の面に貼る（東西のように柱と柱のあいだには入らない）。
番号：S（南の妻）・N（北の妻）＋材の記号（laser_tsuppari と同じ：DD 2本目の胴差、C まぐさ、S 窓台、F 低い帯の横材）、
同じ記号が2本あれば下から -1・-2。
使い方：python3 laser_tsuma.py（MOKEI_OUT で出力先を変えられる）"""
import json, os, sys
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import laser_kako as lk

VERSION = 'laser_tsuma 2026-12-04 01:15'
S = 1 / 50.0
CODE = {'胴差': 'D', '2本目の胴差': 'DD', 'まぐさ': 'C', '窓台': 'S', '西の低い帯の横材': 'F'}
lk.TAB.setdefault('kokuu2', 0.5)


def load():
    d = json.load(open(os.path.join(HERE, 'data', 'tsuppari_tsuma.json'), encoding='utf-8'))
    items = []
    for it in d['items']:
        side = 'S' if it['k'] < 13 else 'N'
        g = Polygon([(x * S, z * S) for x, z in it['elev']])
        x0, y0, _, _ = g.bounds
        items.append(dict(it=it, side=side, g=affinity.translate(g, -x0, -y0)))
    grp = {}
    for p in items:
        grp.setdefault((p['side'], CODE[p['it']['name']]), []).append(p)
    for (sd, cd), ps in grp.items():
        ps.sort(key=lambda p: p['it']['z'][0])
        for i, p in enumerate(ps):
            p['lab'] = sd + cd + ('-%d' % (i + 1) if len(ps) > 1 else '')
    return d, items


def main(gap=1.2, margin=lk.MARGIN_SHEET):
    d, items = load()
    items.sort(key=lambda p: -p['g'].bounds[2])
    W = round(max(p['g'].bounds[2] for p in items) + 2 * margin + 1)
    shelves = []                                   # [使った長さ, 高さ, [部品]]：長い材から、入るいちばん詰まる行へ
    cap = W - 2 * margin
    for p in items:
        L, h = p['g'].bounds[2], p['g'].bounds[3]
        best = None
        for sh in shelves:
            rem = cap - (sh[0] + gap + L)
            if rem >= 0 and (best is None or rem < best[0]):
                best = (rem, sh)
        if best:
            best[1][0] += gap + L
            best[1][1] = max(best[1][1], h)
            best[1][2].append(p)
        else:
            shelves.append([L, h, [p]])
    Hs = round(sum(sh[1] for sh in shelves) + gap * (len(shelves) - 1) + 2 * margin + 0.5)
    s = lk.Sheet('18_妻の横材_南北_航空ベニア2', W, Hs,
                 VERSION + '。%s。航空ベニア2 mm（%d×%d）。南北の妻の、構造を伝える横材 %d本（ユーザー 12-04）。'
                 '妻の壁は柱の外の層なので、柱の外の面に貼る。番号は部品の中（S＝南、N＝北）' % (d['version'], W, Hs, len(items)), 'kokuu2')
    s.add(box(0, 0, W, Hs), 'ref')
    y = Hs - margin
    rows = []
    for L_, h, ps in shelves:
        y -= h
        x = margin
        for p in ps:
            g = affinity.translate(p['g'], x, y)
            s.add(lk.outline(g), 'cut', tabs=True)
            fl = lk.fit_label(p['lab'], g, hs=(2.0, 1.8, 1.6, 1.4, 1.2, 1.0, 0.8), inset=0.2)
            if fl is None:
                print('番号が入らない', p['lab'])
            else:
                s.add(unary_union(fl[0]), 'eng')
            x += p['g'].bounds[2] + gap
            it = p['it']
            rows.append((p['lab'], it['name'], it['k'], it['z'], round(p['g'].bounds[2], 2), round(p['g'].bounds[3], 2)))
        y -= gap
    s.save()
    with open(os.path.join(HERE, 'tsuma_nagasa.md'), 'w', encoding='utf-8') as f:
        f.write('# 南北の妻の横材（%s、%s）\n\n航空ベニア2 mm。柱の外の面に貼る（妻の壁は柱の外の層）。長さ・せいは模型のmm。\n\n'
                '| 番号 | 材 | 高さ（実物） | 長さ | せい |\n|---|---|---|---|---|\n' % (VERSION, d['version']))
        for r in sorted(rows):
            f.write('| %s | %s | %d〜%d | %.1f | %.1f |\n' % (r[0], r[1], r[3][0], r[3][1], r[4], r[5]))
    print(VERSION, len(rows), '本', W, Hs, rows)


if __name__ == '__main__':
    main()
