"""構造模型（1/50）：壁の曲がる横の材 7本（data/tsuppari_flat.json の curved）を、メープル1 mm の帯2枚を曲げながら貼って作る（ユーザー 12-03）。
  15_曲がる横の材の帯_メープル1：材ごとに帯2枚（-1＝型の側、-2＝外の側）。幅＝材のせい、長さ＝その層の真ん中の弧の長さ＋両端0.5（やすりで柱に合わせる）。
  16_曲げの型_しなベニヤ3：型5つ（14.5と15.54は胴差と低い帯が同じ平面なので型を共用）。型の縁＝材の、曲がりの内の側の面。
    縁の両端の外へ6延ばし、材の端の位置に短い線を彫る。
使い方：python3 laser_mage.py（MOKEI_OUT で出力先を変えられる）"""
import json, os, sys
import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import laser_kako as lk

VERSION = 'laser_mage 2026-12-03 23:20'
S = 1 / 50.0
CODE = {'胴差': 'D', '窓台': 'S', '西の低い帯の横材': 'F'}
EXTRA = 0.5        # 帯の両端に足す長さ（やすりで柱の面に合わせる）
FORM_W = 12.0      # 型の幅（縁から曲がりの中心の側へ）
FORM_EXT = 6.0     # 型の縁を材の端の外へ延ばす長さ


def faces(it):
    """平面の輪を角（40°より強い折れ）で分け、いちばん点の多い2本＝材の2つの面（模型の mm）"""
    P = np.array(it['plan'], float)
    if np.allclose(P[0], P[-1]):
        P = P[:-1]
    v1 = P - np.roll(P, 1, 0); v2 = np.roll(P, -1, 0) - P
    ang = np.degrees(np.arctan2(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0], (v1 * v2).sum(1)))
    cs = [i for i in range(len(P)) if abs(ang[i]) > 40]
    segs = []
    for a, b in zip(cs, cs[1:] + [cs[0] + len(P)]):
        Q = P[[j % len(P) for j in range(a, b + 1)]] * S
        segs.append((LineString(Q).length, Q))
    two = sorted(segs, key=lambda s: -len(s[1]))[:2]
    (La, A), (Lb, B) = sorted(two, key=lambda s: s[0])     # A＝短い面＝曲がりの内の側
    return LineString(A), LineString(B)


def load():
    d = json.load(open(os.path.join(HERE, 'data', 'tsuppari_flat.json'), encoding='utf-8'))
    out = []
    for it in d['items']:
        if not it.get('curved'):
            continue
        A, B = faces(it)
        h = (it['z'][1] - it['z'][0]) * S
        t = it['t'] * S
        lab = 'W%s%d' % (CODE[it['name']], int(it['k']))
        Ls = [A.length + (B.length - A.length) * f for f in (0.25, 0.75)]     # 層の真ん中の弧の長さ（内の面から 1/4・3/4）
        out.append(dict(it=it, A=A, B=B, h=h, t=t, lab=lab, L=Ls))
    return d, out


def form(A, B):
    """型：内の面 A を縁に、曲がりの中心の側へ FORM_W。両端は接線の向きに FORM_EXT 延ばす"""
    c = np.array(A.coords)
    t0 = (c[0] - c[1]) / np.linalg.norm(c[0] - c[1]); t1 = (c[-1] - c[-2]) / np.linalg.norm(c[-1] - c[-2])
    edge = LineString(np.vstack([c[0] + t0 * FORM_EXT, c, c[-1] + t1 * FORM_EXT]))
    side = None
    for sgn in (1, -1):
        o = edge.offset_curve(sgn * FORM_W)
        if o.distance(B) > edge.distance(B):
            side = sgn
    g = edge.buffer(side * FORM_W, single_sided=True, cap_style=2, join_style=2)
    ticks = []
    for p, q in ((c[0], c[1]), (c[-1], c[-2])):       # 材の端の位置の線（縁から 4 内へ）
        tv = (q - p) / np.linalg.norm(q - p)
        nv = np.array([-tv[1], tv[0]])
        from shapely.geometry import Point
        if not g.contains(Point(*(p + nv * 2.0))):     # 型の内へ向ける
            nv = -nv
        ticks.append(LineString([p + nv * 0.6, p + nv * 4.0]))
    return g, ticks, side


