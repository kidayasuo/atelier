"""構造模型（1/50、西館全体）：レーザーカッターのデータを、架構の部品 kakou の出力から作る（模型係）。

入力：data/kakou_flat.json（Rhino の Grasshopper の kakou の出力 plates・floors・cols・rays を、部品ごとにいちばん大きい
      平らな面の外形（穴を含む）として書き出したもの。実物 mm。版 kakou 2026-11-27 22:05）
出力：cut/*.svg（1 単位＝1 mm、実寸。原点は左上、切る・彫る線の左上が板の左上から 3 mm）
色：赤 #FF0000＝切る、青 #0000FF＝彫る（線）、黒＝参考（板の外形・文字。レーザーに送る前に消す）
試し切りの出力の段：1＝赤、2＝橙 #FF8000、3＝紫 #FF00FF

決まり（育ち舎の sodachiya/mokei/laser.py と同じ）：
- 切り幅は約 0.2 として、穴は 0.2 小さく、外形は 0.2 大きく描く（外形は外へ 0.1、穴は内へ 0.1）。
  → 切れた部品と穴がちょうどの寸法になる。試し切りで切り幅が分かったら KERF を直す。
- 小さい部品（250 mm 以下）は外形に 2 か所のつなぎ（切り残し）。

  python3 kadai/kako/mokei/laser_kako.py
"""
import json, math, os
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union, substring
from shapely import affinity

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('MOKEI_OUT', os.path.join(HERE, 'cut'))   # 試すときは MOKEI_OUT=/tmp/... で
VERSION = 'laser_kako 2026-12-04 09:50'

S = 1 / 50                 # 実物 mm → 模型 mm
KERF = 0.2                 # 切り幅（仮。試し切りで決める）
FOOT = 450 * S             # 柱を FL から下へ延ばす長さ（立ち上がり：底板の上面 GL−150 → FL＝GL+300）
GAP = 1.2                  # 部品どうしのあき（切る線と切る線のあいだ）
MARGIN_SHEET = 7.5         # 板の縁からのあき（ユーザー 12-02：端は 7〜8 mm あけるとペグで押さえやすい。前は 4）
END_MARGIN = 7.5           # メープルの板の両端（ペグで押さえる所）
COL_MARGIN, COL_GAP = 1.5, 0.8   # 柱のメープルの板：縁からのあきと部品のあき（12-01、ユーザー：端まで使う。メープルが足りない）
PIN_D = 2.0                # 位置合わせのピン（真鍮の丸棒 φ2）。穴は描くとき 0.2 小さく
KETA = (3.6, 5.2)          # 楕円の桁（実物 180×260 の 1/50）
GIRDER_CLR = 0.2           # 桁の穴＝桁＋0.2（実物の穴＋10 の 1/50）。試し切りで決める
TAB = {'maple1': 0.4, 'shina3': 0.5, 'acryl': 0.5}
POS = ['E', 'I', 'M1', 'M2', 'W']   # 柱の位置の順（東から西へ）
LABEL = {'E': 1, 'I': 2, 'W': 3, 'M1': 4, 'M2': 5}   # 彫る番号：1東・2内・3西（前のまま）、k8に足した柱は4・5（東から、11-29）
COL_HOLE = 6.1             # 柱（6.0）を通す四角の穴の、切れたあとの大きさ（試し切りの T1 で決める）

D = json.load(open(os.path.join(HERE, 'data', 'kakou_flat.json')))
RAYS = D['rays']


# ---------------------------------------------------------------- 読む
def frame_of(c):
    best = None
    for i, (a, b) in enumerate(RAYS):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        sd = ((c[0] - a[0]) * dy - (c[1] - a[1]) * dx) / L
        if best is None or abs(sd) < abs(best[1]):
            best = (i + 8, sd)
    return best


def poly(p):
    outer = [l['p'] for l in p['loops'] if l['outer']][0]
    holes = [l['p'] for l in p['loops'] if not l['outer']]
    g = Polygon([(x * S, y * S) for x, y in outer], [[(x * S, y * S) for x, y in h] for h in holes])
    return g if g.is_valid else g.buffer(0)


def cn(p):
    return p['c'][0] * p['n'][0] + p['c'][1] * p['n'][1]


def extend(g):
    """柱の層を FL から下へ FOOT 延ばす（立ち上がりの穴に高さいっぱい差して台の上面に載る、kouhou 11-13）"""
    y0 = g.bounds[1]
    if y0 > 0.5:
        return g
    low = g.intersection(box(-1e6, y0, 1e6, y0 + 0.5))
    x0, _, x1, _ = low.bounds
    return unary_union([g, box(x0, y0 - FOOT, x1, y0 + 0.01)]).buffer(0)


def load():
    beams, floors, cols = [], [], []
    for p in D['plates']:
        k, sd = frame_of(p['c'])
        beams.append(dict(k=k, side='S' if sd < 0 else 'N', g=poly(p)))
    for p in D['floors']:
        k, sd = frame_of(p['c'])
        floors.append(dict(k=k, side='S' if sd < 0 else 'N', g=poly(p), kind='耐風梁' if k == 18 else '2階の床梁'))
    cur = None
    for p in D['cols']:
        k, sd = frame_of(p['c'])
        g = poly(p)
        if abs(sd) < 30:
            cur = dict(k=k, core=extend(g), top=[], bot=[], cn=cn(p))
            cols.append(cur)
        else:
            (cur['top'] if cn(p) > cur['cn'] else cur['bot']).append(extend(g))
    for k in range(8, 19):
        cs = sorted([c for c in cols if c['k'] == k], key=lambda c: -c['core'].centroid.x)
        # 東・内・（足した柱 M1・M2：k8 の三等分、11-29）・西
        names = ['E', 'I'] + ['M%d' % (i + 1) for i in range(len(cs) - 3)] + ['W']
        for name, c in zip(names, cs):
            c['pos'] = name
    return beams, floors, cols


