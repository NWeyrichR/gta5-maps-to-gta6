"""curb.py: room between the lanes of San Andreas' streets and the kerb, measured on the map's collision (step up or drop of more than 7 cm, or a wall). study: prints the distances"""
import sys,pickle,math,random,collections
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
import numpy as np
W='D:/SADLC/work/'
class Ground:
    """height of the topmost collision near z, looked up by cells of 8 m"""
    def __init__(s):
        t=np.concatenate([q[3] for q in pickle.load(open(W+'whole/colsoup.pickle','rb'))]).astype(np.float64);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);k=(l>1e-4)&(np.abs(n[:,2])>.5*l);s.t=t[k];s.n=n[k]
        lo=np.floor(s.t[:,:,:2].min(1)/8).astype(int);hi=np.floor(s.t[:,:,:2].max(1)/8).astype(int);one=(lo==hi).all(1);s.c=collections.defaultdict(list)
        for i in range(len(s.t)):
            for u in range(lo[i,0],hi[i,0]+1):
                for v in range(lo[i,1],hi[i,1]+1): s.c[u,v].append(i)
        s.c={k:np.array(v,np.int32) for k,v in s.c.items()}
    def z(s,x,y,z,up=.6,down=1.2):
        i=s.c.get((int(x//8),int(y//8)))
        if i is None: return None
        t=s.t[i];a,b,c=t[:,0],t[:,1],t[:,2];f=lambda p,q: (q[:,0]-p[:,0])*(y-p[:,1])-(q[:,1]-p[:,1])*(x-p[:,0])
        d,e,g=f(a,b),f(b,c),f(c,a);k=((d>=-1e-6)&(e>=-1e-6)&(g>=-1e-6))|((d<=1e-6)&(e<=1e-6)&(g<=1e-6))
        if not k.any(): return None
        n=s.n[i][k];h=a[k][:,2]-((x-a[k][:,0])*n[:,0]+(y-a[k][:,1])*n[:,1])/n[:,2];h=h[(h<z+up)&(h>z-down)];return h.max() if len(h) else None
    def kerb(s,x,y,z,dx,dy,far=16.,step=.2):
        """metres from here along (dx,dy) to the kerb -> (metres, height just before it) or None"""
        h=s.z(x,y,z)
        if h is None: return None
        r=0.
        while r<far:
            r+=step;q=s.z(x+dx*r,y+dy*r,h)
            if q is None or abs(q-h)>.07: return r-step,h
            h=q
        return None
def ground():
    import os
    f=W+'life/curb-ground.pickle'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    g=Ground();pickle.dump(g,open(f,'wb'));return g
if __name__=='__main__':
    import time;t0=time.time();import curb;g=curb.ground();print("ground",round(time.time()-t0),'s');import roadnet
    N,W_,_=roadnet.network((1800.,5600.,.3));random.seed(3);c=collections.defaultdict(list);miss=collections.Counter();E=[(a,b) for a in N for b in N[a].ways if N[a].klass==3 and roadnet.roads._lanes(N[a].ways[b])[0]]
    for a,b in random.sample(E,2500):
        p,q=N[a].at,N[b].at;d=math.dist(p[:2],q[:2])
        if d<8: continue
        u=((q[0]-p[0])/d,(q[1]-p[1])/d);to,back=roadnet.roads._lanes(N[a].ways[b]);m=[(x+y)/2 for x,y in zip(p,q)];k=g.kerb(m[0],m[1],m[2]+.3,u[1],-u[0]);miss[(to,back),k is None]+=1
        if k: c[to,back].append(k[0])
    for k,v in sorted(c.items()): print('lanes',k,'n',len(v),'no kerb',miss[k,True],'metres middle->kerb pct 5..95',np.round(np.percentile(v,[5,25,50,75,95]),1))