def main():
    d, items = load()
    out_dir = os.environ.get('MOKEI_OUT', os.path.join(HERE, 'cut'))
    # ---------- 15 帯（メープル1）
    strips = []
    for m in items:
        for i, L in enumerate(m['L']):
            strips.append(('%s-%d' % (m['lab'], i + 1), box(0, 0, L + 2 * EXTRA, m['h'])))
    strips.sort(key=lambda s: -s[1].bounds[2])
    W = round(max(g.bounds[2] for _, g in strips) + 2 * lk.MARGIN_SHEET + 1)
    gap = 1.2
    y = lk.MARGIN_SHEET
    placed = []
    for n, g in strips:
        placed.append((n, affinity.translate(g, lk.MARGIN_SHEET, y)))
        y += g.bounds[3] + gap
    H = round(y - gap + lk.MARGIN_SHEET + 0.5)
    s = lk.Sheet('15_曲がる横の材の帯_メープル1', W, H,
                 VERSION + '。%s。メープル1 mm の残り（%d×%d 以上）。木目は帯の長さの向き。壁の曲がる横の材 %d本を、帯2枚を曲げながら貼って作る（ユーザー 12-03）。'
                 '-1 は型の側、-2 は外の側。番号は貼り合わせる面に彫ってある（貼ると隠れる）。帯の長さはその層の弧＋両端 %.1f（柱の面に合わせてやする）'
                 % (d['version'], W, H, len(items), EXTRA), 'maple1')
    s.add(box(0, 0, W, H), 'ref')
    for n, g in placed:
        s.add(g.buffer(lk.KERF / 2, join_style=2), 'cut', tabs=True)
        f = lk.fit_label(n, g, hs=(1.8, 1.6, 1.4, 1.2, 1.0), inset=0.35)
        if f:
            s.add(unary_union(f[0]), 'eng')
        else:
            print('番号が入らない', n)
    s.save()
    # ---------- 16 型（しなベニヤ3）
    forms = {}
    for m in items:
        key = (m['it']['k'], tuple(np.round(m['A'].coords[0], 1)))
        forms.setdefault(key, []).append(m)
    fl = []
    for key, ms in forms.items():
        g, ticks, _ = form(ms[0]['A'], ms[0]['B'])
        lab = ' '.join(sorted({m['lab'] for m in ms}))
        fl.append((lab, g, ticks))
    # 長い向きを横にして、縦に並べる
    rows = []
    for lab, g, ticks in fl:
        best = None
        for a in np.linspace(0, 180, 181):
            r = affinity.rotate(g, a, origin=(0, 0))
            hh = r.bounds[3] - r.bounds[1]
            if best is None or hh < best[0]:
                best = (hh, a)
        a = best[1]
        g2 = affinity.rotate(g, a, origin=(0, 0)); t2 = [affinity.rotate(t, a, origin=(0, 0)) for t in ticks]
        x0, y0, _, _ = g2.bounds
        rows.append((lab, affinity.translate(g2, -x0, -y0), [affinity.translate(t, -x0, -y0) for t in t2]))
    W2 = round(max(g.bounds[2] for _, g, _ in rows) + 2 * lk.MARGIN_SHEET + 1)
    y = lk.MARGIN_SHEET
    s2items = []
    for lab, g, ticks in rows:
        s2items.append((lab, affinity.translate(g, lk.MARGIN_SHEET, y), [affinity.translate(t, lk.MARGIN_SHEET, y) for t in ticks]))
        y += g.bounds[3] + 2.0
    H2 = round(y - 2.0 + lk.MARGIN_SHEET + 0.5)
    s2 = lk.Sheet('16_曲げの型_しなベニヤ3', W2, H2,
                  VERSION + '。しなベニヤ3の残り（%d×%d 以上）。曲がる横の材を貼る型%dつ。縁（曲がった長い辺）が材の内の側の面。彫った短い線が材の端の位置。'
                  '縁にセロハンテープを貼ってボンドが付かないようにし、帯-1を縁に、帯-2をボンドで重ね、マスキングテープで巻いて押さえる' % (W2, H2, len(rows)), 'shina3')
    s2.add(box(0, 0, W2, H2), 'ref')
    for lab, g, ticks in s2items:
        s2.add(g.buffer(lk.KERF / 2, join_style=2), 'cut', tabs=True)
        for t in ticks:
            s2.add(t, 'eng')
        inner = g.buffer(-1.0)
        f = lk.fit_label(lab, g, hs=(3.0, 2.7, 2.4, 2.1, 1.8, 1.6), inset=1.5)
        if f:
            s2.add(unary_union(f[0]), 'eng')
        else:
            print('型の番号が入らない', lab)
    s2.save()
    # ---------- 表
    with open(os.path.join(HERE, 'mage_ichiran.md'), 'w', encoding='utf-8') as f:
        f.write('# 壁の曲がる横の材（%s、%s）\n\n' % (VERSION, d['version']))
        f.write('メープル1 mm の帯2枚を、しなベニヤ3の型に沿わせて曲げながら貼る（ユーザー 12-03）。厚さ2 mm＝実物100。\n\n')
        f.write('| 番号 | 材 | k | 高さ（実物） | 模型のせい | 帯-1の長さ | 帯-2の長さ | いちばんきつい曲がりの半径（模型、内の面） |\n|---|---|---|---|---|---|---|---|\n')
        for m in items:
            c = np.array(m['A'].coords)
            hd = np.unwrap(np.arctan2(*np.diff(c, axis=0).T[::-1]))
            turn = abs(np.degrees(hd[-1] - hd[0]))
            sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]
            R = float('inf')          # いちばんきつい所の半径：6 mm（実物300）ごとの向きの変わりから
            for x in np.arange(0, sl[-1] - 6.0, 1.0):
                i0, i1 = np.searchsorted(sl, x), min(np.searchsorted(sl, x + 6.0), len(hd))
                if i1 - 1 > i0 and abs(hd[i1 - 1] - hd[i0]) > 1e-3:
                    R = min(R, (sl[min(i1, len(sl) - 1)] - sl[i0]) / abs(hd[i1 - 1] - hd[i0]))
            f.write('| %s | %s | %g | %d〜%d | %.1f | %.1f | %.1f | 約%.0f（全体で%.0f°曲がる） |\n' % (
                m['lab'], m['it']['name'], m['it']['k'], m['it']['z'][0], m['it']['z'][1], m['h'],
                m['L'][0] + 2 * EXTRA, m['L'][1] + 2 * EXTRA, R, turn))
        f.write('\n## 作り方（案、セッション 12-03）\n\n'
                '1. 型の縁（曲がった長い辺）にセロハンテープを貼る（ボンドが付かない）。型は材の数だけ（14と15は胴差と低い帯で同じ型を2回使う）。\n'
                '2. 帯-1を縁に当て、彫った短い線（材の端の位置）に両端を合わせる。帯-1の内の側（番号の無い面）が型に当たる。\n'
                '3. 帯-1の外の面（番号の面）と帯-2の番号の面にボンドを薄く塗って重ね、マスキングテープで型ごと何周か巻いて押さえる。\n'
                '4. 半径が小さいもの（WD8・WD17、模型で約36）は、帯を水で湿らせてから曲げると割れにくい（貼る前に型に沿わせて乾かしておくとよい）。\n'
                '5. 乾いたら外し、両端を柱の面に合わせてやすりで少しずつ削る（両端に0.5ずつ長くしてある。斜めに当たる所は斜めに）。\n'
                '6. 柱と柱のあいだに、まっすぐな材と同じ高さで貼る。\n')
    print('帯', len(strips), '型', len(rows), W, H, W2, H2)


if __name__ == '__main__':
    main()
