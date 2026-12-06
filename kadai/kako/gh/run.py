# -*- coding: utf-8 -*-
#! python 3
VERSION = 'run 2026-12-06 13:30'     # 版（直すたびに、そのときの時刻に）
"""
部品を Grasshopper なしで走らせて焼き付ける（12-01、ユーザー：このプロジェクトでは Grasshopper を使わない）。

この gh/ の部品（kabe・yane・kakou・tenjo・naiheki・yanesou・kabeji・kiso・yuka）を、前の Grasshopper の
キャンバスと同じつなぎ方で順に走らせ、出力を bake.py の MAP のレイヤーに焼き付ける。
上流（屋根の面など）を直したら、下流も一緒に作り直す。焼き付けるレイヤーの物は先に消す。保存はしない。

Rhino の中で（Claude は RhinoのMCP接続の run_python で）：
    exec(open('<この gh/>/run.py', encoding='utf-8').read())
    print(bake_parts(['kakou', 'tenjo']))        # 焼き付ける部品の名前。上流は自動で走る
    r = build(['yane'])                          # 焼き付けずに出力だけ欲しいとき：r['yane']['roof'] など

部品の入力の値（前のキャンバスのスライダーとパネルの値）は下の INPUT。実験で変える値ではないので、ここで直す。
"""
import io
import os
import Rhino
import Rhino.Geometry as rg

HERE = '/Users/kida/Developer/atelier/kadai/kako/gh'
K = '\n'.join(str(k) for k in range(8, 19))      # 架構 k8〜k18
SITE_LAYER = '基準線::z=0::敷地の境'              # kabe の site（敷地の境の曲線）
INPUT = dict(
    kabe=dict(R=2000.0, RC=5000.0),             # 角の半径（壁の内の面）・西の曲がり（ユーザー 11-29）
    yane=dict(plan='A'),
    kakou=dict(eHead=140.0),                     # 東の頭のずらし（ユーザー 11-29）。屋根の内の桁は無し（部品の既定 iTo＝0、ユーザー 12-01）
)
# 部品ごとの上流（前のキャンバスのつなぎ方）
NEED = dict(kabe=[], yane=['kabe'], kakou=['kabe', 'yane'], tenjo=['kabe', 'yane'],
            naiheki=['yane', 'kakou'], yanesou=['kabe', 'yane'],
            kabeji=['kabe', 'yane', 'kakou', 'tenjo'], jikumi=['kabe', 'yane', 'kakou', 'tenjo'], tsuppari=['kabe', 'yane', 'kakou', 'tenjo'], kiso=['kabe'], yuka=['kabe', 'kiso'], yugu=['kabe', 'yane', 'kakou'], yamatobari=['kabe', 'yane', 'kakou', 'tenjo'])
# 内の耐力壁（naiheki、階段の箱）はやめた（ユーザー 12-01：階段室は耐力にしない、11-30のエスキス）。基礎と床はその壁の線を使わない


# 新しい部品の焼き付け先（bake.py の MAP に足すもの）
MAP_NEW = [('jikumi', 'dodai', '外壁::土台', '杉'), ('jikumi', 'dosa', '外壁::胴差', '杉'), ('jikumi', 'dosa2', '外壁::2本目の胴差', '杉'), ('jikumi', 'obi', '外壁::東の帯のまぐさ', '杉'), ('jikumi', 'noki', '外壁::東の軒桁', '杉'), ('jikumi', 'band', '外壁::低い窓の帯の横材', '杉'), ('jikumi', 'heads', '外壁::まぐさ', '杉'), ('jikumi', 'sills', '外壁::窓台', '杉'), ('jikumi', 'ukezai', '外壁::柱の面の受け材', '杉'), ('jikumi', 'studs', '外壁::間柱と縦材', '杉'), ('jikumi', 'tsuke', '外壁::付け柱', '杉'), ('yuka', 'uke', '基礎::大引受け', 'コンクリート'),
           ('yugu', 'catwalk', '遊具::キャットウォーク', '杉'), ('yugu', 'ring', '遊具::輪の通路と短い橋', '杉'), ('yugu', 'landing', '遊具::踊り場', '杉'),
           ('yugu', 'rails', '遊具::手すり', '杉'), ('yugu', 'bridge', '遊具::吊り橋', '鋼'), ('yugu', 'net', '遊具::摺鉢ネット', '鋼'), ('yugu', 'pit', '遊具::穴の縁', 'コンクリート'),
           ('yugu', 'ladder', '遊具::はしご', '杉'), ('yugu', 'slide', '遊具::すべり台', '鋼'), ('yugu', 'deck', '遊具::デッキと家具階段', '杉'), ('yugu', 'screen', '遊具::ついたて', '杉'), ('yugu', 'soft', '遊具::やわらかい床', '床の仕上げ'),
           ('yamatobari', 'ue', '外壁::大和張り::上板', '大和張り'), ('yamatobari', 'ura', '外壁::大和張り::裏の板', '大和張り'),
           ('tsuppari', 'dosa', '外壁::ツッパリ::胴差', '杉'), ('tsuppari', 'dosa2', '外壁::ツッパリ::2本目の胴差', '杉'), ('tsuppari', 'obi', '外壁::ツッパリ::東の帯のまぐさ', '杉'), ('tsuppari', 'band', '外壁::ツッパリ::低い帯の横材', '杉')]


