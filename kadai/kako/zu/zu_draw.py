# -*- coding: utf-8 -*-
VERSION = 'zu_draw 2026-12-06 16:40'     # 版（直すたびに、そのときの時刻に）
"""
課題の図面（A2）を描く。線は Rhino の zu_export.py が書いた zu/data/zu_*.json。

    python3 kadai/kako/zu/zu_draw.py [出力のフォルダ]

紙の単位は mm。伏図は 1/100。文字の書体は SVG ではヒラギノ角ゴ（Mac で開くと）、PDF は Noto Sans CJK（クラウドで作るとき）。
線の太さ（1/100 の構造図の慣例）：切断した柱 0.5（塗り）、見えの大梁 0.35、小梁・母屋 0.18、通り芯 0.13 の一点鎖線、寸法 0.13。
"""
import json, math, os, re, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Circle, Rectangle
from matplotlib import font_manager as fm
import logging
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
OUTD = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out')

# 書体
for f in fm.findSystemFonts():
    if 'NotoSansCJK' in f.replace(' ', '') and 'Regular' in f:
        fm.fontManager.addfont(f)
plt.rcParams['font.family'] = ['Hiragino Kaku Gothic ProN', 'Noto Sans CJK JP', 'sans-serif']
plt.rcParams['svg.fonttype'] = 'none'
plt.rcParams['pdf.fonttype'] = 42

# 架構の線（kabeji と同じ）
CX, CY, RW = 194662.93237, -41348.26335, 205017.7
TH_S = math.atan2(-65173.47495 - CY, -8965.4788 - CX) % (2 * math.pi)
VIEW0 = (-17000.0, -29000.0)        # zu_export の平面の書き出しの原点（カメラの的）
A2 = (594.0, 420.0)
PT = 72.0 / 25.4                    # mm → pt（線の太さ）


def theta(k):
    return TH_S - (k - 1.0) * 3000.0 / RW


def k_of(x, y):
    t = math.atan2(y - CY, x - CX)
    t = t + 2 * math.pi * round((TH_S - t) / (2 * math.pi))
    return 1 + (TH_S - t) * RW / 3000.0


def load(name):
    with open(os.path.join(DATA, 'zu_%s.json' % name), encoding='utf-8') as f:
        return json.load(f)


