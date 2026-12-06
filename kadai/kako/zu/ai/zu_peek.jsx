// zu_peek.jsx　版 2026-12-06 21:45　S-01 の画像の今の大きさを読む（読むだけ）
#target illustrator
var d = null;
for (var i = 0; i < app.documents.length; i++) if (/構造システム概要\.ai$/.test(app.documents[i].name)) d = app.documents[i];
app.coordinateSystem = CoordinateSystem.DOCUMENTCOORDINATESYSTEM;
var K = 72 / 25.4, out = [];
var L = d.layers.getByName("図");
for (var i = 0; i < L.pageItems.length; i++) {
  var it = L.pageItems[i];
  if (it.typename == "GroupItem" && it.name.length == 4) continue;
  var b = it.geometricBounds;
  out.push(it.typename + " " + it.name + " x" + (b[0] / K).toFixed(1) + " y" + (-b[1] / K).toFixed(1) + " w" + ((b[2] - b[0]) / K).toFixed(1) + " h" + ((b[1] - b[3]) / K).toFixed(1));
}
out.join("\n");
