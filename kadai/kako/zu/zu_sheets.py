# -*- coding: utf-8 -*-
VERSION = 'zu_sheets 2026-12-06 22:00'     # 版（直すたびに、そのときの時刻に）
"""
課題の図面の割付（A2 横）。zu_draw.py の道具を使う。

  S-01 基礎伏図・2階床伏図（1/100）
  S-02 屋根伏図（1/100）・構造アクソメ
  S-03 構造断面図（1/100）・部材リスト・構造システムの概要

    python3 kadai/kako/zu/zu_sheets.py [出力のフォルダ]
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
_out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'out')
sys.argv = [sys.argv[0], _out]
__file__ = os.path.join(HERE, 'zu_draw.py')
exec(compile(open(__file__, encoding='utf-8').read(), __file__, 'exec'))

from matplotlib.patches import Rectangle as MRect
F = faces()
OX, OY = -18200.0, -29200.0          # 伏図の真ん中（world）。紙の (px, py) に置く

# 部材の記号（部材リストと同じ）
SYM = {
    '架構::柱': 'C1', '架構::梁': 'RG1', '架構::2階の床梁': '2G1', '2階の床::小梁と縁の材': '2b1',
    '屋根::母屋': 'M1', '屋根::縁の材': 'RB2', '基礎::地中梁': 'FG1', '基礎::柱の台': 'F1',
}
LW_MAIN, LW_SUB, LW_THIN = 0.45, 0.18, 0.13


def objs(layer, cond=None):
    return [o for o in F['objs'] if o['layer'] == layer and (cond is None or cond(o))]


def label_obj(pl, o, s, size=2.3, dk=0.0, rot=None, at=None):
    ang, L = obj_axis(o)
    x, y = at if at else (o['c'][0], o['c'][1])
    pl.text(x, y, s, size=size, rot=ang if rot is None else rot)


def label_pairs(pl, layer, s, cond=None, frac=0.5, size=2.6):
    """対の梁（架構の線の両側の2本）に記号を一つ。架構の線の上、長さの frac の所"""
    by_k = {}
    for o in objs(layer, cond):
        by_k.setdefault(round(o['k']), []).append(o)
    for k, os_ in sorted(by_k.items()):
        pts = [p for o in os_ for fc_ in o['faces'] for pts, n in [(fc_[0], fc_[1])] if n[2] > 0.05 for p in pts]
        if not pts:
            continue
        th = theta(k)
        rs = [math.hypot(p[0] - CX, p[1] - CY) for p in pts]
        fr = frac(k) if callable(frac) else frac
        r = min(rs) + (max(rs) - min(rs)) * fr
        x, y = CX + r * math.cos(th), CY + r * math.sin(th)
        pl.text(x, y, s(k) if callable(s) else s, size=size, rot=frame_ang(k))


def outline_wall(pl, z=None):
    """外壁の線（壁の内の面）：土台の外形を細線で（伏図の目安）"""
    for o in objs('外壁::土台'):
        for fc_ in o['faces']:
            pts, n = fc_[0], fc_[1]
            if n[2] > 0.5:
                pl.line([(p[0], p[1]) for p in pts] + [(pts[0][0], pts[0][1])], lw=LW_THIN, ls=(0, (3, 1.5)), z=1)


def outline_found(pl):
    """建物の外形の目安：外周の立ち上がりを細い線で（基礎伏図と同じ Rhino の隠れ線から。12-04、古い面のデータを使っていた）"""
    D = load('found')
    segs = []
    for ln in D['lines']:
        idx = ln[0]
        if 0 <= idx < len(D['objs']) and D['objs'][idx]['layer'] == '基礎::立ち上がり' and (len(ln) < 4 or ln[3]):
            segs.append([pl.P(x + TGT[0], y + TGT[1]) for x, y in ln[2]])
    _lc(pl.ax, segs, LW_THIN, '基礎の外形', z=1)


def plan_frame(pl, ks=range(8, 19)):
    pl.grid(ks, r0=RW - 1500.0, r1=RW + 17800.0)
    pl.grid_arcs()


def span_table(sheet, x, y, size=2.2):
    """架構のスパン（柱の芯から芯、m）の表"""
    ax = sheet.ax
    C = cols(300.0)
    rows = []
    for k in range(8, 19):
        th = theta(k)
        rs = []
        for g in C:
            c = g.centroid
            if abs(k_of(c.x, c.y) - k) < 0.12:
                rs.append(math.hypot(c.x - CX, c.y - CY))
        rs.sort()
        if len(rs) >= 2:
            rows.append((k, rs))
    ax.text(x, y, '架構のスパン（柱の芯から芯、m）', fontsize=size * PT, ha='left', va='top', weight='bold')
    y -= size * 2.0
    ax.text(x, y, '架構', fontsize=size * PT, ha='left', va='top')
    ax.text(x + 14, y, '東の柱→内の柱→西の柱', fontsize=size * PT, ha='left', va='top')
    ax.text(x + 62, y, '東→西', fontsize=size * PT, ha='left', va='top')
    ax.plot([x, x + 76], [y - size * 1.4, y - size * 1.4], color='k', lw=0.18 * PT)
    y -= size * 1.9
    for k, rs in rows:
        segs = [(rs[i + 1] - rs[i]) / 1000.0 for i in range(len(rs) - 1)]
        ax.text(x, y, 'K%d' % k, fontsize=size * PT, ha='left', va='top')
        ax.text(x + 14, y, ' ＋ '.join('%.2f' % v for v in segs), fontsize=size * PT, ha='left', va='top')
        ax.text(x + 62, y, '%.2f' % ((rs[-1] - rs[0]) / 1000.0), fontsize=size * PT, ha='left', va='top')
        y -= size * 1.55
    return y


TITLE_Y = 401.0      # 図の題の基準線（3枚とも）
NOTE_Y = 48.0        # 特記の上端（3枚とも）
LIST_Y = 128.0       # 部材リストの見出しの基準線（S-02・S-03、右下）


# ================================================================ S-02（基礎・2階床）
def sheet1():
    sh = Sheet('構造伏図（1）基礎・2階床', 2)
    # 基礎伏図（左）
    pl = Plan(sh, 118, 218, OX, OY)
    plan_frame(pl)
    lw = lambda lay: LW_MAIN if lay in ('基礎::地中梁', '基礎::立ち上がり') else LW_SUB
    hld_plan(pl, 'found')
    put_cols(pl, cols(300.0))
    plan_dims(pl, full=False)
    for o in objs('基礎::地中梁'):
        label_obj(pl, o, 'FG1', at=frame_mid(round(o['k']), 4200.0), rot=frame_ang(round(o['k'])))
    for o in objs('基礎::柱の台'):
        x, y = frame_mid(round(o['k']) + 0.22, 2750.0)       # 柱の台の北の脇（地中梁の線の上に置くと FG1 に読める、12-06）
        pl.text(x, y, 'F1', size=2.2, rot=frame_ang(round(o['k'])))
    xw, yw = frame_mid(12.5, 12880.0)
    pl.text(xw, yw, 'FW1', size=2.3, rot=frame_ang(12.5) + 90 if frame_ang(12.5) < 0 else frame_ang(12.5) - 90)
    xs, ys = frame_mid(12.5, 8000.0)
    pl.text(xs, ys, 'FS1（ベタ基礎の底板 t200）', size=2.2, rot=frame_ang(12.5))
    pl.title(25, 401, '基礎伏図')
    pl.notes(25, NOTE_Y, ['基礎はベタ基礎。底板 FS1 の上端は FL−600（GL＝FL−300）',
                      '地中梁 FG1 の上端は FL−148（大引を載せる）',
                      '外周の立ち上がり FW1 の上端は FL±0',
                      '■ は柱 C1 の足元（FL+300 で切る）。内の柱は柱の台 F1 に載る',
                      '南北の端の架構（K8・K18）の柱は外周の立ち上がりに載る',
                      '東の寸法は東の柱の列の円弧の長さ。ほかの寸法は屋根伏図・2階床伏図による'])
    # 2階床伏図（右）
    pl2 = Plan(sh, 332, 218, OX, OY)
    plan_frame(pl2)
    outline_found(pl2)
    lw2 = lambda lay: LW_MAIN if lay in ('架構::2階の床梁', '架構::桁とキー') else LW_SUB
    hld_plan(pl2, 'floor2', hidden={'架構::桁とキー'})
    put_cols(pl2, cols(2000.0))
    plan_dims(pl2, kmax=12)
    label_pairs(pl2, '架構::2階の床梁', lambda k: '2G2' if k == 18 else '2G1', frac=lambda k: 0.42 if k == 8 else (0.75 if k == 18 else 0.55))
    for k in (8, 9, 10, 11):
        x, y = frame_mid(k + 0.66, 3700.0)                 # 寸法の段（架構の線の北0.55・1.05 m）を避ける
        pl2.text(x, y, '2b1', size=2.2, rot=frame_ang(k + 0.5) + 90 if frame_ang(k + 0.5) < 0 else frame_ang(k + 0.5) - 90)
    x, y = frame_mid(10.0, 2350.0)
    pl2.text(x, y, '2B1', size=2.3, rot=frame_ang(10) + 90 if frame_ang(10) < 0 else frame_ang(10) - 90)
    pl2.title(232, 401, '2階床伏図')
    pl2.notes(232, NOTE_Y, ['2階の床は K8〜K12 の南半分（会議室・休憩室）。2FL＝FL+3260、梁の上端は FL+3170',
                        '2G1：対の床梁（架構の線の両側に1本ずつ）。柱を両脇から挟み、キーで留める',
                        '2b1 の上に構造用合板 t24 を4周釘打ち（剛床）',
                        '2B1：内の柱の通りの桁（K8〜K12）。2G2：北の妻の耐風梁（K18）',
                        '■ は柱 C1（FL+2000 で切る）'] + NOTE_DIM)
    yb = member_list(sh, 448, LIST_Y, part='low')        # 部材リストは2枚とも右下の同じ所（12-06、ユーザー：統一）
    span_table(sh, 448, yb - 6)
    pl.north(570, 380)
    sh.save('S-02_基礎伏図_2階床伏図')


# ================================================================ 部材リスト
MEMBERS = [
    ('low', 'FS1', '底板（ベタ基礎）', 'RC t200', '上端 FL−600'),
    ('low', 'FW1', '外周の立ち上がり', 'RC 幅500', '上端 FL±0'),
    ('low', 'FG1', '地中梁', 'RC 400×452', '架構の線ごと'),
    ('low', 'F1', '柱の台', 'RC 500×500', '内の柱の下'),
    ('low', 'C1', '柱', '集成材 300×300', '頭は梁の形に膨らむ'),
    ('low', '2G1', '2階の床梁（対）', '集成材 2-160×600', 'E105'),
    ('low', '2G2', '耐風梁（K18、対）', '集成材 2-160×500〜400', ''),
    ('low', '2B1', '内の桁（2階、架構をつなぐ）', '集成材 楕円180×260', '柱と対の梁を貫く'),
    ('low', '2b1', '2階の小梁', '杉 105×150 @910', '梁の側面に金物'),
    ('high', 'RG1', '屋根の梁（対）', '集成材 2-160×500〜400', '端500・真ん中400'),
    ('high', 'RB1', '東の桁（架構をつなぐ）', '集成材 楕円180×260', 'K8〜K18'),
    ('high', 'M1', '母屋', '杉 60×150 @455（水平）', '上面は梁の上端とツラ'),
    ('high', 'RB2', '縁の材（壁ぎわ・棟の側）', '杉 100×150', '母屋の端を受ける'),
    ('high', '—', '屋根の構造用合板', 't24 4周釘打ち', '水平構面'),
]


def member_list(sh, x, y, part=None, size=2.2):
    ax = sh.ax
    ax.text(x, y, '部材リスト', fontsize=size * PT * 1.1, ha='left', va='bottom', weight='bold')   # 基準線を図の題とそろえる
    y -= size * 1.6
    cols_ = [0, 10, 40, 80]
    for c, h in zip(cols_, ('記号', '名前', '材と断面', '備考')):
        ax.text(x + c, y, h, fontsize=size * PT, ha='left', va='top')
    ax.plot([x, x + 130], [y - size * 1.4, y - size * 1.4], color='k', lw=0.18 * PT)
    y -= size * 1.9
    for p, s, n, m, r in MEMBERS:
        if part and p != part:
            continue
        for c, t in zip(cols_, (s, n, m, r)):
            ax.text(x + c, y, t, fontsize=size * PT, ha='left', va='top')
        y -= size * 1.55
    return y


# ================================================================ S-03（屋根・断面）
def sheet2():
    sh = Sheet('構造伏図（2）屋根・構造断面図', 3)
    pl = Plan(sh, 118, 218, OX, OY)
    plan_frame(pl)
    outline_found(pl)
    put_cols(pl, cols(4000.0))
    lw = lambda lay: LW_MAIN if lay in ('架構::梁', '架構::桁とキー') else LW_SUB
    hld_plan(pl, 'roof')
    plan_dims(pl)
    label_pairs(pl, '架構::梁', 'RG1', frac=lambda k: 0.45 if k == 8 else 0.62, size=2.6)
    for k in (9, 12, 15):
        x, y = frame_mid(k + 0.66, 3700.0)
        a = frame_ang(k + 0.5)
        pl.text(x, y, 'M1', size=2.2, rot=a)
    for k in (10, 13):
        x, y = frame_mid(k + 0.5, 1350.0)
        a = frame_ang(k + 0.5)
        pl.text(x, y, 'RB2', size=2.0, rot=a + 90 if a < 0 else a - 90)
    x, y = frame_mid(16.5, 120.0)
    pl.text(x, y, 'RB1', size=2.2, rot=frame_ang(16.5) + 90 if frame_ang(16.5) < 0 else frame_ang(16.5) - 90)
    pl.title(25, 401, '屋根伏図')
    pl.notes(25, NOTE_Y, ['屋根は片流れ（東の梁の上端 FL+8050 → 西の軒 FL+4650 前後、架構ごとに勾配が異なる）',
                      'RG1：対の屋根の梁（架構の線の両側に1本ずつ）。柱を両脇から挟み、頭の膨らみをキーで留める',
                      '特記なき母屋は M1（杉 60×150、水平の間隔455）。上面は梁の上端とツラ、梁の側面に金物で留める',
                      'RB2：壁ぎわと棟の側（排気のスリットの西の縁）の縁の材。母屋の端を受け、梁の側面に留める',
                      '屋根の構造用合板 t24 を母屋・梁の上に4周釘打ち（水平構面）。■ は柱 C1（FL+4000 で切る）'] + NOTE_DIM)
    # 断面（右）：題の左端を2階床伏図の題と同じ x＝232、上の断面の題は TITLE_Y
    hld_section(sh, 'sect14', 14, 232 + 178, TITLE_Y - 95, title='構造断面図（K13〜K14の間で切り、北のK14の架構を見る）')
    hld_section(sh, 'sect10', 10, 232 + 178, 135.0, title='構造断面図（K9〜K10の間で切り、北のK10の架構を見る）')
    member_list(sh, 448, LIST_Y - 28, part='high')
    pl.north(215, 380)
    sh.save('S-03_屋根伏図_構造断面図')


AXON_SKIP = {'外壁::間柱と縦材', '屋根::屋根の構造用合板', '2階の床::構造用合板', '基礎::底板', '外壁::まぐさ',
             '外壁::窓台', '外壁::低い窓の帯の横材', '外壁::付け柱'}


def axon(sh, cx, cy, sc, d=(-1.0, 1.0, -0.82)):
    """アクソメ（平行投影、裏を向いた面は描かない、遠い面から順に白で塗る）。sc：紙の mm／実物の mm"""
    d = np.array(d, float)
    d /= np.linalg.norm(d)
    r = np.cross(d, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, d)
    items = []
    for o in F['objs']:
        if o['layer'] in AXON_SKIP:
            continue
        lw = 0.25 if o['layer'] in ('架構::柱', '架構::梁', '架構::2階の床梁', '架構::桁とキー') else 0.13
        for fc_ in o['faces']:
            P = np.array(fc_[0], float)
            if np.dot(fc_[1], d) > 0.05:
                continue
            items.append(((P @ d).mean(), np.c_[P @ r, P @ u], lw))
    allp = np.vstack([t[1] for t in items])
    mid = (allp.min(0) + allp.max(0)) / 2.0
    items.sort(key=lambda t: -t[0])
    polys = [(t[1] - mid) * sc + np.array([cx, cy]) for t in items]
    pc = PolyCollection(polys, facecolors='white', edgecolors='k', linewidths=[t[2] * PT for t in items], zorder=3)
    sh.ax.add_collection(pc)


# ================================================================ S-03 断面
WOOD = {'架構::柱', '架構::梁', '架構::桁とキー', '架構::2階の床梁', '屋根::母屋', '屋根::縁の材', '2階の床::小梁と縁の材',
        '外壁::土台', '外壁::胴差', '外壁::2本目の胴差', '外壁::東の帯のまぐさ', '外壁::東の軒桁', '外壁::まぐさ',
        '外壁::窓台', '外壁::低い窓の帯の横材', '外壁::付け柱', '外壁::間柱と縦材', '屋根::屋根の構造用合板', '2階の床::構造用合板'}
CONC = {'基礎::地中梁', '基礎::柱の台', '基礎::立ち上がり', '基礎::大引受け', '基礎::底板'}


def section(sh, k, px, py, depth=1700.0, s=100.0, title=None):
    """"""
    """架構の線 k で切って北を見る断面（1/100）。紙：x＝(東の柱の通りからの西への距離)を左へ、y＝z"""
    th = theta(k)
    dk = np.array([math.cos(th), math.sin(th), 0.0])          # 架構の線の向き（西へ＝r が増える）
    nrm = np.array([-math.sin(th), math.cos(th), 0.0])
    # 北（k が増える側）を見る
    q = np.array([CX + (RW + 5000) * math.cos(theta(k + 0.5)), CY + (RW + 5000) * math.sin(theta(k + 0.5)), 0])
    o = np.array([CX, CY, 0.0])
    if np.dot(q - o, nrm) < 0:
        nrm = -nrm
    r0 = RW + 1050.0
    def X(P):
        rr = (P - o) @ dk
        return px - (rr - r0) / s
    def Y(P):
        return py + P[..., 2] / s
    ax = sh.ax
    beyond, cuts = [], {}
    for ob in F['objs']:
        if ob['layer'] not in WOOD and ob['layer'] not in CONC:
            continue
        b = ob['bb']
        for fc_ in ob['faces']:
            P = np.array(fc_[0], float)
            dd = (P - o) @ nrm
            if dd.max() < -1.0 or dd.min() > depth:
                continue
            # 切り口：面の辺が平面をまたぐ所
            if dd.min() < 0 < dd.max():
                pts = []
                n_ = len(P)
                for i in range(n_):
                    a, c = P[i], P[(i + 1) % n_]
                    da, dc = dd[i], dd[(i + 1) % n_]
                    if (da < 0) != (dc < 0):
                        t = da / (da - dc)
                        pts.append(a + (c - a) * t)
                for i in range(0, len(pts) - 1, 2):
                    cuts.setdefault(id(ob), (ob, []))[1].append((pts[i], pts[i + 1]))
            if np.dot(fc_[1], nrm) > 0.05:
                continue
            keep = P[dd >= -0.5]
            if len(keep) < 2:
                continue
            Q = np.c_[X(P), Y(P)]
            # 平面の手前の点は平面へ寄せる（簡単に）
            if dd.min() < 0:
                Pc = P.copy()
                for i in range(len(P)):
                    if dd[i] < 0:
                        Pc[i] = P[i] - nrm * dd[i]
                Q = np.c_[X(Pc), Y(Pc)]
            lw = 0.13
            beyond.append((dd.mean(), Q, lw, '#ffffff'))
    beyond.sort(key=lambda t: -t[0])
    pc = PolyCollection([t[1] for t in beyond], facecolors=[t[3] for t in beyond], edgecolors='k',
                        linewidths=[t[2] * PT for t in beyond], zorder=3)
    ax.add_collection(pc)
    from shapely.ops import polygonize
    for key, (ob, segs) in cuts.items():
        lines = [LineString([(X(a), Y(a)), (X(c), Y(c))]) for a, c in segs]
        polys = list(polygonize(unary_union(lines)))
        fc = '#000000' if ob['layer'] in WOOD else '#b0b0b0'
        for g in polys:
            ax.add_patch(MPoly(list(g.exterior.coords), closed=True, fc=fc, ec='k', lw=0.3 * PT, zorder=6))
    # 高さの線（GL・1FL・2FL）
    xa, xb = px - 175, px + 22
    for z, nm in ((-300, 'GL'), (0, '1FL ±0')) + (((3260, '2FL +3,260'),) if k <= 12 else ()):
        yy = py + z / s
        ax.plot([xa, xb], [yy, yy], color='k', lw=0.13 * PT, ls=(0, (6, 1.5, 1, 1.5)), zorder=2)
        ax.text(xb + 2, yy, nm, fontsize=2.2 * PT, va='center', ha='left')
    if title:
        ax.text(xa, py + 92, title, fontsize=4.2 * PT, ha='left', va='bottom', weight='bold')
        ax.text(xa + 4.2 * len(title) + 3, py + 92, '1/100', fontsize=3.0 * PT, ha='left', va='bottom')
        ax.plot([xa, xa + 4.2 * len(title) + 16], [py + 90.8, py + 90.8], color='k', lw=0.35 * PT)
    # 柱の通りと寸法（柱の芯）
    C = cols(300.0)
    rs = sorted(math.hypot(g.centroid.x - CX, g.centroid.y - CY) for g in C if abs(k_of(g.centroid.x, g.centroid.y) - k) < 0.12)
    yb = py - 300 / s - 13
    for i, rr in enumerate(rs):
        x_ = px - (rr - r0) / s
        ax.plot([x_, x_], [yb + 2, py + 85], color='k', lw=0.13 * PT, ls=(0, (6, 1.5, 1, 1.5)), zorder=1)
        nm = 'E' if i == 0 else ('W' if i == len(rs) - 1 else 'I')
        ax.add_patch(Circle((x_, yb - 2.5), 3.2, fill=False, lw=0.25 * PT))
        ax.text(x_, yb - 2.5, nm, fontsize=2.4 * PT, ha='center', va='center')
    for i in range(len(rs) - 1):
        xa_, xb_ = px - (rs[i] - r0) / s, px - (rs[i + 1] - r0) / s
        ax.plot([xa_, xb_], [yb + 4, yb + 4], color='k', lw=0.13 * PT)
        ax.text((xa_ + xb_) / 2, yb + 4.6, '{:,}'.format(int(round(rs[i + 1] - rs[i], -1))), fontsize=2.0 * PT, ha='center', va='bottom')
        for x_ in (xa_, xb_):
            ax.plot([x_ - 0.8, x_ + 0.8], [yb + 3.2, yb + 4.8], color='k', lw=0.25 * PT)


def sheet3():
    """S-01 構造システムの概要（12-06、ユーザー：説明を1枚目に）。文は3段（Illustrator で gaiyou.md から流す）。
    構造アクソメは右の区画に描き、zu_build.jsx が3段目の文の下の空きの真ん中へ動かす（名前が「アクソメ…」の物）"""
    sh = Sheet('構造システムの概要', 1)
    title_at(sh.ax, 25, TITLE_Y, '構造システムの概要', scale=None)
    XR = 305.0
    top, left, foot = hld_axon(sh, XR + 138.0, 200.0, 0.0084)
    ty = top + 12.0
    title_at(sh.ax, XR, ty, '構造アクソメ（南西から見る）', scale=None)
    sh.ax.texts[-1].set_gid('アクソメの題'); sh.ax.lines[-1].set_gid('アクソメの題')
    sh.ax.text(XR, ty - 4, '柱・梁・桁・母屋・2階の床・壁の枠（土台・胴差）・基礎。外壁の合板・仕上げは省く。',
               fontsize=2.3 * PT, ha='left', va='top', gid='アクソメの注')
    fx, fy = foot
    sh.ax.add_patch(Circle((fx, fy), 1.6, fill=False, lw=0.35 * PT, zorder=9)).set_gid('アクソメの支点')
    sh.ax.plot([fx + 1.2, fx + 10], [fy - 1.2, fy - 10], color='k', lw=0.18 * PT, zorder=9, gid='アクソメの支点')
    sh.ax.text(fx + 11, fy - 10, '支点：柱の足元（鋼板挿入＋ドリフトピン、ピン）\n内の柱は柱の台F1、外周の柱は立ち上がりFW1に留める',
               fontsize=2.3 * PT, ha='left', va='top', linespacing=1.5, gid='アクソメの支点')
    sh.extra = [dict(k='gaiyou', cols=[[25.0, 395.0, 130.0, 36.0], [165.0, 395.0, 130.0, 36.0], [305.0, 395.0, 130.0, 36.0]],
                     img=70.0, qr=30.0, axon=[XR, 584.0, 40.0])]
    sh.save('S-01_構造システムの概要')


def _wrap(line, n):
    """n 字（全角）の幅で折る。半角は0.55字に数え、英数字の途中では折らず、句読点・閉じ括弧で行を始めない"""
    def wd(ch):
        return 0.55 if ch.isascii() else 1.0
    parts, rest = [], line
    while True:
        acc, b = 0.0, 0
        while b < len(rest) and acc + wd(rest[b]) <= n:
            acc += wd(rest[b]); b += 1
        if b >= len(rest):
            parts.append(rest)
            return parts
        b0 = b
        while b > b0 - 14 and b > 1 and rest[b - 1].isascii() and rest[b].isascii() and (rest[b - 1] + rest[b]).replace('.', 'a').replace(',', 'a').replace('/', 'a').replace('-', 'a').isalnum():
            b -= 1
        if b <= 1:
            b = b0
        while b < len(rest) and rest[b] in '。、，．」）』】・':
            b += 1                              # ぶら下げ
        parts.append(rest[:b])
        rest = rest[b:]


PHOTO_H = 45.0      # 囲みの中の写真の場所（mm）。写真は木田さんが自分のレイヤーに貼る（12-05）


def text_block(sh, x, y, size=2.7, w=272, cols=2, gap=12.0, ybot=46.0):
    """gaiyou.md を段組で流す（12-05、ユーザー：行が長くて読みにくい）。
    # は全幅の見出し。## ### は見出し。#### は囲み（次の見出しまで）：枠で囲み、最後に写真の場所を空ける。
    前後の ` は外す（木田さんの引用の書き方）"""
    ax = sh.ax
    T = open(os.path.join(HERE, 'gaiyou.md'), encoding='utf-8').read().strip().split('\n')
    cw = (w - gap * (cols - 1)) / cols
    n = int(cw / size)
    lh = size * 1.6
    # 1) 部品の列にする：（種類, 文字, 高さ）
    items = []
    box = None
    for line in T:
        t = line.strip().strip('`').strip()
        if line.startswith('# '):
            ax.text(x, y, line[2:], fontsize=4.2 * PT, ha='left', va='top', weight='bold')
            y -= 9
            continue
        if line.startswith('#') and box is not None:
            items.append(box); box = None
        if line.startswith('#### '):
            box = ['box', line[5:], []]
            continue
        if box is not None:
            if t:
                box[2].append(t)
            continue
        if line.startswith('## '):
            items.append(('h2', line[3:], 7.5))
        elif line.startswith('### '):
            items.append(('h3', line[4:], size * 1.7 + 0.8))
        elif not t:
            items.append(('sp', '', 1.5))
        else:
            ps = _wrap(t, n - (1 if t.startswith('・') else 0))
            items.append(('p', ps, lh * len(ps)))
    if box is not None:
        items.append(box)
    # 2) 段に流す
    ytop = y
    c, yy = 0, ytop
    yend = ytop
    for it in items:
        if it[0] == 'box':
            sz = size * 0.92
            nb = int((cw - 6) / sz)
            ls = [p for t in it[2] for p in _wrap(t, nb)]
            hgt = 3 + sz * 1.9 + len(ls) * sz * 1.55 + PHOTO_H + 6
        else:
            hgt = it[2]
        brk = it[0] == 'h2' and yy < ytop - 1.0       # 2つ目からの大見出しは次の段の頭から
        if (brk or yy - hgt < ybot) and c + 1 < cols:
            c += 1; yy = ytop
            if it[0] == 'sp':
                continue
        x0 = x + c * (cw + gap)
        if it[0] == 'h2':
            yy -= 1.0
            ax.text(x0, yy, it[1], fontsize=3.0 * PT, ha='left', va='top', weight='bold'); yy -= 6.5
        elif it[0] == 'h3':
            yy -= 0.8
            ax.text(x0, yy, it[1], fontsize=size * 1.05 * PT, ha='left', va='top', weight='bold'); yy -= size * 1.7
        elif it[0] == 'sp':
            yy -= 1.5
        elif it[0] == 'p':
            for j, part in enumerate(it[1]):
                ax.text(x0 + (size if j and it[1][0].startswith('・') else 0), yy, part, fontsize=size * PT, ha='left', va='top')
                yy -= lh
        else:
            y0 = yy - 1.0
            yy = y0 - 2.5
            ax.text(x0 + 3, yy, it[1], fontsize=size * PT, ha='left', va='top', weight='bold'); yy -= sz * 1.9
            for part in ls:
                ax.text(x0 + 3, yy, part, fontsize=sz * PT, ha='left', va='top'); yy -= sz * 1.55
            yy -= 1.5
            ph = MRect((x0 + 3, yy - PHOTO_H), cw - 6, PHOTO_H, fill=False, lw=0.13 * PT, ls=(0, (3, 1.5)))
            ph.set_gid('写真の場所')
            ax.add_patch(ph)
            ax.text(x0 + cw / 2, yy - PHOTO_H / 2, '写真（木田さんのレイヤーに貼る）', fontsize=2.2 * PT, ha='center', va='center', color='0.5', gid='写真の場所')
            yy -= PHOTO_H + 3
            fr = MRect((x0, yy), cw, y0 - yy, fill=False, lw=0.25 * PT)
            fr.set_gid('囲み')
            ax.add_patch(fr)
            yy -= 2.0
        yend = min(yend, yy)
    return yend


