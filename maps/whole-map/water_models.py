"""water_models.py <area>: GTA V's water that is a model and not a quad (canals, pools, fountains; shaders water_*), from the exported tiles -> out/water_models.npz: v (n,3,3) triangles in GTA VI coordinates, s shader number, and a list on the screen"""
import sys,glob,collections;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
from concurrent.futures import ProcessPoolExecutor as P
def one(f):
    if 'water' not in open(f,encoding='utf-8',errors='replace').read(): return []
    out=[];V=[];sh=name=None
    for l in open(f,encoding='utf-8',errors='replace'):
        k=l[0]
        if k=='g': q=l.split();V=[];sh=q[1] if q[1].startswith('water') else None
        elif k in 'om' and l[1]==' ': name=l.split()[1]
        elif sh is None: continue
        elif k=='v' and l[1]==' ': p=l.split(None,4);V.append((float(p[1])-800,float(p[2])+9350,float(p[3])-28))
        elif k=='f': out.append((sh,[V[int(i)] for i in l.split()[1:4]]))
    return out
if __name__=='__main__':
    F=[f for f in glob.glob(f'D:/GTAV/extract/{sys.argv[1]}[0-9]/tiles/*.txt')]
    with P(4) as p: R=[t for r in p.map(one,F,chunksize=8) for t in r]
    S=sorted({s for s,_ in R});v=np.array([t for _,t in R],'f8');s=np.array([S.index(a) for a,_ in R]);np.savez('D:/GTAV/out/water_models.npz',v=v,s=s,names=S)
    for i,n in enumerate(S):
        w=v[s==i];a=np.abs((w[:,1,0]-w[:,0,0])*(w[:,2,1]-w[:,0,1])-(w[:,1,1]-w[:,0,1])*(w[:,2,0]-w[:,0,0]))/2;z=w[:,:,2];flat=np.ptp(z,1)<.05
        h=collections.Counter();[h.update({round(float(b),1):float(c)}) for b,c in zip(z.mean(1),a)]
        print(n,len(w),'triangles',round(a.sum()),'m2, flat',round(a[flat].sum()),'x %.0f..%.0f y %.0f..%.0f'%(w[:,:,0].min(),w[:,:,0].max(),w[:,:,1].min(),w[:,:,1].max()),'heights',[(k,round(c)) for k,c in h.most_common(8)])
