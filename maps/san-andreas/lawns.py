"""lawns.py: links of the car network that lead over a lawn or a hedge between two pieces of road, as San Andreas' own paths do on some avenues with a green strip.
Measured on what is seen (work/whole/mapseen.npz: every triangle with its texture), for the collision calls many lawns tarmac. Result work/life/lawns.json: {golf, strips}: [[a, b], ...], which roadnet.py leaves out."""
import sys,json,math,collections,time,re
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
import numpy as np
W='D:/SADLC/work/';OUT=W+'life/lawns.json';GREEN=re.compile(r'grass|hedge|lawn|flower|bush|garden',re.I);ROAD=re.compile(r'road|hiway|tarmac|asph|snped|cross|dirt|track|path|conc|pave|junction|street|drive|edge',re.I)
class Seen:
    def __init__(s,P):
        """P: points the roads go through (n,2): only triangles in the 8 m cells there are kept"""
        z=np.load(W+'whole/mapseen.npz');T=z['tri'];s.names=[str(n) for n in z['names']];X=z['tex'];side=2048;grid=np.zeros((side,side),bool);k=lambda v:(np.floor(v/8).astype(int)+side//2).clip(0,side-1);q=k(P)
        for i in(-1,0,1):
            for j in(-1,0,1): grid[(q[:,0]+i).clip(0,side-1),(q[:,1]+j).clip(0,side-1)]=True
        near=np.zeros(len(T),bool)
        for a in range(0,len(T),1<<20):                                                                              # in parts: the file has eight million triangles
            t=T[a:a+(1<<20)];lo=k(t[:,:,:2].min(1));hi=k(t[:,:,:2].max(1));n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);m=grid[lo[:,0],lo[:,1]]|grid[hi[:,0],hi[:,1]]|((hi-lo).max(1)>1);near[a:a+(1<<20)]=m&(l>1e-4)&(np.abs(n[:,2])>.6*l)
        s.t=T[near].astype(np.float64);s.x=X[near];s.n=np.cross(s.t[:,1]-s.t[:,0],s.t[:,2]-s.t[:,0]);lo=np.floor(s.t[:,:,:2].min(1)/8).astype(int);hi=np.floor(s.t[:,:,:2].max(1)/8).astype(int);c=collections.defaultdict(list)
        for i in range(len(s.t)):
            for u in range(lo[i,0],hi[i,0]+1):
                for v in range(lo[i,1],hi[i,1]+1): c[u,v].append(i)
        s.c={k:np.array(v,np.int32) for k,v in c.items()}
    def at(s,x,y,z):
        """name of the texture on top there, near height z"""
        i=s.c.get((math.floor(x/8),math.floor(y/8)))
        if i is None: return ''
        t=s.t[i];a,b,c=t[:,0],t[:,1],t[:,2];f=lambda p,q:(q[:,0]-p[:,0])*(y-p[:,1])-(q[:,1]-p[:,1])*(x-p[:,0]);d,e,g=f(a,b),f(b,c),f(c,a);j=i[((d>=0)&(e>=0)&(g>=0))|((d<=0)&(e<=0)&(g<=0))]
        if not len(j): return ''
        n=s.n[j];h=s.t[j,0,2]-((x-s.t[j,0,0])*n[:,0]+(y-s.t[j,0,1])*n[:,1])/n[:,2];o=(h<z+1.2)&(h>z-1.5);return s.names[s.x[j[int(np.argmax(np.where(o,h,-1e9)))]]] if o.any() else ''
MEDIAN=('pavemiddirt_law','vegaspavement2_256','kbpavement_test')                                      # the raised strips between two carriageways that are not green
def medians(S,P):
    """short ways from one one-way carriageway to another: [[nodes]]"""
    one=lambda k: any((w[0]==0)!=(w[1]==0) for w in S[k]['ways'].values())
    C=[];seen=set()
    for a in P:
        if not one(a) or len(S[a]['ways'])<3: continue
        for b in S[a]['ways']:
            w=S[a]['ways'][b]
            if b not in P or (w[0]==0)!=(w[1]==0): continue
            ch=[a,b]
            while len(S[ch[-1]]['ways'])==2 and math.dist(P[a],P[ch[-1]])<40: ch.append(next(x for x in S[ch[-1]]['ways'] if x!=ch[-2]))
            e=ch[-1]
            if e in P and all(k in P for k in ch) and one(e) and len(S[e]['ways'])>=3 and math.dist(P[a],P[e])<40 and (min(a,e),max(a,e)) not in seen: seen.add((min(a,e),max(a,e)));C.append(ch)
    print('links between two carriageways',len(C),flush=True)
    return C
def sort(bad,most=35.):
    """golf course: all of it; a piece of at most 35 m between two roads: a strip or a lawn; anything longer is a track through a meadow, as San Andreas has them, and stays"""
    golf=[b for b in bad if b[5].startswith('golf')];rest=[b for b in bad if not b[5].startswith('golf')];of=collections.defaultdict(list)
    for i,b in enumerate(rest): of[tuple(b[0])].append(i);of[tuple(b[1])].append(i)
    seen=set();short=[]
    for i in range(len(rest)):
        if i in seen: continue
        q=[i];seen.add(i)
        for j in q:
            for k in rest[j][:2]:
                for m in of[tuple(k)]:
                    if m not in seen: seen.add(m);q.append(m)
        if sum(rest[j][3] for j in q)<=most: short+=[rest[j] for j in q]
    json.dump(dict(golf=[b[:2] for b in golf],strips=[b[:2] for b in short]),open(OUT,'w'));print('golf',len(golf),'strips',len(short),'tracks that stay',len(rest)-len(short));print([(b[4],b[3],b[5]) for b in short][:40])
if __name__=='__main__':
    t0=time.time();import sa_roads;S,_,_=sa_roads.load();off=(1800.,5600.,.3);P={k:tuple(a+b for a,b in zip(v['at'],off)) for k,v in S.items() if not v['boat']}
    E=sorted({(min(a,b),max(a,b)) for a in P for b in S[a]['ways'] if b in P and a!=b});g=Seen(np.array([[(1-f)*P[a][i]+f*P[b][i] for i in(0,1)] for a,b in E for f in(0,.25,.5,.75,1)]));print('links',len(E),'triangles',len(g.t),round(time.time()-t0),flush=True)
    bad=[];green=collections.Counter()
    for a,b in E:
        p,q=P[a],P[b];d=math.dist(p[:2],q[:2]);n=max(2,int(d*2));M=[g.at(*[p[i]+(q[i]-p[i])*k/n for i in(0,1,2)]) for k in range(n+1)];G=[bool(GREEN.search(m)) and not ROAD.search(m) for m in M];L=sum(G)*d/(n+1)
        if L>=1. and S[a]['traffic']<3 and S[b]['traffic']<3: bad.append((a,b,round(d,1),round(L,1),[round(v) for v in p[:2]],[M[i] for i in range(n+1) if G[i]][0]))
        green.update({m for m,x in zip(M,G) if x})
    for c in medians(S,P):
        M=[(a,b,[g.at(*[P[a][i]+(P[b][i]-P[a][i])*k/12 for i in(0,1,2)]) for k in range(13)]) for a,b in zip(c,c[1:])]
        for a,b,m in M:
            t=next((x for x in m if x in MEDIAN),None)
            if t: d=math.dist(P[a][:2],P[b][:2]);bad.append((min(a,b),max(a,b),round(d,1),round(d*sum(x in MEDIAN for x in m)/13,1),[round(v) for v in P[a][:2]],t))
    json.dump(bad,open(OUT+'.study','w'));sort(bad)