# ================================================================ Rhino の隠れ線（zu_export の HiddenLineDrawing）で描く
TGT = np.array([-17000.0, -29000.0, 3000.0])
MAIN = {'架構::柱', '架構::梁', '架構::2階の床梁', '架構::桁とキー', '基礎::地中梁', '基礎::立ち上がり'}
JP = {'架構::柱': '柱', '架構::梁': '屋根の梁', '架構::2階の床梁': '2階の床梁', '架構::桁とキー': '桁とキー',
      '屋根::母屋': '母屋', '屋根::縁の材': '縁の材', '2階の床::小梁と縁の材': '2階の小梁', '基礎::地中梁': '地中梁',
      '基礎::柱の台': '柱の台', '基礎::立ち上がり': '立ち上がり', '基礎::大引受け': '大引受け', '基礎::底板': '底板'}


def _lc(ax, segs, lw, gid, ls='-', z=3):
    if not segs:
        return
    lc = LineCollection(segs, colors='k', linewidths=lw * PT, linestyles=ls, zorder=z, capstyle='butt')
    lc.set_gid(gid)
    ax.add_collection(lc)


def hld_plan(pl, name, hidden=()):
    """伏図の線：見える線は部材の種類ごとの太さ、hidden の層の隠れ線は破線"""
    D = load(name)
    objs_ = D['objs']
    groups = {}
    for ln in D['lines']:
        idx, sec, pts = ln[0], ln[1], ln[2]
        vis = ln[3] if len(ln) > 3 else 1
        lay = objs_[idx]['layer'] if 0 <= idx < len(objs_) else ''
        if not vis and lay not in hidden:
            continue
        key = (lay, vis)
        groups.setdefault(key, []).append([pl.P(x + TGT[0], y + TGT[1]) for x, y in pts])
    for (lay, vis), segs in groups.items():
        lw = (LW_MAIN if lay in MAIN else LW_SUB) if vis else LW_THIN
        _lc(pl.ax, segs, lw, '%s%s' % (JP.get(lay, lay), '' if vis else '（隠れ線）'),
            ls='-' if vis else (0, (2.5, 1.2)), z=3 if vis else 4)


