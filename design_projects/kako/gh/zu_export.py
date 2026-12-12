# -*- coding: utf-8 -*-
VERSION = 'zu_export 2026-12-04 12:10'     # 版（直すたびに、そのときの時刻に）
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
    """claude::モデル の下の、名前（後ろの2段）が names の層の物。層が隠れていても取る（12-04：基礎・床の層は隠してある）"""
    doc = _doc()
    out = []
    for i in range(doc.Layers.Count):
        L = doc.Layers[i]
        if L is None or L.IsDeleted:
            continue
        fp = L.FullPath or ''
        if not fp.startswith('claude::'):
            continue
        tail = '::'.join(fp.split('::')[-2:])
        if tail not in names:
            continue
        for o in (doc.Objects.FindByLayer(L) or []):
            if isinstance(o.Geometry, (G.Brep, G.Extrusion)):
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


def _simple(tail, g):
    """隠れ線の計算が止まる形を、見た目の同じ簡単な形に（12-04：外周の立ち上がり一つで止まった）。
    立ち上がり：いちばん大きい上向きの平らな面（穴つき）を下へ押し出した立体"""
    if tail != '基礎::立ち上がり':
        return g
    best = None
    for f in g.Faces:
        ok, pl = f.TryGetPlane(0.5)
        if not ok or abs(pl.Normal.Z) < 0.9:
            continue
        # 上の面＝いちばん高い水平の面（12-04：面の向きが取れず、下面を選んで平らな輪になっていた）
        a = (round(f.GetBoundingBox(True).Max.Z, 1), G.AreaMassProperties.Compute(f).Area)
        if best is None or a > best[0]:
            best = (a, f)
    if best is None:
        return g
    bb = g.GetBoundingBox(True)
    fb = best[1].DuplicateFace(False)
    ztop = fb.GetBoundingBox(True).Max.Z
    x = fb.Faces[0].CreateExtrusion(G.LineCurve(G.Point3d(0, 0, ztop), G.Point3d(0, 0, bb.Min.Z)), True)
    return x if x is not None else g


def _hld(objs, vp, clip=None, tol=0.5, hidden=False):
    hp = G.HiddenLineDrawingParameters()
    hp.AbsoluteTolerance = tol
    hp.IncludeTangentEdges = False
    hp.IncludeHiddenCurves = hidden
    hp.SetViewport(vp)
    for c_ in ([] if clip is None else (clip if isinstance(clip, (list, tuple)) else [clip])):
        hp.AddClippingPlane(c_)
    for i, (tail, o) in enumerate(objs):
        g = o.Geometry
        if isinstance(g, G.Extrusion):
            g = g.ToBrep()
        hp.AddGeometry(_simple(tail, g), G.Transform.Identity, i)
    hld = G.HiddenLineDrawing.Compute(hp, True)
    lines = []
    for seg in hld.Segments:
        vis = seg.SegmentVisibility == G.HiddenLineDrawingSegment.Visibility.Visible
        if not vis and not (hidden and seg.SegmentVisibility == G.HiddenLineDrawingSegment.Visibility.Hidden):
            continue
        crv = seg.CurveGeometry
        if crv is None:
            continue
        pc = seg.ParentCurve
        idx = -1
        sect = False
        try:
            src = pc.SourceObject
            idx = int(src.Tag) if src is not None and src.Tag is not None else -1
        except Exception:
            pass
        try:
            sect = str(pc.SilhouetteType) == 'SectionCut'
        except Exception:
            sect = False
        pl = crv.ToPolyline(0.2, 0.05, 0.0, 0.0)
        if pl is None:
            continue
        pts = [[round(p.X, 1), round(p.Y, 1)] for p in pl.ToPolyline()]
        lines.append([idx, 1 if sect else 0, pts, 1 if vis else 0])
    return lines


