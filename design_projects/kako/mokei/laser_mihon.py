"""構造模型（1/50）：見本の壁と、母屋の上の屋根の層（ユーザー 12-04）。data/mihon.json（Rhino の tenjo・yanesou・jikumi から書き出し）。
  19_見本の壁と屋根の板_航空ベニア0.4：東12の構造用合板（外の面、0〜4700）、西13の構造用合板（帯の上の横材の上990〜胴差の下3170）、
     天井の合板（スパン15〜17、t24）、野地板（スパン17）。曲がった面は Rhino で広げた形。
  20_見本の壁の間柱_航空ベニア2：東12（105〜2930と3170〜4460）・西13（990〜3170）の間柱。幅1.2（実物60）、厚さ2＝実物100。
  21_断熱_厚さ2の板：断熱（ネオマ100→2）スパン16・17。材は2 mmの板（航空ベニア2の残りか厚紙）。
  通気垂木（スパン16・17）は1×1のヒノキを手で：mihon_ichiran.md の長さ。
倉庫の扉の門形・西スパン8の窓のL字は、黒く示すだけ（ユーザー 12-04）でデータは無い。
使い方：python3 laser_mihon.py（MOKEI_OUT で出力先を変えられる）"""
import json, os, sys
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import laser_kako as lk

VERSION = 'laser_mihon 2026-12-04 14:55'
S = 1 / 50.0
for k_, v_ in (('kokuu04', 0.3), ('kokuu2', 0.5), ('board2', 0.5)):
    lk.TAB.setdefault(k_, v_)


def poly(loops):
    P = [np.array(l) * S for l in loops if len(l) >= 3]
    outer = max(P, key=lambda p: Polygon(p).area)
    g = Polygon(outer, [p for p in P if p is not outer])
    g = g.buffer(0)
    # 長い向きを横に
    best = None
    for a in np.arange(0, 180, 0.5):
        r = affinity.rotate(g, a, origin='centroid')
        h = r.bounds[3] - r.bounds[1]
        if best is None or h < best[0]:
            best = (h, a)
    g = affinity.rotate(g, best[1], origin='centroid')
    x0, y0, _, _ = g.bounds
    return affinity.translate(g, -x0, -y0)


def shelf(pieces, W, margin, gap):
    """長い物から、入るいちばん詰まる行へ。返す：[(lab, g)], 高さ"""
    pieces = sorted(pieces, key=lambda p: -p[1].bounds[2])
    rows = []
    cap = W - 2 * margin
    for lab, g in pieces:
        L, h = g.bounds[2], g.bounds[3]
        best = None
        for r in rows:
            rem = cap - (r[0] + gap + L)
            if rem >= 0 and (best is None or rem < best[0]):
                best = (rem, r)
        if best:
            best[1][0] += gap + L; best[1][1] = max(best[1][1], h); best[1][2].append((lab, g))
        else:
            rows.append([L, h, [(lab, g)]])
    H = sum(r[1] for r in rows) + gap * (len(rows) - 1) + 2 * margin
    out = []
    y = H - margin
    for L_, h, ps in rows:
        y -= h
        x = margin
        for lab, g in ps:
            out.append((lab, affinity.translate(g, x, y)))
            x += g.bounds[2] + gap
        y -= gap
    return out, H


def write(name, pieces, W, mat, note, margin=lk.MARGIN_SHEET, gap=1.2, hs=(4.0, 3.0, 2.4, 2.0, 1.6, 1.2, 1.0, 0.8)):
    placed, H = shelf(pieces, W, margin, gap)
    W2 = round(max(g.bounds[2] for _, g in placed) + margin + 0.5)
    H = round(H + 0.5)
    s = lk.Sheet(name, W2, H, VERSION + '。' + note % dict(W=W2, H=H), mat)
    s.add(box(0, 0, W2, H), 'ref')
    for lab, g in placed:
        s.add(lk.outline(g), 'cut', tabs=True)
        fl = lk.fit_label(lab, g, hs=hs, inset=0.3)
        if fl is None:
            print('番号が入らない', lab)
        else:
            s.add(unary_union(fl[0]), 'eng')
    s.save()
    return W2, H


