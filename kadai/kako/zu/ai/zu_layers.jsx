// zu_layers.jsx — 図面の SVG を Illustrator で開き、部材の種類ごとにレイヤーへ分ける
// 使い方：Illustrator で ファイル > スクリプト > その他のスクリプト… からこのファイルを選ぶ。
//   SVG を選ぶ窓が出る（複数可）。それぞれ開いて、同じ名前の .ai で保存する。
// SVG の中の名前の付いたまとまり（柱、母屋、2階の床梁（隠れ線）、切り口 など）が、その名前のレイヤーになる。
// 文字は「文字」、名前の無い線は「枠と注記」に入る。
#target illustrator

(function () {
    var auto = (typeof ZU_FILES !== 'undefined');
    var files = auto ? ZU_FILES : File.openDialog('図面の SVG を選ぶ', '*.svg', true);
    if (!files || !files.length) return;
    for (var f = 0; f < files.length; f++) {
        var doc = app.open(files[f]);
        sortLayers(doc);
        var out = new File(files[f].fsName.replace(/\.svg$/i, '.ai'));
        var opt = new IllustratorSaveOptions();
        opt.pdfCompatible = true;
        doc.saveAs(out, opt);
        if (auto) doc.close(SaveOptions.DONOTSAVECHANGES);
    }
    if (!auto) alert('できました：' + files.length + ' 枚');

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