def _col_sections(z):
    out = []
    pl = G.Plane(G.Point3d(0, 0, z), G.Vector3d.ZAxis)
    for tail, o in _objs(['架構::柱']):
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
        res['lines'] = _hld(objs, vp, hidden=kw.get('hidden', name == 'floor2'))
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
        o_ = kw['origin']
        n_ = kw['normal']
        depth = kw.get('depth', 1700.0)
        pn = G.Plane(G.Point3d(*o_), G.Vector3d(*n_))
        objs = []
        for tail, o in _objs(SETS['sect']):
            bb = o.Geometry.GetBoundingBox(True)
            ds = [pn.DistanceTo(c) for c in bb.GetCorners()]
            if max(ds) >= -1.0 and min(ds) <= depth:
                objs.append((tail, o))
        # 切断面は法線と反対の側を残す（12-04に確かめた）。手前の面は法線を −n にして奥（n の側）を残し、
        # 奥も depth で切る（12-04、ユーザー：K14で東の桁が右へ突き出して見えた。前は手前の側を残していた）
        clip = G.Plane(G.Point3d(*o_), G.Vector3d(-n_[0], -n_[1], -n_[2]))
        far = G.Plane(G.Point3d(o_[0] + n_[0] * depth, o_[1] + n_[1] * depth, o_[2]), G.Vector3d(*n_))
        clip = [clip, far]
        vp = _vp(G.Vector3d(*n_), G.Vector3d(0, 0, 1))
        res['lines'] = _hld(objs, vp, clip=clip, tol=0.5)
        res['objs'] = _meta(objs)
        # 切り口（塗る形）：平面で切った輪を世界の座標で
        cuts = []
        for i, (tail, o) in enumerate(objs):
            g = o.Geometry
            if isinstance(g, G.Extrusion):
                g = g.ToBrep()
            ok, cs, ps = G.Intersect.Intersection.BrepPlane(g, pn, 0.05)
            for c in (cs or []):
                p_ = c.ToPolyline(0.2, 0.05, 0.0, 0.0)
                if p_ is not None:
                    cuts.append([i, [[round(q.X, 1), round(q.Y, 1), round(q.Z, 1)] for q in p_.ToPolyline()]])
        res['cuts'] = cuts
        res['target'] = [-17000.0, -29000.0, 3000.0]
        x_ = vp.CameraX
        res['axes'] = [[x_.X, x_.Y, x_.Z], [0, 0, 1]]
        res['plane'] = [o_, n_]
    res['secs'] = round(time.time() - t0, 1)
    nm_ = kw.get('tag', name)
    with open(os.path.join(OUT, 'zu_%s.json' % nm_), 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False)
    return '%s：線 %d、%.0f 秒' % (nm_, len(res.get('lines', [])), res['secs'])


MESH_LAYERS = ['架構::柱', '架構::梁', '架構::桁とキー', '架構::2階の床梁', '屋根::母屋', '屋根::縁の材',
               '2階の床::小梁と縁の材', '基礎::地中梁', '基礎::柱の台', '基礎::立ち上がり', '基礎::大引受け', '基礎::底板',
               '外壁::土台', '外壁::胴差', '外壁::2本目の胴差', '外壁::東の帯のまぐさ', '外壁::東の軒桁',
               '外壁::まぐさ', '外壁::窓台', '外壁::低い窓の帯の横材', '外壁::付け柱', '外壁::間柱と縦材',
               '屋根::屋根の構造用合板', '2階の床::構造用合板']


