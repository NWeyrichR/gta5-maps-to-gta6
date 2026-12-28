"""roadtex.py: which textures of San Andreas are streets? Those that lie under the game's own car paths. Result work/whole/roadtex.json: [name, number, nodes on it, hectares]"""
import sys,json;sys.path[:0]=['D:/SADLC/tools']
import numpy as np,collections,sa_roads
r=sa_roads.load();N=r[0] if isinstance(r,tuple) else r
P=np.array([v['at'] for v in N.values() if not v['boat']])+[1800,5600,.3]
f=np.load('D:/SADLC/work/whole/mapseen.npz');t,x,names=f['tri'],f['tex'],f['names']
a=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);A=np.linalg.norm(a,axis=1)/2;flat=np.abs(a[:,2])>1.4*A
# every triangle goes into all cells of 16 m its box touches (up to 8 by 8); the cells of nodes only
S=16;need={(int(p[0]//S),int(p[1]//S)) for p in P};grid=np.zeros((900,1400),bool)
for i,j in need: grid[i+200,j+100]=True
I=np.nonzero(flat)[0];lo=np.floor(t[I,:,:2].min(1)/S).astype(int);hi=np.floor(t[I,:,:2].max(1)/S).astype(int);g=collections.defaultdict(list)
for i,(l,h) in zip(I,zip(lo.tolist(),hi.tolist())):
    if not grid[l[0]+200:h[0]+201,l[1]+100:h[1]+101].any(): continue
    for u in range(l[0],h[0]+1):
        for v in range(l[1],h[1]+1):
            if grid[u+200,v+100]: g[u,v].append(i)
cnt=collections.Counter();none=0
for p in P:
    q=np.array(g.get((int(p[0]//S),int(p[1]//S)),[]),int)
    if not len(q): none+=1;continue
    T=t[q].astype(float);O,B,D=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0];d=B[:,0]*D[:,1]-D[:,0]*B[:,1];X,Y=p[0]-O[:,0],p[1]-O[:,1]
    with np.errstate(all='ignore'):
        s=(X*D[:,1]-D[:,0]*Y)/d;r=(B[:,0]*Y-X*B[:,1])/d;z=np.abs(O[:,2]+s*B[:,2]+r*D[:,2]-p[2])
    z=np.where((s>=0)&(r>=0)&(s+r<=1)&(z<2.5),z,9.);k=int(z.argmin())
    if z[k]<9: cnt[int(x[q[k]])]+=1
    else: none+=1
Ar=np.zeros(len(names));np.add.at(Ar,x[flat],A[flat]/1e4)
json.dump([[str(names[q]),int(q),k,float(Ar[q])] for q,k in cnt.most_common()],open('D:/SADLC/work/whole/roadtex.json','w'))
print(len(P),'nodes, none',none,'textures',len(cnt))
for q,k in cnt.most_common(90): print(k,names[q],round(Ar[q],1),end=' | ')
print('\nLARGE, no node:',[(str(names[q]),round(Ar[q])) for q in np.argsort(-Ar) if cnt[int(q)]==0][:60])
