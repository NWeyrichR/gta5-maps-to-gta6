"""make_canals.py: GTA V's modelled water (water_sheets.py) as pieces of GTA VI's water table -> out/canals.txt (quad lines, taken in by make_sea.py canals).
Each sheet becomes squares (4 m, small pools 1 m) put together to rectangles; the rim reaches under the bank. Water at the sea's level (0) goes to 0.3 like the sea. Foam and fountains under 50 m2 are left out."""
import sys;sys.path.insert(0,'D:/VC2VI/pylib');sys.path.insert(0,'D:/GTAV/tools');import numpy as np,water_sheets
SEA=[tuple(map(float,l.split()[1:5])) for l in open('D:/GTAV/out/sea.txt') if l.startswith('quad') and l.split()[5]=='0' and l.split()[8]=='0.300' and l.split()[-1]=='45']
def rects(M):
    M=M.copy();out=[]
    while M.any():
        # the biggest rectangle of what is left (histogram method)
        h=np.zeros(M.shape[1],int);best=(0,)
        for j in range(M.shape[0]):
            h=np.where(M[j],h+1,0);st=[]
            for i in range(len(h)+1):
                c=h[i] if i<len(h) else 0;s=i
                while st and st[-1][1]>=c:
                    s,k=st.pop()
                    if k*(i-s)>best[0]: best=(k*(i-s),s,j-k+1,i,j+1)
                st.append((s,c))
        _,a,b,c,d=best;M[b:d,a:c]=False;out.append((a,b,c,d))
    return out
out=[]
for ar,n,w in sorted(water_sheets.sheets(),key=lambda r:-r[0]):
    if n=='water_terrainfoam' or ar<50: continue
    z=float(np.median(w[:,:,2]));z=0.0 if abs(z)<.6 else z;w=w if z==0 else w[(w[:,:,2]>z-.12).all(1)]   # canals slope from -0.5 up to the sea's 0: all of it at the sea's level, the banks are at 1.1
    if not len(w): print('nothing flat',n,ar);continue
    st=4 if ar>600 else 1;lo=np.floor(w[:,:,:2].min((0,1))/st).astype(int);hi=np.ceil(w[:,:,:2].max((0,1))/st).astype(int);S=4;M=np.zeros(((hi[1]-lo[1])*S,(hi[0]-lo[0])*S),bool)
    X=(np.arange(M.shape[1])+.5)*st/S+lo[0]*st;Y=(np.arange(M.shape[0])+.5)*st/S+lo[1]*st
    for t in w:
        a,b,c=t[:,:2];i0,i1=np.searchsorted(X,[t[:,0].min(),t[:,0].max()]);j0,j1=np.searchsorted(Y,[t[:,1].min(),t[:,1].max()])
        if i0==i1 or j0==j1: continue
        x,y=np.meshgrid(X[i0:i1],Y[j0:j1]);e=lambda p,q:(q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0]);A,B,C=e(a,b),e(b,c),e(c,a);M[j0:j1,i0:i1]|=((A>=0)&(B>=0)&(C>=0))|((A<=0)&(B<=0)&(C<=0))
    m=M.reshape(M.shape[0]//S,S,M.shape[1]//S,S).any((1,3));n0=m.sum()
    if z==0:
        for a,b,c,d in SEA:
            i0,i1=[int(np.clip(v,0,m.shape[1])) for v in (np.ceil(a/st)-lo[0],np.floor(c/st)-lo[0])];j0,j1=[int(np.clip(v,0,m.shape[0])) for v in (np.ceil(b/st)-lo[1],np.floor(d/st)-lo[1])];m[j0:j1,i0:i1]=False
    k=0;H=0.3 if z==0 else z
    # squares of the water table are 512 m: no piece may cross one
    xs=sorted({0,m.shape[1]}|{c for c in range(m.shape[1]) if ((c+lo[0])*st)%512==0});ys=sorted({0,m.shape[0]}|{c for c in range(m.shape[0]) if ((c+lo[1])*st)%512==0})
    for x0,x1 in zip(xs,xs[1:]):
        for y0,y1 in zip(ys,ys[1:]):
            for a,b,c,d in rects(m[y0:y1,x0:x1]): out.append('quad %d %d %d %d 0 0.000000 0.0000 %.3f 26 26 26 26 41'%((a+x0+lo[0])*st,(b+y0+lo[1])*st,(c+x0+lo[0])*st,(d+y0+lo[1])*st,H));k+=1
    print('%-15s %7.0f m2 height %.2f squares %d, already sea %d, pieces %d'%(n,ar,H,m.sum(),n0-m.sum(),k))
open('D:/GTAV/out/canals.txt','w',newline='\n').write('\n'.join(out)+'\n');print(len(out),'pieces')
