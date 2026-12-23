"""zbn_store.py out.txt: the game's static collision files as the running game knows them (read only).
Store "Static Bounds" (image + 0xAAD3DA0): +8 first streaming index, +0x38 one pointer a slot (loaded or 0), +0x9C slots; +0xE0 half size packed in 11, 11 and 10 bits, +0x80 name map {u64 key, u32 slot, u32 next},
+0x100/110/120 centre x y z, +0x130 squared distance up to which it is loaded. Writes: slot, 64-bit name, centre, half size, reach, loaded, filter of the first child."""
import sys,struct,math;sys.path.insert(0,'D:/VC2VI/tools');sys.path.insert(0,'D:/VC2VI/pylib')
import numpy as np
from gmem import Game
g=Game();b=g.base;S=b+0xAAD3DA0;n=g.d(S+0x9c);first=g.d(S+8)
arr=lambda o,t,w=1:np.frombuffer(g.rd(g.q(S+o),n*w*np.dtype(t).itemsize),t)
P=arr(0x38,'<u8');H=arr(0xC8,'<i2',3).reshape(-1,3);U=arr(0xE0,'<u4');C=np.stack([arr(o,'<f4') for o in (0x100,0x110,0x120)],1);R=arr(0x130,'<f4')
T=np.frombuffer(g.rd(g.q(S+0x80),16*g.d(S+0x88)),[('k','<u8'),('s','<u4'),('n','<u4')]);names={int(s):int(k) for k,s,_ in T.tolist() if s<n and k}
h=np.frombuffer(g.rd(g.q(b+0xABCC598)+4*first,4*n),'<u4');print('slots',n,'loaded',int((P>0).sum()),'names',len(names))
H=np.stack([U&0x7ff,(U>>11)&0x7ff,U>>22],1).astype(int)
L=[l[2:].strip() for l in open('D:/SANDY/out/packages_now.txt') if l[0]=='+' and l.strip().lower().endswith('.rpf')]
W=[]
with open(sys.argv[1],'w') as f:
    for s in range(n):
        if not (abs(C[s])<3e4).all() or not H[s].any(): continue
        k=names.get(s,0);l='%d %016x %.1f %.1f %.1f %d %d %d %.0f %d %08x'%(s,k,*C[s],*H[s],math.sqrt(max(0,R[s])),P[s]>0,h[s]);f.write(l+'\n')
        if H[s][2]<=1 and min(H[s][:2])>25: W.append(l)

import collections
cnt=collections.Counter((h>>16).tolist())
for sh in (81,82,83,80,84,85,79): print('shift',sh,[(L[i].split('/')[-1],cnt.get(i+sh,0)) for i in range(len(L)) if 'water_bvh' in L[i]])
near=[s for s in range(n) if abs(C[s][0]+2893)<300 and abs(C[s][1]-6694)<350 and abs(C[s][2]-112)<3 and H[s][2]<=2]
for s in near: print(s,'%016x'%names.get(s,0),C[s],H[s],int(math.sqrt(max(0,R[s]))),'%08x'%h[s])