def _flat(*vals):
    out = []
    for v in vals:
        if v is None:
            continue
        if isinstance(v, (list, tuple)):
            out += _flat(*v)
        else:
            out.append(v)
    return out


def _site():
    doc = Rhino.RhinoDoc.ActiveDoc
    li = doc.Layers.FindByFullPath(SITE_LAYER, -1)
    if li < 0:
        raise ValueError('レイヤー %s が無い' % SITE_LAYER)
    cs = [o.Geometry for o in doc.Objects.FindByLayer(doc.Layers[li]) or [] if isinstance(o.Geometry, rg.Curve)]
    if len(cs) != 1:
        raise ValueError('%s に曲線が %d 本（1本のはず）' % (SITE_LAYER, len(cs)))
    return cs[0]


def part(name, **inp):
    """部品 name.py を、inp を入力にして走らせ、走ったあとの名前の表（出力を含む）を返す"""
    g = {'__name__': '__part__', 'HERE': HERE}
    g.update(INPUT.get(name, {}))
    g.update(inp)
    src = io.open(os.path.join(HERE, name + '.py'), encoding='utf-8').read()
    exec(compile(src, name + '.py', 'exec'), g)
    return g


def _inputs(name, r):
    kb = r.get('kabe', {})
    if name == 'kabe':
        return dict(site=_site(), k=K)
    if name == 'yane':
        return dict(k=K, eave=kb['eaveA'], outline=kb['roofB'])
    if name == 'kakou':
        return dict(k=K, west=kb['inner'], roof=r['yane']['roof'], eave=kb['roofB'])
    if name == 'tenjo':
        return dict(roof=r['yane']['roof'], inner=kb['inner'], k=K)
    ka = r.get('kakou', {})
    obst = _flat(ka.get('plates'), ka.get('floors'), ka.get('girders'), ka.get('cols'))
    if name == 'naiheki':
        return dict(roof=r['yane']['roof'], obst=obst)
    if name == 'yanesou':
        return dict(roof=r['yane']['roof'], outer=kb['outer'], outline=kb['roofB'], k=K)
    if name in ('kabeji', 'jikumi', 'tsuppari', 'yamatobari'):
        te = r['tenjo']
        return dict(inner=kb['inner'], roof=r['yane']['roof'], obst=obst + _flat(te.get('ply'), te.get('edge')),
                    table=ka.get('table'), k=K)
    if name == 'yugu':
        return dict(inner=kb['inner'], cols=ka.get('cols'))
    if name == 'kiso':
        return dict(inner=kb['inner'], k=K, wl=None)
    if name == 'yuka':
        ki = r['kiso']
        return dict(inner=kb['inner'], lines=ki.get('lines'), pads=ki.get('pads'), wl=None)
    raise ValueError('部品の名前が分からない：%s' % name)


def build(names):
    """names とその上流を順に走らせる。返す：{部品の名前: 名前の表}。部品の log の1行目（版）と問題も見る"""
    order = []

    def add(n):
        for u in NEED[n]:
            add(u)
        if n not in order:
            order.append(n)
    for n in names:
        add(n)
    r = {}
    for n in order:
        g = part(n, **_inputs(n, r))
        r[n] = g
        lg = str(g.get('log', ''))
        if 'エラー' in lg or '見えない' in lg or 'できない' in lg:
            raise RuntimeError('%s が止まった：\n%s' % (n, lg))
    return r


