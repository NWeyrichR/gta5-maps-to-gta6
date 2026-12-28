"""t_ray.py x y z [name] [n]: the player goes to a place of the game; rays there against the same rays in San Andreas' own collision"""
from whole import *
import subprocess
M='D:/VDLC/mods/'
def order(lines,wait,end):
    p=os.path.getsize(M+'vdlc.log');open(M+'o.tmp','w').write('\n'.join(lines)+'\n');os.replace(M+'o.tmp',M+'vdlc_do.txt');t=time.time()
    while time.time()-t<wait:
        time.sleep(.3);b=open(M+'vdlc.log','rb');b.seek(p);b=b.read().decode('latin1')
        if end(b): return b
    return b
def soup(x,y,r):
    pk=B+'colsoup.pickle'
    if os.path.exists(pk): Q=pickle.load(open(pk,'rb'))
    else:
        d=data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');C={}
        for f in g.d:
            if f.endswith('.col'):
                for c in cols(g.get(f)): C[c[0]]=c
        Q=[]
        for k in d['near']:
            p=P[k];c=C.get(D[p[0]][0])
            if c is None: continue
            R=turn(p[5:9]);at0=np.array(p[2:5])+OFF;at=lambda v:np.asarray(v,float).reshape(-1,3)@R.T+at0;T=[];K=[]
            if len(c[6]): v=at(c[5]);T.append(v[np.asarray(c[6]).reshape(-1,3)[:,::-1]]);K+=[0]*len(T[-1])
            for lo,hi,_ in c[4]: v=at([[(lo,hi)[b>>q&1][q] for q in range(3)] for b in range(8)]);T.append(v[CUBE]);K+=[1]*12
            if T: T=np.concatenate(T).astype(np.float32);Q.append((D[p[0]][0],T.min((0,1)),T.max((0,1)),T,np.array(K,np.int8)))
        pickle.dump(Q,open(pk,'wb'))
    q=[(n,T,K) for n,lo,hi,T,K in Q if lo[0]<x+r and hi[0]>x-r and lo[1]<y+r and hi[1]>y-r]
    return [n for n,T,K in q for _ in T],np.concatenate([T for _,T,_ in q]).astype(float),np.concatenate([K for *_,K in q])
def shoot(T,a,b):
    d=b-a;e1=T[:,1]-T[:,0];e2=T[:,2]-T[:,0];p=np.cross(d,e2);det=(e1*p).sum(1);ok=np.abs(det)>1e-12;i=np.where(ok,1/np.where(ok,det,1),0);s=a-T[:,0];u=(s*p).sum(1)*i;q=np.cross(s,e1);v=(d*q).sum(1)*i;t=(e2*q).sum(1)*i
    t=np.where(ok&(u>=0)&(v>=0)&(u+v<=1)&(t>1e-4)&(t<=1),t,9);k=int(t.argmin());return (t[k]*np.linalg.norm(d),k,det[k]>0) if t[k]<9 else (None,-1,None)
if __name__=='__main__':
    x,y,z=map(float,sys.argv[1:4]);name=sys.argv[4] if len(sys.argv)>4 else '';n=int(sys.argv[5]) if len(sys.argv)>5 else 300
    N,T,K=soup(x,y,90);rng=np.random.default_rng(1)
    if z<900: order(['time 12',f'jump {x} {y} {z} 0 1'],14,lambda b:False)
    x,y,z=map(float,open(M+'vdlc_at.txt').read().split()[:3]);R=[]
    for i in range(n):
        a=np.array([x+rng.uniform(-60,60),y+rng.uniform(-60,60),0.]);w=i%3
        if w<2: hi=a+[0,0,z+80];t,k,_=shoot(T,hi,a+[0,0,z-60]);g=hi[2]-t if t else z
        if w==0: R.append(('down',a+[0,0,z+80],a+[0,0,z-60]))
        elif w==1: R.append(('up',a+[0,0,g-.4],a+[0,0,g+80]))              # from just under the topmost surface: is it solid from behind?
        else: f=rng.uniform(0,6.283);c=np.array([x+rng.uniform(-40,40),y+rng.uniform(-40,40),z+1.]);R.append(('level',c,c+[60*math.cos(f),60*math.sin(f),0]))
    R=[(w,np.round(a,3),np.round(b,3)) for w,a,b in R]
    b=order(['ray '+' '.join('%.3f'%v for v in (*a,*b)) for _,a,b in R],40,lambda b:b.count('\nray ')+b.startswith('ray ')>=n)
    L=re.findall(r'^ray (\S+) (\S+) (\S+) (\S+) (\S+) (\S+) \| (\d+) hit (\d+) at \((\S+), (\S+), (\S+)\)',b,re.M);print(name,'at %.1f %.1f %.1f'%(x,y,z),'triangles',len(T),'answers',len(L))
    S=collections.defaultdict(collections.Counter);bad=collections.Counter();ex=[]
    for (w,a,b_),l in zip(R,L):
        t,k,front=shoot(T,a,b_);h=np.linalg.norm(np.array(list(map(float,l[8:11])))-a) if l[7]=='1' else None
        if t is None: r='both nothing' if h is None else 'game only'
        elif h is None or h>t+.25: r='MISSING %s %s'%(('mesh','box')[K[k]],'front' if front else 'back')
        elif h<t-.25: r='game earlier'
        else: r='same'
        S[w][r]+=1
        if r[0]=='M': bad[N[k]]+=1;ex.append((w,N[k],np.round(a,1).tolist(),round(t,1),h and round(float(h),1)))
        if r in('game only','game earlier'): ex.append((r,w,np.round(a,1).tolist(),t and round(t,1),round(float(h),1)))
    for w in S: print('  ',w,dict(S[w]))
    print('   missing in',bad.most_common(8));[print('     ',e) for e in ex[:6]]
