// present_kozo.jsx　版 2026-12-06 15:05
// 育ち舎架構プレゼン.ai の6枚目「構造　架構と耐力壁の分布」を、今の西館（kako.3dm）で描き直す（12-06）。
// 12-06：このあと present_kozo_fix1.jsx（題と方位を枠の下へ、東の面の札を下の列へ、変更の札を枠の右上へ）と present_kozo_fix2.jsx（枠を2 mm下げる）を流した。
// 素材：zu/data/present_kozo.json（zu/present_kozo.py が書く。本館は前と同じ、西館は Rhino から）。
// - 前の図の線と面（架構・耐力壁の4つの組）は、レイヤー「外した物」の組「6枚目の構造（前課題）」へ移す。
// - 同じ所・同じ並びに、新しい組を作る（位置は前の「架構」の組の左上から割り出す）。
// - 名前と注：「階段の箱」は耐力壁でなくなったので「東の面」に、「西の面（両面に合板）」は「西の面」に。凡例と注を今の案に。
// - 題「構造　架構と耐力壁の分布」が上の断面図Aの通りの記号にかかっていたので、下げる（ユーザー 12-06）。
// - 変更の枠と札（レイヤー「変更の枠と札」の組「6枚目の構造」）。
var PREV = app.activeDocument; var d = null;
for (var i = 0; i < app.documents.length; i++) if (/育ち舎架構/.test(app.documents[i].fullName.fsName)) { d = app.documents[i]; break; }
app.activeDocument = d;
var K = 72 / 25.4;
var ATE = "/Users/kida/Developer/atelier/";
var f = new File(ATE + "kadai/kako/zu/data/present_kozo.json"); f.encoding = "UTF-8"; f.open("r"); var J = eval("(" + f.read() + ")"); f.close();
var LOG = [];

var LS = d.layers.getByName("説明"); var lkS = LS.locked; LS.locked = false;
// 構造の図の組（子に「架構（柱・梁・桁・2階の床梁）」）
var G = null;
for (var i = 0; i < LS.groupItems.length; i++) {
    var g = LS.groupItems[i];
    try { g.groupItems.getByName("架構（柱・梁・桁・2階の床梁）"); G = g; break; } catch (e) {}
}
if (!G) throw "構造の図の組が見つからない";
var oldK = G.groupItems.getByName("架構（柱・梁・桁・2階の床梁）");
var ob = oldK.geometricBounds;
var AX = ob[0] - 19.99 * K, AY = ob[1] + 18.17 * K;      // 前の素材の架構の左上（mm）：19.99, 18.17
function P(p) { return [AX + p[0] * K, AY - p[1] * K]; }
function hex(h) { var c = new RGBColor(); c.red = parseInt(h.substr(1, 2), 16); c.green = parseInt(h.substr(3, 2), 16); c.blue = parseInt(h.substr(5, 2), 16); return c; }

// 前の組を外した物へ
var LX = d.layers.getByName("外した物"); var lkX = LX.locked, vsX = LX.visible; LX.locked = false; LX.visible = true;
var OLD = null; try { OLD = LX.groupItems.getByName("6枚目の構造（前課題）"); } catch (e) {}
if (!OLD) { OLD = LX.groupItems.add(); OLD.name = "6枚目の構造（前課題）"; }
var ORDER = ["wall.EW", "wall.DG", "wall.NS", "wall.PT", "kako"];
var OLDNAME = { "kako": "架構（柱・梁・桁・2階の床梁）", "wall.NS": "耐力壁：南北（桁の方向）", "wall.EW": "耐力壁：東西（梁間）",
    "wall.DG": "耐力壁：斜め（両方向）", "wall.PT": "南の妻の垂れ壁・袖壁（門型）" };
