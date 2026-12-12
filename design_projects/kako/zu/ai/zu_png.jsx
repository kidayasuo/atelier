// zu_png.jsx　版 2026-12-06 21:20　構造システム概要.ai を今のまま PNG に（組み直さない、見るだけ）
#target illustrator
var d = null;
for (var i = 0; i < app.documents.length; i++) if (/構造システム概要/.test(app.documents[i].name) && /\.ai$/.test(app.documents[i].name)) d = app.documents[i];
if (!d) d = app.open(new File("~/Library/Mobile Documents/com~apple~CloudDocs/大学/建築設計実習II 架構/構造システム概要.ai"));
app.activeDocument = d;
var o = new ExportOptionsPNG24(); o.horizontalScale = 150; o.verticalScale = 150; o.artBoardClipping = true; o.transparency = false;
for (var a = 0; a < 3; a++) { d.artboards.setActiveArtboardIndex(a); d.exportFile(new File("/Users/kida/Developer/atelier/kadai/kako/zu/out/now_" + (a + 1) + ".png"), ExportType.PNG24, o); }
var L = []; for (var i = 0; i < d.layers.length; i++) L.push(d.layers[i].name + ":" + d.layers[i].pageItems.length);
L.join(", ");