# ---------------------------------------------------------------- 板と書き出し
class Sheet:
    def __init__(self, name, w, h, note, mat):
        self.name, self.w, self.h, self.note, self.mat = name, w, h, note, mat
        # 切る順（ユーザー 12-02）：彫る → 穴（内の輪）→ 外形 → 最後に板を分ける線（cut_last、緑。別のレイヤー）
        self.layers = {'ref': [], 'eng': [], 'cut': [], 'cut_last': []}
        self.colors = {'ref': '#000000', 'eng': '#0000FF', 'cut': '#FF0000', 'cut_last': '#00A000'}
        self.texts = []
        self.tabbed_ids = set()

    def add(self, g, lay='cut', tabs=False):
        self.layers.setdefault(lay, []).append((g, tabs))

    def text(self, x, y, t, sz=3):
        self.texts.append((x, y, t, sz))

    def _tab(self, p):
        """外形の、いちばん長い 2 本の直線の辺の真ん中に切り残し"""
        h = TAB[self.mat] / 2
        ext = LineString(p.exterior.coords)
        cs = np.array(p.exterior.coords)
        segs = sorted(((math.hypot(*(cs[i + 1] - cs[i])), i) for i in range(len(cs) - 1)), reverse=True)
        L = ext.length
        picks = []
        for ln, i in segs:
            if ln < 2 * h + 0.6:
                break
            m = ext.project(Point((cs[i] + cs[i + 1]) / 2))
            if all(abs(m - q) > L * 0.2 for q in picks):
                picks.append(m)
            if len(picks) == 2:
                break
        if len(picks) < 2:
            picks = [L * 0.25, L * 0.75]
        a, b = sorted(picks)
        return [substring(ext, a + h, b - h), substring(ext, b + h, L), substring(ext, 0, a - h)] + \
               [LineString(i.coords) for i in p.interiors]

    def save(self):
        os.makedirs(OUT, exist_ok=True)
        allg = [g for lay, items in self.layers.items() if lay != 'ref' for g, _ in items]
        b = unary_union([g.envelope for g in allg]).bounds if allg else (0, 0, self.w, self.h)
        H = self.h

        def P(a):
            return 'M' + ' L'.join(f'{x:.3f},{H - y:.3f}' for x, y in a)
        L = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}mm" height="{self.h}mm" viewBox="0 0 {self.w} {self.h}">',
             f'<!-- {VERSION}。{self.note} -->']
        order = ['ref', 'eng'] + [k for k in self.layers if k not in ('ref', 'eng')]
        for lay in order:
            items = self.layers.get(lay, [])
            if not items:
                continue
            L.append(f'<g id="{lay}" fill="none" stroke="{self.colors[lay]}" stroke-width="0.01">')
            inner, outer = [], []           # 穴を先に、外形を後に（外形が先だと部品が落ちて穴がずれる）
            for g, tabs in items:
                for p in getattr(g, 'geoms', [g]):
                    if p.geom_type == 'Polygon':
                        inner += [r for r in p.interiors]
                        outer += (self._tab(p)[:3] if tabs else [p.exterior])
                    else:
                        outer.append(p)
            for r in inner + outer:
                a = np.array(r.coords)
                closed = len(a) > 2 and np.allclose(a[0], a[-1])
                L.append(f'<path d="{P(a)}{" Z" if closed else ""}"/>')
            L.append('</g>')
        if self.texts:
            L.append('<g id="参考の文字（送る前に消す）" fill="#000000" stroke="none" font-family="sans-serif">')
            for x, y, t, sz in self.texts:
                L.append(f'<text x="{x:.2f}" y="{H - y:.2f}" font-size="{sz}">{t}</text>')
            L.append('</g>')
        L.append('</svg>')
        open(os.path.join(OUT, self.name + '.svg'), 'w').write('\n'.join(L))
        return b


def outline(g):
    """切る外形：外へ KERF/2、穴は内へ KERF/2（＝穴は 0.2 小さく、部品は 0.2 大きく描く）"""
    ext = Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2)
    holes = [Polygon(h.coords).buffer(-KERF / 2, join_style=1) for h in g.interiors]
    return Polygon(ext.exterior.coords, [h.exterior.coords for h in holes if not h.is_empty])


def ellipse(cx, cy, w, h, n=72):
    return Polygon([(cx + w / 2 * math.cos(2 * math.pi * i / n), cy + h / 2 * math.sin(2 * math.pi * i / n)) for i in range(n)])


def _arc(cx, cy, r, a0, a1, rx=None, n=None):
    """円弧の点（度、a0→a1）。rx を与えると横の半径だけ変える"""
    rx = r if rx is None else rx
    n = n or max(6, int(abs(a1 - a0) / 12))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


# 一筆の線の文字（高さ 1、幅 0.6 の枠）。ユーザー 12-01：読みやすい文字に（前は 7 セグメント）
GLYPH = {
    '0': [_arc(0.3, 0.5, 0.5, 0, 360, rx=0.28)],
    '1': [[(0.12, 0.78), (0.32, 1.0), (0.32, 0.0)], [(0.12, 0.0), (0.52, 0.0)]],
    '2': [_arc(0.3, 0.72, 0.26, 160, -40, rx=0.26) + [(0.04, 0.0), (0.58, 0.0)]],
    '3': [_arc(0.29, 0.76, 0.24, 150, -90, rx=0.24) + _arc(0.29, 0.27, 0.27, 90, -150, rx=0.28)[1:]],
    '4': [[(0.44, 0.0), (0.44, 1.0), (0.02, 0.32), (0.6, 0.32)]],
    '5': [[(0.55, 1.0), (0.1, 1.0), (0.06, 0.56)] + _arc(0.3, 0.32, 0.31, 140, -150, rx=0.28)],
    '6': [_arc(0.62, 0.38, 0.62, 118, 182, rx=0.58) + _arc(0.3, 0.3, 0.3, 180, 540, rx=0.27)],
    '7': [[(0.03, 1.0), (0.58, 1.0), (0.2, 0.0)]],
    '8': [_arc(0.3, 0.76, 0.24, -90, 270, rx=0.23), _arc(0.3, 0.27, 0.27, 90, 450, rx=0.28)],
    '9': [[(0.6 - x, 1.0 - y) for x, y in _arc(0.62, 0.38, 0.62, 118, 182, rx=0.58) + _arc(0.3, 0.3, 0.3, 180, 540, rx=0.27)]],
    '-': [[(0.1, 0.45), (0.5, 0.45)]],
    '.': [[(0.27, 0.0), (0.33, 0.0), (0.33, 0.08), (0.27, 0.08), (0.27, 0.0)]],
    'S': [_arc(0.3, 0.76, 0.24, 20, 270, rx=0.26) + _arc(0.3, 0.27, 0.25, 90, -160, rx=0.28)[1:]],
    'N': [[(0.05, 0.0), (0.05, 1.0), (0.55, 0.0), (0.55, 1.0)]],
    'E': [[(0.55, 1.0), (0.06, 1.0), (0.06, 0.0), (0.55, 0.0)], [(0.06, 0.52), (0.46, 0.52)]],
    'W': [[(0.0, 1.0), (0.15, 0.0), (0.3, 0.72), (0.45, 0.0), (0.6, 1.0)]],
    'I': [[(0.3, 0.0), (0.3, 1.0)], [(0.15, 1.0), (0.45, 1.0)], [(0.15, 0.0), (0.45, 0.0)]],
    'F': [[(0.55, 1.0), (0.06, 1.0), (0.06, 0.0)], [(0.06, 0.52), (0.45, 0.52)]],
    'k': [[(0.06, 1.0), (0.06, 0.0)], [(0.5, 0.64), (0.06, 0.24)], [(0.2, 0.37), (0.55, 0.0)]],
    'A': [[(0.0, 0.0), (0.3, 1.0), (0.6, 0.0)], [(0.1, 0.34), (0.5, 0.34)]],
    'B': [[(0.06, 0.52)] + _arc(0.3, 0.76, 0.24, 270, 450, rx=0.22)[::-1][::-1] + [(0.06, 1.0), (0.06, 0.0)] + _arc(0.3, 0.26, 0.26, -90, 90, rx=0.26) + [(0.06, 0.52)]],
    'C': [_arc(0.33, 0.5, 0.5, 50, 310, rx=0.3)],
    'D': [[(0.06, 0.0), (0.06, 1.0), (0.2, 1.0)] + _arc(0.2, 0.5, 0.5, 90, -90, rx=0.38) + [(0.06, 0.0)]],
}
GLYPH['B'] = [[(0.06, 0.0), (0.06, 1.0), (0.28, 1.0)] + _arc(0.28, 0.76, 0.24, 90, -90, rx=0.24)[1:] + [(0.06, 0.52), (0.3, 0.52)] + _arc(0.3, 0.26, 0.26, 90, -90, rx=0.27)[1:] + [(0.06, 0.0)]]
GLYPH_W, GLYPH_SP = 0.6, 0.28      # 文字の幅と字間（高さを 1 として）


