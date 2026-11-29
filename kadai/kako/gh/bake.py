# -*- coding: utf-8 -*-
#! python 3
VERSION = 'bake 2026-11-29 19:45'     # 版（直すたびに、そのときの時刻に）。log の1行目にも出る
"""
「焼き付け」部品（Rhino 8/9 Mac、Grasshopper の Python 3 スクリプト部品）。

同じキャンバスの部品（kakou・kiso・tenjo・kabeji・naiheki・yuka・yanesou）の出力を、名前で探して、
Rhino のレイヤー ROOT::<部位> に焼き付け、レイヤーに材質（色・透明）を付ける（ユーザー 11-29：マテリアルを設定）。
run が True のときだけ動く（ボタンをつなぐ）。焼き付ける前に、そのレイヤーの物を消す（前の焼き付けを入れ替える）。
ROOT 以外のレイヤーには触れない。保存はしない（保存はユーザー）。

入力  run（Bool、ボタン）・root（文字、既定 'claude::モデル'）
出力  out（使わない）・log
"""
import Rhino
import System
import Rhino.Geometry as rg

ROOT = 'claude::モデル'
# 材質：名前 → (色 RGB, 透明 0〜1)
MAT = {
    '集成材': ((214, 172, 120), 0.0),      # 梁・柱・桁（カラマツの集成材）
    '杉': ((226, 196, 150), 0.0),          # 母屋・垂木・胴縁・間柱・大引・小梁・縁の材
    '合板': ((222, 200, 160), 0.0),        # 構造用合板・野地板
    '断熱': ((240, 226, 150), 0.0),        # ネオマフォーム
    '大和張り': ((176, 120, 82), 0.0),     # 杉の大和張り
    'コンクリート': ((175, 175, 170), 0.0),
    'セルラーガラス': ((60, 62, 66), 0.0),
    '銅': ((184, 115, 51), 0.0),
    '鋼': ((120, 124, 130), 0.0),          # 床束（鋼製束）
    '屋根材': ((70, 72, 76), 0.0),         # 金属の屋根と PV
    '床の仕上げ': ((205, 170, 125), 0.0),
    'ガラス': ((200, 225, 235), 0.6),
    '乳白ガラス': ((240, 240, 236), 0.35),
}
# 部品の名前・出力 → (レイヤー, 材質)
MAP = [
    ('kakou', 'plates', '架構::梁', '集成材'), ('kakou', 'cols', '架構::柱', '集成材'),
    ('kakou', 'floors', '架構::2階の床梁', '集成材'), ('kakou', 'girders', '架構::桁とキー', '集成材'),
    ('kiso', 'upstand', '基礎::立ち上がり', 'コンクリート'), ('kiso', 'slab', '基礎::底板', 'コンクリート'),
    ('kiso', 'beams', '基礎::地中梁', 'コンクリート'), ('kiso', 'pads', '基礎::柱の台', 'コンクリート'),
    ('kiso', 'glass', '基礎::セルラーガラス', 'セルラーガラス'), ('kiso', 'cover', '基礎::保護の板金', '銅'),
    ('yuka', 'ohbiki', '1階の床::大引', '杉'), ('yuka', 'tsuka', '1階の床::床束', '鋼'),
    ('yuka', 'ply1', '1階の床::構造用合板', '合板'), ('yuka', 'fin1', '1階の床::仕上げ', '床の仕上げ'),
    ('yuka', 'joists', '2階の床::小梁と縁の材', '杉'), ('yuka', 'ply2', '2階の床::構造用合板', '合板'),
    ('yuka', 'fin2', '2階の床::仕上げ', '床の仕上げ'),
    ('kabeji', 'girts', '外壁::胴縁', '杉'), ('kabeji', 'studs', '外壁::間柱と縦材', '杉'),
    ('kabeji', 'ply', '外壁::構造用合板', '合板'), ('kabeji', 'ins', '外壁::断熱', '断熱'),
    ('kabeji', 'battens', '外壁::通気胴縁と横の胴縁', '杉'), ('kabeji', 'clad', '外壁::大和張り', '大和張り'),
    ('naiheki', 'studs', '内の耐力壁::間柱', '杉'), ('naiheki', 'plates', '内の耐力壁::上下の材', '杉'),
    ('naiheki', 'ply', '内の耐力壁::構造用合板', '合板'),
    ('tenjo', 'purlins', '屋根::母屋', '杉'), ('tenjo', 'edge', '屋根::縁の材', '杉'),
    ('tenjo', 'ply', '屋根::天井の構造用合板', '合板'), ('tenjo', 'glass', '屋根::棟のガラスの帯', 'ガラス'),
    ('yanesou', 'ins', '屋根::断熱', '断熱'), ('yanesou', 'rafters', '屋根::通気垂木', '杉'),
    ('yanesou', 'noji', '屋根::野地板', '合板'), ('yanesou', 'roofing', '屋根::屋根材とPV', '屋根材'),
    ('yanesou', 'hikari', '屋根::光の筋のガラス', '乳白ガラス'),
]


