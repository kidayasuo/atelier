import json, os, numpy as np, collections
# 桁の頭ごとの外の梁の面から、木の桁の長さと頭での向きの変わりを出す。版：keys_plan 2026-12-03 08:40
S=1/50.
d=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','keys_heads.json')))
names={'0':('東の桁（屋根）',list(range(8,19))),'25':('2階の床梁の内の桁',list(range(8,13)))}
plan={}
for gi,hits in d['girders'].items():
    byb=collections.defaultdict(list)
    for h in hits: byb[h['beam']].append(np.array(h['p']))
    beams=sorted(byb, key=lambda b: np.mean([p[1] for p in byb[b]]))
    frames=[beams[i:i+2] for i in range(0,len(beams),2)]
    name,ks=names[gi]
    assert len(frames)==len(ks), (gi,len(frames))
    F=[]
    for k,(bs,bn) in zip(ks,frames):
        pts=byb[bs]+byb[bn]
        pts=sorted(pts,key=lambda p:p[1])
        south=pts[0] if len(byb[bs])==2 or k!=ks[0] else None
        north=pts[-1] if len(byb[bn])==2 or k!=ks[-1] else None
        if k==ks[0] and len(byb[bs])==1: south=None
        if k==ks[-1] and len(byb[bn])==1: north=None
        F.append(dict(k=k,south=south,north=north,all=pts))
    segs=[]
    for a,b in zip(F,F[1:]):
        p0,p1=a['north'],b['south']; v=p1-p0; L=np.linalg.norm(v)
        segs.append(dict(k0=a['k'],k1=b['k'],p0=p0,p1=p1,u=v/L,L=L))
    keys=[]
    for i,f in enumerate(F):
        sin=segs[i-1] if i>0 else None; sout=segs[i] if i<len(segs) else None
        # key ends: shortened 50 real (1 mm model) inside the outer faces, perpendicular to the adjacent segment
        e0 = (sin['p1']+sin['u']*50, sin['u']) if sin else None
        e1 = (sout['p0']-sout['u']*50, sout['u']) if sout else None
        keys.append(dict(k=f['k'],e0=e0,e1=e1,inner=f['all']))
    plan[gi]=dict(name=name,F=F,segs=segs,keys=keys)
    print(name)
    for s in segs:
        print('  桁 k%d–k%d  外の面のあいだ %.1f → 木の桁 %.2f mm'%(s['k0'],s['k1'],s['L']*S,s['L']*S+2))
    for i in range(1,len(segs)):
        a=segs[i-1]['u'];b=segs[i]['u']; ang=np.degrees(np.arccos(np.clip(a@b,-1,1)))
        print('  k%d の頭で向きが変わる角度 %.2f°'%(segs[i]['k0'],ang))