class Sheet:
    def __init__(self, title, no):
        self.fig = plt.figure(figsize=(A2[0] / 25.4, A2[1] / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, A2[0])
        self.ax.set_ylim(0, A2[1])
        self.ax.set_aspect('equal')
        self.ax.axis('off')
        self.title, self.no = title, no
        self._frame()

    def _frame(self):
        ax = self.ax
        ax.add_patch(Rectangle((10, 10), A2[0] - 20, A2[1] - 20, fill=False, lw=0.5 * PT))
        # 表題欄（右下）
        x0, y0, w, h = A2[0] - 10 - 170, 10, 170, 22
        ax.add_patch(Rectangle((x0, y0), w, h, fill=False, lw=0.35 * PT))
        for xx in (x0 + 60, x0 + 135):
            ax.plot([xx, xx], [y0, y0 + h], color='k', lw=0.18 * PT)
        ax.plot([x0, x0 + 60], [y0 + 11, y0 + 11], color='k', lw=0.18 * PT)
        ax.text(x0 + 2, y0 + 16.5, '建築設計実習II–2「架構と建築」　構造システム概要', fontsize=6.0, va='center', gid='表題欄')
        ax.text(x0 + 2, y0 + 5.5, 'こどもたちの育ち舎　西館の遊戯室', fontsize=6.0, va='center', gid='表題欄')
        ax.text(x0 + 62, y0 + 11, self.title, fontsize=10.5, va='center', weight='bold', gid='表題欄')
        ax.text(x0 + 137, y0 + 16.5, '図面番号　S-%02d' % self.no, fontsize=6.0, va='center', gid='表題欄')
        ax.text(x0 + 137, y0 + 5.5, '2026.12.07　木田', fontsize=6.0, va='center', gid='表題欄')

    def save(self, base):
        """12-06（ユーザー：原本は構造を正しく持てる形に）：.ai を原本にするため、描いた物を JSON に書き出す
        （zu/ai/zu_build.jsx が Illustrator で本物の線と文字に組む）。PNG は見直し用。"""
        os.makedirs(OUTD, exist_ok=True)
        items = export_items(self.ax)
        items += getattr(self, 'extra', [])
        json.dump(dict(version=VERSION, base=base, no=self.no, title=self.title, page_mm=list(A2), items=items),
                  open(os.path.join(OUTD, base + '.json'), 'w', encoding='utf-8'), ensure_ascii=False)
        self.fig.savefig(os.path.join(OUTD, base + '.png'), dpi=110)
        plt.close(self.fig)
        return
        sv = os.path.join(OUTD, base + '.svg')
        self.fig.savefig(sv)
        plt.close(self.fig)
        # 同じ id が重なると Illustrator が名前を落とす：二つ目からは「名前_2」…（読み込むスクリプトが番号を外す）
        import re as _re
        seen = {}
        def _uniq(m):
            k = m.group(1)
            seen[k] = seen.get(k, 0) + 1
            return 'id="%s"' % (k if seen[k] == 1 else '%s_%d' % (k, seen[k]))
        txt = open(sv, encoding='utf-8').read()
        open(sv, 'w', encoding='utf-8').write(_re.sub(r'id="([^"]+)"', _uniq, txt))


class Plan:
    """1/100 の伏図。world（mm）→ 紙（mm）：(x − ox)/100 を紙の (px, py) へ"""

    def __init__(self, sheet, px, py, ox=-17000.0, oy=-29000.0, s=100.0):
        self.sh, self.ax = sheet, sheet.ax
        self.px, self.py, self.ox, self.oy, self.s = px, py, ox, oy, s

    def P(self, x, y):
        return (self.px + (x - self.ox) / self.s, self.py + (y - self.oy) / self.s)

    def line(self, pts, lw=0.25, color='k', ls='-', z=2, gid=None):
        q = [self.P(x, y) for x, y in pts]
        ln, = self.ax.plot([a for a, b in q], [b for a, b in q], color=color, lw=lw * PT, ls=ls, solid_capstyle='butt', zorder=z)
        if gid:
            ln.set_gid(gid)

    def poly(self, pts, fc='k', ec='k', lw=0.35, z=3, hatch=None, gid=None):
        q = [self.P(x, y) for x, y in pts]
        pt = self.ax.add_patch(MPoly(q, closed=True, fc=fc, ec=ec, lw=lw * PT, zorder=z, hatch=hatch))
        if gid:
            pt.set_gid(gid)

    def text(self, x, y, s, size=2.5, rot=0.0, ha='center', va='center', z=6, bg=True, **kw):
        a, b = self.P(x, y)
        t = self.ax.text(a, b, s, fontsize=size * PT, rotation=rot, ha=ha, va=va, zorder=z,
                         rotation_mode='anchor', **kw)
        if bg:
            t.set_bbox(dict(fc='white', ec='none', pad=0.3))
        return t

    # 通り芯：架構の線 k8〜k18（一点鎖線、端に記号の丸）
    def grid(self, ks=range(8, 19), r0=None, r1=None, bubble='west'):
        r0 = r0 or RW - 1500.0
        r1 = r1 or RW + 17500.0
        for k in ks:
            th = theta(k)
            a = (CX + r0 * math.cos(th), CY + r0 * math.sin(th))
            b = (CX + r1 * math.cos(th), CY + r1 * math.sin(th))
            self.line([a, b], lw=0.13, ls=(0, (12, 2, 1.5, 2)), z=1, gid='通り芯')
            for end in ((b,) if bubble == 'west' else (a, b)):
                pa = self.P(*end)
                d = (math.cos(th), math.sin(th))
                c = (pa[0] + d[0] * 4.5, pa[1] + d[1] * 4.5)
                self.ax.add_patch(Circle(c, 4.0, fill=False, lw=0.25 * PT, zorder=5)).set_gid('通り芯')
                self.ax.text(c[0], c[1], 'K%d' % k, fontsize=2.6 * PT, ha='center', va='center', zorder=6, gid='通り芯')

    def dim_frames(self, ks=range(8, 19), r=RW - 2600.0, off=0.0):
        """架構の間隔の寸法（東の柱の通りで3000）：弧の上の寸法線"""
        pts = []
        for k in ks:
            th = theta(k)
            pts.append((CX + r * math.cos(th), CY + r * math.sin(th)))
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            self.line([a, b], lw=0.13, z=4)
            m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
            if ang > 90: ang -= 180
            if ang < -90: ang += 180
            self.text(m[0], m[1], '3,000', size=1.9, rot=ang, va='bottom', bg=False)
        for a in pts:
            q = self.P(*a)
            self.ax.plot([q[0] - 0.9, q[0] + 0.9], [q[1] - 0.9, q[1] + 0.9], color='k', lw=0.25 * PT, zorder=4)

    def north(self, x, y, size=12):
        ax = self.ax
        ax.add_patch(Circle((x, y), size / 2, fill=False, lw=0.25 * PT))
        ax.add_patch(MPoly([(x, y + size / 2), (x - size / 6, y - size / 4), (x, y - size / 8)], closed=True, fc='k', ec='k', lw=0.2 * PT))
        ax.add_patch(MPoly([(x, y + size / 2), (x + size / 6, y - size / 4), (x, y - size / 8)], closed=True, fc='white', ec='k', lw=0.2 * PT))
        ax.text(x, y + size / 2 + 2.2, 'N', fontsize=3.0 * PT, ha='center')

    def title(self, x, y, s, scale='1/100'):
        title_at(self.ax, x, y, s, scale)

    def notes(self, x, y, lines, size=2.3, head='特記なき限り下記とする'):
        notes_at(self.ax, x, y, lines, size, head)

    # 東の柱の列（E1）と内の柱の列（E2）の通り芯：円弧の一点鎖線と、南の端に記号（12-06、60周年の構造図にならって両方向に）
    def grid_arcs(self, k0=7.55, k1=18.45, rows=(('E1', RW + 1200.0), ('E2', RW + 3400.0))):
        for nm, r in rows:
            n = 60
            pts = [(CX + r * math.cos(theta(k0 + (k1 - k0) * i / n)), CY + r * math.sin(theta(k0 + (k1 - k0) * i / n))) for i in range(n + 1)]
            self.line(pts, lw=0.13, ls=(0, (12, 2, 1.5, 2)), z=1, gid='通り芯')
            th = theta(k0)
            a = self.P(*pts[0]); b = self.P(*pts[1])
            d = np.array(a) - np.array(b); d = d / np.linalg.norm(d)
            c = (a[0] + d[0] * 4.5, a[1] + d[1] * 4.5)
            self.ax.add_patch(Circle(c, 4.0, fill=False, lw=0.25 * PT, zorder=5)).set_gid('通り芯')
            self.ax.text(c[0], c[1], nm, fontsize=2.6 * PT, ha='center', va='center', zorder=6, gid='通り芯')


def text_w(s, size):
    """文字の幅（mm）のめやす：全角1、半角0.55"""
    return sum(0.55 if ch.isascii() else 1.0 for ch in s) * size


def title_at(ax, x, y, s, scale='1/100', size=4.2):
    ax.text(x, y, s, fontsize=size * PT, ha='left', va='bottom', weight='bold', gid='題')
    w = text_w(s, size)
    if scale:
        ax.text(x + w + 3, y, scale, fontsize=3.0 * PT, ha='left', va='bottom', gid='題')
        w += 3 + text_w(scale, 3.0)
    ax.plot([x, x + w + 2], [y - 1.2, y - 1.2], color='k', lw=0.35 * PT, gid='題')


def notes_at(ax, x, y, lines, size=2.3, head='特記なき限り下記とする'):
    """特記：一つの文字のかたまり（Illustrator で一つの文字に）"""
    txt = '\n'.join([head] + ['%d. %s' % (i + 1, t) for i, t in enumerate(lines)])
    ax.text(x, y, txt, fontsize=size * PT, ha='left', va='top', linespacing=1.55, gid='特記')


# ---------------------------------------------------------------- 面のデータ（zu_export.zu_faces）
import numpy as np
from matplotlib.collections import PolyCollection, LineCollection
from shapely.geometry import Polygon as SPoly, MultiPolygon, LineString
from shapely.ops import unary_union


def faces():
    D = load('faces')
    for o in D['objs']:
        b = o['bb']
        o['c'] = ((b[0] + b[3]) / 2.0, (b[1] + b[4]) / 2.0, (b[2] + b[5]) / 2.0)
        o['k'] = k_of(o['c'][0], o['c'][1])
    return D


def cols(z):
    """柱の切り口を、柱ごとに一つの形にまとめる（芯と両面の層の3枚が重なっている）"""
    C = load('cols')['cols'][str(int(z))]
    ps = [SPoly(p).buffer(0) for p in C if len(p) >= 3]
    u = unary_union([p.buffer(1.0) for p in ps]).buffer(-1.0)
    return list(u.geoms) if isinstance(u, MultiPolygon) else [u]


def dashed_outline(pl, D, layers, lw=0.18, zclip=None):
    """下に隠れた部材の外形を破線で（上を向いた面の輪）"""
    for o in D['objs']:
        if o['layer'] not in layers:
            continue
        if zclip and not (zclip[0] <= o['c'][2] <= zclip[1]):
            continue
        ps = [SPoly([(p[0], p[1]) for p in fc_[0]]).buffer(0) for fc_ in o['faces'] if fc_[1][2] > 0.05 and len(fc_[0]) >= 3]
        u = unary_union([p for p in ps if not p.is_empty])
        for g in (u.geoms if hasattr(u, 'geoms') else [u]):
            if g.is_empty or not hasattr(g, 'exterior'):
                continue
            pl.line(list(g.exterior.coords), lw=lw, ls=(0, (2.5, 1.2)), z=8)


def _patch(rings, fc, lw, z):
    from matplotlib.path import Path
    from matplotlib.patches import PathPatch
    verts, codes = [], []
    for r in rings:
        verts += list(r) + [r[0]]
        codes += [Path.MOVETO] + [Path.LINETO] * (len(r) - 1) + [Path.CLOSEPOLY]
    return PathPatch(Path(verts, codes), fc=fc, ec='k', lw=lw * PT, zorder=z, joinstyle='miter')


def top_view(pl, D, layers, lw_of, zclip=None, fill='white', nofill=()):
    """真上から：上を向いた面を、低い物から順に白で塗り、外形を線で。lw_of(layer)→線の太さ"""
    items = []
    for o in D['objs']:
        if o['layer'] not in layers:
            continue
        if zclip and not (zclip[0] <= o['c'][2] <= zclip[1]):
            continue
        lw = lw_of(o['layer'])
        for fc_ in o['faces']:
            pts, n = fc_[0], fc_[1]
            holes = fc_[3] if len(fc_) > 3 else []
            if n[2] < 0.05:
                continue
            P = np.array(pts, float)
            rings = [[pl.P(x, y) for x, y, z in pts]] + [[pl.P(x, y) for x, y, z in h] for h in holes]
            items.append((P[:, 2].mean(), rings, lw, 'none' if o['layer'] in nofill else fill))
    items.sort(key=lambda t: t[0])
    for i, (z_, rings, lw, fc) in enumerate(items):
        pl.ax.add_patch(_patch(rings, fc, lw, 2 + i * 1e-5))


def put_cols(pl, polys, label=None, size=2.0):
    for g in polys:
        if g.is_empty:
            continue
        pl.poly(list(g.exterior.coords), fc='k', lw=0.3, z=7, gid='柱')


def obj_axis(o):
    """部材の平面の向き（上を向いた面の点の主軸、度）と長さ"""
    P = np.array([p for fc_ in o['faces'] if fc_[1][2] > 0.05 for p in fc_[0]], float)
    if len(P) < 3:
        P = np.array([p for fc_ in o['faces'] for p in fc_[0]], float)
    xy = P[:, :2] - P[:, :2].mean(0)
    w, v = np.linalg.eigh(np.cov(xy.T))
    ax_ = v[:, 1]
    ang = math.degrees(math.atan2(ax_[1], ax_[0]))
    if ang > 90: ang -= 180
    if ang <= -90: ang += 180
    L = float(np.ptp(xy @ ax_))
    return ang, L


def frame_mid(k, s):
    """架構の線 k の上、東の柱の通り（RW+1050）から西へ s の点"""
    th = theta(k)
    r = RW + 1050.0 + s
    return (CX + r * math.cos(th), CY + r * math.sin(th))


def frame_ang(k):
    th = theta(k)
    a = math.degrees(th) % 180.0
    return a - 180.0 if a > 90 else a


# ---------------------------------------------------------------- 書き出し（12-06）：matplotlib の描いた物 → JSON（紙の mm、左下が原点・上へ y）
from matplotlib.colors import to_hex, to_rgba
from matplotlib.lines import Line2D
from matplotlib.text import Text
from matplotlib.patches import Patch
from matplotlib.collections import Collection


def _col(c):
    if c is None:
        return None
    r = to_rgba(c)
    if r[3] == 0:
        return None
    return to_hex(r[:3])


def _dash(ls, lw):
    """(offset, seq) → pt の並び（matplotlib は線の太さを掛けている）"""
    try:
        off, seq = ls
    except Exception:
        return None
    if not seq:
        return None
    return [round(float(v), 2) for v in seq]


def _merge_segs(segs):
    """同じ書式の線分を、つながる所でつなぐ（Illustrator の物の数を減らす）"""
    from shapely.ops import linemerge
    from shapely.geometry import MultiLineString
    L = [list(map(tuple, s)) for s in segs if len(s) >= 2]
    two = [s for s in L if len(s) == 2]
    many = [s for s in L if len(s) > 2]
    out = many
    if two:
        m = linemerge(MultiLineString([[tuple(round(c, 3) for c in p) for p in s] for s in two]))
        gs = getattr(m, 'geoms', [m])
        out += [list(g.coords) for g in gs]
    return out


_OPS = '＋＝×／'
_JP_SP = re.compile(r'(?<=[^\x00-\x7F\s%s]) (?=[^\s%s])|(?<=[^\s.%s]) (?=[^\x00-\x7F\s%s])' % ((_OPS,) * 4))


def jp_tight(s):
    """日本語の文中の半角スペースを詰める（CLAUDE.md）。数式の演算子（＋＝×／）の前後と、番号「1. 」の後ろは残す"""
    return _JP_SP.sub('', s)


def export_items(ax):
    arts = []
    for a in ax.get_children():
        if not a.get_visible():
            continue
        if isinstance(a, (Line2D, Text, Patch, Collection)):
            arts.append(a)
    arts.sort(key=lambda a: a.get_zorder())
    items = []
    for a in arts:
        gid = a.get_gid() or ''
        if isinstance(a, Text):
            t = a.get_text()
            if not t.strip():
                continue
            x, y = a.get_position()
            bb = a.get_bbox_patch()
            items.append(dict(k='text', s=jp_tight(t), x=round(float(x), 3), y=round(float(y), 3), size=round(a.get_fontsize(), 2),
                              ha=a.get_ha(), va=a.get_va(), rot=round(a.get_rotation(), 2), bold=a.get_weight() in ('bold', 700, 'heavy'),
                              color=_col(a.get_color()), bg=bool(bb is not None and _col(bb.get_facecolor()) == '#ffffff'),
                              ls=a.get_linespacing(), gid=gid))
        elif isinstance(a, Line2D):
            xy = a.get_xydata()
            if len(xy) < 2:
                continue
            items.append(dict(k='path', pts=[[round(float(p[0]), 3), round(float(p[1]), 3)] for p in xy], closed=False,
                              stroke=_col(a.get_color()), lw=round(a.get_linewidth(), 3),
                              dash=None if a.get_linestyle() in ('-', 'solid') else _dash(a._dash_pattern, a.get_linewidth()),
                              fill=None, gid=gid))
        elif isinstance(a, Patch):
            polys = a.get_path().to_polygons(a.get_patch_transform())
            fc = _col(a.get_facecolor()) if a.get_fill() else None
            ec = _col(a.get_edgecolor()) if a.get_linewidth() > 0 else None
            if not polys or (fc is None and ec is None):
                continue
            items.append(dict(k='poly', rings=[[[round(float(p[0]), 3), round(float(p[1]), 3)] for p in r] for r in polys],
                              fill=fc, stroke=ec, lw=round(a.get_linewidth(), 3),
                              dash=None if a.get_linestyle() in ('-', 'solid') else _dash(a._dash_pattern, a.get_linewidth()), gid=gid))
        elif isinstance(a, Collection):
            from matplotlib.collections import LineCollection as _LC
            lws = a.get_linewidths()
            ecs = a.get_edgecolors()
            if isinstance(a, _LC):
                segs = a.get_segments()
                ls = a.get_linestyles()
                d = None
                if ls and ls[0][1]:
                    d = [round(float(v), 2) for v in ls[0][1]]
                st = dict(stroke=_col(ecs[0]) if len(ecs) else '#000000', lw=round(float(lws[0]), 3) if len(lws) else 0.3, dash=d)
                for sg in _merge_segs([[[float(p[0]), float(p[1])] for p in s] for s in segs]):
                    items.append(dict(k='path', pts=[[round(p[0], 3), round(p[1], 3)] for p in sg], closed=False, fill=None, gid=gid, **st))
            else:
                fcs = a.get_facecolors()
                for i, p in enumerate(a.get_paths()):
                    polys = p.to_polygons()
                    if not polys:
                        continue
                    fc = _col(fcs[i % len(fcs)]) if len(fcs) else None
                    ec = _col(ecs[i % len(ecs)]) if len(ecs) else None
                    lw = float(lws[i % len(lws)]) if len(lws) else 0.0
                    items.append(dict(k='poly', rings=[[[round(float(q[0]), 3), round(float(q[1]), 3)] for q in r] for r in polys],
                                      fill=fc, stroke=ec if lw > 0 else None, lw=round(lw, 3), dash=None, gid=gid))
    return items
