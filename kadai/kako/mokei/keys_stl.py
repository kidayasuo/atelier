# キーと桁のSTL（模型 1/50、単位 mm）。版：keys 2026-12-03 08:40
import numpy as np, os, struct
VERSION='keys 2026-12-03 08:55'
OUT=os.environ.get('KEYS_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)),'keys')); os.makedirs(OUT,exist_ok=True)
A,B=3.6,5.2          # 楕円（実物180×260）
def rod(L,a=A,b=B,n=96):
    t=np.linspace(0,2*np.pi,n,endpoint=False)
    ring=np.c_[a/2*np.cos(t),b/2*np.sin(t)]
    tris=[]
    for i in range(n):
        j=(i+1)%n
        p0=(*ring[i],0);p1=(*ring[j],0);q0=(*ring[i],L);q1=(*ring[j],L)
        tris+= [(p0,p1,q1),(p0,q1,q0)]
        tris+= [((0,0,0),p1,p0),((0,0,L),q0,q1)]
    return tris
def save(name,tris):
    with open(os.path.join(OUT,name),'wb') as f:
        f.write(VERSION.encode().ljust(80,b' ')); f.write(struct.pack('<I',len(tris)))
        for t in tris:
            v=np.array(t,float); n=np.cross(v[1]-v[0],v[2]-v[0]); n=n/(np.linalg.norm(n) or 1)
            f.write(struct.pack('<12fH',*n,*v.ravel(),0))
items=[('キー_10mm_キーだけの頭_34本.stl',10.0),('キー_9mm_桁の列の端の頭_4本.stl',9.0),('キー_8mm_桁の列の中の頭_12本.stl',8.0),
       ('桁の予備_52.4mm_東の桁_10本.stl',52.4),('桁の予備_53.0mm_2階の内の桁_4本.stl',53.0)]
for nm,L in items: save(nm,rod(L))
# 仮のキーは長い物だけ（ユーザー 12-03）：1つの架構の中で梁＋柱＋梁を貫き、両側に10ずつ出して治具の溝に載せ、位置を合わせる。
# 短い仮のキーはやめ、本物のキーを架構の組み立てと同時に入れる（ユーザー 12-03）
save('仮のキー_30mm_長い_0.05細い.stl',rod(30.0,A-0.05,B-0.05))
for i,dd in enumerate((0.0,0.05,0.10,0.15)):
    save('合わせの見本_%d_楕円%.2fx%.2f_長さ%dmm.stl'%(i+1,A+dd,B+dd,10+i),rod(10.0+i,A+dd,B+dd))
print(sorted(os.listdir(OUT)))