def hld_axon(sh, cx, cy, sc):
    D = load('axon')
    objs_ = D['objs']
    allp = np.array([p for ln in D['lines'] for p in ln[2]], float)
    mid = (allp.min(0) + allp.max(0)) / 2.0
    groups = {}
    for ln in D['lines']:
        idx = ln[0]
        lay = objs_[idx]['layer'] if 0 <= idx < len(objs_) else ''
        P = (np.array(ln[2], float) - mid) * sc + np.array([cx, cy])
        groups.setdefault(lay, []).append(P)
    for lay, segs in groups.items():
        _lc(sh.ax, segs, 0.25 if lay in MAIN else 0.13, 'アクソメ_' + JP.get(lay, lay.split('::')[-1]))
    allq = np.vstack([P for segs in groups.values() for P in segs])
    col = np.vstack(groups.get('架構::柱', [allq]))
    return allq[:, 1].max(), allq[:, 0].min(), col[np.argmin(col[:, 1])]


def hld_section(sh, name, k, px, py, title=None, s=100.0):
    """断面（Rhino の切断面の隠れ線）。切り口は Rhino で切った輪を塗る（木は黒、コンクリートは灰）"""
    D = load(name)
    camx = np.array(D['axes'][0], float)
    r0 = RW + 1050.0
    th = theta(k)
    PE = np.array([CX + r0 * math.cos(th), CY + r0 * math.sin(th), 0.0])
    xE = (PE - TGT) @ camx
    def M(x, y):
        return (px + (x - xE) / s, py + (y + TGT[2]) / s)
    def MW(P):
        P = np.array(P, float)
        return M((P - TGT) @ camx, P[2] - TGT[2])
    ax = sh.ax
    segs = [[M(x, y) for x, y in ln[2]] for ln in D['lines']]
    _lc(ax, segs, 0.13, '断面_見えがかり')
    objs_ = D['objs']
    for idx, pts in D.get('cuts', []):
        lay = objs_[idx]['layer']
        q = [MW(p) for p in pts]
        if len(q) < 3:
            continue
        pt = MPoly(q, closed=True, fc='#000000' if lay in WOOD else '#b4b4b4', ec='k', lw=0.25 * PT, zorder=6)
        pt.set_gid('切り口')
        ax.add_patch(pt)
    # 高さの線と高さの寸法（12-04、ユーザー：GL と FL の関係）
    xa, xb = px - 178, px + 24
    P_ = np.array([p for ln in D['lines'] for p in ln[2]], float)
    zs = P_[:, 1] + TGT[2]
    z_top = float(zs.max())
    xw = P_[:, 0].min()
    z_eave = float(zs[P_[:, 0] < xw + 400.0].max())
    lv = [(-300, 'GL（FL−300）'), (0, '1FL ±0')] + ([(3260, '2FL +3,260')] if k <= 12 else []) + \
         [(round(z_eave, -1), '軒（西） FL+{:,}'.format(int(round(z_eave, -1)))),
          (round(z_top, -1), '最高 FL+{:,}'.format(int(round(z_top, -1))))]
    for z, nm in lv:
        yy = py + z / s
        ax.plot([xa, xb], [yy, yy], color='k', lw=0.13 * PT, ls=(0, (6, 1.5, 1, 1.5)), zorder=2)
        ax.text(xb + 2, yy, nm, fontsize=2.2 * PT, va='center', ha='left', gid='寸法')
    zl = sorted(z for z, nm in lv)
    xd = xa + 4.0
    ax.plot([xd, xd], [py + zl[0] / s, py + zl[-1] / s], color='k', lw=0.13 * PT, zorder=7, gid='寸法')
    for i_, z in enumerate(zl):
        yy = py + z / s
        ax.plot([xd - 0.8, xd + 0.8], [yy - 0.8, yy + 0.8], color='k', lw=0.3 * PT, zorder=7, gid='寸法')
        if i_ + 1 < len(zl):
            ax.text(xd - 0.8, py + (z + zl[i_ + 1]) / 2 / s, '{:,}'.format(int(zl[i_ + 1] - z)), fontsize=1.9 * PT,
                    rotation=90, ha='right', va='center', zorder=7)
    if title:
        title_at(ax, xa, py + 95, title)
    # 柱の通りと寸法
    C = cols(300.0)
    rs = sorted(math.hypot(g.centroid.x - CX, g.centroid.y - CY) for g in C if abs(k_of(g.centroid.x, g.centroid.y) - k) < 0.12)
    yb = py - 300 / s - 13
    xs = []
    for i, rr in enumerate(rs):
        x_ = MW([CX + rr * math.cos(th), CY + rr * math.sin(th), 0.0])[0]
        xs.append(x_)
        ax.plot([x_, x_], [yb + 2, py + 88], color='k', lw=0.13 * PT, ls=(0, (6, 1.5, 1, 1.5)), zorder=1)
        nm = 'E1' if i == 0 else ('W' if i == len(rs) - 1 else 'E2')     # 伏図の E1・E2 と同じ（12-06：I は 1 と紛らわしい）
        ax.add_patch(Circle((x_, yb - 2.5), 3.2, fill=False, lw=0.25 * PT)).set_gid('通り芯')
        ax.text(x_, yb - 2.5, nm, fontsize=2.4 * PT, ha='center', va='center', gid='通り芯')
    for i in range(len(rs) - 1):
        a_, b_ = xs[i], xs[i + 1]
        ax.plot([a_, b_], [yb + 4, yb + 4], color='k', lw=0.13 * PT, gid='寸法')
        ax.text((a_ + b_) / 2, yb + 4.6, '{:,}'.format(int(round(rs[i + 1] - rs[i], -1))), fontsize=2.0 * PT, ha='center', va='bottom')
        for x_ in (a_, b_):
            ax.plot([x_ - 0.8, x_ + 0.8], [yb + 3.2, yb + 4.8], color='k', lw=0.25 * PT, gid='寸法')
    sect_labels(ax, MW, k, rs, th, z_eave, z_top)


