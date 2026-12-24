"""ground.py: height of the solid ground (GTA V's own collision, out/vb/split) at many points at once, in VI coordinates. Cars and people stand on this, whatever the model above it is called."""
import collections,os,sys;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
RIVER=None
def tris(a,b):
    f=f'D:/GTAV/out/vb/split/{a}_{b}.npy'
    if not os.path.exists(f): return np.zeros((0,3,3))
    return np.load(f)['v'].astype('f8')
def heights(pts,base,up=3.0,down=3.0):
    """pts: [(x, y)], base: expected height of each -> highest surface between base-down and base+up, or None"""
    out=[None]*len(pts);by=collections.defaultdict(list)
    for i,(x,y) in enumerate(pts): by[int((x+800)//200),int((y-9350)//200)].append(i)
    for (tx,ty),I in by.items():
        v=np.concatenate([tris(a,b) for a in (tx-1,tx,tx+1) for b in (ty-1,ty,ty+1)])   # a big triangle is kept in the tile of its middle
        lo,hi=v[:,:,:2].min(1),v[:,:,:2].max(1);X0,Y0=tx*200-800,ty*200+9350;k=(hi[:,0]>=X0)&(lo[:,0]<=X0+200)&(hi[:,1]>=Y0)&(lo[:,1]<=Y0+200);v,lo,hi=v[k],lo[k],hi[k]
        a,b,c=v[:,0],v[:,1],v[:,2];d=(b[:,1]-c[:,1])*(a[:,0]-c[:,0])+(c[:,0]-b[:,0])*(a[:,1]-c[:,1]);k=abs(d)>1e-6;a,b,c,d,lo,hi=a[k],b[k],c[k],d[k],lo[k],hi[k]
        cell=collections.defaultdict(list)
        for i in I: cell[int(pts[i][0]//10),int(pts[i][1]//10)].append(i)
        for (cx,cy),J in cell.items():
            q=np.nonzero((hi[:,0]>=cx*10)&(lo[:,0]<=cx*10+10)&(hi[:,1]>=cy*10)&(lo[:,1]<=cy*10+10))[0]
            if not len(q): continue
            A,B,C,D=a[q],b[q],c[q],d[q]
            for i in J:
                x,y=pts[i];u=((B[:,1]-C[:,1])*(x-C[:,0])+(C[:,0]-B[:,0])*(y-C[:,1]))/D;w=((C[:,1]-A[:,1])*(x-C[:,0])+(A[:,0]-C[:,0])*(y-C[:,1]))/D
                z=(u*A[:,2]+w*B[:,2]+(1-u-w)*C[:,2])[(u>=-1e-6)&(w>=-1e-6)&(u+w<=1.000001)];z=z[(z>base[i]-down)&(z<base[i]+up)]
                if len(z): out[i]=float(z.max())
    return out
