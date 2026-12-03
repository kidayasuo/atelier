# -*- coding: utf-8 -*-
VERSION = 'zu_export 2026-12-04 02:10'     # 版（直すたびに、そのときの時刻に）
"""
図面の線を Rhino から書き出す（12-04）。Rhino の中で：

    exec(open('/Users/kida/Developer/atelier/kadai/kako/gh/zu_export.py', encoding='utf-8').read())
    zu_export('roof')       # 'roof' 'floor2' 'found' 'axon' 'sect' 'objs'

それぞれ kadai/kako/zu/data/zu_<名前>.json に書く。描くのは zu/zu_draw.py（クラウドの側、matplotlib）。
線は HiddenLineDrawing（見える線だけ）。平面の伏図は真上から（座標はそのまま世界の X・Y）。
柱は高さ z で切った切り口（伏図の柱）。部材ごとの外接の箱と中心も書く（記号を付ける場所）。
"""
import json, os, time
import Rhino
import Rhino.Geometry as G

ROOT = '/Users/kida/Developer/atelier/kadai/kako'
OUT = os.path.join(ROOT, 'zu', 'data')

SETS = {
    'roof': ['架構::梁', '架構::桁とキー', '屋根::母屋', '屋根::縁の材'],
    'floor2': ['架構::2階の床梁', '2階の床::小梁と縁の材'],
    'found': ['基礎::地中梁', '基礎::柱の台', '基礎::立ち上がり', '基礎::大引受け'],
    'axon': ['架構::柱', '架構::梁', '架構::桁とキー', '架構::2階の床梁', '屋根::母屋', '屋根::縁の材',
             '2階の床::小梁と縁の材', '基礎::地中梁', '基礎::柱の台', '基礎::立ち上がり',
             '外壁::土台', '外壁::胴差', '外壁::2本目の胴差', '外壁::東の帯のまぐさ', '外壁::東の軒桁'],
    'sect': ['架構::柱', '架構::梁', '架構::桁とキー', '架構::2階の床梁', '屋根::母屋', '屋根::縁の材',
             '2階の床::小梁と縁の材', '2階の床::構造用合板', '屋根::屋根の構造用合板',
             '基礎::地中梁', '基礎::柱の台', '基礎::立ち上がり', '基礎::底板',
             '外壁::土台', '外壁::胴差', '外壁::2本目の胴差', '外壁::東の帯のまぐさ', '外壁::東の軒桁',
             '外壁::間柱と縦材', '外壁::まぐさ', '外壁::窓台', '外壁::低い窓の帯の横材', '外壁::付け柱',
             '1階の床::大引', '1階の床::構造用合板'],
}
COLZ = {'roof': 4000.0, 'floor2': 2000.0, 'found': 300.0}


def _doc():
    return __rhino_doc__


def _objs(names):
    doc = _doc()
    out = []
    for o in doc.Objects:
        L = doc.Layers[o.Attributes.LayerIndex]
        if not L.IsVisible or not o.Visible:
            continue
        fp = L.FullPath
        tail = '::'.join(fp.split('::')[-2:])
        if tail in names and isinstance(o.Geometry, (G.Brep, G.Extrusion)):
            out.append((tail, o))
    return out


def _vp(cam_dir, up, target=G.Point3d(-17000, -29000, 3000)):
    vp = Rhino.DocObjects.ViewportInfo()
    vp.ChangeToParallelProjection(True)
    d = G.Vector3d(cam_dir)
    d.Unitize()
    vp.SetCameraLocation(target - d * 80000.0)
    vp.SetCameraDirection(d)
    vp.SetCameraUp(up)
    vp.SetFrustum(-30000, 30000, -30000, 30000, 1, 200000)
    return vp