def bake_parts(names, root='claude::モデル'):
    """names の部品の出力を、bake.py の MAP のレイヤーに焼き付ける（前の物は消す）。返す：log の行"""
    b = {'__name__': '__bake__'}
    exec(compile(io.open(os.path.join(HERE, 'bake.py'), encoding='utf-8').read(), 'bake.py', 'exec'), b)
    r = build(names)
    doc = Rhino.RhinoDoc.ActiveDoc
    log = [VERSION] + [str(r[n].get('log', '')).split('\n')[0] for n in r]
    for comp, out, lay, mat in b['MAP'] + MAP_NEW:
        if comp not in names:
            continue
        li = b['layer_index'](doc, root + '::' + lay)
        L = doc.Layers[li]
        L.RenderMaterialIndex = b['material_index'](doc, mat)
        L.Color = __import__('System').Drawing.Color.FromArgb(*b['MAT'][mat][0])
        doc.Layers.Modify(L, li, True)
        for o in doc.Objects.FindByLayer(L) or []:
            doc.Objects.Delete(o, True)
        at = Rhino.DocObjects.ObjectAttributes()
        at.LayerIndex = li
        n = bad = 0
        import System
        for v in _flat(r[comp].get(out)):
            v = getattr(v, 'Value', v)
            g_ = System.Guid.Empty
            if isinstance(v, rg.Brep):
                g_ = doc.Objects.AddBrep(v, at)
            elif isinstance(v, rg.Extrusion):
                g_ = doc.Objects.AddExtrusion(v, at)
            else:
                continue
            if g_ == System.Guid.Empty:
                bad += 1                       # 不正な立体は Rhino が受け取らない（数えていたのに置かれていなかった、12-01）
            else:
                n += 1
        log.append('%s：%d（%s）%s' % (lay, n, mat, '　置けなかった %d' % bad if bad else ''))
    doc.Views.Redraw()
    return log


def export_flat(path=None):
    """模型係の data/kakou_flat.json を、今の架構（kakou）から書き出す（12-01：Grasshopper をやめたので、ここから）。
    形式は前の書き出しと同じ：部品ごとにいちばん大きい平らな面の、面の上の (X 向きの座標, z) の輪（穴を含む）。
    plates・floors・cols・girders（外接の箱と体積）・rays（架構の線 k8〜k18）・version"""
    import json
    import System
    path = path or os.path.join(HERE, '..', 'mokei', 'data', 'kakou_flat.json')
    r = build(['kakou'])
    ka = r['kakou']

    def flat(b):
        b = getattr(b, 'Value', b)
        if isinstance(b, rg.Extrusion):
            b = b.ToBrep()
        best = None
        for f in b.Faces:
            ok, pl = f.TryGetPlane(0.01)
            if not ok:
                continue
            a = rg.AreaMassProperties.Compute(f).Area
            if best is None or a > best[0]:
                best = (a, f, pl)
        a, f, pl = best
        n = pl.ZAxis
        n.Unitize()
        X = rg.Vector3d(-n.Y, n.X, 0.0)        # 面の上の水平の向き
        X.Unitize()
        vm = rg.VolumeMassProperties.Compute(b)       # c は立体の重心（前の書き出しと同じ。面の重心では厚さの半分ずれる）
        c = vm.Centroid if vm else rg.AreaMassProperties.Compute(f).Centroid
        loops = []
        for lp in f.Loops:
            crv = lp.To3dCurve()
            pl_ = crv.ToPolyline(0.05, 0.02, 0.2, 200.0)
            pts = list(pl_.ToPolyline()) if pl_ else []
            loops.append(dict(outer=(lp.LoopType == rg.BrepLoopType.Outer),
                              p=[[round(q.X * X.X + q.Y * X.Y, 1), round(q.Z, 1)] for q in pts]))
        return dict(n=[round(n.X, 6), round(n.Y, 6), round(n.Z, 6)], d=0, t=0, X=[round(X.X, 6), round(X.Y, 6), 0.0],
                    c=[round(c.X), round(c.Y), round(c.Z)], loops=loops)
    out = dict(plates=[flat(b) for b in _flat(ka['plates'])], floors=[flat(b) for b in _flat(ka['floors'])],
               cols=[flat(b) for b in _flat(ka['cols'])])
    gs = []
    for b in _flat(ka['girders']):
        b = getattr(b, 'Value', b)
        bb = b.GetBoundingBox(True)
        v = rg.VolumeMassProperties.Compute(b)
        gs.append(dict(min=[round(bb.Min.X), round(bb.Min.Y), round(bb.Min.Z)],
                       max=[round(bb.Max.X), round(bb.Max.Y), round(bb.Max.Z)], vol=round(v.Volume / 1e6, 3) if v else 0))
    out['girders'] = gs
    out['rays'] = [[[round(c.PointAtStart.X, 6), round(c.PointAtStart.Y, 6)], [round(c.PointAtEnd.X, 6), round(c.PointAtEnd.Y, 6)]]
                   for c in _flat(ka['rays'])]
    out['version'] = str(ka.get('VERSION', ''))
    with io.open(path, 'w', encoding='utf-8') as f_:
        f_.write(json.dumps(out, ensure_ascii=False))
    return '%s：梁 %d・床梁 %d・柱 %d・桁 %d・架構の線 %d（%s）' % (
        os.path.basename(path), len(out['plates']), len(out['floors']), len(out['cols']), len(gs), len(out['rays']), out['version'])