for (var oi = 0; oi < ORDER.length; oi++) {
    var key = ORDER[oi]; var og = null, same = [];
    for (var gi = 0; gi < G.groupItems.length; gi++) if (G.groupItems[gi].name == OLDNAME[key] || (key == "wall.PT" && G.groupItems[gi].name == "南の妻の門型")) same.push(G.groupItems[gi]);
    // 前に途中で止まった時の新しい組（前の組の手前に置いた物、note が無い）を消す
    for (var si = 0; si < same.length; si++) if (same[si].note == "kozo 12-06" || (same.length > 1 && si == 0)) { same[si].locked = false; same[si].remove(); same.splice(si, 1); si--; }
    if (same.length > 1) throw "同じ名前の組が残っている：" + OLDNAME[key];
    og = same.length ? same[0] : null;
    if (og) { og.locked = false; og.hidden = false; }
    if (og && og.note == "kozo 12-06") { LOG.push(key + " 済"); continue; }
    var ng = G.groupItems.add();
    if (og) ng.move(og, ElementPlacement.PLACEBEFORE);
    ng.name = (key == "wall.PT") ? "南の妻の門型" : OLDNAME[key]; ng.note = "kozo 12-06";
    var paths = J.groups[key].paths;
    for (var pi = 0; pi < paths.length; pi++) {
        var p = paths[pi]; var pts = [];
        for (var k = 0; k < p.pts.length; k++) pts.push(P(p.pts[k]));
        var it;
        if (p.closed && p.holes && p.holes.length) {
            it = ng.compoundPathItems.add();
            var a = it.pathItems.add(); a.setEntirePath(pts); a.closed = true;
            for (var h = 0; h < p.holes.length; h++) {
                var hp = []; for (var k = 0; k < p.holes[h].length; k++) hp.push(P(p.holes[h][k]));
                var b = it.pathItems.add(); b.setEntirePath(hp); b.closed = true;
            }
            var a0 = it.pathItems[0]; a0.filled = true; a0.fillColor = hex(p.fill); a0.stroked = false;
        } else {
            it = ng.pathItems.add(); it.setEntirePath(pts); it.closed = p.closed;
            if (p.fill) { it.filled = true; it.fillColor = hex(p.fill); } else it.filled = false;
            if (p.stroke) { it.stroked = true; it.strokeColor = hex(p.stroke); it.strokeWidth = p.lw; it.strokeCap = StrokeCap.ROUNDENDCAP; it.strokeJoin = StrokeJoin.ROUNDENDJOIN; } else it.stroked = false;
        }
        if (p.op < 0.999) it.opacity = p.op * 100;
    }
    if (og) og.move(OLD, ElementPlacement.PLACEATEND);
    LOG.push(key + " " + paths.length);
}

// 名前と注・凡例と注・題
var LAB = G.groupItems.getByName("構造");
function allText(g, out) {
    for (var i = 0; i < g.pageItems.length; i++) {
        var it = g.pageItems[i];
        if (it.typename == "TextFrame") out.push(it); else if (it.typename == "GroupItem") allText(it, out);
    }
    return out;
}
function allPaths(g, out) {
    for (var i = 0; i < g.pageItems.length; i++) {
        var it = g.pageItems[i];
        if (it.typename == "PathItem") out.push(it); else if (it.typename == "GroupItem") allPaths(it, out);
    }
    return out;
}
var TX = allText(LAB, []);
var tStair = null, tLast = null, tTitle = [];
for (var i = 0; i < TX.length; i++) {
    var t = TX[i], c = t.contents;
    if (c == "西の面（両面に合板）") { t.contents = "西の面（スパン12〜17）"; LOG.push("西の面"); }
    else if (c == "階段の箱") tStair = t;
    else if (c == "南の妻" ) { t.contents = "南の妻（門型）"; LOG.push("南の妻"); }
    else if (c == "南の妻の垂れ壁・袖壁（門型の一部）") { t.contents = "南の妻の門型（本館：垂れ壁・袖壁、西館：柱と上下の壁の枠）"; LOG.push("凡例"); }
    else if (c == "西館の外壁は窓を含めて構造用合板で通す。") { t.contents = "西館の南北は東と西の壁（スパン12〜17）、東西は架構と北の妻で受ける。"; LOG.push("注1"); }
    else if (c == "屋根は母屋の上の合板を水平構面に。") tLast = t;
    else if (c == "構造" || c == "架構と耐力壁の分布") tTitle.push(t);
}
if (tLast) {
    var tn = tLast.duplicate(tLast, ElementPlacement.PLACEAFTER);
    tn.contents = "西館の階段の箱は耐力壁にしない（逃げ道なので、地震の力を負わせない）。";
    tn.translate(0, -4 * K); LOG.push("注2");
}
// 「階段の箱」の札を「東の面」へ：前の印（点と線）を消し、東の壁の点から字へ線を引き直す
if (tStair) {
    var oldDot = P([89.224, 104.821]);
    var PS = allPaths(LAB, []); var nrm = 0;
    for (var i = PS.length - 1; i >= 0; i--) {
        var pp = PS[i].pathPoints; var hit = false;
        for (var k = 0; k < pp.length; k++) { var a = pp[k].anchor; if (Math.abs(a[0] - oldDot[0]) < 1.2 && Math.abs(a[1] - oldDot[1]) < 1.2) hit = true; }
        if (hit) { PS[i].remove(); nrm++; }
    }
    tStair.contents = "東の面（スパン12〜17）";
    var dot = P(J.pts.east); var tb = tStair.geometricBounds;
    var tgt = [(tb[0] + tb[2]) / 2, tb[1] + 0.6 * K];
    var par = tStair.parent;
    var ln = par.pathItems.add(); ln.setEntirePath([dot, tgt]); ln.filled = false; ln.stroked = true; ln.strokeWidth = 0.3; ln.strokeColor = hex("#222222");
    var dc = par.pathItems.ellipse(dot[1] + 0.21 * K, dot[0] - 0.21 * K, 0.42 * K, 0.42 * K); dc.stroked = false; dc.filled = true; dc.fillColor = hex("#222222");
    LOG.push("東の面（前の印 " + nrm + " を消した）");
}
// 題を下げる（上の断面図Aの通りの記号の下へ）
var DY = -24;
for (var i = 0; i < tTitle.length; i++) tTitle[i].translate(0, DY);
LOG.push("題 " + tTitle.length);
LS.locked = lkS; LX.locked = lkX; LX.visible = vsX;

