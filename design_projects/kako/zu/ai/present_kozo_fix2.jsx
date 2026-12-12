// 6枚目の構造：枠の上端を 2 mm 下げる（断面図Aの「北 →」と重なるので）。題と方位も。注を短く（12-06 15:40）
var PREV=app.activeDocument;var d=null;for(var i=0;i<app.documents.length;i++)if(/育ち舎架構/.test(app.documents[i].fullName.fsName)){d=app.documents[i];break;}app.activeDocument=d;
var K=72/25.4,ATE="/Users/kida/Developer/atelier/",DY=-2*K;
var LS=d.layers.getByName("説明");var lkS=LS.locked;LS.locked=false;
var G=null;for(var i=0;i<LS.groupItems.length;i++){var g=LS.groupItems[i];try{g.groupItems.getByName("架構（柱・梁・桁・2階の床梁）");G=g;break;}catch(e){}}
var LAB=G.groupItems.getByName("構造");
function allT(g,o){for(var i=0;i<g.pageItems.length;i++){var it=g.pageItems[i];if(it.typename=="TextFrame")o.push(it);else if(it.typename=="GroupItem")allT(it,o);}return o;}
var TX=allT(LAB,[]);
for(var i=0;i<TX.length;i++){var t=TX[i],c=t.contents;
 if(c=="構造"||c=="架構と耐力壁の分布")t.translate(0,DY);
 else if(c=="N"){var ng=t.parent;if(ng.typename=="GroupItem"&&ng.name=="方位")ng.translate(0,DY);else t.translate(0,DY);}
 else if(c.indexOf("西館の南北は東と西の壁")==0)t.contents="西館の南北は東と西の壁、東西は架構と北の妻で受ける。";}
LS.locked=lkS;
var L=d.layers.getByName("変更の枠と札");var lk=L.locked;L.locked=false;var g=L.groupItems.getByName("6枚目の構造");
var R=[];for(var i=0;i<g.pathItems.length;i++)R.push(g.pathItems[i]);
R.sort(function(a,b){return (b.geometricBounds[2]-b.geometricBounds[0])-(a.geometricBounds[2]-a.geometricBounds[0]);});
for(var j=0;j<2;j++){var pp=R[j].pathPoints;for(var k=0;k<pp.length;k++){var a=pp[k].anchor;if(a[1]>R[j].geometricBounds[3]+1){pp[k].anchor=[a[0],a[1]+DY];pp[k].leftDirection=pp[k].anchor;pp[k].rightDirection=pp[k].anchor;}}}
R[2].translate(0,DY);g.textFrames[0].translate(0,DY);
L.locked=lk;d.save();
var o=new ExportOptionsPNG24();o.horizontalScale=300;o.verticalScale=300;o.artBoardClipping=true;
d.artboards.setActiveArtboardIndex(5);d.exportFile(new File(ATE+"kadai/kako/present/_mihon/p6_kz.png"),ExportType.PNG24,o);
try{app.activeDocument=PREV;}catch(e){}
"ok";
