# -*- coding: utf-8 -*-
"""前課題のプレゼン（育ち舎架構プレゼン.ai）の3枚目・4枚目を、架構の課題の Rhino モデルに合わせて整理するための形（12-05）。
Rhino（kako.3dm を開いた方）で：exec(open('.../kadai/kako/zu/present_fix.py', encoding='utf-8').read())

ユーザー 12-05：「図は全て Rhino から、かつ、そこから整理してください」。
  - 壁の内の面・外の面の多角形（部屋の色を新しい壁に合わせる、前の壁をなぞる外構の線を外すのに使う）
  - 屋根の平面の外形（軒の線。前は壁の外形を780ずらした計算の線だった）
出力：zu/data/present_fix.json（モデルの座標、mm）
"""
import json, math
import Rhino.Geometry as rg

ATE = '/Users/kida/Developer/atelier/'
ZU_DIR = ATE + 'kadai/kako/zu/'
T_WALL, T_EAST = 238.0, 150.0

exec(open(ATE + 'kadai/kako/gh/run.py', encoding='utf-8').read())
KB = {}
exec(open(ATE + 'kadai/kako/gh/kabeji.py', encoding='utf-8').read(), KB)
Wall, theta, CX, CY, RW = KB['Wall'], KB['theta'], KB['CX'], KB['CY'], KB['RW']

r = build(['kabe'])
_th13 = theta(13.0)
W = Wall(r['kabe']['inner'], seam=rg.Point3d(CX + (RW + 1050) * math.cos(_th13), CY + (RW + 1050) * math.sin(_th13), 0))


def east_at(s):
    p = W.c.PointAt(W.t(s))
    return math.hypot(p.X - CX, p.Y - CY) < RW + 1300.0


STEP = 50.0
S = [min(i * STEP, W.L) for i in range(int(W.L // STEP) + 1)]
inner = [[round(W.at(s, 0.0).X, 1), round(W.at(s, 0.0).Y, 1)] for s in S]
outer = [[round(W.at(s, T_EAST if east_at(s) else T_WALL).X, 1), round(W.at(s, T_EAST if east_at(s) else T_WALL).Y, 1)] for s in S]

# 屋根：屋根の層の物をメッシュにして、上から見た外形（Mesh.GetOutlines）
doc = __rhino_doc__
ROOF = ('claude::モデル::屋根::屋根材とPV', 'claude::モデル::屋根::野地板', 'claude::モデル::屋根::縁の材',
        'claude::モデル::屋根::屋根の構造用合板', 'claude::モデル::屋根::棟のガラスの帯', 'claude::モデル::屋根::光の筋のガラス')
mesh = rg.Mesh()
mp = rg.MeshingParameters.FastRenderMesh
for L_ in doc.Layers:
    if (L_.FullPath or '') in ROOF:
        for o in doc.Objects.FindByLayer(L_) or []:
            g = o.Geometry
            if isinstance(g, rg.Extrusion):
                g = g.ToBrep()
            if isinstance(g, rg.Brep):
                for m in rg.Mesh.CreateFromBrep(g, mp) or []:
                    mesh.Append(m)
            elif isinstance(g, rg.Mesh):
                mesh.Append(g)
outs = mesh.GetOutlines(rg.Plane.WorldXY) or []
roof = [[[round(p.X, 1), round(p.Y, 1)] for p in pl] for pl in outs]

json.dump({'inner': inner, 'outer': outer, 'roof': roof}, open(ZU_DIR + 'data/present_fix.json', 'w', encoding='utf-8'))
print('壁の内 %d 点・外 %d 点・屋根の外形 %d（%s 点）' % (len(inner), len(outer), len(roof), [len(x) for x in roof]))