def export_tsuppari(path=None, tsuma=False):
    """模型係の data/tsuppari_flat.json（12-02）：東と西の壁の、柱と柱のあいだのツッパリ（柱の外の面とツラの横材）。
    胴差・2本目の胴差・東の帯のまぐさ・東の軒桁・西の低い帯の横材・柱から柱の窓台とまぐさ（長さ1.8 m 以上）。南北の妻の材は除く。
    部品ごとに：name・k（真ん中の架構の位置）・z（下端・上端）・t（壁の厚さの向きの幅＝板の厚さ）・
    まっすぐな材は立面の外形 elev（弦の向きの座標, z。origin・X が弦の始まりと向き）と、両端の小口の平面の角度 ends
    （0＝直角。柱の面に合わせて斜めに切る所）。曲がった材は平面の輪 plan（x, y）
    tsuma=True：南北の妻の層の材だけを data/tsuppari_tsuma.json に（12-04、ユーザー：構造を伝える横材は南も北も作る）"""
    import json
    import math as _m
    path = path or os.path.join(HERE, '..', 'mokei', 'data', 'tsuppari_tsuma.json' if tsuma else 'tsuppari_flat.json')
    r = build(['jikumi'])
    J = r['jikumi']
    KB = J['_kabeji']()
    W = J['_col_plane'](KB, KB['Wall'](r['kabe']['inner']), [float(x) for x in range(8, 19)], 100.0)
    kof = KB['k_of']

    def sof(p):
        ok, t_ = W.c.ClosestPoint(rg.Point3d(p.X, p.Y, 0))
        return W.s_of(t_)

    def one(name, b):
        b = getattr(b, 'Value', b)
        bb = b.GetBoundingBox(True)
        c = bb.Center
        if (W.off(sof(c)) > -1.0) != bool(tsuma):
            return None                                   # 妻の層の材（tsuma のときは妻の層の材だけ）
        vs = [v.Location for v in b.Vertices]
        # 材の向き：両端（壁に沿った s の最小・最大）の点を結ぶ弦
        ss = [sof(q) for q in vs]
        if max(ss) - min(ss) > W.L / 2:
            ss = [x if x > W.L / 2 else x + W.L for x in ss]
        s0, s1 = min(ss), max(ss)
        pa, pb = W.at(s0 % W.L, 50.0), W.at(s1 % W.L, 50.0)
        X = rg.Vector3d(pb.X - pa.X, pb.Y - pa.Y, 0.0)
        X.Unitize()
        Y = rg.Vector3d(-X.Y, X.X, 0.0)
        o = rg.Point3d(pa.X, pa.Y, 0.0)
        loc = [((q - o) * X, (q - o) * Y, q.Z) for q in vs]
        ys = [l[1] for l in loc]
        d = dict(name=name, k=round(kof(c.X, c.Y), 2), z=[round(bb.Min.Z), round(bb.Max.Z)], t=100)
        # 曲がった材か：鉛直の大きな面に平らでない面がある（12-03：頂点だけで見ると、壁の線から作った円弧の材が
        # まっすぐに見え、西のまっすぐな材が曲がって見えていた）
        h0_ = bb.Max.Z - bb.Min.Z
        curved = False
        for g in b.Faces:
            ok, plg = g.TryGetPlane(0.5)
            if ok:
                continue
            u_, v_ = g.Domain(0).Mid, g.Domain(1).Mid
            nv = g.NormalAt(u_, v_)
            if abs(nv.Z) < 0.3 and rg.AreaMassProperties.Compute(g).Area > 0.3 * 100.0 * h0_:
                curved = True
                break
        if curved:
            # 平面の外形：高さの真ん中で切った輪を、0.2 mm の細かさで点に
            zm = (bb.Min.Z + bb.Max.Z) / 2.0
            ok, cs_, ps_ = rg.Intersect.Intersection.BrepPlane(b, rg.Plane(rg.Point3d(0, 0, zm), rg.Vector3d.ZAxis), 0.01)
            cs_ = list(rg.Curve.JoinCurves(cs_, 0.1)) if ok and cs_ else []
            if cs_:
                c_ = max(cs_, key=lambda x: x.GetLength())
                pl_ = c_.ToPolyline(0.2, 0.02, 0.0, 0.0)
                pts_ = list(pl_.ToPolyline()) if pl_ else []
            else:
                pts_ = []
            # 模型でまっすぐと見てよいか：弦に直角の幅が 130 より小さい（東の壁は半径約206 m、3 mで約4.5、模型で0.09 mm）
            if pts_:
                # 材の長さの向き：点の散らばりの主軸（対角の2点では、幅の分だけ傾いた）
                mx_ = sum(q.X for q in pts_) / len(pts_)
                my_ = sum(q.Y for q in pts_) / len(pts_)
                sxx = sum((q.X - mx_) ** 2 for q in pts_)
                syy = sum((q.Y - my_) ** 2 for q in pts_)
                sxy = sum((q.X - mx_) * (q.Y - my_) for q in pts_)
                an_ = 0.5 * _m.atan2(2.0 * sxy, sxx - syy)
                ny_ = rg.Vector3d(-_m.sin(an_), _m.cos(an_), 0.0)
                wy_ = [(q.X - mx_) * ny_.X + (q.Y - my_) * ny_.Y for q in pts_]
                if max(wy_) - min(wy_) < 130.0:
                    curved = False
        if curved and pts_:
            if True:
                d['plan'] = [[round(q.X, 1), round(q.Y, 1)] for q in pts_]
                d['curved'] = True
                d['length'] = round(s1 - s0)
                return d
        # 立面：(弦の向きの座標, z) の外形（凸包）
        pts = sorted(set((round(l[0], 1), round(l[2], 1)) for l in loc))

        def cross(o_, a_, b_):
            return (a_[0] - o_[0]) * (b_[1] - o_[1]) - (a_[1] - o_[1]) * (b_[0] - o_[0])
        lo_, hi_ = [], []
        for p_ in pts:
            while len(lo_) >= 2 and cross(lo_[-2], lo_[-1], p_) <= 0:
                lo_.pop()
            lo_.append(p_)
        for p_ in reversed(pts):
            while len(hi_) >= 2 and cross(hi_[-2], hi_[-1], p_) <= 0:
                hi_.pop()
            hi_.append(p_)
        hull = lo_[:-1] + hi_[:-1]
        # 小口の平面の角度：鉛直で、弦の向きを向いた平らな面（0＝直角）。柱の面の層の形で小口に段（60）が付く所は step
        h_ = bb.Max.Z - bb.Min.Z
        ends, step = [], 0
        for g in b.Faces:
            ok, plg = g.TryGetPlane(1.0)
            if not ok or abs(plg.ZAxis.Z) > 0.2:
                continue
            m = plg.ZAxis
            m.Unitize()
            ag = rg.AreaMassProperties.Compute(g).Area
            if abs(m * X) > 0.5 and ag > 0.3 * 100.0 * h_:
                ends.append(round(_m.degrees(_m.acos(min(1.0, abs(m * X)))), 1))
            elif abs(m * Y) > 0.9 and ag < 0.2 * 100.0 * h_ * 10:
                step += 1
        d.update(origin=[round(o.X, 1), round(o.Y, 1)], X=[round(X.X, 6), round(X.Y, 6)],
                 elev=[[p_[0], p_[1]] for p_ in hull], ends=sorted(ends), step=step,
                 length=round(max(l[0] for l in loc) - min(l[0] for l in loc)))
        return d
    items = []
    for key, nm in (('dosa', '胴差'), ('dosa2', '2本目の胴差'), ('obi', '東の帯のまぐさ'), ('noki', '東の軒桁'),
                    ('band', '西の低い帯の横材'), ('heads', 'まぐさ'), ('sills', '窓台')):
        for b in _flat(J.get(key)):
            bb = getattr(b, 'Value', b).GetBoundingBox(True)
            if key in ('heads', 'sills') and bb.Diagonal.Length < 1800.0:
                continue
            d = one(nm, b)
            if d is not None:
                items.append(d)
    items.sort(key=lambda d: (d['name'], d['k'], d['z'][0]))
    out = dict(version=str(J.get('VERSION', '')), scale_note='実物mm。模型は1/50（厚さ100→2 mm）', items=items)
    with io.open(path, 'w', encoding='utf-8') as f_:
        f_.write(json.dumps(out, ensure_ascii=False))
    cnt = {}
    for d in items:
        cnt[d['name']] = cnt.get(d['name'], 0) + 1
    return '%s：%s（%s）' % (os.path.basename(path), '・'.join('%s %d' % kv for kv in cnt.items()), out['version'])
