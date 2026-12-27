"""plan.py: counts what the whole of San Andreas needs, against VI's limits. Reads only."""
import sys,collections,math,time
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
from sa import *
import numpy as np
t=time.time();ide,ipl=lists();g=Img(G+'models/gta3.img');D,par=defs(ide);P=places(ipl,g,D)
O=[(k,p) for k,p in enumerate(P) if p[1]&0xFF in(0,13) and p[0] in D]
lod={p[9] for _,p in O if p[9]>=0};named={k for k,p in O if D[p[0]][0].startswith('lod')}
print('outside',len(O),'interior 13:',sum(p[1]&0xFF==13 for _,p in O),'lods linked',len(lod),'named lod',len(named),'named but not linked',len(named-lod),'linked, other name',len(lod-named))
H=[(k,p) for k,p in O if k not in lod and k not in named]
print('near',len(H),'with lod',sum(p[9]>=0 for _,p in H),'with hours',sum(D[p[0]][4] is not None for _,p in H),'animated',sum(D[p[0]][5] is not None for _,p in H))
u={p[0] for _,p in H};l={P[k][0] for k in lod|named};x={D[i][1] for i in u|l}
print('near models',len(u),'far models',len(l),'txds',len(x),'txd MB',sum(g.d[n+'.txd'][1] for n in x if n+'.txd' in g.d)>>20,'dff MB',sum(g.d[D[i][0]+'.dff'][1] for i in u|l if D[i][0]+'.dff' in g.d)>>20)
print('models without dff',[D[i][0] for i in u|l if D[i][0]+'.dff' not in g.d][:20],'txd missing',[n for n in x if n+'.txd' not in g.d][:20])
print('draw distances near',sorted(collections.Counter(int(D[p[0]][2]//50*50) for _,p in H).items()));print('far',sorted(collections.Counter(int(D[P[k][0]][2]//100*100) for k in lod|named).items()))
A=np.array([[p[2],p[3],max(120,D[p[0]][2]*2.5)] for _,p in H])
def most(S,scale):
    T=collections.defaultdict(list)
    for x,y,d in A: T[int(x//S),int(y//S)].append((x,y,d*scale))
    B=[]
    for c in T.values():
        c=np.array(c);r=c[:,2].max();B.append((c[:,0].min()-r,c[:,0].max()+r,c[:,1].min()-r,c[:,1].max()+r,len(c)))
    B=np.array(B);return len(B),max((B[(B[:,0]<x)&(B[:,1]>x)&(B[:,2]<y)&(B[:,3]>y),4].sum(),x,y) for x in range(-3000,3001,250) for y in range(-3000,3001,250))
for S in(256,512): print('tile',S,'maps, most objects at once',most(S,1),'at 0.7',most(S,.7))
c=collections.Counter(p[0] for _,p in H);print('most used',[(D[i][0],n) for i,n in c.most_common(25)]);print(round(time.time()-t,1),'s')