// 変更の枠と札
var L = d.layers.getByName("変更の枠と札"); var lk = L.locked; L.locked = false;
try { L.groupItems.getByName("6枚目の構造").remove(); } catch (e) {}
var src = L.groupItems.getByName("3枚目");
var g = src.duplicate(L, ElementPlacement.PLACEATEND); g.name = "6枚目の構造";
var b = G.geometricBounds; var m = 3 * K;
var F = [b[0] - m, Math.min(b[1] + m, -2246), b[2] + m, b[3] - m];
var t = g.textFrames[0]; var rects = []; for (var i = 0; i < g.pathItems.length; i++) rects.push(g.pathItems[i]);
var frO = null, frI = null, tag = null; var xb = t.geometricBounds; var fr = [];
for (var i = 0; i < rects.length; i++) { var r = rects[i]; var q = r.geometricBounds; if (q[0] <= xb[0] + 1 && q[2] >= xb[2] - 1 && q[1] >= xb[1] - 1 && q[3] <= xb[3] + 1 && (q[2] - q[0]) < (xb[2] - xb[0]) + 60) tag = r; else fr.push(r); }
fr.sort(function (a, b) { return (b.geometricBounds[2] - b.geometricBounds[0]) - (a.geometricBounds[2] - a.geometricBounds[0]); }); frO = fr[0]; frI = fr[1];
var oB = frO.geometricBounds, tB = tag.geometricBounds, xB = t.geometricBounds;
var dxT = tB[0] - oB[0], dyT = tB[1] - oB[1], txo = xB[0] - tB[0], tyo = xB[1] - tB[1];
function setRect(r, x0, y0, x1, y1) { r.setEntirePath([[x0, y0], [x1, y0], [x1, y1], [x0, y1]]); r.closed = true; }
var gap = (frI.geometricBounds[0] - oB[0]);
setRect(frO, F[0], F[1], F[2], F[3]); setRect(frI, F[0] + gap, F[1] - gap, F[2] - gap, F[3] + gap);
t.contents = "変更点　西館：内側に柱の列を加え、梁のスパンを縮めた。\r耐力壁を今の案に（東の壁を加え、階段の箱を外した）。";
var pad = txo; var tw = t.geometricBounds[2] - t.geometricBounds[0], th = tB[1] - tB[3];
var tx0 = F[0] + dxT, ty0 = Math.min(F[1] + dyT, F[1] - 2 * K);
setRect(tag, tx0, ty0, tx0 + tw + 2 * pad, ty0 - th);
t.translate((tx0 + txo) - t.geometricBounds[0], (ty0 + tyo) - t.geometricBounds[1]);
L.locked = lk;
d.save();
var o = new ExportOptionsPNG24(); o.horizontalScale = 300; o.verticalScale = 300; o.artBoardClipping = true;
d.artboards.setActiveArtboardIndex(5); d.exportFile(new File(ATE + "kadai/kako/present/_mihon/p6_kz.png"), ExportType.PNG24, o);
try { app.activeDocument = PREV; } catch (e) {}
LOG.join(" / ") + " / AX " + Math.round(AX) + " AY " + Math.round(AY);
