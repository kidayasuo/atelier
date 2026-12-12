// zu_layers.jsx — 図面の SVG を Illustrator で開き、部材の種類ごとにレイヤーへ分ける
// 使い方：Illustrator で ファイル > スクリプト > その他のスクリプト… からこのファイルを選ぶ。
//   SVG を選ぶ窓が出る（複数可）。同じ名前の .ai が無ければ作り、あれば自動のレイヤーの中身だけを入れ替える
//   （12-05：木田さんが足したレイヤーは残す。自動のレイヤーの名前は、隠した「_zu」レイヤーに控える。自動のレイヤーに
//   描き足した物は、次の入れ替えで消える）。
// SVG の中の名前の付いたまとまり（柱、母屋、2階の床梁（隠れ線）、切り口 など）が、その名前のレイヤーになる。
// 文字は「文字」、名前の無い線は「枠と注記」に入る。
#target illustrator

var ZU_RESULT = (function () {
    var auto = (typeof ZU_FILES !== 'undefined');
    var files = auto ? ZU_FILES : File.openDialog('図面の SVG を選ぶ', '*.svg', true);
    if (!files || !files.length) return '';
    var report = [];
    for (var f = 0; f < files.length; f++) {
        var out = new File(files[f].fsName.replace(/\.svg$/i, '.ai'));
        try {
            report.push(out.exists ? update(files[f], out) : create(files[f], out));
        } catch (e) {
            report.push(out.name + '：失敗（' + e + '）');
        }
    }
    if (!auto) alert(report.join('\n'));
    return report.join('\n');

    function saveAi(doc, out) {
        var opt = new IllustratorSaveOptions();
        opt.pdfCompatible = true;
        doc.saveAs(out, opt);
    }

    function create(svg, out) {
        var doc = app.open(svg);
        sortLayers(doc);
        markAuto(doc, autoNames(doc));
        saveAi(doc, out);
        doc.close(SaveOptions.DONOTSAVECHANGES);
        return out.name + '：新しく作った';
    }

    // 前からある .ai：自動のレイヤー（_zu に名前を控えたもの）の中身だけを新しい図に入れ替える。
    // ほかのレイヤー（木田さんが足したもの）、レイヤーの順・表示・ロックはそのまま。
    function update(svg, out) {
        for (var i = 0; i < app.documents.length; i++) {
            var d0 = app.documents[i];
            if (d0.fullName && d0.fullName.fsName === out.fsName && !d0.saved)
                return out.name + '：開いていて未保存の変更があるので、触らなかった';
        }
        var src = app.open(svg);
        sortLayers(src);
        var dst = app.open(out);
        var names = autoNames(src);
        var old = readAuto(dst);
        var n = 0;
        for (var i = 0; i < src.layers.length; i++) {
            var L = src.layers[i];
            if (L.name === '_zu' || L.pageItems.length === 0) continue;
            var D;
            try { D = dst.layers.getByName(L.name); } catch (e) { D = dst.layers.add(); D.name = L.name; }
            var lk = D.locked, vs = D.visible;
            D.locked = false; D.visible = true;
            for (var j = D.pageItems.length - 1; j >= 0; j--) {
                if (D.pageItems[j].parent === D) { D.pageItems[j].locked = false; D.pageItems[j].remove(); }
            }
            for (var j = 0; j < L.pageItems.length; j++) {
                var it = L.pageItems[j];
                if (it.parent !== L) continue;
                it.duplicate(D, ElementPlacement.PLACEATEND);
                n++;
            }
            D.locked = lk; D.visible = vs;
        }
        // 前は自動だったが今回の図に無いレイヤーは消す（木田さんのレイヤーは _zu に無いので残る）
        var gone = [];
        for (var k = 0; k < old.length; k++) {
            if (indexOf(names, old[k]) >= 0) continue;
            try { var G = dst.layers.getByName(old[k]); G.locked = false; G.remove(); gone.push(old[k]); } catch (e) {}
        }
        markAuto(dst, names);
        src.close(SaveOptions.DONOTSAVECHANGES);
        dst.save();
        dst.close(SaveOptions.DONOTSAVECHANGES);
        return out.name + '：自動のレイヤー' + names.length + '枚を入れ替えた（部品' + n + '）' + (gone.length ? '、消したレイヤー：' + gone.join('・') : '');
    }

    function indexOf(a, x) { for (var i = 0; i < a.length; i++) if (a[i] === x) return i; return -1; }

    function autoNames(doc) {
        var a = [];
        for (var i = 0; i < doc.layers.length; i++)
            if (doc.layers[i].name !== '_zu' && doc.layers[i].pageItems.length > 0) a.push(doc.layers[i].name);
        return a;
    }

    // 自動のレイヤーの名前を、隠してロックした「_zu」レイヤーの文字に控える
    function markAuto(doc, names) {
        var Z;
        try { Z = doc.layers.getByName('_zu'); Z.locked = false; Z.visible = true; while (Z.pageItems.length) Z.pageItems[0].remove(); }
        catch (e) { Z = doc.layers.add(); Z.name = '_zu'; }
        var t = Z.textFrames.add();
        t.contents = names.join('\r');
        t.position = [0, 0];
        Z.zOrder(ZOrderMethod.SENDTOBACK);
        Z.visible = false; Z.locked = true;
    }

    function readAuto(doc) {
        try {
            var Z = doc.layers.getByName('_zu');
            if (Z.textFrames.length) return Z.textFrames[0].contents.split(/[\r\n]+/);
        } catch (e) {}
        return [];
    }

    function layerOf(doc, nm) {
        try { return doc.layers.getByName(nm); } catch (e) {}
        var L = doc.layers.add();
        L.name = nm;
        return L;
    }

    function cleanName(nm) {
        // 読み込みで付く「_1」などの番号や、matplotlib の既定の名前を外す
        nm = nm.replace(/[ _]\d+_?$/, '');
        if (/^(figure|axes|patch|line2d|text|PathCollection|LineCollection|PolyCollection|path|g)\b/i.test(nm)) return '';
        return nm;
    }

    function sortLayers(doc) {
        var named = [], texts = [], rest = [];
        function walk(container) {
            var items = container.pageItems;
            for (var i = 0; i < items.length; i++) {
                var it = items[i];
                if (it.parent !== container) continue;
                var nm = cleanName(it.name || '');
                if (nm) { named.push([it, nm]); continue; }
                if (it.typename === 'GroupItem') { walk(it); continue; }
                if (it.typename === 'TextFrame') texts.push(it); else rest.push(it);
            }
        }
        var top = doc.layers[0];
        walk(top);
        for (var i = 0; i < rest.length; i++) rest[i].move(layerOf(doc, '枠と注記'), ElementPlacement.PLACEATEND);
        for (var i = 0; i < named.length; i++) named[i][0].move(layerOf(doc, named[i][1]), ElementPlacement.PLACEATEND);
        for (var i = 0; i < texts.length; i++) texts[i].move(layerOf(doc, '文字'), ElementPlacement.PLACEATEND);
        // 空になった最初のレイヤーを消す
        try { if (top.pageItems.length === 0 && doc.layers.length > 1) top.remove(); } catch (e) {}
        // 切り口・柱・文字を上に、空のレイヤーは消す
        var front = ['柱', '切り口', '文字'];
        for (var i = 0; i < front.length; i++) {
            try { doc.layers.getByName(front[i]).zOrder(ZOrderMethod.BRINGTOFRONT); } catch (e) {}
        }
        for (var i = doc.layers.length - 1; i >= 0; i--) {
            try { if (doc.layers[i].pageItems.length === 0 && doc.layers.length > 1) doc.layers[i].remove(); } catch (e) {}
        }
    }
})();
ZU_RESULT;
