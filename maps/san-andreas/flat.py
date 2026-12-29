"""flat.py: which parts of San Andreas' models are decals: see-through (by the picture or by the colour of their corners) and lying close over another surface.
San Andreas has no word for it. Result work/whole/flat.json: {model: [textures]}; whole.py draws them with GTA VI's own decal material, without a shadow"""
import sys
from whole import *
NEAR=.35;STEP=8.
NOT=re.compile('fence|ivy|plant|metal|steel|drum|girder|partition|pipe|bball|fall1|wall|barn|goldengate')          # gratings, leaves and such lie close over things too
def candidates():
    """[(model, texture, triangles in the world of one placement)] of the see-through parts"""
    d=data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');f=np.load(B+'mapseen.npz');alpha={str(n) for n,c in zip(f['names'],f['colour']) if c[3]<.998};o=[];first={}
    for k in d['near']: first.setdefault(P[k][0],k)
    for i,k in first.items():
        p=P[k];m=D[i][0]
        if p[4]>900: continue
        try: parts=clump(g.get(m+'.dff'))
        except Exception: continue
        T=collections.defaultdict(list)
        for n,F,q in parts:
            if not len(q['tri']) or re.search(r'_dam$|_vlo$',n): continue
            F=F if D[i][5] else np.eye(4);v=((np.c_[q['pos'],np.ones(len(q['pos']))]@F)[:,:3])@turn(p[5:9]).T+np.array(p[2:5])+np.array([1800,5600,0.])
            low=q['col'][:,3][q['tri']].min(1)<250 if q['col'] is not None else np.zeros(len(q['tri']),bool)
            for a in np.unique(q['tm']):
                t=q['mats'][a]['tex'] or '';w=(q['tm']==a)&(low|(t in alpha))
                if w.any(): T[t].append(v[q['tri'][w]])
        o+=[(m,t,np.concatenate(v)) for t,v in T.items()]
    return o
def study():
    t0=time.time();C=candidates();say(len(C),'see-through parts');f=np.load(B+'mapseen.npz');S=f['tri'];solid=f['colour'][f['tex']][:,3]>=.998
    pts=[];own=[];wt=[];up=[]
    for i,(m,t,v) in enumerate(C):
        n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);a=np.linalg.norm(n,axis=1)/2;z=np.abs(n[:,2])/np.maximum(2*a,1e-9);q=np.argsort(-a)[:60]
        pts.append(v[q].mean(1));own.append(np.full(len(q),i));wt.append(a[q]);up.append(z[q])
    pts,own,wt,up=map(np.concatenate,(pts,own,wt,up));code=lambda x,y: (np.floor(x/STEP).astype(np.int64)+4000)*10000+np.floor(y/STEP).astype(np.int64)
    need=np.unique(code(pts[:,0],pts[:,1]));n=np.cross(S[:,1]-S[:,0],S[:,2]-S[:,0]);S=S[solid&(np.abs(n[:,2])>.4*np.linalg.norm(n,axis=1))];lo=np.floor(S[:,:,:2].min(1)/STEP).astype(int);hi=np.floor(S[:,:,:2].max(1)/STEP).astype(int);sp=(hi-lo).max(1);L=[];K=[]
    for dx in range(0,min(40,sp.max())+1):
        for dy in range(0,min(40,sp.max())+1):
            w=np.nonzero((lo[:,0]+dx<=hi[:,0])&(lo[:,1]+dy<=hi[:,1]))[0]
            if not len(w): continue
            c=(lo[w,0]+dx+4000).astype(np.int64)*10000+lo[w,1]+dy;b=np.isin(c,need);L.append(w[b]);K.append(c[b])
    L=np.concatenate(L);K=np.concatenate(K);o=np.argsort(K,kind='stable');L,K=L[o],K[o];say(len(L),'solid triangles near them');close=np.zeros(len(pts),bool);pc=code(pts[:,0],pts[:,1]);a=np.searchsorted(K,pc);b=np.searchsorted(K,pc,'right')
    for i in range(len(pts)):
        t=S[L[a[i]:b[i]]]
        if not len(t): continue
        x,y,z=pts[i];p,q,r=t[:,0],t[:,1],t[:,2];d=(q[:,1]-r[:,1])*(p[:,0]-r[:,0])+(r[:,0]-q[:,0])*(p[:,1]-r[:,1]);d=np.where(np.abs(d)<1e-9,1e-9,d)
        u=((q[:,1]-r[:,1])*(x-r[:,0])+(r[:,0]-q[:,0])*(y-r[:,1]))/d;v=((r[:,1]-p[:,1])*(x-r[:,0])+(p[:,0]-r[:,0])*(y-r[:,1]))/d;w=(u>-.01)&(v>-.01)&(u+v<1.01);h=z-(u*p[:,2]+v*q[:,2]+(1-u-v)*r[:,2])[w];close[i]=((h>-.06)&(h<NEAR)).any()
    W=np.bincount(own,wt);N=np.bincount(own,wt*(close&(up>.5)));U=np.bincount(own,wt*(up>.5));return C,N/np.maximum(W,1e-9),U/np.maximum(W,1e-9),W
if __name__=='__main__':
    C,near,level,area=study();R=collections.defaultdict(list);c=collections.Counter();no=collections.Counter()
    for (m,t,_),n,l,a in zip(C,near,level,area):
        if n>.6 and not NOT.search(t): R[m].append(t);c[t]+=1
        elif l>.8: no[t]+=1
    json.dump(R,open(B+'flat.json','w'));say(len(R),'models with decals');print('decals',c.most_common(110));print('level but in the air',no.most_common(50))
