"""fix_order.py <pool folder>: puts the blocks of the textures in 64 KB tiles with 16-byte blocks (BC3, BC5; 1024x1024 and up) into the right order, without building the pools again.
Up to 24 Dec 2026 the order of ttpf.py was used, which is wrong for them (see find_order.py): little squares on glass and asphalt. k.bin -> k.new; every 40th texture is compared
with what make_pool.py makes now. Nothing is replaced here."""
import sys,os
sys.path[:0]=['D:/VC2VI/pylib','D:/GTAV/tools','D:/VC2VI/tools','D:/VC2VI/ref/vise_src/VISE/scripts/stream-texture']
import numpy as np,make_pool as M
from make_pool import ttpf
OLD=[0,0,0,0,-1,-2,1,2,-3,3,-4,4,-5,5,-6,6];NEW=ttpf.PATTERNS_64K[4];assert NEW[4:8]==[1,-1,2,-2]
where=lambda p:np.array([[(ttpf._part(p,x,True)|ttpf._part(p,y,False))//16 for x in range(64)] for y in range(64)]).ravel()
perm=np.empty(4096,int);perm[where(NEW)]=where(OLD);assert sorted(perm)==list(range(4096))
def main(out,k):
    src={}
    for r in reversed(M.SRC):
        for l in open(r+'/textures.txt'):
            p=l.split()
            if len(p)>4: src[p[0].lower()]=(p[0].lower(),f'{r}/{p[0]}.bin',*map(int,p[1:5]))
    T=[]
    for l in open(out+'/names.txt'):
        p=l.split();w,h,f=map(int,p[4:7])
        if int(p[2],16)&3==k: T.append((p[0],w,h,f))
    at=n=same=0
    with open(f'{out}/{k}.bin','rb') as i,open(f'{out}/{k}.new','wb') as o:
        for name,w,h,f in T:   # in the order they were written: those in 64 KB tiles come first in the file
            e=8 if f in(71,80) else 16;q=M.kinds().get((e,w,h))
            if not q or q[0]: continue
            lv=0
            while min(w>>lv,h>>lv)>=4 and lv<src[name][4]: lv+=1
            if lv<q[2]: continue
            size=ttpf.Layout(w,h,q[2],f,65536).size;d=i.read(size);assert len(d)==size
            if e==16:
                d=np.frombuffer(d,'u1').reshape(-1,4096,16)[:,perm].tobytes()
                if n%40==0:
                    r=M.one(src[name]);assert r[1][3]==d,('differs from make_pool',name);same+=1
                n+=1
            o.write(d);at+=size
        while (c:=i.read(1<<24)): o.write(c)
    assert os.path.getsize(f'{out}/{k}.new')==os.path.getsize(f'{out}/{k}.bin');print(k,'put in order',n,'compared',same,'big part',at>>20,'MB',flush=True)
if __name__=='__main__': main(sys.argv[1],int(sys.argv[2]))