def label_width(txt, h):
    return len(txt) * h * (GLYPH_W + GLYPH_SP) - h * GLYPH_SP


def label(txt, x, y, h=1.6):
    """彫る文字（一筆の線、左下が (x, y)、高さ h）"""
    out = []
    for i, ch in enumerate(txt):
        ox = x + i * h * (GLYPH_W + GLYPH_SP)
        for st in GLYPH.get(ch, []):
            out.append(LineString([(ox + px * h, y + py * h) for px, py in st]))
    return out


def fit_label(txt, region, hs=(3.0, 2.7, 2.4, 2.1, 1.8, 1.6, 1.4), inset=0.5):
    """region（部品の中の隠れる所）に収まる、いちばん大きい文字。(線, 高さ) か None"""
    room = region.buffer(-inset)
    if room.is_empty:
        return None
    cx, cy = room.centroid.x, room.centroid.y
    x0, y0, x1, y1 = room.bounds
    for h in hs:
        w = label_width(txt, h)
        for ang in (0, 90, -90):
            best = None
            for fx in np.linspace(0, 1, 25):
                for fy in np.linspace(0, 1, 25):
                    px, py = x0 + fx * (x1 - x0), y0 + fy * (y1 - y0)
                    rect = affinity.rotate(box(px - w / 2, py - h / 2, px + w / 2, py + h / 2), ang, origin=(px, py))
                    if room.contains(rect):
                        d = math.hypot(px - cx, py - cy)
                        if best is None or d < best[0]:
                            best = (d, px, py)
            if best:
                _, px, py = best
                ls = label(txt, px - w / 2, py - h / 2, h)
                return [affinity.rotate(l, ang, origin=(px, py)) for l in ls], h
    return None


def raster_nest(items, W, H, res=0.25, gap=GAP, margin=MARGIN_SHEET, rots=(90, 270), keepout=None, xfirst=False):
    """FFT の畳み込みで、下から詰める（items は優先の順。各々 (key, geom)）"""
    from numpy.fft import rfft2, irfft2
    from matplotlib.path import Path

    def rast(g, nx, ny):
        ys, xs = np.mgrid[0:ny, 0:nx]
        pts = np.c_[(xs.ravel() + 0.5) * res, (ys.ravel() + 0.5) * res]
        out = np.zeros(nx * ny, bool)
        for p in getattr(g, 'geoms', [g]):
            ins = Path(np.asarray(p.exterior.coords)).contains_points(pts)
            out |= ins
        return out.reshape(ny, nx)
    nx, ny = int(round(W / res)), int(round(H / res))
    occ = np.zeros((ny, nx), bool)
    mx, my = margin if isinstance(margin, tuple) else (margin, margin)   # (板の端＝x、長い辺＝y)
    mxi, myi = int(round(mx / res)), int(round(my / res))
    occ[:myi, :] = occ[-myi:, :] = True
    occ[:, :mxi] = occ[:, -mxi:] = True
    if keepout is not None:
        occ |= rast(keepout, nx, ny)
    res_t, fail = {}, []
    for key, g in items:
        best = None
        for r in rots:
            g0 = g if g.geom_type == 'MultiPolygon' else Polygon(g.exterior.coords)
            gr = affinity.rotate(g0, r, origin=(0, 0))
            x0, y0, x1, y1 = gr.bounds
            pw, ph = int(np.ceil((x1 - x0 + gap) / res)) + 2, int(np.ceil((y1 - y0 + gap) / res)) + 2
            if pw >= nx or ph >= ny:
                continue
            gl = affinity.translate(gr, -x0 + gap / 2, -y0 + gap / 2).buffer(gap / 2)
            mask = rast(gl, pw, ph)
            conv = irfft2(rfft2(occ.astype(np.float32)) * rfft2(mask[::-1, ::-1].astype(np.float32), s=(ny, nx)), s=(ny, nx))
            valid = conv[ph - 1:ny, pw - 1:nx] < 0.5
            idx = np.argwhere(valid)
            if len(idx) == 0:
                continue
            k = (np.lexsort((idx[:, 0], idx[:, 1])) if xfirst else np.lexsort((idx[:, 1], idx[:, 0])))[0]
            i, j = idx[k]
            if best is None or ((j, i) < (best[0][1], best[0][0]) if xfirst else (i, j) < best[0]):
                best = ((i, j), r, mask, x0, y0)
        if best is None:
            fail.append(key)
            continue
        (i, j), r, mask, x0, y0 = best
        ph, pw = mask.shape
        occ[i:i + ph, j:j + pw] |= mask
        res_t[key] = (r, j * res + gap / 2 - x0, i * res + gap / 2 - y0)
    return res_t, fail


def tf(g, t):
    r, dx, dy = t
    return affinity.translate(affinity.rotate(g, r, origin=(0, 0)), dx, dy)