def layer_index(doc, full):
    parent = System.Guid.Empty
    path = ''
    idx = -1
    for name in full.split('::'):
        path = (path + '::' + name) if path else name
        idx = doc.Layers.FindByFullPath(path, -1)
        if idx < 0:
            L = Rhino.DocObjects.Layer()
            L.Name = name
            L.ParentLayerId = parent
            idx = doc.Layers.Add(L)
        parent = doc.Layers[idx].Id
    return idx


def material_index(doc, name):
    col, tr = MAT[name]
    mname = 'kako_' + name
    for i in range(doc.Materials.Count):
        m = doc.Materials[i]
        if m is not None and not m.IsDeleted and m.Name == mname:
            return i
    m = Rhino.DocObjects.Material()
    m.Name = mname
    m.DiffuseColor = System.Drawing.Color.FromArgb(*col)
    m.Transparency = tr
    return doc.Materials.Add(m)


def bake(root):
    doc = Rhino.RhinoDoc.ActiveDoc
    gh = ghenv.Component.OnPingDocument()      # noqa: F821
    comps = {}
    for o in gh.Objects:
        nn = getattr(o, 'NickName', None)
        if nn and hasattr(o, 'Params'):
            comps.setdefault(nn, o)
    log = []
    for comp, out, lay, mat in MAP:
        c = comps.get(comp)
        if c is None:
            log.append('部品 %s が無い' % comp)
            continue
        ps = [p for p in c.Params.Output if p.NickName == out]
        if not ps:
            log.append('%s に出力 %s が無い' % (comp, out))
            continue
        li = layer_index(doc, root + '::' + lay)
        L = doc.Layers[li]
        mi = material_index(doc, mat)
        L.RenderMaterialIndex = mi
        L.Color = System.Drawing.Color.FromArgb(*MAT[mat][0])
        doc.Layers.Modify(L, li, True)
        for o in doc.Objects.FindByLayer(L) or []:
            doc.Objects.Delete(o, True)
        at = Rhino.DocObjects.ObjectAttributes()
        at.LayerIndex = li
        n = 0
        for g in ps[0].VolatileData.AllData(True):
            v = getattr(g, 'Value', None)
            if isinstance(v, rg.Brep):
                doc.Objects.AddBrep(v, at)
                n += 1
            elif isinstance(v, rg.Extrusion):
                doc.Objects.AddExtrusion(v, at)
                n += 1
        log.append('%s：%d（%s）' % (lay, n, mat))
    doc.Views.Redraw()
    return log


log = VERSION + '\nrun（ボタン）を押すと焼き付ける'
_run = globals().get('run')
if _run is not None and bool(getattr(_run, 'Value', _run)):
    _root = globals().get('root')
    _root = str(getattr(_root, 'Value', _root)) if _root else ROOT
    try:
        log = VERSION + '\n' + '\n'.join(bake(_root))
    except Exception as ex:
        import traceback
        log = VERSION + '\nエラー：%s\n%s' % (ex, traceback.format_exc()[-600:])
