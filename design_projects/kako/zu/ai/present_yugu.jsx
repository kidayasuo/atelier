// present_yugu.jsx — 版 2026-12-06 13:20
// 育ち舎架構プレゼン.ai の3枚目（1階平面）・4枚目（2階平面）の遊具の線を、西館のモデルの遊具で描き替える（12-06）。
// zu/data/present_yugu1F.json・2F.json（present_yugu.py が Rhino で書く。紙の mm）を読む。先に ZU_PAGE（3か4）と ZU_AI を決めておく。
// 前の遊具の線（r_81 デッキ・家具階段・ついたて、r_82 キャットウォーク、r_83 摺鉢ネット・吊り橋、r_84 すべり台、
// r_80 の中の穴の縁とデッキの周りのやわらかい床、4枚目の「輪の通路の縁」）は、消さずに「外した物」（隠してある）へ移す。
// r_80 の切り株の周りのやわらかい床・r_85 切り株・r_86 ひだは残す（12-06：デッキの周りのやわらかい床は前のデッキの形をなぞり、新しいデッキと二重に見えた）。
#target illustrator
var ZU_PAGE = (typeof ZU_PAGE !== 'undefined') ? ZU_PAGE : 3;
var ZU_RESULT = (function () {
    var DATA = File(File($.fileName).parent.parent.fsName + '/data/present_yugu' + (ZU_PAGE - 2) + 'F.json');
    DATA.encoding = 'UTF-8'; DATA.open('r'); var J = eval('(' + DATA.read() + ')'); DATA.close();
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    var d = null;
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].fullName.fsName == ZU_AI.fsName) d = app.documents[i];
    var AB = d.artboards[ZU_PAGE - 1].artboardRect;
    var K = 72 / 25.4;
    function P(q) { return [AB[0] + q[0] * K, AB[1] - q[1] * K]; }
    function lay(nm) { try { return d.layers.getByName(nm); } catch (e) { var L = d.layers.add(); L.name = nm; return L; } }
    function gray(k) { var c = new GrayColor(); c.gray = k; return c; }
    function setPath(p, pts) {
        p.setEntirePath(pts.slice(0, Math.min(pts.length, 900)));
        for (var j = 900; j < pts.length; j++) { var a = p.pathPoints.add(); a.anchor = pts[j]; a.leftDirection = pts[j]; a.rightDirection = pts[j]; }
    }
    var OUT = lay('外した物'); var ov = OUT.visible, ol = OUT.locked; OUT.visible = true; OUT.locked = false;
    var FIG = d.layers.getByName('図'); var fl = FIG.locked; FIG.locked = false;
    var plan = null;
    for (var i = 0; i < FIG.groupItems.length && !plan; i++) {
        var g = FIG.groupItems[i], b = g.geometricBounds, cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2;
        if (cx < AB[0] || cx > AB[2] || cy > AB[1] || cy < AB[3]) continue;
        try { g.groupItems.getByName('線（Rhino）'); plan = g; } catch (e) {}
    }
    var GOUT; try { GOUT = OUT.groupItems.getByName(ZU_PAGE + '枚目の遊具（前課題）'); } catch (e) { GOUT = OUT.groupItems.add(); GOUT.name = ZU_PAGE + '枚目の遊具（前課題）'; }
    var RE = /遊戯室.(デッキ|キャットウォーク|摺鉢ネット|すべり台)/;
    var hit = [], r80 = [];
    function walk(g) {
        for (var i = g.groupItems.length - 1; i >= 0; i--) {
            var c = g.groupItems[i];
            if (c.parent !== g) continue;
            if (RE.test(c.name)) hit.push(c); else if (/遊戯室.穴の底/.test(c.name)) r80.push(c); else walk(c);
        }
    }
    walk(plan.groupItems.getByName('線（Rhino）'));
    var style0 = '';
    if (hit.length && hit[0].pathItems.length) { var q0 = hit[0].pathItems[0]; style0 = ' 前の線の幅 ' + Math.round(q0.strokeWidth / K * 100) / 100 + 'mm'; }
    for (var i = 0; i < hit.length; i++) hit[i].move(GOUT, ElementPlacement.PLACEATEND);
    // r_80 の中の穴の縁：新しい穴（φ3.2）の中心の近くの、さし渡し 25〜40 mm の丸い線
    var NC = null;
    for (var i = 0; i < J.items.length; i++) if (J.items[i].cls == (ZU_PAGE == 3 ? 'out' : 'thin') && J.items[i].pts.length > 60) {
        var xs = 0, ys = 0, n = J.items[i].pts.length, x0 = 1e9, x1 = -1e9;
        for (var j = 0; j < n; j++) { xs += J.items[i].pts[j][0]; ys += J.items[i].pts[j][1]; x0 = Math.min(x0, J.items[i].pts[j][0]); x1 = Math.max(x1, J.items[i].pts[j][0]); }
        if (x1 - x0 > 30 && x1 - x0 < 34) { NC = P([xs / n, ys / n]); break; }
    }
    var npit = 0;
    if (NC) for (var k = 0; k < r80.length; k++) for (var i = r80[k].pathItems.length - 1; i >= 0; i--) {
        var p = r80[k].pathItems[i], b = p.geometricBounds, w = (b[2] - b[0]) / K, h = (b[1] - b[3]) / K;
        var cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2;
        if (w > 25 && w < 40 && Math.abs(w - h) < 3 && Math.abs(cx - NC[0]) / K < 25 && Math.abs(cy - NC[1]) / K < 25) { p.move(GOUT, ElementPlacement.PLACEATEND); npit++; }
    }
    // r_80 のうち、切り株の周りのやわらかい床（中心から stump_r＋10 mm の内）でない物：デッキの周りのやわらかい床
    var SC = P(J.stump), nsoft = 0;
    for (var k = 0; k < r80.length; k++) for (var i = r80[k].pathItems.length - 1; i >= 0; i--) {
        var p = r80[k].pathItems[i], b = p.geometricBounds;
        var far = Math.max(Math.abs(b[0] - SC[0]), Math.abs(b[2] - SC[0]), Math.abs(b[1] - SC[1]), Math.abs(b[3] - SC[1])) / K;
        if (far > J.stump_r + 10) { p.move(GOUT, ElementPlacement.PLACEATEND); nsoft++; }
    }
    var L = lay(ZU_PAGE == 3 ? '西館（架構の課題）' : '西館 2階（架構の課題）'); L.locked = false; L.visible = true;
    var nring = 0;
    for (var i = L.groupItems.length - 1; i >= 0; i--) {
        var nm = L.groupItems[i].name;
        if (/^遊具/.test(nm)) L.groupItems[i].remove();
        else if (/輪の通路の縁/.test(nm)) { L.groupItems[i].move(GOUT, ElementPlacement.PLACEATEND); nring++; }
    }
    for (var i = L.layers.length - 1; i >= 0; i--) if (/輪の通路の縁/.test(L.layers[i].name)) {
        var SL = L.layers[i]; SL.locked = false; SL.visible = true;
        for (var j = SL.pageItems.length - 1; j >= 0; j--) { SL.pageItems[j].move(GOUT, ElementPlacement.PLACEATEND); nring++; }
        SL.remove();
    }
    var gY = L.groupItems.add(); gY.name = '遊具（Rhino の遊具、' + (ZU_PAGE == 3 ? 'FL+1500 で切る' : '2FL+1000 で切る') + '）';
    var LW = { out: 0.13, rail: 0.07, thin: 0.07, up: 0.1, cut: 0.25 };
    var cnt = 0;
    for (var i = 0; i < J.items.length; i++) {
        var it = J.items[i], pts = [];
        for (var j = 0; j < it.pts.length; j++) pts.push(P(it.pts[j]));
        var p = gY.pathItems.add(); setPath(p, pts); p.closed = !!it.closed || it.cls == 'fill' || it.cls == 'white';
        if (it.cls == 'white') { p.closed = true; p.filled = true; p.fillColor = gray(0); p.stroked = false; }
        else if (it.cls == 'fill') { p.filled = true; p.fillColor = gray(100); p.stroked = false; }
        else {
            p.filled = false; p.stroked = true; p.strokeColor = gray(100); p.strokeWidth = LW[it.cls] * K;
            if (it.cls == 'up') { p.strokeDashes = [1.0 * K, 0.6 * K]; }
        }
        cnt++;
    }
    OUT.visible = ov; OUT.locked = ol; FIG.locked = fl;
    d.save();
    return '外した組 ' + hit.length + '・穴の縁 ' + npit + '・デッキの周りのやわらかい床 ' + nsoft + '・輪の通路の縁 ' + nring + '・新しい線 ' + cnt + style0;
})();
ZU_RESULT;