# ---------------------------------------------------------------- 01 試し切り
def test_sheets():
    """T1：しなベニヤ3（梁・台・治具）。T2：メープル1 mm（柱）。出力を3段、各段に桁の穴 A〜D、四角の穴、20 mm 角"""
    variants = [(c, (KETA[0] + c - KERF, KETA[1] + c - KERF)) for c in (0.0, 0.1, 0.2, 0.3)]   # 穴＝桁＋c（描くのは −0.2）
    cols = [('cut', '#FF0000'), ('cut2', '#FF8000'), ('cut3', '#FF00FF')]
    for tname, mat, w, h, note in [
            ('01_試し切り_T1_しなベニヤ3', 'shina3', 106, 86, 'しなベニヤ3の端（106×86）。段1〜3×（桁の穴 A〜D、柱の四角の穴 6.0・6.1・6.2、20 mm 角）'),
            ('01_試し切り_T2_メープル1', 'maple1', 95, 86, 'メープル1 mmのSの板の端（95×86）。段1〜3×（桁の穴 A〜D、幅6.0の帯と、つなぎ0.4、20 mm 角）')]:
        s = Sheet(tname, w, h, note, mat)
        for li, (lay, col) in enumerate(cols):
            s.layers[lay] = []
            s.colors[lay] = col
            oy = h - 4 - (li + 1) * 26
            ox = 4
            s.add(unary_union(label(str(li + 1), ox, oy + 14, 2.0)), 'eng')
            x = ox + 4
            for i, (c, (hw, hh)) in enumerate(variants):
                s.add(ellipse(x + 3, oy + 10, hw, hh), lay)
                s.add(unary_union(label('ABCD'[i], x + 2.2, oy + 3.5, 1.4)), 'eng')
                x += 7.5
            if mat == 'shina3':
                for i, a in enumerate((6.0, 6.1, 6.2)):
                    d = a - KERF
                    s.add(box(x + 1, oy + 10 - d / 2, x + 1 + d, oy + 10 + d / 2), lay)
                    s.add(unary_union(label(str(i + 1), x + 2.5, oy + 3.5, 1.4)), 'eng')
                    x += 9
            else:
                strip = box(x + 1, oy + 4, x + 1 + 6.0 + KERF, oy + 16)
                s.add(strip, lay, tabs=True)
                x += 10
            q = 20 + KERF
            s.add(box(x + 2, oy + 1, x + 2 + q, oy + 1 + q), lay)
        s.text(2, h + 1.5, f'{tname}：{note}', 2.5)
        s.save()
    return variants


def test_sheet_small():
    """T1を小さな端切れでも試せるように、上下左右を詰めた版（ユーザー 12-04）。中身は T1 と同じ：
    出力3段×（桁の楕円の穴 A〜D＝桁＋0・0.1・0.2・0.3、柱の四角の穴 1〜3＝6.0・6.1・6.2、20 mm 角）。
    各段は、左に段の番号、真ん中の上に楕円4つ・下に四角3つ、右に20角。縁1.5・あき1.2"""
    variants = [(c, (KETA[0] + c - KERF, KETA[1] + c - KERF)) for c in (0.0, 0.1, 0.2, 0.3)]
    cols = [('cut', '#FF0000'), ('cut2', '#FF8000'), ('cut3', '#FF00FF')]
    m, g = 1.5, 1.2
    q = 20 + KERF
    rowh = q
    pitch_e = 5.0                                  # 楕円（幅3.4）の間隔
    pitch_s = 7.0                                  # 四角（6.0）の間隔
    lab_w = 2.4
    mid_w = max(4 * pitch_e, 3 * pitch_s)
    W = round(m + lab_w + g + mid_w + g + q + m + 0.5, 1)
    H = round(2 * m + 3 * rowh + 2 * g + 0.5, 1)
    s = Sheet('01_試し切り_T1_しなベニヤ3_小', W, H,
              f'しなベニヤ3の端切れ（{W:g}×{H:g}以上）。T1と同じ中身を詰めた版。段1〜3（赤・橙・紫）×（桁の穴 A〜D、柱の四角の穴 1〜3＝6.0・6.1・6.2、20 mm 角）。'
              '縁は1.5なので、板はクリップかテープで押さえる', 'shina3')
    s.add(box(0, 0, W, H), 'ref')
    for li, (lay, col) in enumerate(cols):
        s.layers[lay] = []
        s.colors[lay] = col
        y0 = H - m - (li + 1) * rowh - li * g          # この段の下の端
        x = m
        s.add(unary_union(label(str(li + 1), x + 0.3, y0 + rowh / 2 - 1.0, 2.0)), 'eng')
        x += lab_w + g
        # 上：楕円4つ（縦長、高さ5.2）とその下の文字
        ye = y0 + rowh - 0.3 - KETA[1] / 2
        for i, (c, (hw, hh)) in enumerate(variants):
            cx = x + pitch_e * i + pitch_e / 2
            s.add(ellipse(cx, ye, hw, hh), lay)
            s.add(unary_union(label('ABCD'[i], cx - 0.45, ye - hh / 2 - 2.0, 1.3)), 'eng')
        # 下：四角3つとその上の文字
        for i, a in enumerate((6.0, 6.1, 6.2)):
            d = a - KERF
            cx = x + pitch_s * i + pitch_s / 2
            s.add(box(cx - d / 2, y0 + 0.3, cx + d / 2, y0 + 0.3 + d), lay)
            s.add(unary_union(label(str(i + 1), cx - 0.4, y0 + 0.3 + d + 0.5, 1.3)), 'eng')
        x += mid_w + g
        s.add(box(x, y0, x + q, y0 + q), lay)
    s.save()
    return W, H


# ---------------------------------------------------------------- 02 柱（メープル1 mm×6枚）
LAYERS6 = ['1_外の層_下（裏返す）', '2_芯', '3_芯', '4_芯', '5_芯', '6_外の層_上']


