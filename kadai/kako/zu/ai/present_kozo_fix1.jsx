// 6枚目の構造の図の手直し（12-06 15:30）：題と方位を枠の下へ、東の面の札を下の列へ、変更の札を枠の右上へ、注を短く
var PREV=app.activeDocument;var d=null;for(var i=0;i<app.documents.length;i++)if(/育ち舎架構/.test(app.documents[i].fullName.fsName)){d=app.documents[i];break;}app.activeDocument=d;
var K=72/25.4,ATE="/Users/kida/Developer/atelier/";
var f=new File(ATE+"kadai/kako/zu/data/present_kozo.json");f.encoding="UTF-8";f.open("r");var J=eval("("+f.read()+")");f.close();
var LS=d.layers.getByName("説明");var lkS=LS.locked;LS.locked=false;
var G=null;for(var i=0;i<LS.groupItems.length;i++){var g=LS.groupItems[i];try{g.groupItems.getByName("架構（柱・梁・桁・2階の床梁）");G=g;break;}catch(e){}}
var LAB=G.groupItems.getByName("構造");
function allT(g,o){for(var i=0;i<g.pageItems.length;i++){var it=g.pageItems[i];if(it.typename=="TextFrame")o.push(it);else if(it.typename=="GroupItem")allT(it,o);}return o;}
function hex(h){var c=new RGBColor();c.red=parseInt(h.substr(1,2),16);c.green=parseInt(h.substr(3,2),16);c.blue=parseInt(h.substr(5,2),16);return c;}
// 新しい架構の組の左上から AX, AY（present_kozo.jsx と同じ：前の素材の 19.99, 18.17 に当たる点）は、外した物の前の組から
var LX=d.layers.getByName("外した物");var OLD=LX.groupItems.getByName("6枚目の構造（前課題）");
var ob=OLD.groupItems.getByName("架構（柱・梁・桁・2階の床梁）").geometricBounds;var AX=ob[0]-19.99*K,AY=ob[1]+18.17*K;
function P(p){return [AX+p[0]*K,AY-p[1]*K];}
var TX=allT(LAB,[]),tE=null,tW=null,tS=[],tT=[],tN=null,LOG=[];
for(var i=0;i<TX.length;i++){var t=TX[i],c=t.contents;
 if(c=="東の面（スパン12〜17）"||c=="東の面")tE=t;else if(c=="西の面（スパン12〜17）")tW=t;else if(c=="南の妻（門型）")tS.push(t);
 else if(c=="構造"||c=="架構と耐力壁の分布")tT.push(t);else if(c=="N")tN=t;
 else if(c.indexOf("西館の南北は東と西の壁")==0)t.contents="西館の南北は東と西の壁（スパン12〜17）、東西は架構と北の妻。";
 else if(c.indexOf("西館の階段の箱は耐力壁にしない")==0)t.contents="西館の階段の箱は耐力壁にしない（逃げ道を守る）。";}
// 東の面：前の線と点（東の壁の点 J.pts.east に端がある物）を消して、下の列へ
var old=P(J.pts.east),par=tE.parent,nrm=0;
for(var i=par.pathItems.length-1;i>=0;i--){var pp=par.pathItems[i].pathPoints,hit=false;for(var k=0;k<pp.length;k++){var a=pp[k].anchor;if(Math.abs(a[0]-old[0])<1.5&&Math.abs(a[1]-old[1])<1.5)hit=true;}
 var gb=par.pathItems[i].geometricBounds;if(!hit&&Math.abs((gb[0]+gb[2])/2-old[0])<1.5&&Math.abs((gb[1]+gb[3])/2-old[1])<1.5)hit=true;
 if(hit){par.pathItems[i].remove();nrm++;}}
tE.contents="東の面";
var s2=null;for(var i=0;i<tS.length;i++){if(!s2||Math.abs(tS[i].geometricBounds[0]-tW.geometricBounds[2])<Math.abs(s2.geometricBounds[0]-tW.geometricBounds[2]))s2=tS[i];}
var wb=tW.geometricBounds,sb=s2.geometricBounds,eb=tE.geometricBounds,cx=(wb[2]+sb[0])/2;
tE.translate(cx-(eb[0]+eb[2])/2,wb[1]-eb[1]);eb=tE.geometricBounds;
var dot=P([94.36,98.17]),tgt=[(eb[0]+eb[2])/2,eb[1]+0.6*K];
var ln=par.pathItems.add();ln.setEntirePath([dot,tgt]);ln.filled=false;ln.stroked=true;ln.strokeWidth=0.3;ln.strokeColor=hex("#222222");
var dc=par.pathItems.ellipse(dot[1]+0.21*K,dot[0]-0.21*K,0.42*K,0.42*K);dc.stroked=false;dc.filled=true;dc.fillColor=hex("#222222");
LOG.push("東の面 "+nrm);
// 枠の上端（上の断面図Aの通りの記号と「北 →」の下）
var FT=-1768.82-171.0*K;
// 題：枠の上端から 5 mm 下へ。方位も同じだけ
var top=-1e9;for(var i=0;i<tT.length;i++)top=Math.max(top,tT[i].geometricBounds[1]);
var dy=(FT-5*K)-top;for(var i=0;i<tT.length;i++)tT[i].translate(0,dy);
if(tN){var ng=tN.parent;if(ng.typename=="GroupItem"&&ng.name=="方位")ng.translate(0,dy);else{tN.translate(0,dy);LOG.push("方位の線は動かしていない");}}
LOG.push("題 "+Math.round(dy));
LS.locked=lkS;
// 変更の枠と札
var L=d.layers.getByName("変更の枠と札");var lk=L.locked;L.locked=false;var g=L.groupItems.getByName("6枚目の構造");
var b=G.geometricBounds,m=3*K,F=[b[0]-m,FT,b[2]+m,b[3]-m];
var t=g.textFrames[0],rects=[];for(var i=0;i<g.pathItems.length;i++)rects.push(g.pathItems[i]);
rects.sort(function(a,b){return (b.geometricBounds[2]-b.geometricBounds[0])-(a.geometricBounds[2]-a.geometricBounds[0]);});
var frO=rects[0],frI=rects[1],tag=rects[2];
var gap=frI.geometricBounds[0]-frO.geometricBounds[0];
function setRect(r,x0,y0,x1,y1){r.setEntirePath([[x0,y0],[x1,y0],[x1,y1],[x0,y1]]);r.closed=true;}
var tb=tag.geometricBounds,xb=t.geometricBounds,txo=xb[0]-tb[0],tyo=xb[1]-tb[1],tw=tb[2]-tb[0],th=tb[1]-tb[3];
setRect(frO,F[0],F[1],F[2],F[3]);setRect(frI,F[0]+gap,F[1]-gap,F[2]-gap,F[3]+gap);
var tx0=F[2]-gap-2*K-tw,ty0=F[1]-gap-2*K;
setRect(tag,tx0,ty0,tx0+tw,ty0-th);t.translate((tx0+txo)-t.geometricBounds[0],(ty0+tyo)-t.geometricBounds[1]);
L.locked=lk;d.save();
var o=new ExportOptionsPNG24();o.horizontalScale=300;o.verticalScale=300;o.artBoardClipping=true;
d.artboards.setActiveArtboardIndex(5);d.exportFile(new File(ATE+"kadai/kako/present/_mihon/p6_kz.png"),ExportType.PNG24,o);
try{app.activeDocument=PREV;}catch(e){}
LOG.join(" / ");