def main():
    d = json.load(open(os.path.join(HERE, 'data', 'mihon.json'), encoding='utf-8'))
    it = d['items']
    vers = '、'.join(v for k, v in d['versions'].items() if k in ('tenjo', 'yanesou', 'jikumi'))
    tsp = json.load(open(os.path.join(HERE, 'data', 'tsuppari_flat.json'), encoding='utf-8'))['items']
    def dosa_len(k, side):
        for x in tsp:
            if x['name'] == '胴差' and x['k'] == k and ((x['origin'][0] > -14000) == (side == 'E')):
                return x['length'] * S
    rows_md = []
    # ---- 19 航空ベニア0.4
    p19 = []
    wE = dosa_len(12.5, 'E'); wW = dosa_len(13.5, 'W')
    p19.append(('E12', box(0, 0, wE, 4700 * S)))
    p19.append(('W13', box(0, 0, wW, (3170 - 990) * S)))
    rows_md += [('E12', '東12の構造用合板（外の面）', '0〜4700（土台の下〜2本目の胴差の上）', '%.1f×%.1f' % (wE, 94.0)),
                ('W13', '西13の構造用合板（外の面）', '990〜3170（帯の上の横材の上〜胴差の下）', '%.1f×%.1f' % (wW, 43.6))]
    for x in it:
        if x['part'] == 'tenjo' and x['key'] == 'ply' and x['flat']:
            g = poly(x['flat']); lab = 'C%d' % x['span']
            p19.append((lab, g)); rows_md.append((lab, '天井の合板（スパン%d）' % x['span'], '母屋の上', '%.1f×%.1f' % (g.bounds[2], g.bounds[3])))
        if x['part'] == 'yanesou' and x['key'] == 'noji' and x['flat']:
            g = poly(x['flat']); lab = 'N%d' % x['span']
            p19.append((lab, g)); rows_md.append((lab, '野地板（スパン%d）' % x['span'], '通気垂木の上', '%.1f×%.1f' % (g.bounds[2], g.bounds[3])))
    W19, H19 = write('19_見本の壁と屋根の板_航空ベニア0.4', p19, 260, 'kokuu04',
                     '航空ベニア0.4（%(W)d×%(H)d）。E12・W13＝見本の壁の構造用合板（外の面に貼る。内から間柱が見える）。C15〜C17＝天井の合板（母屋の上）、N17＝野地板。'
                     '屋根の板は Rhino で広げた形なので、曲がった所は曲げて貼る（ユーザー 12-04）')
    # ---- 20 間柱
    p20 = []
    st = [x for x in it if x['key'] == 'studs']
    keep = []
    for x in st:
        z0, z1 = x['bb'][0][2], x['bb'][1][2]
        if x['side'] == 'E' and z1 <= 4460 + 1:
            keep.append(x)
        if x['side'] == 'W' and z0 >= 990 - 1 and z1 <= 3170 + 1:
            keep.append(x)
    for side in ('E', 'W'):
        xs = [x for x in keep if x['side'] == side]
        xs.sort(key=lambda x: (x['c'][1], x['bb'][0][2]))
        for i, x in enumerate(xs):
            z0, z1 = x['bb'][0][2], x['bb'][1][2]
            L = (z1 - z0) * S
            lab = '%s%d' % ('E12-' if side == 'E' else 'W13-', i + 1)
            p20.append((lab, box(0, 0, L, 60 * S)))
            rows_md.append((lab, '間柱', '%d〜%d' % (z0, z1), '%.1f×1.2' % L))
    W20, H20 = write('20_見本の壁の間柱_航空ベニア2', p20, 130, 'kokuu2',
                     '航空ベニア2（%(W)d×%(H)d）。見本の壁の間柱。幅1.2＝実物60、厚さ2＝実物100。番号は下から、南から（E12-1…、W13-1…）。細いので番号は無い物もある', gap=0.8)
    # ---- 21 断熱
    p21 = []
    for x in it:
        if x['part'] == 'yanesou' and x['key'] == 'ins' and x['flat']:
            g = poly(x['flat']); lab = 'H%d' % x['span']
            p21.append((lab, g)); rows_md.append((lab, '断熱（ネオマ100、スパン%d）' % x['span'], '天井の合板の上', '%.1f×%.1f' % (g.bounds[2], g.bounds[3])))
    W21, H21 = write('21_断熱_厚さ2の板', p21, 230, 'board2',
                     '厚さ2の板（%(W)d×%(H)d）。断熱100→2。スパン16・17。スチレンペーパーはレーザーで切らない（溶けて煙が出る）。航空ベニア2の残りか厚紙で')
    # ---- 垂木の長さ
    raf = [x for x in it if x['part'] == 'yanesou' and x['key'] == 'rafters' and x['flat']]
    raf.sort(key=lambda x: (x['span'], -x['c'][1]))
    with open(os.path.join(HERE, 'mihon_ichiran.md'), 'w', encoding='utf-8') as f:
        f.write('# 見本の壁と屋根の層（%s、%s）\n\n長さ・大きさは模型のmm。\n\n| 番号 | 材 | 高さ・位置（実物） | 大きさ |\n|---|---|---|---|\n' % (VERSION, vers))
        for r in rows_md:
            f.write('| %s | %s | %s | %s |\n' % r)
        f.write('\n## 通気垂木（1×1のヒノキ、手で切る）\n\n断熱の上、架構の線に沿う向き。番号はスパン-北から。\n\n| 番号 | 長さ |\n|---|---|\n')
        cnt = {}
        for x in raf:
            cnt[x['span']] = cnt.get(x['span'], 0) + 1
            P = max((np.array(l) for l in x['flat']), key=len)
            L = np.ptp(P, axis=0).max() * S
            f.write('| %d-%d | %.1f |\n' % (x['span'], cnt[x['span']], L))
        f.write('\n倉庫の扉（東14・15・17）の角パイプの門形と、西スパン8の窓のL字は、黒く示すだけ（ユーザー 12-04）。\n')
    print(VERSION, '19', W19, H19, len(p19), '20', W20, H20, len(p20), '21', W21, H21, len(p21), '垂木', len(raf))


if __name__ == '__main__':
    main()