def zu_mesh(path=None, angle=15.0):
    """構造の部材を粗いメッシュにして書く（12-04：HiddenLineDrawing は基礎で止まった。図はクラウドで描く）"""
    t0 = time.time()
    mp = G.MeshingParameters()
    mp.SimplePlanes = True
    mp.RefineGrid = False
    mp.JaggedSeams = False
    mp.MinimumEdgeLength = 5.0
    mp.MaximumEdgeLength = 0.0
    mp.GridAngle = angle * 3.14159 / 180.0
    mp.Tolerance = 2.0
    out = []
    for tail, o in _objs(MESH_LAYERS):
        g = o.Geometry
        if isinstance(g, G.Extrusion):
            g = g.ToBrep()
        ms = G.Mesh.CreateFromBrep(g, mp)
        if not ms:
            continue
        m = G.Mesh()
        for x in ms:
            m.Append(x)
        m.Vertices.CombineIdentical(True, True)
        vs = [[round(v.X), round(v.Y), round(v.Z)] for v in m.Vertices]
        fs = []
        for f in m.Faces:
            fs.append([f.A, f.B, f.C] if f.IsTriangle else [f.A, f.B, f.C, f.D])
        bb = g.GetBoundingBox(True)
        out.append(dict(layer=tail, id=str(o.Id), v=vs, f=fs,
                        bb=[round(v, 1) for v in (bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z)]))
    res = dict(version=VERSION, objs=out, grid=_grid(), secs=round(time.time() - t0, 1))
    path = path or os.path.join(OUT, 'zu_mesh.json')
    if not os.path.isdir(os.path.dirname(path)):
        os.makedirs(os.path.dirname(path))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    return 'mesh：%d 個、面 %d、%.0f 秒' % (len(out), sum(len(o['f']) for o in out), res['secs'])


def zu_faces(path=None, tol=2.0):
    """部材の面ごとに、外の輪（折れ線）と法線を書く（メッシュは梁・柱で三角が多すぎた、12-04）"""
    t0 = time.time()
    out = []
    for tail, o in _objs(MESH_LAYERS):
        g = o.Geometry
        if isinstance(g, G.Extrusion):
            g = g.ToBrep()
        fs = []
        for f in g.Faces:
            try:
                c = f.OuterLoop.To3dCurve()
            except Exception:
                continue
            if c is None:
                continue
            pl = c.ToPolyline(tol, 0.08, 0.0, 0.0)
            if pl is None:
                continue
            pts = [[round(p.X), round(p.Y), round(p.Z)] for p in pl.ToPolyline()]
            if len(pts) < 3:
                continue
            u, v = f.Domain(0).Mid, f.Domain(1).Mid
            n = f.NormalAt(u, v)
            if f.OrientationIsReversed:
                n = -n
            ok, pln = f.TryGetPlane(0.5)
            holes = []
            for lp in f.Loops:
                if lp.LoopType != G.BrepLoopType.Inner:
                    continue
                hc = lp.To3dCurve()
                hp = hc.ToPolyline(tol, 0.08, 0.0, 0.0) if hc else None
                if hp is not None:
                    holes.append([[round(p.X), round(p.Y), round(p.Z)] for p in hp.ToPolyline()])
            fs.append([pts, [round(n.X, 3), round(n.Y, 3), round(n.Z, 3)], 1 if ok else 0] + ([holes] if holes else []))
        bb = g.GetBoundingBox(True)
        out.append(dict(layer=tail, id=str(o.Id), faces=fs,
                        bb=[round(v, 1) for v in (bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z)]))
    res = dict(version=VERSION, objs=out, grid=_grid(), secs=round(time.time() - t0, 1))
    path = path or os.path.join(OUT, 'zu_faces.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    return 'faces：%d 個、面 %d、点 %d、%.0f 秒' % (len(out), sum(len(o['faces']) for o in out),
                                               sum(len(x[0]) for o in out for x in o['faces']), res['secs'])


def zu_cols(zs=(300.0, 2000.0, 2800.0, 4000.0), path=None):
    """柱を高さ z で切った切り口（伏図の柱）"""
    res = dict(version=VERSION, cols={str(int(z)): _col_sections(z) for z in zs})
    path = path or os.path.join(OUT, 'zu_cols.json')
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, separators=(',', ':'))
    return 'cols：' + '・'.join('%s:%d' % (k, len(v)) for k, v in res['cols'].items())