def column_sheets(cols, beams, floors, sheetW=585.0, sheetH=95.0, batch_name='1回目', keys=None, spacer_keys=None, order_file=None, strips=False):
    """6枚の板（1枚目は裏返して一番下）。どの板も同じ位置に部品とピン穴。1台のレーザーの台に6枚を並べて一度に切る"""
    pin_y = sheetH / 2
    pins = [Point(END_MARGIN + 2.0, pin_y), Point(sheetW - END_MARGIN - 2.0, pin_y)]
    keep = unary_union([p.buffer(PIN_D / 2 + 0.8) for p in pins])
    # 優先：北西（k15〜k18）→ 北から
    order = sorted(cols, key=lambda c: (-c['k'], POS.index(c['pos'])))
    if keys is not None:
        order = [c for c in order if (c['k'], c['pos']) in keys]
    xfirst = True
    if order_file:
        # 並べる順を、探して見つけた物に固定する（12-02：東の柱の頭が四角になり、ふつうの順では 6枚に 28〜29本しか入らない）
        od = json.load(open(os.path.join(HERE, order_file)))
        rank = {tuple(k): i for i, k in enumerate(od['order'])}
        order = sorted(order, key=lambda c: rank.get((c['k'], c['pos']), 999))
        xfirst = od['xfirst']
    fps = []
    extra = spacers(beams, floors, cols)       # 芯の4枚だけに入る詰め木（4 mm の積層になる）
    for c in order:
        fp = unary_union([c['core']] + c['top'] + c['bot']).buffer(KERF / 2)
        fps.append(((c['k'], c['pos']), fp))
    # 12-01（ユーザー）：メープルは M 6枚＋追加 2枚（195 に 3つ切り×2）しか無い。板の端まで使う（縁 1.5、あき 0.8）、左から詰める
    t, fail = raster_nest(fps, sheetW, sheetH, keepout=keep, gap=COL_GAP, margin=(END_MARGIN, COL_MARGIN), xfirst=xfirst)
    end_m = END_MARGIN
    if fail:
        # 端のあきは「できれば」（ユーザー 12-02：詰める方が大事なこともある）。入りきらなければ端も詰める
        pins = [Point(COL_MARGIN + 2.0, pin_y), Point(sheetW - COL_MARGIN - 2.0, pin_y)]
        keep = unary_union([p.buffer(PIN_D / 2 + 0.8) for p in pins])
        t, fail = raster_nest(fps, sheetW, sheetH, keepout=keep, gap=COL_GAP, margin=COL_MARGIN, xfirst=xfirst)
        end_m = COL_MARGIN
    # 詰め木は、柱を置いた残りに（1回目に入らない分は 2回目に）
    if spacer_keys is not None:
        extra = [(n, g) for n, g in extra if n in spacer_keys]
    if keys is None or order_file or spacer_keys is not None:
        occ = unary_union([tf(fp, t[k]).buffer(COL_GAP / 2) for k, fp in fps if k in t] + [keep])
        t2, fail2 = raster_nest([(n, g.buffer(KERF / 2)) for n, g in extra], sheetW, sheetH, keepout=occ, rots=(0, 90), gap=COL_GAP, margin=(end_m, COL_MARGIN))
    else:
        t2, fail2 = {}, []
    done = [c for c in order if (c['k'], c['pos']) in t]
    # 6枚を台の上に縦に、すき間なくくっつけて並べる（12-01、ユーザー：前は板と板のあいだ 10 mm で、枠が板からはみ出た）。
    # 1枚ずつのファイル（02_柱_<回>_<n>枚目_…）も書く。どちらも板の左下の角が原点
    bedW = sheetW
    bedH = 6 * sheetH      # strips のときは M の板 1枚（95）を 6本の帯に分ける
    note = (f'メープル1 mm の板（95×{sheetW:g}）。上から{"・".join(LAYERS6)}。'
            f'柱{len(done)}本（{", ".join(f"k{k}{p}" for k, p in sorted(t))}）＋詰め木{len(t2)}個。'
            f'1枚目（外の層の下）は、切ったあと長い辺を軸に裏返して一番下に重ねる（彫った柱脚の線が外を向く）。'
            f'ピン φ{PIN_D} で6枚を重ねる')
    if strips:
        big = Sheet(f'02_柱_{batch_name}_メープルM1枚_6本の帯', round(bedW), round(bedH),
                    f'M の板（95×585）を1枚、黒の枠に合わせて置く。長い向きに 6本の帯（幅 {sheetH:.2f}）に切り分け、上の帯から 1〜6枚目。' + note, 'maple1')
        for i in range(1, 6):
            big.add(LineString([(-0.5, i * sheetH), (sheetW + 0.5, i * sheetH)]), 'cut_last')
    else:
        big = Sheet(f'02_柱_{batch_name}_メープル1_6枚', round(bedW), round(bedH),
                    '6枚を縦にすき間なくくっつけて台に並べ、黒の枠に合わせる。' + note, 'maple1')
    singles = [Sheet(f'02_柱_{batch_name}_{lname}', round(sheetW), round(sheetH),
                     f'1枚だけ。板の左下の角を原点に置く。{li + 1}枚目：{lname}。' + note, 'maple1') for li, lname in enumerate(LAYERS6)]
    for li, lname in enumerate(LAYERS6):
      for s, oy in ((big, bedH - (li + 1) * sheetH), (singles[li], 0.0)):
        ox = 0
        mirror = (li == 0)

        def place(g):
            if mirror:
                g = affinity.scale(g, 1, -1, origin=(0, sheetH / 2))
            return affinity.translate(g, ox, oy)
        s.add(place(box(0, 0, sheetW, sheetH)), 'ref')
        s.text(ox + 1, oy + sheetH - 3.5, f'{li + 1}枚目：{lname}', 2.5)
        for p in pins:
            s.add(place(p.buffer((PIN_D - KERF) / 2, 32)), 'cut')
        for c in done:
            tt = t[(c['k'], c['pos'])]
            if lname.startswith(('2', '3', '4', '5')):
                parts_ = [c['core']]
            elif li == 0:
                parts_ = c['bot']
            else:
                parts_ = c['top']
            for g in parts_:
                s.add(place(tf(outline(g), tt)), 'cut', tabs=True)
            if li in (0, 5):        # 柱脚の線（FL、立ち上がりから出る所）：外の層の外の面に彫る
                for g in parts_:
                    if g.bounds[1] < -FOOT + 0.5:
                        x0, _, x1, _ = g.intersection(box(-1e6, -0.05, 1e6, 0.05)).bounds
                        s.add(place(tf(LineString([(x0 + 0.3, 0), (x1 - 0.3, 0)]), tt)), 'eng')
            if li == 5:             # 番号：上の外の層の、立ち上がりに隠れる足の所（FL−2〜−8）に彫る。k と 1＝東・2＝内・3＝西
                for g in parts_:
                    if g.bounds[1] < -FOOT + 0.5:
                        lab = f'{c["k"]}-{LABEL[c["pos"]]}'
                        fl = fit_label(lab, g.intersection(box(-1e6, -8.6, 1e6, -1.4)), hs=(2.4, 2.1, 1.8, 1.6, 1.4, 1.2), inset=0.5)
                        if fl is None:
                            print('柱の番号が入らない', lab)
                        else:
                            s.add(place(tf(unary_union(fl[0]), tt)), 'eng')
        if li in (1, 2, 3, 4):
            for n, g in extra:
                if n in t2:
                    s.add(place(tf(outline(g), t2[n])), 'cut', tabs=True)
    if not strips:
        for sg in singles:
            sg.save()
    if strips:
        big.save()
    elif sheetW * 3 <= 585.0:
        # 12-01（ユーザー）：短い板は手で切らず、M の板（95×585）をそのまま台に並べ、レーザーで 3つに切り分ける。
        # 1枚目の M に 1〜3枚目、2枚目の M に 4〜6枚目。区切りの線（赤）は 195 と 390
        cell = 585.0 / 3
        m2 = Sheet(f'02_柱_{batch_name}_メープルM2枚', 585, round(2 * sheetH),
                   f'M の板（95×585）を2枚、縦にすき間なくくっつけて台に並べ、黒の枠に合わせる。上の M＝1〜3枚目、下の M＝4〜6枚目（左から）。'
                   f'区切りの線（{cell:g} おき）も切るので、切ったら 6枚に分かれる。' + note, 'maple1')
        for li, sg in enumerate(singles):
            bx = (li % 3) * cell + (cell - sheetW) / 2
            by = (1 - li // 3) * sheetH
            for lay, items in sg.layers.items():
                if lay == 'ref':
                    continue
                for g, tabs in items:
                    m2.add(affinity.translate(g, bx, by), lay, tabs=tabs)
            m2.text(bx + 1, by + sheetH - 3.5, f'{li + 1}枚目：{LAYERS6[li]}', 2.5)
        for bi in range(2):
            m2.add(box(0, bi * sheetH, 585, (bi + 1) * sheetH), 'ref')
            for k in (1, 2):
                m2.add(LineString([(k * cell, bi * sheetH - 0.5), (k * cell, (bi + 1) * sheetH + 0.5)]), 'cut_last')
        m2.save()
    else:
        big.save()
    return done, fail, t2, fail2


def spacers(beams, floors, cols):
    """芯の4枚に入れる詰め木（4 mm）：
    - 西の外壁の中（壁の厚さ200→4 mm）：対の梁の延長のあいだ（光の筋は外壁の内の面で止まる、kettei 11-27）
    - k18 の耐風梁の対のあいだ（1 m 前後おき、kettei 11-27）"""
    out = []
    WALL = 200 * S
    for k in range(8, 19):
        bs = [b['g'] for b in beams if b['k'] == k]
        w = [c for c in cols if c['k'] == k and c['pos'] == 'W'][0]
        shaft = unary_union(w['top'] + w['bot'])
        xw = shaft.bounds[0]                       # 西の柱の外の面＝外壁の内の面
        zone = box(xw - WALL, -1e3, xw, 1e3)
        g = bs[0].intersection(bs[1]).intersection(zone).difference(w['core'].buffer(0.05))
        g = Polygon(g.exterior.coords) if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area)
        out.append((f'壁{k}', Polygon(g.exterior.coords).simplify(0.02)))
    fl = [f['g'] for f in floors if f['k'] == 18]
    c18 = sorted([c for c in cols if c['k'] == 18], key=lambda c: -c['core'].centroid.x)
    xs = [unary_union(c['top'] + c['bot']).centroid.x for c in c18]   # E, I, W の芯
    both = fl[0].intersection(fl[1])
    stations = [(xs[0] + xs[1]) / 2, xs[1] + (xs[2] - xs[1]) / 3, xs[1] + 2 * (xs[2] - xs[1]) / 3]
    for i, x in enumerate(stations):
        g = both.intersection(box(x - 100 * S, -1e3, x + 100 * S, 1e3))
        g = g if g.geom_type == 'Polygon' else max(g.geoms, key=lambda q: q.area)
        out.append((f'風{i + 1}', Polygon(g.exterior.coords).simplify(0.02)))
    return out