def _hld(objs, vp, clip=None, tol=0.5):
    hp = G.HiddenLineDrawingParameters()
    hp.AbsoluteTolerance = tol
    hp.IncludeTangentEdges = False
    hp.IncludeHiddenCurves = False
    hp.SetViewport(vp)
    if clip is not None:
        hp.AddClippingPlane(clip)
    for i, (tail, o) in enumerate(objs):
        g = o.Geometry
        if isinstance(g, G.Extrusion):
            g = g.ToBrep()
        hp.AddGeometry(g, G.Transform.Identity, i)
    hld = G.HiddenLineDrawing.Compute(hp, True)
    lines = []
    for seg in hld.Segments:
        if seg.SegmentVisibility != G.HiddenLineDrawingSegment.Visibility.Visible:
            continue
        crv = seg.CurveGeometry
        if crv is None:
            continue
        pc = seg.ParentCurve
        idx = -1
        sil = False
        sect = False
        try:
            src = pc.SourceObject
            idx = int(src.Tag) if src is not None and src.Tag is not None else -1
        except Exception:
            pass
        try:
            sil = pc.SilhouetteType != G.SilhouetteType.None
        except Exception:
            pass
        try:
            sect = pc.IsSceneSilhouette is False and pc.SilhouetteType == G.SilhouetteType.SectionCut
        except Exception:
            sect = False
        pl = crv.ToPolyline(0.2, 0.05, 0.0, 0.0)
        if pl is None:
            continue
        pts = [[round(p.X, 1), round(p.Y, 1)] for p in pl.ToPolyline()]
        lines.append([idx, 1 if sect else 0, pts])
    return lines


def _col_sections(z):
    doc = _doc()
    out = []
    pl = G.Plane(G.Point3d(0, 0, z), G.Vector3d.ZAxis)
    for o in doc.Objects:
        L = doc.Layers[o.Attributes.LayerIndex]
        if not o.Visible or not L.FullPath.endswith('架構::柱'):
            continue
        ok, cs, ps = G.Intersect.Intersection.BrepPlane(o.Geometry, pl, 0.05)
        for c in (cs or []):
            p_ = c.ToPolyline(0.1, 0.05, 0.0, 0.0)
            if p_ is not None:
                out.append([[round(q.X, 1), round(q.Y, 1)] for q in p_.ToPolyline()])
    return out


def _meta(objs):
    out = []
    for tail, o in objs:
        bb = o.Geometry.GetBoundingBox(True)
        out.append(dict(layer=tail, id=str(o.Id), bb=[round(v, 1) for v in (bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z)]))
    return out


def _grid():
    doc = _doc()
    out = []
    for o in doc.Objects:
        L = doc.Layers[o.Attributes.LayerIndex]
        if L.FullPath.startswith('基準線') and isinstance(o.Geometry, G.Curve):
            p_ = o.Geometry.ToPolyline(0.5, 0.05, 0.0, 0.0)
            if p_ is not None:
                out.append(dict(layer=L.FullPath, pts=[[round(q.X, 1), round(q.Y, 1)] for q in p_.ToPolyline()]))
    return out


def zu_export(name, **kw):
    t0 = time.time()
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    res = dict(version=VERSION, name=name)
    if name in ('roof', 'floor2', 'found'):
        objs = _objs(SETS[name])
        vp = _vp(G.Vector3d(0, 0, -1), G.Vector3d(0, 1, 0))
        res['lines'] = _hld(objs, vp)
        res['objs'] = _meta(objs)
        res['cols'] = _col_sections(kw.get('colz', COLZ[name]))
        res['grid'] = _grid()
    elif name == 'axon':
        objs = _objs(SETS['axon'])
        d = kw.get('dir', G.Vector3d(-1.0, 1.0, -0.82))       # 南東の上から（アイソメに近い）
        vp = _vp(d, G.Vector3d(0, 0, 1))
        res['lines'] = _hld(objs, vp, tol=1.0)
        res['objs'] = _meta(objs)
        res['view'] = [d.X, d.Y, d.Z]
        x_ = vp.CameraX
        y_ = vp.CameraY
        res['axes'] = [[x_.X, x_.Y, x_.Z], [y_.X, y_.Y, y_.Z]]
    elif name == 'sect':
        objs = _objs(SETS['sect'])
        # 架構の線 k（既定14）に沿って、架構の線の上で切り、北から南を見る
        o_ = kw['origin']
        n_ = kw['normal']
        clip = G.Plane(G.Point3d(*o_), G.Vector3d(*n_))
        vp = _vp(G.Vector3d(*n_), G.Vector3d(0, 0, 1))
        res['lines'] = _hld(objs, vp, clip=clip, tol=0.5)
        res['objs'] = _meta(objs)
        x_ = vp.CameraX
        res['axes'] = [[x_.X, x_.Y, x_.Z], [0, 0, 1]]
        res['plane'] = [o_, n_]
    res['secs'] = round(time.time() - t0, 1)
    with open(os.path.join(OUT, 'zu_%s.json' % name), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False)
    return '%s：線 %d、%.0f 秒' % (name, len(res.get('lines', [])), res['secs'])
