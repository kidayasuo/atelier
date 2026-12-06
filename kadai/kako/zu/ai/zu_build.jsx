// zu_build.jsx　版 2026-12-06 21:10
// A2「構造システム概要」（3枚）を、zu_sheets.py の書き出し（zu/out/S-0x_*.json）から Illustrator に組む（12-06、ユーザー：原本は構造を正しく持てる形に）。
// - 線・塗りは本物のパス、文字は本物の文字（題・特記・部材リストなどは一つずつの文字のかたまり）。
// - 概要の文は zu/gaiyou.md を段組のエリア内文字に流す（見出し・本文・箇条・引用を書式で分ける）。
// - 原本：iCloud の「大学/建築設計実習II 架構/構造システム概要.ai」。このスクリプトが作るレイヤー（OWN）だけを作り直し、
//   ほかのレイヤー（「イラスト」など、木田さんが貼る物）には触れない。
// - 最後に印刷用の PDF（構造システム概要.pdf）と見直し用の PNG を書き出す。
#target illustrator
var ATE = "/Users/kida/Developer/atelier/";
var OUT = ATE + "kadai/kako/zu/out/";
var DOCP = "~/Library/Mobile Documents/com~apple~CloudDocs/大学/建築設計実習II 架構/構造システム概要.ai";
var SHEETS = ["S-01_基礎伏図_2階床伏図", "S-02_屋根伏図_構造アクソメ", "S-03_構造断面図_概要"];
var K = 72 / 25.4, PW = 594, PH = 420, GAP = 30;
var OWN = ["文字", "寸法", "通り芯", "図", "枠と表題", "概要の文"];
var LOG = [];

function readJSON(p) { var f = new File(p); f.encoding = "UTF-8"; f.open("r"); var s = f.read(); f.close(); return eval("(" + s + ")"); }
function readText(p) { var f = new File(p); f.encoding = "UTF-8"; f.open("r"); var s = f.read(); f.close(); return s; }
function rgb(h) { var c = new RGBColor(); if (!h) h = "#000000"; c.red = parseInt(h.substr(1, 2), 16); c.green = parseInt(h.substr(3, 2), 16); c.blue = parseInt(h.substr(5, 2), 16); return c; }
function font(bold) { try { return app.textFonts.getByName(bold ? "HiraginoSans-W6" : "HiraginoSans-W3"); } catch (e) { return null; } }
var F3 = font(false), F6 = font(true);

// ---- ドキュメント
var d = null, f0 = new File(DOCP);
for (var i = 0; i < app.documents.length; i++) if (app.documents[i].fullName.fsName == f0.fsName) d = app.documents[i];
if (!d && f0.exists) d = app.open(f0);
if (!d) {
    d = app.documents.add(DocumentColorSpace.RGB, PW * K, PH * K);
    d.saveAs(f0);
}
app.activeDocument = d;
app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
// アートボード：A2 横を3枚、左から
for (var a = 0; a < 3; a++) {
    var r = [a * (PW + GAP) * K, 0, (a * (PW + GAP) + PW) * K, -PH * K];
    if (a < d.artboards.length) d.artboards[a].artboardRect = r; else d.artboards.add(r);
    d.artboards[a].name = SHEETS[a].substr(0, 4);
}
// 自分のレイヤーを作り直す（ほかは残す）
for (var li = d.layers.length - 1; li >= 0; li--) {
    var L_ = d.layers[li];
    for (var j = 0; j < OWN.length; j++) if (L_.name == OWN[j]) { L_.locked = false; L_.visible = true; L_.remove(); break; }
}
var LY = {};
for (var j = OWN.length - 1; j >= 0; j--) { var L_ = d.layers.add(); L_.name = OWN[j]; LY[OWN[j]] = L_; }
// 一番下に作ったので、「イラスト」が無ければ一番上に作る
var LI = null; try { LI = d.layers.getByName("イラスト"); } catch (e) { LI = d.layers.add(); LI.name = "イラスト"; }
LI.zOrder(ZOrderMethod.BRINGTOFRONT);
// 空いた「レイヤー 1」は消す
for (var li = d.layers.length - 1; li >= 0; li--) { var L_ = d.layers[li]; if (/^レイヤー|^Layer/.test(L_.name) && L_.pageItems.length == 0 && d.layers.length > 1) L_.remove(); }