# ---------------------------------------------------------------- 03 梁（しなベニヤ3）
def beam_sheet(beams, floors, cols, W=841.0, H=594.0, use_h=240.0, name='03_梁と台と治具_しなベニヤ3', extras=True, y_off=0.0, note=None):
    """A1 の上の帯（841×use_h）に、屋根の梁22・2階の床梁10・耐風梁2、台、治具。残りは底板のためにあけておく"""
    items = []
    for b in beams:
        items.append((f'{b["k"]}{b["side"]}', b['g'], 'roof', b['k']))
    for f in floors:
        items.append((f'{f["k"]}{f["side"]}{"F" if f["kind"] == "2階の床梁" else "W"}', f['g'], 'floor', f['k']))
    # 番号は部品そのものに、柱の凹みに入って隠れる所（梁∩柱）に彫る（ユーザー 12-01：切り離すと分からなくなる）
    labs = {}
    for n, g, kind, k in items:
        lab = n.replace('F', '-2').replace('W', '-3') if kind == 'floor' else n
        best = None
        for c in cols:
            if c['k'] != k:
                continue
            reg = g.intersection(c['core'])
            if reg.is_empty or reg.area < 20:
                continue
            for r in getattr(reg, 'geoms', [reg]):
                f = fit_label(lab, r)
                if f and (best is None or f[1] > best[1]):
                    best = f
        if best is None:
            print('番号が入らない', n)
        labs[n] = unary_union(best[0]) if best else None
    # 梁は上端の直線が水平になるように回してから詰める
    prep = []
    for n, g, kind, k in items:
        ext = np.array(g.exterior.coords)
        top = ext[ext[:, 1] > g.bounds[3] - 0.5]
        hull = g.convex_hull
        best = None
        for a in np.linspace(-35, 35, 141):
            r = affinity.rotate(hull, a, origin=(0, 0))
            hh = r.bounds[3] - r.bounds[1]
            if best is None or hh < best[0]:
                best = (hh, a)
        prep.append((n, affinity.rotate(g, best[1], origin=(0, 0)), kind))
        if labs.get(n) is not None:
            labs[n] = affinity.rotate(labs[n], best[1], origin=(0, 0))
    # 柱の台（遊戯室の中の内の柱、k11〜k18：10 mm 角、厚さ＝床の板、柱の穴）
    pads = []
    for k in (range(11, 19) if extras else []):
        cI = [c for c in cols if c['k'] == k and c['pos'] == 'I'][0]
        pads.append((f'台{k}', box(-5, -5, 5, 5).difference(box(-COL_HOLE / 2, -COL_HOLE / 2, COL_HOLE / 2, COL_HOLE / 2)), 'pad'))
    jigs = []
    for i in range(4 if extras else 0):     # コの字のブロック（溝 6.0＋遊び0.1、深さ 10）
        u = box(0, 0, 20, 16).difference(box(7, 6, 7 + 6.1, 16.1))
        jigs.append((f'コ{i + 1}', u, 'jig'))
    for i in range(2 if extras else 0):     # 長い当て（GL の線）
        jigs.append((f'当て{i + 1}', box(0, 0, 300, 10), 'jig'))
    allp = prep + pads + jigs
    def fp(n, g, kind):
        o = outline(g) if g.interiors else Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2)
        return o
    t, fail = raster_nest([(n, fp(n, g, kind)) for n, g, kind in allp], W, use_h, res=0.5, rots=(0, 180))
    s = Sheet(name, round(W), round(H),
              f'しなベニヤ3 A1（841×594）の上の帯 約{use_h:g} mm を使う（残りは底板のためにあけておく）。'
              f'屋根の梁22・2階の床梁10・耐風梁2・柱の台8（遊戯室の中の内の柱、k11〜k18）・コの字のブロック4・長い当て2。'
              f'梁の番号は部品の、柱の凹みに入って隠れる所に彫る（ユーザー 12-01）。彫った面を柱の側に向けて組む', 'shina3')
    if note:
        s.note = note + '。梁の番号は部品の、柱の凹みに入って隠れる所に彫る。彫った面を柱の側に向けて組む'
    s.add(box(0, 0, W, H), 'ref')
    if y_off:
        s.add(box(0, H - 290.0, W, H - 235.0), 'ref')     # 11-30 の板の、03 と 06 のあいだの残りの帯
        s.note += '。12-01：11-30に03・06を切ったA1の残りの帯（上から235〜290）に置いた。その板を同じ原点（左上の角）で台に戻して切る'
    else:
        s.add(box(0, H - use_h, W, H), 'ref')
    for n, g, kind in allp:
        if n not in t:
            continue
        gg = tf(outline(g) if g.interiors else Polygon(g.exterior.coords).buffer(KERF / 2, join_style=2), t[n])
        gg = affinity.translate(gg, 0, H - use_h + y_off)
        s.add(gg, 'cut', tabs=(kind in ('pad', 'jig')) or gg.bounds[2] - gg.bounds[0] < 250)
        if kind in ('roof', 'floor') and labs.get(n) is not None:
            s.add(affinity.translate(tf(labs[n], t[n]), 0, H - use_h + y_off), 'eng')
    s.save()
    return t, fail


