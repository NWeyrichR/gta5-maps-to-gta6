"""ground_at.py X,Y [X,Y ...] (GTA VI coordinates): heights of the collision there; looks in the neighbour tiles too, a big triangle is kept in the tile of its middle"""
import sys;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np,functools
@functools.lru_cache(40)
def L(a,b):
    try: return np.load(f'D:/GTAV/out/vb/split/{a}_{b}.npy')['v']
    except FileNotFoundError: return np.zeros((0,3,3),'f4')
def at(X,Y):
    z=set();A=int((X+800)//200);B=int((Y-9350)//200)
    for a in (A-1,A,A+1):
        for b in (B-1,B,B+1):
            v=L(a,b);lo=v[:,:,:2].min(1);hi=v[:,:,:2].max(1);k=(lo[:,0]<=X)&(hi[:,0]>=X)&(lo[:,1]<=Y)&(hi[:,1]>=Y)
            for p,q,r in v[k].astype('f8'):
                D=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1])
                if abs(D)<1e-9: continue
                u=((q[1]-r[1])*(X-r[0])+(r[0]-q[0])*(Y-r[1]))/D;w=((r[1]-p[1])*(X-r[0])+(p[0]-r[0])*(Y-r[1]))/D
                if u>=0 and w>=0 and u+w<=1: z.add(round(float(u*p[2]+w*q[2]+(1-u-w)*r[2]),1))
    return sorted(z)
if __name__=='__main__':
    for s in sys.argv[1:]: x,y=map(float,s.split(','));print((x,y),at(x,y))