function layerOf(it) {
    var g = it.gid || "";
    if (g == "表題欄") return "枠と表題";
    if (g == "寸法") return "寸法";
    if (g == "通り芯") return "通り芯";
    if (it.k == "text") return "文字";
    if (g == "題" || g == "支点") return "文字";
    return "図";
}
var GR = {};
function grp(sheet, ln) {
    var key = sheet + "/" + ln;
    if (!GR[key]) { var g = LY[ln].groupItems.add(); g.name = sheet; GR[key] = g; }
    return GR[key];
}

function P(ox, p) { return [ox + p[0] * K, -(PH - p[1]) * K]; }

function stylePath(pi, it) {
    if (it.fill) { pi.filled = true; pi.fillColor = rgb(it.fill); } else pi.filled = false;
    if (it.stroke && it.lw > 0) {
        pi.stroked = true; pi.strokeColor = rgb(it.stroke); pi.strokeWidth = it.lw;
        if (it.dash && it.dash.length) pi.strokeDashes = it.dash;
    } else pi.stroked = false;
}

function addText(g, ox, it) {
    var a = (it.rot || 0) * Math.PI / 180;
    var tgt0 = P(ox, [it.x, it.y]);
    var t = g.textFrames.pointText(tgt0);
    t.contents = it.s.replace(/\n/g, "\r");
    var ca = t.textRange.characterAttributes;
    var fnt = it.bold ? F6 : F3;
    if (fnt) ca.textFont = fnt;
    ca.size = it.size;
    if (it.color && it.color != "#000000") ca.fillColor = rgb(it.color);
    var nl = it.s.split("\n").length;
    if (nl > 1) { ca.autoLeading = false; ca.leading = it.size * (Number(it.ls) || 1.2) * 1.2; }
    var j = it.ha == "center" ? Justification.CENTER : (it.ha == "right" ? Justification.RIGHT : Justification.LEFT);
    t.textRange.paragraphAttributes.justification = j;
    // 縦の揃え（基準線のずらし、pt）
    var em = Number(it.size) || 8, dy = 0;
    if (it.va == "center" || it.va == "center_baseline") dy = -0.36 * em;
    else if (it.va == "top") dy = -0.86 * em;
    else if (it.va == "bottom") dy = 0.14 * em + (nl - 1) * (it.size * (Number(it.ls) || 1.2) * 1.2);
    if (it.va == "center" && nl > 1) dy += (nl - 1) * it.size * (Number(it.ls) || 1.2) * 1.2 / 2;
    // 基準線をずらす（回す前は縦だけ）
    if (isNaN(dy)) { LOG.push('dy? ' + it.s.substr(0, 10) + ' ' + it.va + ' ' + it.size); dy = 0; }
    t.translate(0, dy);
    if (it.rot) {
        // 字の基準点（tgt0 から dy 上下）を中心に回す：左下を中心に回したあと、基準点が動いた分を戻す
        var b = t.geometricBounds, pv = [b[0], b[3]], an = [tgt0[0], tgt0[1] + dy];
        t.rotate(it.rot, true, true, true, true, Transformation.BOTTOMLEFT);
        var c = Math.cos(a), s_ = Math.sin(a), vx = an[0] - pv[0], vy = an[1] - pv[1];
        var nx = pv[0] + c * vx - s_ * vy, ny = pv[1] + s_ * vx + c * vy;
        // 回したあとの基準点を、回した基準線のずれの位置へ
        var want = [tgt0[0] - Math.sin(a) * dy, tgt0[1] + Math.cos(a) * dy];
        t.translate(want[0] - nx, want[1] - ny);
    }
    if (it.bg) {
        var b = t.geometricBounds, pd = 0.3 * K;
        var r = g.pathItems.rectangle(b[1] + pd, b[0] - pd, b[2] - b[0] + 2 * pd, b[1] - b[3] + 2 * pd);
        r.stroked = false; r.filled = true; r.fillColor = rgb("#ffffff");
        r.move(t, ElementPlacement.PLACEAFTER);
    }
    return t;
}

