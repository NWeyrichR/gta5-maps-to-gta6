"""t_col.py: what of San Andreas' collision reaches the pack"""
from whole import *
d=data();D,P=d['D'],d['P'];box,_=made();g=Img(G+'models/gta3.img');C={};dup=0;ver=collections.Counter()
for f in g.d:
    if f.endswith('.col'):
        for c in cols(g.get(f)): dup+=c[0] in C;C[c[0]]=c;ver[c[2]]+=1
print('collision models',len(C),dict(ver),'double',dup)
near=d['near'];far=d['far'];no=collections.Counter();emp=collections.Counter();left=collections.Counter()
for k in near:
    m=D[P[k][0]][0];c=C.get(m)
    if m not in box: left[m]+=1
    if c is None: no[m]+=1
    elif not(len(c[6]) or c[3] or c[4]): emp[m]+=1
print('near placed',len(near),'| no collision model',sum(no.values()),len(no),no.most_common(12),'| empty',sum(emp.values()),emp.most_common(8),'| left out of the pack',sum(left.values()),left.most_common(8))
fc=collections.Counter(D[P[k][0]][0] for k in far if (c:=C.get(D[P[k][0]][0])) is not None and (len(c[6]) or c[3] or c[4]))
print('far copies with a collision of their own, not used:',sum(fc.values()),fc.most_common(25))
ks=sum(1 for k in near if (c:=C.get(D[P[k][0]][0])) and (c[3] or c[4]));print('placed with spheres or boxes',ks)
# broken data: index beyond, extreme points
bad=[m for m,c in C.items() if len(c[6]) and (c[6].max()>=len(c[5]) or np.abs(c[5]).max()>250)];print('strange',len(bad),bad[:8])
# which way faces look: ground models, share of up-looking area
used={D[P[k][0]][0] for k in near};up=dn=0
for m in used:
    c=C.get(m)
    if c is None or not len(c[6]): continue
    v=c[5];f=c[6];n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);a=np.linalg.norm(n,axis=1)/2;z=n[:,2]/2;s=np.abs(z)>.9*a
    up+=z[s&(z>0)].sum();dn+=-z[s&(z<0)].sum()
print('flat area looking up %.0f, down %.0f'%(up,dn))
v=np.array([[(0,1)[b>>k&1] for k in range(3)] for b in range(8)],float);f=CUBE;n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);print('box faces outward',[(int(np.sign((n[i]*(v[f[i]].mean(0)-.5)).sum()))) for i in range(12)])
