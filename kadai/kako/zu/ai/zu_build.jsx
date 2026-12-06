// zu_build.jsx　版 2026-12-07 00:00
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
var SHEETS = ["S-01_構造システムの概要", "S-02_基礎伏図_2階床伏図", "S-03_屋根伏図_構造断面図"];   // 12-06：説明を1枚目に（ユーザー）
var K = 72 / 25.4, PW = 594, PH = 420, GAP = 30;
var OWN = ["文字", "寸法", "通り芯", "図", "枠と表題", "概要の文", "図の場所（印刷しない）"];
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
try { LY["図の場所（印刷しない）"].printable = false; } catch (e) {}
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

// ---- 概要の文（gaiyou.md → 段に順に流す）
// 文を「図の場所のメモ（\<ここに…）」と「（2）の見出し」で三つに分け、あいだに図の枠（印刷しない）と QR を置く（12-06、ユーザー）。
// 段は左から順：文の塊は段の残りに流し、あふれたら次の段の頭へつなぐ。最後の枠は入りきる高さまで縮める。
function gaiyou(ox, it, sheet) {
    var md = readText(ATE + "kadai/kako/zu/gaiyou.md").split(/\r?\n/);
    var g = LY["概要の文"].groupItems.add(); g.name = sheet;
    var QR = [];
    try { QR = readJSON(OUT + "qr.json").qr; } catch (e) { QR = []; }
    var CIRC = ["①", "②", "③", "④", "⑤"];
    var blocks = [], cur = { t: "text", paras: [], kinds: [] }, urls = [];
    function push(p, k) { cur.paras.push(p); cur.kinds.push(k); }
    function flushUrls() {
        if (!urls.length) return;
        var a = []; for (var u = 0; u < urls.length; u++) a.push(CIRC[u] + urls[u]);
        push("下のQR：" + a.join("　"), "qu"); urls = [];
    }
    function cut(box) { flushUrls(); if (cur.paras.length) blocks.push(cur); if (box) blocks.push(box); cur = { t: "text", paras: [], kinds: [] }; }
    for (var i = 0; i < md.length; i++) {
        var line = md[i].replace(/\s+$/, "");
        if (/^\\?</.test(line)) {
            var mf = line.match(/図(?:[（(]([^）)]+)[）)])?[:：]\s*([^＞>]+)/), body = mf ? mf[2] : "", cap = "";
            if (body.indexOf("｜") >= 0) { cap = body.split("｜")[1].replace(/^\s+|\s+$/g, ""); body = body.split("｜")[0]; }
            var fl = body.replace(/^\s+|\s+$/g, "") ? body.replace(/^\s+|\s+$/g, "").split(/[\s、,]+/) : [];
            cut({ t: "img", files: fl, where: mf ? (mf[1] || "") : "", cap: cap }); continue;
        }
        if (/^#{1,3} /.test(line) && cur.box) cut({ t: "qr" });           // QR は引用の囲みのすぐ後（12-06、ユーザー）
        if (/^#{1,4} /.test(line)) flushUrls();
        if (/^# /.test(line)) continue;                                     // 大見出しはシートの題で描く
        if (/^#### /.test(line)) { cut(null); cur.box = true; push(line.substr(5), "qh"); continue; }
        if (/^## /.test(line)) { push(line.substr(3), "h2"); continue; }
        if (/^### /.test(line)) { push(line.substr(4), "h3"); continue; }
        var t = line.replace(/\\`/g, "").replace(/`/g, "").replace(/^\s+|\s+$/g, "");
        if (!t) continue;
        if (/^>/.test(t)) {
            t = t.replace(/^>\s*/, "");
            var mu = t.match(/^(.+?):\s*(https?:\S+)$/);
            if (mu) { urls.push(mu[1]); continue; }
            push(t, "q"); continue;
        }
        flushUrls();
        if (/^[-・] ?/.test(t)) { push("・" + t.replace(/^[-・] ?/, ""), "li"); continue; }
        push(t, "p");
    }
    flushUrls(); if (cur.paras.length) blocks.push(cur);
    for (var b0 = 0; b0 < blocks.length; b0++) if (blocks[b0].t == "text") { blocks[b0].first = true; break; }

    var C = it.cols, st = { ci: 0, y: C[0][1] }, GAPB = 3.0;
    function X(ci) { return ox + C[ci][0] * K; }
    function Y(mm) { return -(PH - mm) * K; }
    function vis(tf) { try { tf.textRange.characterAttributes; } catch (e) {} var n = 0, L = tf.lines; for (var i = 0; i < L.length; i++) n += L[i].contents.replace(/[\r\n]/g, "").length; return n; }
    function over(t0) { return vis(t0) < t0.story.textRange.contents.replace(/[\r\n]/g, "").length; }
    function frame(ci, topmm, hmm, prev) {
        var r = g.pathItems.rectangle(Y(topmm), X(ci), C[ci][2] * K, hmm * K);
        return prev ? g.textFrames.areaText(r, TextOrientation.HORIZONTAL, prev) : g.textFrames.areaText(r);
    }
    function setH(tf, topmm, hmm) { var tp = tf.textPath; tp.height = hmm * K; tp.top = Y(topmm); }
    var BS = 2.85 * K;       // 本文 2.85 mm（約8.1 pt。12-06：7.7 pt はきつい、文は2段に収めたい）
    function style(story, kinds, keep) {          // keep：最初の段落の前の空きも残す（一続きの文と同じ組みにする）
        var ps = story.paragraphs;
        for (var i = 0; i < ps.length && i < kinds.length; i++) {
            var p = ps[i], k = kinds[i], ca = p.characterAttributes, pa = p.paragraphAttributes;
            ca.textFont = (k == "h2" || k == "h3" || k == "qh") ? F6 : F3;
            ca.autoLeading = false;
            pa.justification = Justification.FULLJUSTIFYLASTLINELEFT;
            pa.spaceBefore = 0; pa.spaceAfter = 0; pa.leftIndent = 0; pa.firstLineIndent = 0;
            var sz = BS;
            if (k == "h2") { sz = 3.7 * K; pa.spaceBefore = ((i || keep) ? 6.0 : 0) * K; pa.spaceAfter = 2.2 * K; pa.justification = Justification.LEFT; }   // （1）（2）：大きく、前後を空ける（12-06、ユーザー）
            else if (k == "h3") { sz = 2.9 * K; pa.spaceBefore = ((i || keep) ? 2.0 : 0) * K; pa.spaceAfter = 0.6 * K; pa.justification = Justification.LEFT; }
            else if (k == "li") { pa.leftIndent = BS; pa.firstLineIndent = -BS; pa.spaceAfter = 0.4 * K; }
            else if (k == "qh") { pa.spaceAfter = 0.6 * K; pa.justification = Justification.LEFT; }
            else if (k == "q") { pa.spaceAfter = 0.6 * K; }
            else if (k == "qu") { sz = BS * 0.85; pa.justification = Justification.LEFT; }
            else { pa.spaceAfter = 0.4 * K; }
            if (/https?:/.test(p.contents)) pa.justification = Justification.LEFT;
            ca.size = sz; ca.leading = sz * (k.charAt(0) == "h" ? 1.3 : 1.6);
        }
    }
    function nextCol() { st.ci++; if (st.ci < C.length) st.y = C[st.ci][1]; }
    // 文の塊を段に流す。枠はつながず、段をまたぐときは段落の切れ目で分ける（つないだ枠の lines は当てにならない、12-06）
    var MAINF = [], MP = [], MK = [], WR = [];      // 本文の仮の枠・本文の段落・回り込ませる物（12-06、ユーザー：本文は一続きに）
    function placeText(b) {
        if (!b.box) { MP = MP.concat(b.paras); MK = MK.concat(b.kinds); }
        var PADX = b.box ? 3.0 : 0, PADY = b.box ? 2.5 : 0, idx = 0, n = b.paras.length, guard = 0;
        while (idx < n && guard++ < 20) {
            if (st.ci >= C.length) { LOG.push("段が足りない"); return; }
            if (st.y - C[st.ci][3] < 20) { nextCol(); continue; }
            var c = C[st.ci], top = st.y - PADY, h = top - c[3];
            var r = g.pathItems.rectangle(Y(top), X(st.ci) + PADX * K, (c[2] - 2 * PADX) * K, h * K);
            var tf = g.textFrames.areaText(r);
            if (!b.box) MAINF.push(tf);
            function fill(m) { tf.contents = b.paras.slice(idx, m).join("\r"); style(tf.story, b.kinds.slice(idx, m), !b.box && !(b.first && idx == 0)); app.redraw(); }
            fill(n);
            var m = n, full = !over(tf);
            if (!full) {
                var lo = idx, hi = n;                       // 入りきる段落の数を二分で探す
                while (hi - lo > 1) { var md2 = Math.floor((lo + hi) / 2); fill(md2); if (over(tf)) hi = md2; else lo = md2; }
                m = lo;
                if (m == idx) { tf.remove(); nextCol(); continue; }
                fill(m);
            }
            var used = h;
            if (full) {
                var nFull = vis(tf), lo2 = 1, hi2 = h;
                for (var q = 0; q < 14; q++) { var mid = (lo2 + hi2) / 2; setH(tf, top, mid); if (vis(tf) < nFull) lo2 = mid; else hi2 = mid; }
                used = hi2 + 0.6; setH(tf, top, used);
            }
            if (b.box) {
                var bt = top + PADY, bb = full ? top - used - PADY : c[3];
                var bg = g.pathItems.rectangle(Y(bt), X(st.ci), c[2] * K, (bt - bb) * K);
                bg.stroked = false; bg.filled = true; bg.fillColor = rgb("#f0f0f0"); bg.move(tf, ElementPlacement.PLACEAFTER);
                var l1 = g.pathItems.add(); l1.setEntirePath([[X(st.ci), Y(bt)], [X(st.ci) + c[2] * K, Y(bt)]]);
                var l2 = g.pathItems.add(); l2.setEntirePath([[X(st.ci), Y(bb)], [X(st.ci) + c[2] * K, Y(bb)]]);
                l1.filled = l2.filled = false; l1.stroked = l2.stroked = true; l1.strokeWidth = l2.strokeWidth = 0.6; l1.strokeColor = l2.strokeColor = rgb("#000000");
                var gb = g.groupItems.add(); gb.name = "引用の囲み";
                l2.move(gb, ElementPlacement.PLACEATEND); l1.move(gb, ElementPlacement.PLACEATEND); tf.move(gb, ElementPlacement.PLACEATEND); bg.move(gb, ElementPlacement.PLACEATEND);
                WR.push({ top: Y(bt), bot: Y(bb), x: X(st.ci) });
            }
            idx = m;
            if (full) st.y = top - used - PADY - GAPB; else nextCol();
        }
    }
    function placeBox(hmm) {
        if (st.y - hmm < C[st.ci][3]) nextCol();
        if (st.ci >= C.length) { LOG.push("枠が入らない"); return null; }
        var r = { x: X(st.ci), top: Y(st.y), w: C[st.ci][2] * K, h: hmm * K };
        st.y -= hmm + GAPB;
        return r;
    }
    for (var bi = 0; bi < blocks.length; bi++) {
        var B = blocks[bi];
        if (st.ci >= C.length) { LOG.push("段が足りない"); break; }
        if (B.t == "text") { placeText(B); continue; }
        if (B.t == "img") {
            var fls = B.files || [], gw = 4 * K, items_ = [], wants = [];
            for (var fi = 0; fi < fls.length; fi++) {
                var nm_ = fls[fi].split("@"), ff = new File(ATE + "kadai/kako/zu/img/" + nm_[0]);
                if (!ff.exists) { LOG.push("画像が無い：" + fls[fi]); continue; }
                var pi_ = g.placedItems.add(); pi_.file = ff; pi_.name = nm_[0]; items_.push(pi_); wants.push(nm_.length > 1 ? parseFloat(nm_[1]) * K : 0);
            }
            var fixed = false; for (var q3 = 0; q3 < wants.length; q3++) if (wants[q3]) fixed = true;
            if (fixed) {                                   // 幅の指定どおりに縮め、下端をそろえて真ん中に並べる（12-06、ユーザー：高さを合わせない）
                var Hm = 0, tw = 0;
                for (var q3 = 0; q3 < items_.length; q3++) { var P_ = items_[q3], w_ = wants[q3] || P_.width, sc_ = w_ / P_.width * 100; P_.resize(sc_, sc_); Hm = Math.max(Hm, P_.height); tw += P_.width; }
                var capH = B.cap ? 6 * K : 0, r;
                if (B.where == "右上" && it.axon) r = { x: ox + it.axon[1] * K - tw - gw * (items_.length - 1), top: Y(C[0][1]), w: tw + gw * (items_.length - 1), h: Hm + capH };
                else { r = placeBox((Hm + capH) / K); if (!r) continue; }
                var x_ = r.x + (r.w - tw - gw * (items_.length - 1)) / 2;
                for (var q3 = 0; q3 < items_.length; q3++) { var P_ = items_[q3]; P_.position = [x_, r.top - (Hm - P_.height)]; x_ += P_.width + gw; }
                if (B.cap) {
                    var cp_ = g.textFrames.pointText([r.x, r.top - Hm - 4 * K]); cp_.contents = B.cap; cp_.name = "図の見出し";
                    cp_.textRange.characterAttributes.size = 2.5 * K; if (F3) cp_.textRange.characterAttributes.textFont = F3;
                }
                if (B.where != "右上") WR.push({ top: r.top, bot: r.top - r.h, x: r.x });
                continue;
            }
            var cw_ = C[Math.min(st.ci, C.length - 1)][2] * K, hmax = it.img * K, Hh = hmax;
            if (items_.length) {
                var sumAR = 0; for (var q3 = 0; q3 < items_.length; q3++) sumAR += items_[q3].width / items_[q3].height;
                Hh = Math.min(hmax, (cw_ - gw * (items_.length - 1)) / sumAR);
            }
            var r = placeBox(Hh / K); if (!r) continue;
            if (items_.length) {
                var x_ = r.x, tw = 0;
                for (var q3 = 0; q3 < items_.length; q3++) tw += items_[q3].width / items_[q3].height * Hh;
                x_ += (r.w - tw - gw * (items_.length - 1)) / 2;
                for (var q3 = 0; q3 < items_.length; q3++) {
                    var P_ = items_[q3], sc_ = Hh / P_.height * 100; P_.resize(sc_, sc_);
                    P_.position = [x_, r.top]; x_ += P_.width + gw;
                    try { P_.embed(); } catch (e) {}
                }
            } else {
                var gi = LY["図の場所（印刷しない）"].groupItems.add(); gi.name = sheet + "の図の場所";
                var rr = gi.pathItems.rectangle(r.top, r.x, r.w, r.h);
                rr.filled = false; rr.stroked = true; rr.strokeColor = rgb("#3399ff"); rr.strokeWidth = 0.5; rr.strokeDashes = [4, 3];
            }
            continue;
        }
        if (B.t == "qr" && QR.length) {
            var r = placeBox(it.qr); if (!r) continue;
            var qs = 18 * K, qg = 8 * K, gq = g.groupItems.add(); gq.name = "QR"; WR.push({ top: r.top, bot: r.top - r.h, x: r.x });
            for (var u = 0; u < QR.length; u++) {
                var Q = QR[u], md_ = qs / Q.n, ox_ = r.x + u * (qs + qg), qy = r.top - 2 * K;
                var cp = gq.compoundPathItems.add();
                for (var rw = 0; rw < Q.n; rw++) {
                    var c0 = -1;
                    for (var cc = 0; cc <= Q.n; cc++) {
                        var on = cc < Q.n && Q.m[rw][cc];
                        if (on && c0 < 0) c0 = cc;
                        if (!on && c0 >= 0) { cp.pathItems.rectangle(qy - rw * md_, ox_ + c0 * md_, (cc - c0) * md_, md_); c0 = -1; }
                    }
                }
                for (var q2 = 0; q2 < cp.pathItems.length; q2++) { var pq = cp.pathItems[q2]; pq.filled = true; pq.stroked = false; pq.fillColor = rgb("#000000"); }
                var lb = gq.textFrames.pointText([ox_, qy - qs - 3.2 * K]);
                lb.contents = CIRC[u] + Q.name;
                lb.textRange.characterAttributes.size = 2.2 * K; if (F3) lb.textRange.characterAttributes.textFont = F3;
            }
        }
    }
    LOG.push("概要：段" + (st.ci + 1) + "の" + Math.round(st.y) + " mmまで");
    if (it.axon) {
        // 文の下の空き（右の区画、x は it.axon[0]〜[1]、下は it.axon[2]）の真ん中へ、アクソメの物をまとめて動かす
        var topmm = (st.ci >= 2) ? st.y - 6 : 395, ax_ = [];
        for (var key in GR) {
            if (key.indexOf(sheet + "/") != 0) continue;
            var G_ = GR[key];
            for (var q4 = 0; q4 < G_.pageItems.length; q4++) if (/^アクソメ/.test(G_.pageItems[q4].name)) ax_.push(G_.pageItems[q4]);
        }
        if (ax_.length) {
            var bb = ax_[0].geometricBounds.slice();
            for (var q4 = 1; q4 < ax_.length; q4++) { var b4 = ax_[q4].geometricBounds; bb[0] = Math.min(bb[0], b4[0]); bb[1] = Math.max(bb[1], b4[1]); bb[2] = Math.max(bb[2], b4[2]); bb[3] = Math.min(bb[3], b4[3]); }
            var cy_ = (Y(topmm) + Y(it.axon[2])) / 2, cx_ = ox + (it.axon[0] + it.axon[1]) / 2 * K;
            var dx = cx_ - (bb[0] + bb[2]) / 2, dy = cy_ - (bb[1] + bb[3]) / 2;
            if (bb[1] + dy > Y(topmm)) dy = Y(topmm) - bb[1];
            for (var q4 = 0; q4 < ax_.length; q4++) ax_[q4].translate(dx, dy);
            LOG.push("アクソメ " + ax_.length + "個を動かした");
            WR.push({ top: bb[1] + dy + 4 * K, bot: bb[3] + dy - 4 * K, x: ox + it.axon[0] * K });
        }
    }
    // 本文を一続きに：仮の枠を消し、3段組の一つのエリア内文字に流し直す。図・QR・引用の囲み・アクソメは回り込みにする
    // （行を足しても引いても後ろが送られ、段の幅も「エリア内文字オプション」で一度に変えられる。12-06、ユーザー）
    for (var q5 = 0; q5 < MAINF.length; q5++) MAINF[q5].remove();
    var xL = C[0][0], xR = C[C.length - 1][0] + C[C.length - 1][2], gut = C[1][0] - (C[0][0] + C[0][2]);
    var big = g.textFrames.areaText(g.pathItems.rectangle(Y(C[0][1]), ox + xL * K, (xR - xL) * K, (C[0][1] - C[0][3]) * K));
    big.name = "本文（3段）";
    big.contents = MP.join("\r");
    try { big.columnCount = C.length; big.columnGutter = gut * K; } catch (e) { LOG.push("段組の設定に失敗：" + e); }
    style(big.story, MK, false);
    big.zOrder(ZOrderMethod.SENDTOBACK);
    for (var q5 = 0; q5 < WR.length; q5++) {
        var w_ = WR[q5], ci_ = 0;
        for (var c5 = 0; c5 < C.length; c5++) if (w_.x >= X(c5) - 2 * K) ci_ = c5;
        var rw = g.pathItems.rectangle(w_.top, X(ci_) - 1 * K, C[ci_][2] * K + 2 * K, w_.top - w_.bot + 1 * K);
        rw.filled = false; rw.stroked = false; rw.name = "文字をよける所";
        try { rw.wrapped = true; rw.wrapOffset = 1 * K; rw.wrapInside = false; } catch (e) { LOG.push("回り込み：" + e); }
    }
    app.redraw();
    LOG.push("本文：" + (over(big) ? "あふれ" : "入りきった"));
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
            var tf_ = addText(g, ox, it); cnt++; if (it.gid) tf_.name = it.gid;
            if (it.gid == "題") TT.push({ tf: tf_, it: it });
            continue;
        }
        if (it.k == "path") {
            var pts = []; for (var q = 0; q < it.pts.length; q++) pts.push(P(ox, it.pts[q]));
            var pi = g.pathItems.add(); pi.setEntirePath(pts); pi.closed = !!it.closed; stylePath(pi, it); cnt++; if (it.gid) pi.name = it.gid;
            if (it.gid == "題") TL.push({ pi: pi, it: it });
            continue;
        }
        if (it.k == "poly") {
            if (it.rings.length == 1) {
                var pts = []; for (var q = 0; q < it.rings[0].length; q++) pts.push(P(ox, it.rings[0][q]));
                var pi = g.pathItems.add(); pi.setEntirePath(pts); pi.closed = true; stylePath(pi, it); if (it.gid) pi.name = it.gid;
            } else {
                var cp = g.compoundPathItems.add(); if (it.gid) cp.name = it.gid;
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
