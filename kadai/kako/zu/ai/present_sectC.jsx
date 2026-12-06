// present_sectC.jsx — 版 2026-12-06 15:10
// 育ち舎架構プレゼン.ai の6枚目「断面図C」の西館を、西館のモデルの断面で描き替える（12-06）。
// zu/data/present_sectC.json（present_sectC.py が Rhino で書く。紙の mm）を読む。先に ZU_AI を決めておく。
// 切る位置は西館だけスパン15の真ん中（15+1.5）へ移し、本館は前のまま（切断線が折れる、ユーザー 12-06）。
// 前の西館・遊戯室の線（組の名前に「西館」「遊戯室」、ただし本館とのすき間の倉庫を除く）は「外した物」（隠してある）へ。
// 新しい西館はレイヤー「西館 断面C（架構の課題）」に。切り口の塗り・外壁の切り口・線。
#target illustrator
var ZU_RESULT = (function () {
    var DATA = File(File($.fileName).parent.parent.fsName + '/data/present_sectC.json');
    DATA.encoding = 'UTF-8'; DATA.open('r'); var J = eval('(' + DATA.read() + ')'); DATA.close();
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    var d = null;
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].fullName.fsName == ZU_AI.fsName) d = app.documents[i];
    var AB = d.artboards[5].artboardRect;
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
    var SRC = d.layers.getByName('素材置き場'); var sl = SRC.locked; SRC.locked = false;
    var sec = find(SRC, /^r 断面C$/);
    var GOUT; try { GOUT = OUT.groupItems.getByName('6枚目の断面Cの西館（前課題）'); } catch (e) { GOUT = OUT.groupItems.add(); GOUT.name = '6枚目の断面Cの西館（前課題）'; }
    var hit = [];
    function walk(g) {
        for (var i = g.groupItems.length - 1; i >= 0; i--) {
            var c = g.groupItems[i];
            if (c.parent !== g) continue;
            if (/西館|遊戯室/.test(c.name) && !/すき間/.test(c.name)) hit.push(c); else walk(c);
        }
    }
    walk(sec);
    for (var i = 0; i < hit.length; i++) hit[i].move(GOUT, ElementPlacement.PLACEATEND);
    var L = lay('西館 断面C（架構の課題）'); L.locked = false; L.visible = true;
    L.move(SRC, ElementPlacement.PLACEBEFORE);
    for (var i = L.groupItems.length - 1; i >= 0; i--) L.groupItems[i].remove();
    var G = L.groupItems.add(); G.name = '断面C（西館、Rhino、スパン15+1.5）';
    var gf = G.groupItems.add(); gf.name = '切り口の塗り';
    for (var i = 0; i < J.fills.length; i++) {
        var pts = []; for (var j = 0; j < J.fills[i].pts.length; j++) pts.push(P(J.fills[i].pts[j]));
        var p = gf.pathItems.add(); setPath(p, pts); p.closed = true; p.filled = true; p.fillColor = gray(85); p.stroked = false;
    }
    var gw = G.groupItems.add(); gw.name = '外壁の切り口';
    for (var i = 0; i < J.wallcut.length; i++) {
        var pts = []; for (var j = 0; j < J.wallcut[i].length; j++) pts.push(P(J.wallcut[i][j]));
        var p = gw.pathItems.add(); setPath(p, pts); p.closed = true; p.filled = true; p.fillColor = gray(55); p.stroked = true; p.strokeColor = gray(100); p.strokeWidth = 0.25 * K;
    }
    var gc = G.groupItems.add(); gc.name = '切り口の線';
    var go = G.groupItems.add(); go.name = '見えがかり';
    var cnt = 0;
    for (var i = 0; i < J.items.length; i++) {
        var it = J.items[i];
        var pts = []; for (var j = 0; j < it.pts.length; j++) pts.push(P(it.pts[j]));
        var p = (it.cls == 'cutline' ? gc : go).pathItems.add(); setPath(p, pts); p.closed = false; p.filled = false;
        p.stroked = true; p.strokeColor = gray(100); p.strokeWidth = (it.cls == 'cutline' ? 0.2 : 0.07) * K;
        cnt++;
    }
    gf.zOrder(ZOrderMethod.SENDTOBACK);
    OUT.visible = ov; OUT.locked = ol; SRC.locked = sl;
    d.save();
    return '外した組 ' + hit.length + '・線 ' + cnt + '・塗り ' + J.fills.length + '・壁 ' + J.wallcut.length;
})();
ZU_RESULT;
