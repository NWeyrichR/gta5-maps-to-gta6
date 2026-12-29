import sys,collections,struct,os;sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib'];sys.argv=['x']
import whole
from sa import *
from dff import *
d=whole.data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');use=collections.Counter(D[P[k][0]][0] for k in d['near']);S=collections.Counter();rows=[]
allm={}
for m in use:
    b=g.get(m+'.dff')
    if b.find(struct.pack('<I',0x253F2F8))<0: continue
    r=[]
    for n,M,ge in clump(b):
        for x in ge['fx']:
            if x['t']==0: r.append(x)
    if r: allm[m]=r
for m,r in allm.items():
    for x in r: S['show',x['show']]+=use[m];S['range',x['range']]+=use[m];S['day/night',x['flags']>>5&3]+=use[m];S['tex',x['corona']]+=use[m]
print(sum(use[m]*len(r) for m,r in allm.items()));print(*S.most_common(60),sep='\n')
for m in('cj_traffic_light4','mtraffic1','billbd2','lamppost2','bollardlight','vegaslampost','sub_floodlite'):
    print(m,D[[i for i in D if D[i][0]==m][0]][2]);[print('   ',[round(q,2) for q in x['p']],x['col'],x['range'],x['size'],x['far'],x['show'],hex(x['flags'])) for x in allm[m][:7]]
# night-only and day-only objects
ide,ipl=lists();DD,_=defs(ide);PP=places(ipl,g,DD);T=[p for p in PP if p[1]&0xFF in(0,13) and p[0] in DD and DD[p[0]][4]]
print('with hours',len(T),collections.Counter(DD[p[0]][4] for p in T).most_common(12));near=set(d['near'])|set(d['far']);left=[k for k,p in enumerate(PP) if p in T and k not in near] if len(T)<3000 else []
print('left out',len(left),collections.Counter(DD[PP[k][0]][0] for k in left).most_common(10),'in gta3',sum(DD[PP[k][0]][0]+'.dff' in g.d for k in left),'models',len({PP[k][0] for k in left}),'new txds',len({DD[PP[k][0]][1] for k in left}-{f[:-5] for f in os.listdir(whole.B+'done')}))
