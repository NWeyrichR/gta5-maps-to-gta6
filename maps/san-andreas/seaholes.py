"""seaholes.py [write]: rectangles to cut out of the sea of GTA VI so that every place of work/sunken.pickle is dry; they never touch water of San Andreas. write: puts them into vdlc_water.txt"""
import pickle,sys,re
import numpy as np
from sunken import LO,S,N,W
F='D:/VDLC/mods/vdlc_water.txt'
dry,w,z,out=pickle.load(open(W+'sunken.pickle','rb'))
need=np.zeros_like(dry)
near=w.copy()                                                                 # the last 6 m before the sea stay: its bed under a pier or a beach
for _ in range(3): near[1:]|=near[:-1].copy();near[:-1]|=near[1:].copy();near[:,1:]|=near[:,:-1].copy();near[:,:-1]|=near[:,1:].copy()
def roof(boxes):
    """the lowest floor or roof above the low ground, as a grid (99 = open to the sky)"""
    t=np.concatenate([q[3] for q in pickle.load(open(W+'whole/colsoup.pickle','rb'))]).astype(float);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);t=t[(l>1e-4)&(abs(n[:,2])>.3*l)&(t[:,:,2].max(1)>.6)]
    lo,hi=t[:,:,:2].min(1),t[:,:,:2].max(1);k=np.zeros(len(t),bool);r=np.full((N,N),99.)
    for a,b,c,d in boxes: k|=(lo[:,0]<=c)&(lo[:,1]<=d)&(hi[:,0]>=a)&(hi[:,1]>=b)
    for a,b,c in t[k]:
        x0,y0=[int(max(0,np.floor((min(a[m],b[m],c[m])-LO[m])/S))) for m in(0,1)];x1,y1=[int(min(N-1,np.ceil((max(a[m],b[m],c[m])-LO[m])/S))) for m in(0,1)]
        if x1<x0 or y1<y0 or not dry[y0:y1+1,x0:x1+1].any(): continue
        X,Y=np.meshgrid(LO[0]+S*(np.arange(x0,x1+1)+.5),LO[1]+S*(np.arange(y0,y1+1)+.5));D=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(D)<1e-9: continue
        u=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/D;v=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/D;h=u*a[2]+v*b[2]+(1-u-v)*c[2];o=(u>=-.02)&(v>=-.02)&(u+v<=1.02)&(h>.6);q=r[y0:y1+1,x0:x1+1];q[o]=np.minimum(q[o],h[o])
    return r
bed=np.zeros_like(dry);todo=[q for q in out if q[2]<8400 and q[1:3]!=(656.,7436.)]                   # not the bed of the sea at the northern edge of the map, nor that of the lake behind the dam
up=roof([q[1:5] for q in todo]);gap=up-z
for q in todo:                                                                # rooms have a roof up to 12 m above their floor; higher than that is the bed of the sea under a pier. Open to the sky: dry land, unless it touches the sea
    a,b,c,d=[int(round((q[i]-LO[(i-1)%2])/S)) for i in(1,2,3,4)];k=dry[b:d,a:c];shore=(k&near[b:d,a:c]).any();o=up[b:d,a:c]==99
    if q[1:3]==(2474.,3676.): shore=False                                     # the metro of Los Santos: one end of its tunnel lies at the sea
    y=k&~near[b:d,a:c]&(np.where(o,False,gap[b:d,a:c]<=12.) if shore else True);need[b:d,a:c]|=y
    if shore: bed[b:d,a:c]|=k&~y
    print('%.0f %.0f  %.0f %.0f  %6.0f m2 -> dry %6d%s'%(*q[1:5],q[0],y.sum()*4,'  at the sea' if shore else ''))
L=[l for l in open(F).read().split('\n') if l.strip()]
for l in L:                                                                   # under a lake of ours nobody sees the sea
    v=l.split()
    if v[0]=='quad': a,b,c,d=[int(round((float(v[i])-LO[(i-1)%2])/S)) for i in(1,2,3,4)];need[max(b,0):max(d,0),max(a,0):max(c,0)]=0
# the table of the game has squares of 512 m and room for no more pieces than it had. A square in which San Andreas has no sea at all loses its sea as a whole: that frees room instead of using it
stay0=near|bed;whole=[]
for x in range(-19456,12000,512):
    for y in range(-17408,18000,512):
        a,b,c,d=[int(round(v)) for v in((x-LO[0])/S,(y-LO[1])/S,(x+512-LO[0])/S,(y+512-LO[1])/S)]
        if a<0 or b<0 or c>N or d>N or stay0[b:d,a:c].any(): continue
        whole.append([x,y,x+512,y+512]);need[b:d,a:c]=0
print(len(whole),'whole squares without sea')
left=need.copy();I=np.zeros((N+1,N+1),int);stay=near|bed;I[1:,1:]=stay.cumsum(0).cumsum(1);wet=lambda a,b,c,d:I[d,c]-I[b,c]-I[d,a]+I[b,a]
R=[]
while left.any():
    ys,xs=np.nonzero(left);best=None
    for k in range(0,len(ys),max(1,len(ys)//24)):
        a,b=xs[k],ys[k];c,d=a+1,b+1;step=32
        while step:                                                             # grow to every side while it stays out of the water; not past 500 m
            g=False
            for r in((a-step,b,c,d),(a,b-step,c,d),(a,b,c+step,d),(a,b,c,d+step)):
                if min(r)<0 or max(r)>N or r[2]-r[0]>250 or r[3]-r[1]>250 or wet(*r): continue
                if left[r[1]:r[3],r[0]:r[2]].sum()>left[b:d,a:c].sum(): a,b,c,d=r;g=True
            if not g: step//=2
        n=left[b:d,a:c].sum()
        if best is None or n>best[0]: best=(n,a,b,c,d)
    n,a,b,c,d=best;left[b:d,a:c]=0
    if n>=(30 if (bed[b:d,a:c].any() or near[max(b-9,0):d+9,max(a-9,0):c+9].any()) else 6): R.append((n,a,b,c,d))
m=2;H=[]
for n,a,b,c,d in R:                                                           # a margin of 4 m where there is no water
    for _ in range(m):
        for r in((a-1,b,c,d),(a,b-1,c,d),(a,b,c+1,d),(a,b,c,d+1)):
            if min(r)>=0 and max(r)<=N and not wet(*r): a,b,c,d=r
    H.append([int(LO[0]+S*a),int(LO[1]+S*b),int(LO[0]+S*c),int(LO[1]+S*d)])
H=whole+H;R=[(0,)]*len(whole)+R
print(need.sum()*4,'m2 to dry;',len(H),'rectangles; left out',int(need.sum()-sum(r[0] for r in R))*4,'m2')
for h,r in list(zip(H,R))[:25]: print('hole',*h,' dries',r[0]*4)
if 'write' in sys.argv: open(F,'w',newline='\n').write('\n'.join([l for l in L if not l.startswith('hole')]+['hole %d %d %d %d'%tuple(h) for h in H])+'\n');print('written')
from PIL import Image,ImageDraw
im=np.zeros((N,N,3),np.uint8)+40;im[w]=(30,70,150);im[dry]=(110,110,60);im[need]=(255,210,0);im=Image.fromarray(im);d=ImageDraw.Draw(im)
for h in H: d.rectangle([(h[0]-LO[0])/S,(h[1]-LO[1])/S,(h[2]-LO[0])/S,(h[3]-LO[1])/S],outline=(255,60,60),width=5)
im.transpose(Image.FLIP_TOP_BOTTOM).resize((1050,1050)).save('out/holes.png')