// ---- 概要の文（gaiyou.md → 段組のエリア内文字）
function gaiyou(ox, it, sheet) {
    var md = readText(ATE + "kadai/kako/zu/gaiyou.md").split(/\r?\n/);
    var g = LY["概要の文"].groupItems.add(); g.name = sheet;
    var paras = [], kinds = [], QR = [];
    try { QR = readJSON(OUT + "qr.json").qr; } catch (e) { QR = []; }
    var CIRC = ["①", "②", "③", "④", "⑤"];
    var inBox = false, urls = [];
    function flushUrls() {
        if (!urls.length) return;
        var a = [];
        for (var u = 0; u < urls.length; u++) a.push(CIRC[u] + urls[u]);
        paras.push("QR（右の段の下）：" + a.join("　")); kinds.push("qu"); urls = [];
    }
    for (var i = 0; i < md.length; i++) {
        var line = md[i].replace(/\s+$/, "");
        if (/^\\?</.test(line)) continue;                       // 図の置き場所のメモ（「\<ここに…」）は流さない
        if (/^#{1,4} /.test(line)) { flushUrls(); inBox = false; }
        if (/^#### /.test(line)) { inBox = true; paras.push(line.substr(5)); kinds.push("qh"); continue; }
        if (/^# /.test(line)) { paras.push(line.substr(2)); kinds.push("h1"); continue; }
        if (/^## /.test(line)) { paras.push(line.substr(3)); kinds.push("h2"); continue; }
        if (/^### /.test(line)) { paras.push(line.substr(4)); kinds.push("h3"); continue; }
        var t = line.replace(/\\`/g, "").replace(/`/g, "").replace(/^\s+|\s+$/g, "");
        if (!t) continue;
        if (/^>/.test(t)) {
            t = t.replace(/^>\s*/, "");
            var mu = t.match(/^(.+?):\s*(https?:\S+)$/);
            if (mu) { urls.push(mu[1]); continue; }
            paras.push(t); kinds.push("q"); continue;
        }
        flushUrls();
        if (/^[-・] ?/.test(t)) { paras.push("・" + t.replace(/^[-・] ?/, "")); kinds.push("li"); continue; }
        paras.push(t); kinds.push("p");
    }
    flushUrls();
    var x0 = ox + it.x * K, y0 = -(PH - it.y) * K, w = it.w * K, gap = it.gap * K, n = it.cols;
    var cw = (w - gap * (n - 1)) / n, h = (it.y - it.ybot) * K;
    var frames = [], QRH = QR.length ? 30 * K : 0;
    for (var c = 0; c < n; c++) {
        var r = g.pathItems.rectangle(y0, x0 + c * (cw + gap), cw, h - (c == n - 1 ? QRH : 0));
        var tf = (c == 0) ? g.textFrames.areaText(r) : g.textFrames.areaText(r, TextOrientation.HORIZONTAL, frames[c - 1]);
        frames.push(tf);
    }
    frames[0].contents = paras.join("\r");
    var BS = 2.7 * K;          // 本文 2.7 mm
    var ps = frames[0].story.paragraphs;
    for (var i = 0; i < ps.length && i < kinds.length; i++) {
        var p = ps[i], k = kinds[i], ca = p.characterAttributes, pa = p.paragraphAttributes;
        ca.textFont = (k == "h1" || k == "h2" || k == "h3" || k == "qh") ? F6 : F3;
        ca.autoLeading = false;
        pa.justification = Justification.FULLJUSTIFYLASTLINELEFT;
        pa.spaceBefore = 0; pa.spaceAfter = 0; pa.leftIndent = 0; pa.firstLineIndent = 0;
        var sz = BS;
        if (k == "h1") { sz = 4.2 * K; pa.spaceAfter = 2.5 * K; pa.justification = Justification.LEFT; }
        else if (k == "h2") { sz = 3.2 * K; pa.spaceBefore = (i ? 3.0 : 0) * K; pa.spaceAfter = 1.2 * K; pa.justification = Justification.LEFT; }
        else if (k == "h3") { sz = 2.9 * K; pa.spaceBefore = 2.0 * K; pa.spaceAfter = 0.6 * K; pa.justification = Justification.LEFT; }
        else if (k == "li") { pa.leftIndent = BS; pa.firstLineIndent = -BS; pa.spaceAfter = 0.4 * K; }
        else if (k == "qh") { sz = BS * 0.92; pa.leftIndent = 4 * K; pa.spaceBefore = 1.6 * K; pa.spaceAfter = 0.4 * K; pa.justification = Justification.LEFT; }
        else if (k == "q") { sz = BS * 0.88; pa.leftIndent = 4 * K; pa.spaceAfter = 0.4 * K; ca.fillColor = rgb("#444444"); }
        else if (k == "qu") { sz = BS * 0.72; pa.leftIndent = 4 * K; ca.fillColor = rgb("#666666"); pa.justification = Justification.LEFT; }
        else { pa.spaceAfter = 0.4 * K; }
        if (/https?:/.test(paras[i])) pa.justification = Justification.LEFT;
        ca.size = sz; ca.leading = sz * (k.charAt(0) == "h" ? 1.3 : 1.6);
    }
    // QR：最後の段の下に並べる（番号は本文の「QR（右の段の下）：①…」と同じ）
    if (QR.length) {
        var qs = 18 * K, qg = 8 * K, qx = x0 + (n - 1) * (cw + gap), qy = y0 - h + 26 * K;
        var gq = g.groupItems.add(); gq.name = "QR";
        for (var u = 0; u < QR.length; u++) {
            var Q = QR[u], md_ = qs / Q.n, ox_ = qx + u * (qs + qg);
            var cp = gq.compoundPathItems.add();
            for (var rr = 0; rr < Q.n; rr++) {
                var c0 = -1;
                for (var cc = 0; cc <= Q.n; cc++) {
                    var on = cc < Q.n && Q.m[rr][cc];
                    if (on && c0 < 0) c0 = cc;
                    if (!on && c0 >= 0) {
                        var p = cp.pathItems.rectangle(qy - rr * md_, ox_ + c0 * md_, (cc - c0) * md_, md_);
                        c0 = -1;
                    }
                }
            }
            for (var pi_ = 0; pi_ < cp.pathItems.length; pi_++) { cp.pathItems[pi_].filled = true; cp.pathItems[pi_].stroked = false; cp.pathItems[pi_].fillColor = rgb("#000000"); }
            var lb = gq.textFrames.pointText([ox_, qy - qs - 3.2 * K]);
            lb.contents = CIRC[u] + Q.name;
            lb.textRange.characterAttributes.size = 2.2 * K; if (F3) lb.textRange.characterAttributes.textFont = F3;
        }
    }
    // あふれ：段に入りきった字数と全体の字数
    var shown = 0; for (var c = 0; c < frames.length; c++) shown += frames[c].characters.length;
    var total = frames[0].story.characters.length;
    LOG.push("概要 " + paras.length + "段落" + (shown < total ? "　あふれ " + (total - shown) + "字" : "　入りきった"));
}

// ---- 組む
for (var si = 0; si < SHEETS.length; si++) {
    var D = readJSON(OUT + SHEETS[si] + ".json");
    var ox = si * (PW + GAP) * K, nm = SHEETS[si].substr(0, 4);
    var cnt = 0, TT = [], TL = [];
    for (var ii = 0; ii < D.items.length; ii++) {
        var it = D.items[ii];
        if (it.k == "gaiyou") { gaiyou(ox, it, nm); continue; }
        var g = grp(nm, layerOf(it));
        if (it.k == "text") {
            var tf_ = addText(g, ox, it); cnt++;
            if (it.gid == "題") TT.push({ tf: tf_, it: it });
            continue;
        }
        if (it.k == "path") {
            var pts = []; for (var q = 0; q < it.pts.length; q++) pts.push(P(ox, it.pts[q]));
            var pi = g.pathItems.add(); pi.setEntirePath(pts); pi.closed = !!it.closed; stylePath(pi, it); cnt++;
            if (it.gid == "題") TL.push({ pi: pi, it: it });
            continue;
        }
        if (it.k == "poly") {
            if (it.rings.length == 1) {
                var pts = []; for (var q = 0; q < it.rings[0].length; q++) pts.push(P(ox, it.rings[0][q]));
                var pi = g.pathItems.add(); pi.setEntirePath(pts); pi.closed = true; stylePath(pi, it);
            } else {
                var cp = g.compoundPathItems.add();
                for (var rr = 0; rr < it.rings.length; rr++) {
                    var pts = []; for (var q = 0; q < it.rings[rr].length; q++) pts.push(P(ox, it.rings[rr][q]));
                    var pi = cp.pathItems.add(); pi.setEntirePath(pts); pi.closed = true;
                }
                stylePath(cp.pathItems[0], it);
            }
            cnt++;
        }
    }
    // 題の縮尺（1/100）は題の字の右へ 3 mm、下線は右端の 2 mm 先まで（Python の字幅の見積もりに頼らない）
    for (var q = 0; q < TT.length; q++) {
        var A = TT[q];
        if (!A.it.bold) continue;
        var right = A.tf.geometricBounds[2];
        for (var r2 = 0; r2 < TT.length; r2++) {
            var B = TT[r2];
            if (B.it.bold || Math.abs(B.it.y - A.it.y) > 0.01 || B.it.x <= A.it.x) continue;
            B.tf.translate(right + 3 * K - B.tf.geometricBounds[0], 0);
            right = B.tf.geometricBounds[2];
        }
        for (var r3 = 0; r3 < TL.length; r3++) {
            var Lq = TL[r3], p0 = Lq.it.pts[0];
            if (Math.abs(p0[0] - A.it.x) > 0.01 || Math.abs(p0[1] - (A.it.y - 1.2)) > 0.01) continue;
            var pp = Lq.pi.pathPoints, e = pp[pp.length - 1], x1 = right + 2 * K;
            e.anchor = [x1, e.anchor[1]]; e.leftDirection = [x1, e.anchor[1]]; e.rightDirection = [x1, e.anchor[1]];
        }
    }
    LOG.push(nm + " " + cnt);
}
d.save();
// 見直し用の PNG と印刷用の PDF
var o = new ExportOptionsPNG24(); o.horizontalScale = 150; o.verticalScale = 150; o.artBoardClipping = true; o.transparency = false;
for (var a = 0; a < 3; a++) { d.artboards.setActiveArtboardIndex(a); d.exportFile(new File(OUT + "A2_" + SHEETS[a].substr(0, 4) + ".png"), ExportType.PNG24, o); }
var po = new PDFSaveOptions(); po.compatibility = PDFCompatibility.ACROBAT7; po.preserveEditability = false;
d.saveAs(new File(f0.parent.fsName + "/構造システム概要.pdf"), po);
// saveAs で PDF が開いた状態になるので .ai を開き直す
var pdfDoc = app.activeDocument; pdfDoc.close(SaveOptions.DONOTSAVECHANGES);
app.open(f0);
LOG.join(" / ");