def acryl_keys(n_keys=6):
    """仮のキー：アクリル3 mm の楕円を4枚重ねて長さ12（梁＋柱＋梁）。木工用ボンドが付かない"""
    s = Sheet('04_仮のキー_アクリル3', 60, 30, f'アクリル3 mm の端（60×30）。楕円{KETA[0]}×{KETA[1]}を{4 * n_keys}枚（4枚で1本、{n_keys}本）', 'acryl')
    i = 0
    for r in range(3):
        for c in range(8):
            g = ellipse(4 + c * 6.5, 4 + r * 7.5, KETA[0] + KERF, KETA[1] + KERF)
            s.add(g, 'cut')
    s.save()


RECUT = {'beam': (8, 18), 'col': {(8, 'M1'), (8, 'M2'), (8, 'W'), (18, 'W')}}   # 11-30：k8・k18の西の柱を東へ（案A）


def recut(beams, floors, cols):
    """切り直しの部品だけの板（python3 laser_kako.py --recut）"""
    bs = [b for b in beams if b['k'] in RECUT['beam']]
    fs = [f for f in floors if f['k'] in RECUT['beam']]
    # 12-01：11-30 に 03・06 を切った A1 の、03 と 06 のあいだの残りの帯（上から 235〜290）に置く。同じ原点で板を戻して切る
    t, f = beam_sheet(bs, fs, cols, W=841.0, H=594.0, use_h=240.0, name='07_切り直し_梁_k8_k18_しなベニヤ3', extras=False, y_off=-45.0)
    print('切り直しの梁と床梁', sorted(t), 'はみ出し', f)
    for w2 in (190.0, 285.0, 585.0):
        d2, fl2, _, _ = column_sheets(cols, beams, floors, sheetW=w2, batch_name='切り直し_k8_k18', keys=RECUT['col'])
        if not fl2:
            break
    print('切り直しの柱', [(c['k'], c['pos']) for c in d2], '板', w2, fl2)



def head_pieces(cols, sets=2):
    """東の柱の頭の、梁の頭を包む小さな片（外の層の 1枚目と 6枚目）だけを切り直す（ユーザー 12-02：細くて飛んだ）。
    どれも約 5×9。k ごとに縦に並べ、上から 6枚目・1枚目（裏返す）を sets 組。番号は部品の外（残りの板）に彫る"""
    E = sorted([c for c in cols if c['pos'] == 'E'], key=lambda c: c['k'])
    pitch_x, pitch_y = 11.0, 13.0
    m = END_MARGIN
    rows = []
    for si in range(sets):
        rows += [('top', '6', si), ('bot', '1', si)]
    W = round(2 * m + 8 + len(E) * pitch_x)
    H = round(2 * m + 6 + len(rows) * pitch_y)
    s = Sheet('08_東の柱の頭の片_メープル1', W, H,
              f'メープル1 mm の残りの板（{W}×{H} 以上）。東の柱 k8〜k18 の、梁の頭を包む小さな片（外の層）。'
              f'上から 6枚目・1枚目（裏返す）を{sets}組（2組目は予備）。列の上の数字が k、行の左の数字が何枚目か。'
              f'細くて飛びやすいので、つなぎを残す。エアアシストを弱めるか、板の上に弱い粘着のマスキングテープを貼ってから切るとよい', 'maple1')
    s.add(box(0, 0, W, H), 'ref')
    for ci, c in enumerate(E):
        x0 = m + 8 + ci * pitch_x
        s.add(unary_union(label(str(c['k']), x0 + 1.0, H - m - 2.6, 2.2)), 'eng')
        for ri, (nm, lay, si) in enumerate(rows):
            small = [g for g in c[nm] if g.area < 50]
            if not small:
                continue
            g = small[0]
            # 針のように細い先（幅 0.8 未満）は、レーザーで焼けて飛ぶだけなので落とす
            g = g.buffer(-0.4, join_style=2).buffer(0.4, join_style=2)
            if g.geom_type == 'MultiPolygon':
                g = max(g.geoms, key=lambda q: q.area)
            if nm == 'bot':
                g = affinity.scale(g, 1, -1, origin=g.centroid)    # 1枚目は裏返して重ねるので、鏡に描く
            g = outline(g)
            bx0, by0, bx1, by1 = g.bounds
            y0 = H - m - 6 - (ri + 1) * pitch_y
            g = affinity.translate(g, x0 + (pitch_x - 1.0 - (bx1 - bx0)) / 2 - bx0, y0 + (pitch_y - 1.0 - (by1 - by0)) / 2 - by0)
            s.add(g, 'cut', tabs=True)
            if ci == 0:
                s.add(unary_union(label(lay, m + 1.0, y0 + pitch_y / 2 - 1.1, 2.2)), 'eng')
    s.save()
    return len(E) * len(rows)


