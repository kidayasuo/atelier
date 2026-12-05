// present_plan.jsx — 育ち舎架構プレゼン.ai の3枚目（1階平面）・4枚目（2階平面）の西館を、架構の課題の形に描き替える（12-05）
// zu/data/present_plan1F.json・2F.json（present_plan.py が Rhino で書く。紙の mm）を読んで、
// 3枚目はレイヤー「西館（架構の課題）」、4枚目は「西館 2階（架構の課題）」に描く。4枚目は先に ZU_PAGE = 4 とする。
// 前の西館の外壁・柱・建具の線は、消さずに「外した物」レイヤー（隠してある）へ移す。
#target illustrator
var ZU_AI = (typeof ZU_AI !== 'undefined') ? ZU_AI : File.openDialog('育ち舎架構プレゼン.ai を選ぶ', '*.ai', false);
var ZU_PAGE = (typeof ZU_PAGE !== 'undefined') ? ZU_PAGE : 3;
var ZU_RESULT = (function () {
    var DATA = File(File($.fileName).parent.parent.fsName + '/data/present_plan' + (ZU_PAGE - 2) + 'F.json');
    DATA.encoding = 'UTF-8'; DATA.open('r'); var J = eval('(' + DATA.read() + ')'); DATA.close();
    app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;
    var d = null;
    for (var i = 0; i < app.documents.length; i++) if (app.documents[i].fullName.fsName == ZU_AI.fsName) d = app.documents[i];
    if (!d) { app.open(ZU_AI); d = app.activeDocument; }
    var AB = d.artboards[ZU_PAGE - 1].artboardRect;
    var K = 72 / 25.4;
    function P(q) { return [AB[0] + q[0] * K, AB[1] - q[1] * K]; }
    function lay(nm) { try { return d.layers.getByName(nm); } catch (e) { var L = d.layers.add(); L.name = nm; return L; } }
    function gray(k) { var c = new GrayColor(); c.gray = k; return c; }
    // setEntirePath は約1000点を超えると Illegal Argument になる（12-05、2階の壁は1252点）。残りは一点ずつ足す
    function setPath(p, pts) {
        p.setEntirePath(pts.slice(0, Math.min(pts.length, 900)));
        for (var j = 900; j < pts.length; j++) { var a = p.pathPoints.add(); a.anchor = pts[j]; a.leftDirection = pts[j]; a.rightDirection = pts[j]; }
    }

    // 1) 前の西館の線を「外した物」へ
    var OUT = lay('外した物'); var ov = OUT.visible, ol = OUT.locked; OUT.visible = true; OUT.locked = false;
    var FIG = d.layers.getByName('図'); var fl = FIG.locked; FIG.locked = false;
    var RE = (ZU_PAGE == 3) ? /西館.?外壁|西館.?柱|西館.?建具|西館.?外への窓|西館.?外の戸|搬入の大戸/
                            : /西館.?外壁|西館.?柱|西館.?建具|西館.?外への窓|西館.?外の戸|搬入の大戸|西館.?軒樋/;
    // その枚の平面図：「線（Rhino）」を持つ図の組のうち、真ん中がその枚の中にあるもの
    var plan = null;
    for (var i = 0; i < FIG.groupItems.length && !plan; i++) {
        var g = FIG.groupItems[i], b = g.geometricBounds, cx = (b[0] + b[2]) / 2, cy = (b[1] + b[3]) / 2;
        if (cx < AB[0] || cx > AB[2] || cy > AB[1] || cy < AB[3]) continue;
        try { g.groupItems.getByName('線（Rhino）'); plan = g; } catch (e) {}
    }
    var hit = [];
    function walk(g) {
        for (var i = g.groupItems.length - 1; i >= 0; i--) {
            var c = g.groupItems[i];
            if (c.parent !== g) continue;
            if (RE.test(c.name)) hit.push(c); else walk(c);
        }
    }
    walk(plan.groupItems.getByName('線（Rhino）'));
    var GOUT; try { GOUT = OUT.groupItems.getByName(ZU_PAGE + '枚目の西館（前課題）'); } catch (e) { GOUT = OUT.groupItems.add(); GOUT.name = ZU_PAGE + '枚目の西館（前課題）'; }
    for (var i = 0; i < hit.length; i++) hit[i].move(GOUT, ElementPlacement.PLACEATEND);

    // 2) 新しい西館
    var L = lay(ZU_PAGE == 3 ? '西館（架構の課題）' : '西館 2階（架構の課題）'); L.locked = false; L.visible = true;
    L.move(FIG, ElementPlacement.PLACEBEFORE);
    // 描き直すのは壁・柱・開口だけ（手で足した引出線・寸法などは残す）
    for (var i = L.groupItems.length - 1; i >= 0; i--) if (/^壁|^柱$|^開口/.test(L.groupItems[i].name)) L.groupItems[i].remove();
    var gW = L.groupItems.add(); gW.name = '壁（' + (ZU_PAGE == 3 ? 'FL+1500' : '2FL+1000') + 'で切る）';
    for (var i = 0; i < J.walls.length; i++) {
        var pts = []; for (var j = 0; j < J.walls[i].length; j++) pts.push(P(J.walls[i][j]));
        var p = gW.pathItems.add(); setPath(p, pts); p.closed = true;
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