def sect_labels(ax, MW, k, rs, th, z_eave, z_top, size=2.4):
    """断面の部材記号（12-06、60周年の軸組図にならって）：RG1・C1・2G1・FG1・F1"""
    def W(r, z):
        return MW([CX + r * math.cos(th), CY + r * math.sin(th), z])
    rE, rI, rW = rs[0], rs[1], rs[-1]
    def lab(p, s, ha='center'):
        ax.text(p[0], p[1], s, fontsize=size * PT, ha=ha, va='center', zorder=9, gid='部材記号',
                bbox=dict(fc='white', ec='none', pad=0.3))
    rm = (rI + rW) / 2.0
    f = (rm - rE) / (rW - rE)
    z_roof = z_top + (z_eave - z_top) * f
    lab(W(rm, z_roof - 1100.0), 'RG1')
    lab(W(rI, 1700.0), 'C1')
    lab(W(rW, 1300.0), 'C1')
    if k <= 12:
        lab(W(rm, 3260.0 - 900.0), '2G1')
    lab(W(rm, -150.0), 'FG1')
    lab(W(rI, -420.0), 'F1')


# ================================================================ 寸法（12-04、ユーザー）
# 東：東の柱の列の円弧の長さ（二段：架構の間隔・全長）。西：柱の芯々の直線距離、二本の柱を結ぶ線に平行。
# 各通り：柱の芯々（二段：一本ずつ・全長）。曲線の壁には R と範囲。
R_ECOL = RW + 1200.0


