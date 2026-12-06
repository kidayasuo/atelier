// present_elev.jsx — 版 2026-12-06 16:15
// 育ち舎架構プレゼン.ai の5枚目「道路の側の立面図」（西から）の西館を、西館のモデルの立面で描き替える（12-06）。
// zu/data/present_elev_road.json（present_elev.py が Rhino で書く。紙の mm）を読む。先に ZU_AI を決めておく。
// 前の西館の線（組の名前に「西館」「搬入の大戸」）は、消さずに「外した物」（隠してある）へ移す。
// 新しい西館はレイヤー「西館 立面（架構の課題）」に。西館の外形を白く塗り（奥の本館の線を隠す）、その上に線。
#target illustrator
var ZU_RESULT = (function () {
    var DATA = File(File($.fileName).parent.parent.fsName + '/data/present_elev_road.json');
    DATA.encoding = 'UTF-8'; DATA.open('r'); var J = eval('(' + DATA.read() + ')'); DATA.close();
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    var d = null;
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].fullName.fsName == ZU_AI.fsName) d = app.documents[i];
    var AB = d.artboards[4].artboardRect;
    var K = 72 / 25.4;
    function P(q) { return [AB[0] + q[0] * K, AB[1] - q[1] * K]; }
    function lay(nm) { try { return d.layers.getByName(nm); } catch (e) { var L = d.layers.add(); L.name = nm; return L; } }
    function gray(k) { var c = new GrayColor(); c.gray = k; return c; }
    function setPath(p, pts) {
        p.setEntirePath(pts.slice(0, Math.min(pts.length, 900)));
        for (var j = 900; j < pts.length; j++) { var a = p.pathPoints.add(); a.anchor = pts[j]; a.leftDirection = pts[j]; a.rightDirection = pts[j]; }
    }
    function find(c, re) { for (var i = 0; i < c.groupItems.length; i++) { var g = c.groupItems[i]; if (re.test(g.name)) return g; var r = find(g, re); if (r) return r; } return null; }
    var OUT = lay('外した物'); var ov = OUT.visible, ol = OUT.locked; OUT.visible = true; OUT.locked = false;
    var EXP = d.layers.getByName('説明'); var el = EXP.locked; EXP.locked = false;
    var road = find(EXP, /^r 道路の側の立面図$/);
    var GOUT; try { GOUT = OUT.groupItems.getByName('5枚目の西館（前課題）'); } catch (e) { GOUT = OUT.groupItems.add(); GOUT.name = '5枚目の西館（前課題）'; }
    var hit = [];
    function walk(g) {
        for (var i = g.groupItems.length - 1; i >= 0; i--) {
            var c = g.groupItems[i];
            if (c.parent !== g) continue;
            if (/西館|搬入の大戸/.test(c.name)) hit.push(c); else walk(c);
        }
    }
    walk(road);
    for (var i = 0; i < hit.length; i++) hit[i].move(GOUT, ElementPlacement.PLACEATEND);
    var L = lay('西館 立面（架構の課題）'); L.locked = false; L.visible = true;
    L.move(EXP, ElementPlacement.PLACEBEFORE);
    for (var i = L.groupItems.length - 1; i >= 0; i--) if (/^道路の側の立面/.test(L.groupItems[i].name)) L.groupItems[i].remove();
    var G = L.groupItems.add(); G.name = '道路の側の立面（西館、Rhino）';
    var gm = G.groupItems.add(); gm.name = '外形（白、奥の本館の線を隠す）';
    for (var i = 0; i < J.mask.length; i++) {
        var pts = []; for (var j = 0; j < J.mask[i].length; j++) pts.push(P(J.mask[i][j]));
        var p = gm.pathItems.add(); setPath(p, pts); p.closed = true; p.filled = true; p.fillColor = gray(0); p.stroked = false;
    }
    var gb = G.groupItems.add(); gb.name = '大和張りの裏の板（見え105、薄いグレー）';
    for (var i = 0; i < (J.backs || []).length; i++) {
        var pts = []; for (var j = 0; j < J.backs[i].length; j++) pts.push(P(J.backs[i][j]));
        var p = gb.pathItems.add(); setPath(p, pts); p.closed = true; p.filled = true; p.fillColor = gray(18); p.stroked = false;
    }
    var LW = { wall: 0.13, roof: 0.13, open: 0.13, beam: 0.09, board: 0.05 };
    var GR = { wall: 100, roof: 100, open: 100, beam: 100, board: 75 };
    var gl = {};
    var NAME = { board: '大和張りの板（135）', wall: '外壁', roof: '屋根', open: '窓・戸', beam: '梁の先・母屋' };
    var cnt = 0;
    for (var i = 0; i < J.items.length; i++) {
        var it = J.items[i];
        if (!gl[it.cls]) { gl[it.cls] = G.groupItems.add(); gl[it.cls].name = NAME[it.cls] || it.cls; }
        var pts = []; for (var j = 0; j < it.pts.length; j++) pts.push(P(it.pts[j]));
        var p = gl[it.cls].pathItems.add(); setPath(p, pts); p.closed = false; p.filled = false;
        p.stroked = true; p.strokeColor = gray(GR[it.cls]); p.strokeWidth = LW[it.cls] * K;
        cnt++;
    }
    gb.zOrder(ZOrderMethod.SENDTOBACK);
    gm.zOrder(ZOrderMethod.SENDTOBACK);
    OUT.visible = ov; OUT.locked = ol; EXP.locked = el;
    d.save();
    return '外した組 ' + hit.length + '・新しい線 ' + cnt + '・外形 ' + J.mask.length;
})();
ZU_RESULT;
