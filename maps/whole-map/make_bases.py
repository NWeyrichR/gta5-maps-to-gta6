"""make_bases.py [test]: height of every tile's origin above 73 m -> out/bases.txt "a b metres". The game measures the distance to a piece from its origin, height included: with the origin at 73 m the full
version never shows on a hill of 330 m. Median of the walkable land in the tile (collision, out/vb/split, faces that look up), in steps of 50 m, only from 100 m on. Tiles whose base changed have to be built again."""
import sys,os,re;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
S='D:/GTAV/out/vb/split/';new={}
for f in sorted(os.listdir(S)):
    m=re.match(r'(-?\d+)_(-?\d+)\.npy$',f)
    if not m: continue
    v=np.load(S+f,mmap_mode='r')['v'];v=np.asarray(v[::max(1,len(v)//200000)],'f8');n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);w=np.abs(n[:,2]);k=w>.6*np.linalg.norm(n,axis=1)
    if not k.any(): continue
    z=v[k,:,2].mean(1);w=w[k];o=np.argsort(z);c=np.cumsum(w[o]);h=z[o][np.searchsorted(c,c[-1]/2)]-73;b=round(h/50)*50
    if b>=100: new[int(m[1]),int(m[2])]=b
F='D:/GTAV/out/bases.txt';old={(int(a),int(b)):float(c) for a,b,c in (l.split() for l in open(F))} if os.path.exists(F) else {}
ch=sorted(t for t in set(old)|set(new) if old.get(t,0)!=new.get(t,0) and not (t in old and t in new and abs(old[t]-new[t])<=50));print('raised tiles',len(new),'changed',len(ch),sorted(set(new.values())))
if 'test' not in sys.argv:
    for t in ch: old[t]=new.get(t,0)
    open(F,'w',newline='\n').writelines(f'{a} {b} {c:g}\n' for (a,b),c in sorted(old.items()) if c);open('D:/GTAV/out/bases_changed.txt','w',newline='\n').writelines(f'{a} {b}\n' for a,b in ch)