def col_rows():
    rows = {}
    for g in cols(300.0):
        c = g.centroid
        k = k_of(c.x, c.y)
        if abs(k - round(k)) < 0.12:
            rows.setdefault(int(round(k)), []).append((math.hypot(c.x - CX, c.y - CY), (c.x, c.y)))
    return {k: sorted(v) for k, v in rows.items()}


def _fmt(v):
    return '{:,}'.format(int(round(v)))


class Dims:
    def __init__(self, pl):
        self.pl, self.segs, self.ticks = pl, [], []

    def _paper(self, w):
        return np.array(self.pl.P(*w), float)

    def _tick(self, q, t):
        d = (t + np.array([-t[1], t[0]])) / math.sqrt(2.0) * 0.8
        self.ticks.append([tuple(q - d), tuple(q + d)])

    def _text(self, q, t, u, txt, size=2.2):
        a = math.degrees(math.atan2(t[1], t[0]))
        if a > 90.0: a -= 180.0
        if a <= -90.0: a += 180.0
        q = q + u * (0.35 + size * 0.38)
        self.pl.ax.text(q[0], q[1], txt, fontsize=size * PT, ha='center', va='center', rotation=a,
                        rotation_mode='anchor', zorder=7, bbox=dict(fc='white', ec='none', pad=0.15), gid='寸法')

    def line(self, a, b, offv, txt, ext=True):
        """直線の寸法。a, b（world）、offv（world の mm のずらし）"""
        a, b, offv = np.array(a, float), np.array(b, float), np.array(offv, float)
        u_w = offv / np.linalg.norm(offv)
        A, B = self._paper(a), self._paper(b)
        A2, B2 = self._paper(a + offv), self._paper(b + offv)
        u = (A2 - A) / max(np.linalg.norm(A2 - A), 1e-9)
        if ext:
            for P0, P2 in ((A, A2), (B, B2)):
                self.segs.append([tuple(P0 + u * 1.0), tuple(P2 + u * 1.2)])
        self.segs.append([tuple(A2), tuple(B2)])
        t = (B2 - A2) / np.linalg.norm(B2 - A2)
        self._tick(A2, t); self._tick(B2, t)
        self._text((A2 + B2) / 2, t, u, txt)

    def arc(self, k0, k1, r, txt, r_from=None):
        th0, th1 = theta(k0), theta(k1)
        n = max(8, int(abs(th1 - th0) * r / 300.0))
        pts = [self._paper((CX + r * math.cos(th0 + (th1 - th0) * i / n), CY + r * math.sin(th0 + (th1 - th0) * i / n))) for i in range(n + 1)]
        self.segs.append([tuple(q) for q in pts])
        for th, q, q2 in ((th0, pts[0], pts[1]), (th1, pts[-1], pts[-2])):
            t = (q2 - q) / np.linalg.norm(q2 - q)
            self._tick(q, t)
            if r_from is not None:
                a = self._paper((CX + (r_from - 150.0) * math.cos(th), CY + (r_from - 150.0) * math.sin(th)))
                u = (q - a) / np.linalg.norm(q - a)
                self.segs.append([tuple(a), tuple(q + u * 1.2)])
        m = pts[len(pts) // 2]
        t = (pts[len(pts) // 2 + 1] - m)
        t = t / np.linalg.norm(t)
        out = self._paper((CX + (r - 500.0) * math.cos((th0 + th1) / 2), CY + (r - 500.0) * math.sin((th0 + th1) / 2))) - m
        self._text(m, t, out / np.linalg.norm(out), txt)

    def draw(self):
        ax = self.pl.ax
        lc = LineCollection(self.segs, colors='k', linewidths=0.13 * PT, zorder=7)
        lc.set_gid('寸法')
        ax.add_collection(lc)
        lc = LineCollection(self.ticks, colors='k', linewidths=0.3 * PT, zorder=7)
        lc.set_gid('寸法')
        ax.add_collection(lc)


def dims_east(D, rows):
    ks = sorted(rows)
    for k in ks[:-1]:
        D.arc(k, k + 1, RW - 300.0, _fmt(3000.0 * R_ECOL / RW), r_from=R_ECOL)
    D.arc(ks[0], ks[-1], RW - 1100.0, _fmt(3000.0 * (ks[-1] - ks[0]) * R_ECOL / RW), r_from=RW - 300.0)


def dims_west(D, rows, ctr):
    ks = sorted(rows)
    for k in ks[:-1]:
        a, b = np.array(rows[k][-1][1]), np.array(rows[k + 1][-1][1])
        t = (b - a) / np.linalg.norm(b - a)
        n = np.array([-t[1], t[0]])
        if n @ ((a + b) / 2 - ctr) < 0:
            n = -n
        D.line(a, b, n * 1400.0, _fmt(np.linalg.norm(b - a)))


def dims_frames(D, rows):
    for k, rs in sorted(rows.items()):
        th = theta(k)
        rad = np.array([math.cos(th), math.sin(th)])
        tn = np.array([math.sin(th), -math.cos(th)])        # θ が減る向き＝k が増える向き（北）
        if k == 18:
            tn = -tn                                         # K18 は南へ（外の北には妻の壁）
        P = [np.array(p) for r_, p in rs]
        for i in range(len(P) - 1):
            D.line(P[i], P[i + 1], tn * 550.0, _fmt(rs[i + 1][0] - rs[i][0]), ext=(i == 0))
        if len(P) > 2:
            D.line(P[0], P[-1], tn * 1050.0, _fmt(rs[-1][0] - rs[0][0]))


def wall_r(pl):
    W = load('wall')
    for sg in W:
        if sg['kind'] != 'arc' or sg['R'] > 100000:
            continue
        ka, kb = sorted((sg['k0'], sg['k1']))
        pm = np.array(sg['pm'])
        c = np.array(sg['c'])
        u = (pm - c) / np.linalg.norm(pm - c)
        q0 = pm + u * 1000.0          # 引き出しを短く（屋根伏図で左の枠の外へ出た、12-06）
        pl.line([tuple(c + u * (sg['R'] - 0)), tuple(q0)], lw=0.13, z=7, gid='寸法')
        for p_ in (sg['p0'], sg['p1']):
            pl.ax.add_patch(Circle(pl.P(*p_), 0.45, fc='k', ec='none', zorder=7)).set_gid('寸法')
        lab = 'R%s\n（壁の内の面、K%.2f〜K%.2f）' % (_fmt(sg['R']), ka, kb)
        q = pl.P(*q0)
        pl.ax.text(q[0] + (-1.0 if u[0] < 0 else 1.0), q[1], lab, fontsize=2.2 * PT,       # 下向きも横へ（特記に近づけない、12-06）
                   ha='right' if u[0] < 0 else 'left', va='bottom' if u[1] > 0.5 else 'center', zorder=7,
                   bbox=dict(fc='white', ec='none', pad=0.3), gid='寸法')


def plan_dims(pl, full=True, kmax=99):
    rows = col_rows()
    D = Dims(pl)
    dims_east(D, rows)
    if full:
        ctr = np.array(frame_mid(13, 6000.0))
        dims_west(D, rows, ctr)
        dims_frames(D, {k: v for k, v in rows.items() if k <= kmax})
    D.draw()
    if full:
        wall_r(pl)


NOTE_DIM = ['通り芯 K8〜K18 は、本館の背骨（R＝205,017.7、中心は図の外）の円弧の上で3,000ずつの放射線',
            '寸法は柱の芯々。東は東の柱の列の円弧の長さ、西と各通りは直線距離（西は二本の柱を結ぶ線に平行）']


if __name__ == '__main__':
    sheet3()      # S-01 概要
    sheet1()      # S-02 基礎・2階床
    sheet2()      # S-03 屋根・断面
    print('ok', OUTD)
