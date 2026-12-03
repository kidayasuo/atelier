# -*- coding: utf-8 -*-
VERSION = 'zu_sheets 2026-12-04 03:20'     # 版（直すたびに、そのときの時刻に）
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

F = faces()
OX, OY = -18200.0, -29200.0          # 伏図の真ん中（world）。紙の (px, py) に置く

# 部材の記号（部材リストと同じ）
SYM = {
    '架構::柱': 'C1', '架構::梁': 'RG1', '架構::2階の床梁': '2G1', '2階の床::小梁と縁の材': '2b1',
    '屋根::母屋': 'M1', '屋根::縁の材': 'RB1', '基礎::地中梁': 'FG1', '基礎::柱の台': 'F1',
}
LW_MAIN, LW_SUB, LW_THIN = 0.35, 0.18, 0.13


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
        pts = [p for o in os_ for pts, n, f in o['faces'] if n[2] > 0.05 for p in pts]
        if not pts:
            continue
        th = theta(k)
        rs = [math.hypot(p[0] - CX, p[1] - CY) for p in pts]
        r = min(rs) + (max(rs) - min(rs)) * frac
        x, y = CX + r * math.cos(th), CY + r * math.sin(th)
        pl.text(x, y, s(k) if callable(s) else s, size=size, rot=frame_ang(k))


def outline_wall(pl, z=None):
    """外壁の線（壁の内の面）：土台の外形を細線で（伏図の目安）"""
    for o in objs('外壁::土台'):
        for pts, n, f in o['faces']:
            if n[2] > 0.5:
                pl.line([(p[0], p[1]) for p in pts] + [(pts[0][0], pts[0][1])], lw=LW_THIN, ls=(0, (3, 1.5)), z=1)


def outline_found(pl):
    """建物の外形の目安：外周の立ち上がりの輪を細い線で"""
    for o in objs('基礎::立ち上がり'):
        for pts, n, f in o['faces']:
            if n[2] > 0.5:
                pl.line([(p[0], p[1]) for p in pts] + [(pts[0][0], pts[0][1])], lw=LW_THIN, z=1)


def plan_frame(pl, ks=range(8, 19)):
    pl.grid(ks, r0=RW - 1200.0, r1=RW + 17800.0)
    pl.dim_frames(ks, r=RW - 600.0)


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