def recut_layers(cols, items, name, sheetW=585.0, sheetH=95.0, note='', x_off=0.0):
    """柱の一部の層だけを切り直す（12-03、ユーザー：1回目の板がエアで動いてずれた）。
    items：[(k, pos, 層)]。層 1＝外の層の下（裏返す）、2〜5＝芯（どれも同じ形）、6＝外の層の上。
    番号は足の所（FL−1.4〜−8.6、立ち上がりに隠れる）に彫る。芯にも彫る（重ねると隠れる）"""
    byk = {(c['k'], c['pos']): c for c in cols}
    geo = []
    for k, pos, li in items:
        c = byk[(k, pos)]
        parts_ = [c['core']] if li in (2, 3, 4, 5) else (c['bot'] if li == 1 else c['top'])
        if li == 1:     # 1枚目は裏返して重ねるので鏡に描く。詰める前に鏡にする（詰めたあとで鏡にすると隣と重なる、12-03）
            parts_ = [affinity.scale(g, -1, 1, origin=(0, 0)) for g in parts_]
        n = sum(1 for g_ in geo if g_[0][:3] == (k, pos, li))
        geo.append(((k, pos, li, n), parts_))
    fps = [(key, unary_union(parts_).buffer(KERF / 2)) for key, parts_ in geo]
    t, fail = raster_nest(fps, sheetW, sheetH, gap=COL_GAP, margin=(END_MARGIN, COL_MARGIN), xfirst=True)
    if fail:
        t, fail = raster_nest(fps, sheetW, sheetH, gap=COL_GAP, margin=COL_MARGIN, xfirst=True)
    s = Sheet(name, round(sheetW), round(sheetH), note, 'maple1')
    s.add(box(0, 0, sheetW, sheetH), 'ref')
    for key, parts_ in geo:
        if key not in t:
            continue
        k, pos, li, _ = key
        tt = t[key]
        placed = [affinity.translate(tf(g, tt), x_off, 0) for g in parts_]
        mir = lambda g: g
        for g, g0 in zip(placed, parts_):
            s.add(mir(outline(g)), 'cut', tabs=True)
            if g0.bounds[1] < -FOOT + 0.5:
                if li in (1, 6):    # 柱脚の線
                    x0, _, x1, _ = g0.intersection(box(-1e6, -0.05, 1e6, 0.05)).bounds
                    s.add(affinity.translate(tf(LineString([(x0 + 0.3, 0), (x1 - 0.3, 0)]), tt), x_off, 0), 'eng')
                lab = f'{k}-{LABEL[pos]}'
                fl = fit_label(lab, g0.intersection(box(-1e6, -8.6, 1e6, -1.4)), hs=(2.4, 2.1, 1.8, 1.6, 1.4, 1.2), inset=0.5)
                if fl:
                    s.add(affinity.translate(tf(unary_union(fl[0]), tt), x_off, 0), 'eng')
    s.save()
    return t, fail

if __name__ == '__main__':
    import sys
    beams, floors, cols = load()
    if '--recut-1203' in sys.argv:
        # 12-03（ユーザー）：1回目で使えなかった片。芯 11＋置き換えたい 2（8-4・11-2・13-2・14-1・14-2・15-2・15-3・16-2・17-1・17-2・17-3）と、14-1 の 1枚目
        P = {1: 'E', 2: 'I', 3: 'W', 4: 'M1', 5: 'M2'}
        bad = [(8, 4), (11, 2), (13, 2), (14, 1), (14, 2), (15, 2), (15, 3), (16, 2), (17, 1), (17, 2), (17, 3), (13, 1), (18, 2)]   # 13-1・18-2：使えるが置き換えたい（12-03）
        items = [(k, P[n], 3) for k, n in bad] + [(14, 'E', 1)]
        items = items + items          # 予備を1組（入らなければ予備だけ減る）
        t, fail = recut_layers(cols, items, '09_柱の切り直し_芯13と14-1の1枚目_メープル1',
                               note='メープル1 mm の M 1枚（95×585）。1回目で使えなかった片と置き換えたい片（と、入るだけの予備）：芯13（番号は足の所に彫った、重ねると隠れる）と、14-1 の 1枚目（外の層の下、裏返す。柱脚の線つき）。'
                                    '板は1枚だけで切る。長い辺の外にペグを当て、エアアシストを弱める。左の端はクリップで止めるので、部品を5右へずらした（ユーザー 12-03）', x_off=5.0)
        print('切り直し', len(t), '入らない', fail)
        sys.exit(0)
    if '--heads' in sys.argv:
        print('頭の片', head_pieces(cols))
        sys.exit(0)
    if '--recut-k8s-floor' in sys.argv:
        # 12-03（ユーザー）：k8 の 2階の床梁の対のうち南の側の先を、南東の角の柱の面まで延ばした（kakou 2026-12-03 09:30）。この1枚だけ切り直す
        fs = [f for f in floors if f['k'] == 8 and f['side'] == 'S' and f['kind'] == '2階の床梁']
        t, f = beam_sheet([], fs, cols, W=220.0, H=40.0, use_h=40.0, name='10_切り直し_k8南の2階の床梁_しなベニヤ3', extras=False)
        print('k8南の床梁', t, f)
        sys.exit(0)
    if '--recut-beams-1203' in sys.argv:
        # 12-03（ユーザー）：03（11-30に最初に切った梁）は出力が弱く、切れていない所があった。A1の半分くらいの予備で切り直す。
        # ついでに西の頭の出っ張り（kakou 12-02 10:30で梁の頭の膨らみを無くした）も直る。今の架構（kakou 2026-12-03 19:50）の梁22・床梁10・耐風梁2を全部
        for W_, H_, tag in ((841.0, 297.0, '841x297'), (420.0, 594.0, '420x594')):
            t, f = beam_sheet(beams, floors, cols, W=W_, H=H_, use_h=H_, name=f'14_梁の切り直し_全部_しなベニヤ3_{tag}', extras=False,
                              note=f'しなベニヤ3、A1の半分（{tag}）。11-30に切った03の梁が切れきらなかったので、全部を今の架構（{D.get("version")}）で切り直す（ユーザー 12-03）。西の頭の膨らみは無くなった')
            print(tag, '入った', len(t), '入らない', f)
        sys.exit(0)
    if '--recut' in sys.argv:
        recut(beams, floors, cols)
        sys.exit(0)
    print(VERSION, '梁', len(beams), '床梁・耐風梁', len(floors), '柱', len(cols))
    if '--test-small' in sys.argv:
        print(test_sheet_small())
        sys.exit(0)
    test_sheets()
    # 12-02（ユーザー）：12-01 に 2回目（k8I・k8W・k9I と、古い形の k8E・k9E）を切った。東の柱の頭が四角になったので k8E・k9E は切り直す。
    # 1回目＝M 6枚に、残りの 30本（並べる順は data/order_1kaime.json）。3回目＝買い足した M の 1枚を 6本の帯にして k8E・k9E（と、入らなかった物）
    done_2 = {(8, 'I'), (8, 'W'), (9, 'I')}
    k3 = {(8, 'E'), (9, 'E')}
    k1 = {(c['k'], c['pos']) for c in cols} - done_2 - k3
    done, fail, t2, f2 = column_sheets(cols, beams, floors, keys=k1, order_file='data/order_1kaime.json')
    print('柱 1回目', len(done), 'はみ出し', fail, '詰め木', len(t2), f2)
    d3, fl3, t32, f32 = column_sheets(cols, beams, floors, sheetW=585.0, sheetH=95.0 / 6, batch_name='3回目', keys=k3 | set(fail), spacer_keys=set(f2), strips=True)
    print('柱 3回目', len(d3), fl3, '詰め木', len(t32), f32)
    t, f = beam_sheet(beams, floors, cols)
    print('梁', len(t), 'はみ出し', f)
    acryl_keys()
