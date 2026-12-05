// present_plan.jsx — 育ち舎架構プレゼン.ai の3枚目（1階平面）の西館を、架構の課題の形に描き替える（12-05）
// zu/data/present_plan1F.json（present_plan.py が Rhino で書く。紙の mm）を読んで、新しいレイヤー「西館（架構の課題）」に描く。
// 前の西館の外壁・柱・建具の線は、消さずに「外した物」レイヤー（隠してある）へ移す。
#target illustrator
var ZU_AI = (typeof ZU_AI !== 'undefined') ? ZU_AI : File.openDialog('育ち舎架構プレゼン.ai を選ぶ', '*.ai', false);
var ZU_RESULT = (function () {
    var DATA = File(File($.fileName).parent.parent.fsName + '/data/present_plan1F.json');
    DATA.encoding = 'UTF-8'; DATA.open('r'); var J = eval('(' + DATA.read() + ')'); DATA.close();
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    var d = null;
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].fullName.fsName == ZU_AI.fsName) d = app.documents[i];
    if (!d) { app.open(ZU_AI); d = app.activeDocument; }
    var AB = d.artboards[2].artboardRect;              // 3枚目
    var K = 72 / 25.4;
    function P(q) { return [AB[0] + q[0] * K, AB[1] - q[1] * K]; }
    function lay(nm) { try { return d.layers.getByName(nm); } catch (e) { var L = d.layers.add(); L.name = nm; return L; } }
    function gray(k) { var c = new GrayColor(); c.gray = k; return c; }

    // 1) 前の西館の線を「外した物」へ
    var OUT = lay('外した物'); var ov = OUT.visible, ol = OUT.locked; OUT.visible = true; OUT.locked = false;
    var FIG = d.layers.getByName('図'); var fl = FIG.locked; FIG.locked = false;
    var RE = /西館.?外壁|西館.?柱|西館.?建具|西館.?外への窓|西館.?外の戸|搬入の大戸/;
    var plan = FIG.groupItems.getByName('平面図');
    var hit = [];
    function walk(g) {
        for (var i = g.groupItems.length - 1; i >= 0; i--) {
            var c = g.groupItems[i];
            if (c.parent !== g) continue;
            if (RE.test(c.name)) hit.push(c); else walk(c);
        }
    }
    walk(plan.groupItems.getByName('線（Rhino）'));
    var GOUT = OUT.groupItems.add(); GOUT.name = '3枚目の西館（前課題）';
    for (var i = 0; i < hit.length; i++) hit[i].move(GOUT, ElementPlacement.PLACEATEND);

    // 2) 新しい西館
    var L = lay('西館（架構の課題）'); L.locked = false; L.visible = true;
    L.move(FIG, ElementPlacement.PLACEBEFORE);
    while (L.pageItems.length) L.pageItems[0].remove();
    var gW = L.groupItems.add(); gW.name = '壁（FL+1500で切る）';
    for (var i = 0; i < J.walls.length; i++) {
        var pts = []; for (var j = 0; j < J.walls[i].length; j++) pts.push(P(J.walls[i][j]));
        var p = gW.pathItems.add(); p.setEntirePath(pts); p.closed = true;
        p.filled = true; p.fillColor = gray(55); p.stroked = true; p.strokeColor = gray(100); p.strokeWidth = 0.35 * K;
    }
    var gC = L.groupItems.add(); gC.name = '柱';
    for (var i = 0; i < J.cols.length; i++) {
        var pts = []; for (var j = 0; j < J.cols[i].length; j++) pts.push(P(J.cols[i][j]));
        var p = gC.pathItems.add(); p.setEntirePath(pts); p.closed = true;
        p.filled = true; p.fillColor = gray(100); p.stroked = false;
    }
    var gO = L.groupItems.add(); gO.name = '開口（窓・扉）';
    var LW = { glass: 0.13, frame: 0.09, door: 0.18, swing: 0.09 };
    for (var i = 0; i < J.opens.length; i++) {
        var o = J.opens[i];
        var p = gO.pathItems.add(); var q = []; for (var j = 0; j < o.pts.length; j++) q.push(P(o.pts[j])); p.setEntirePath(q);
        p.filled = false; p.stroked = true; p.strokeColor = gray(100); p.strokeWidth = LW[o.kind] * K;
        p.name = o.name.substr(0, 30);
    }
    OUT.visible = ov; OUT.locked = ol; FIG.locked = fl;
    d.save();
    return '外した線の組 ' + hit.length + '・壁 ' + J.walls.length + '・柱 ' + J.cols.length + '・開口の線 ' + J.opens.length;
})();
ZU_RESULT;