# ================================================================ S-01
def sheet1():
    sh = Sheet('構造伏図（1）基礎・2階床', 1)
    # 基礎伏図（左）
    pl = Plan(sh, 118, 218, OX, OY)
    plan_frame(pl)
    lw = lambda lay: LW_MAIN if lay in ('基礎::地中梁', '基礎::立ち上がり') else LW_SUB
    top_view(pl, F, {'基礎::立ち上がり', '基礎::地中梁', '基礎::柱の台', '基礎::大引受け'}, lw, nofill={'基礎::立ち上がり'})
    put_cols(pl, cols(300.0))
    for o in objs('基礎::地中梁'):
        label_obj(pl, o, 'FG1', at=frame_mid(round(o['k']), 4200.0), rot=frame_ang(round(o['k'])))
    for o in objs('基礎::柱の台'):
        x, y = frame_mid(round(o['k']), 1550.0)
        pl.text(x, y, 'F1', size=2.0, rot=frame_ang(round(o['k'])))
    xw, yw = frame_mid(12.5, 14200.0)
    pl.text(xw, yw, 'FW1', size=2.3)
    xs, ys = frame_mid(12.5, 8000.0)
    pl.text(xs, ys, 'FS1（ベタ基礎の底板 t200）', size=2.2, rot=frame_ang(12.5))
    pl.title(25, 395, '基礎伏図')
    pl.notes(25, 52, ['基礎はベタ基礎。底板 FS1 の上端は FL−600（GL＝FL−300）',
                      '地中梁 FG1 の上端は FL−148（大引を載せる）',
                      '外周の立ち上がり FW1 の上端は FL±0',
                      '■ は柱 C1 の足元（FL+300 で切る）。内の柱は柱の台 F1 に載る',
                      '南北の端の架構（K8・K18）の柱は外周の立ち上がりに載る'])
    # 2階床伏図（右）
    pl2 = Plan(sh, 332, 218, OX, OY)
    plan_frame(pl2)
    outline_found(pl2)
    lw2 = lambda lay: LW_MAIN if lay in ('架構::2階の床梁', '架構::桁とキー') else LW_SUB
    top_view(pl2, F, {'架構::2階の床梁', '2階の床::小梁と縁の材'}, lw2)
    dashed_outline(pl2, F, {'架構::桁とキー'}, zclip=(2000, 3200))
    put_cols(pl2, cols(2000.0))
    label_pairs(pl2, '架構::2階の床梁', lambda k: '2G2' if k == 18 else '2G1', frac=0.55)
    for k in (8, 9, 10, 11):
        x, y = frame_mid(k + 0.5, 6000.0)
        pl2.text(x, y, '2b1', size=2.0, rot=frame_ang(k + 0.5) + 90 if frame_ang(k + 0.5) < 0 else frame_ang(k + 0.5) - 90)
    x, y = frame_mid(10.0, 2350.0)
    pl2.text(x, y, '2K1', size=2.3, rot=frame_ang(10) + 90 if frame_ang(10) < 0 else frame_ang(10) - 90)
    pl2.title(232, 395, '2階床伏図')
    pl2.notes(232, 52, ['2階の床は K8〜K12 の南半分（会議室・休憩室）。2FL＝FL+3260、梁の上端は FL+3170',
                        '2G1：対の床梁（架構の線の両側に1本ずつ）。柱を両脇から挟み、キーで留める',
                        '2b1 の上に構造用合板 t24 を4周釘打ち（剛床）',
                        '2K1：内の柱の通りの桁（K8〜K12）。2G2：北の妻の耐風梁（K18）',
                        '■ は柱 C1（FL+2000 で切る）'])
    span_table(sh, 448, 392)
    member_list(sh, 448, 300, part='low')
    pl.north(560, 375)
    sh.save('S-01_基礎伏図_2階床伏図')


# ================================================================ 部材リスト
MEMBERS = [
    ('low', 'FS1', '底板（ベタ基礎）', 'RC t200', '上端 FL−600'),
    ('low', 'FW1', '外周の立ち上がり', 'RC 幅500', '上端 FL±0'),
    ('low', 'FG1', '地中梁', 'RC 400×452', '架構の線ごと'),
    ('low', 'F1', '柱の台', 'RC 500×500', '内の柱の下'),
    ('low', 'C1', '柱', '集成材 300×300', '頭は梁の形に膨らむ'),
    ('low', '2G1', '2階の床梁（対）', '集成材 2-160×600', 'E105'),
    ('low', '2G2', '耐風梁（K18、対）', '集成材 2-160×500〜400', ''),
    ('low', '2K1', '内の桁（2階）', '集成材 楕円180×260', '柱と対の梁を貫く'),
    ('low', '2b1', '2階の小梁', '杉 105×150 @910', '梁の側面に金物'),
    ('high', 'RG1', '屋根の梁（対）', '集成材 2-160×500〜400', '端500・真ん中400'),
    ('high', 'RK1', '東の桁', '集成材 楕円180×260', 'K8〜K18'),
    ('high', 'M1', '母屋', '杉 60×150 @455（水平）', '上面は梁の上端とツラ'),
    ('high', 'RB1', '縁の材（壁ぎわ・棟の側）', '杉 100×150', '母屋の端を受ける'),
    ('high', '—', '屋根の構造用合板', 't24 4周釘打ち', '水平構面'),
]


def member_list(sh, x, y, part=None, size=2.2):
    ax = sh.ax
    ax.text(x, y, '部材リスト', fontsize=size * PT * 1.1, ha='left', va='top', weight='bold')
    y -= size * 2.2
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


if __name__ == '__main__':
    sheet1()
    print('ok', OUTD)
