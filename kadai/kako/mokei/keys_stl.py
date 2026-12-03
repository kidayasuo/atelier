# キーと桁のSTL（模型 1/50、単位 mm）。版：keys 2026-12-03 08:40
import numpy as np, os, struct
VERSION='keys 2026-12-03 12:00'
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
# 深さ1mmの押し込み具（ユーザー 12-03：メープルの端材だとボンドで付きそう）。
# 板（14×10×2）の上に、高さ1.0の楕円の出っ張り（0.1細い）。下に敷けば下の端が1mm引っ込み、上から押せば上の端が1mm引っ込む
def box_(x0,y0,z0,x1,y1,z1):
    P=[(x,y,z) for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)]
    F=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    t=[]
    for a,b,c,d in F: t+=[(P[a],P[b],P[c]),(P[a],P[c],P[d])]
    return t
boss=[tuple((x,y,z+2.0) for x,y,z in tr) for tr in rod(1.0,A-0.1,B-0.1)]
save('押し込み具_深さ1mm.stl', box_(-7,-5,0,7,5,2)+boss)
# 一度に刷る物を1つのSTLにまとめる（ユーザー 12-03）。棒は軸を縦に立てて並べる
def place(tris,dx,dy):
    return [tuple((x+dx,y+dy,z) for x,y,z in tr) for tr in tris]
def plate(name, groups, pitch_x=6.0, pitch_y=8.0, cols=12):
    out=[]; y=None; half=0.0
    for g in groups:
        tris,n,(w,h)=g[:3]; same_row=len(g)>3 and g[3]
        if not same_row:
            col=0
            y = 0.0 if y is None else y+half+2.5+h/2     # 前の行の半分＋あき＋この行の半分
            half=h/2
        for _ in range(n):
            if col==cols: col=0; y+=half*2+2.5
            out+=place(tris,col*max(pitch_x,w+2.5),y); col+=1
        half=max(half,h/2)
    save(name,out)
R10,R9,R8=rod(10.0),rod(9.0),rod(8.0)
# 向きを変える組ごとに別のファイル（ユーザー 12-03：Blueprintで組を分ける方法が分からない）
plate('刷る1a_いま_合わせの見本4_縦に立てる.stl',
      [(rod(10.0,A+0.0,B+0.0),1,(A,B)),(rod(11.0,A+0.05,B+0.05),1,(A,B),True),(rod(12.0,A+0.10,B+0.10),1,(A,B),True),(rod(13.0,A+0.15,B+0.15),1,(A,B),True)])
plate('刷る1b_いま_押し込み具3_板を下に.stl', [(box_(-7,-5,0,7,5,2)+boss,3,(14,10))])
plate('刷る2a_太さが決まってから_キー55と長い仮のキー10_縦に立てる.stl',
      [(R10,37,(A,B)),(R9,5,(A,B)),(R8,13,(A,B)),(rod(30.0,A-0.05,B-0.05),10,(A,B))])
plate('刷る2b_太さが決まってから_桁の予備14_傾けるか側面にも支え.stl', [(rod(52.4),10,(A,B)),(rod(53.0),4,(A,B))])
print(sorted(os.listdir(OUT)))
