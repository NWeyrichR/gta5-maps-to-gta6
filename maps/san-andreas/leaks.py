"""leaks.py : what of each room can be seen from the street without looking through its doorway. From places before and beside the door a ray goes to every triangle of the room that faces it;
one that does not cross the opening and meets nothing of the street leaks. Some of those can be seen through the doorway too"""
import sys;ARGS=sys.argv[1:];sys.argv=['x']
from interiors import *
import entrances
PTS=np.array([[1/3,1/3,1/3],[.9,.05,.05],[.05,.9,.05],[.05,.05,.9],[.48,.48,.04],[.04,.48,.48],[.48,.04,.48]])
def tris(name,CAST,g,todo=None):
    """todo: {piece: triangles to be made small} -> all triangles, (piece, number)"""
    q=I_[name];Q,z=own_space(q);T=[];W=[]
    for i,(p,mo) in enumerate(CAST[name]):
        if todo is not None and i not in todo: continue
        M=turn(p[5:9]);n=0
        for _,F,k in mesh_of(name,p,mo,g):
            t=((np.asarray(k['pos'])@M.T+np.array(p[2:5])-z)@Q.T)[np.asarray(k['tri'])];T.append(t);W+=[(i,n+j) for j in range(len(t))];n+=len(t)
    return np.concatenate(T),np.array(W)
def angles(v,cam): d=v-cam;return np.arctan2(d[...,0],-d[...,1]),np.arctan2(d[...,2],np.hypot(d[...,0],d[...,1]))
def blocked(cam,P,T,both=False):
    """does a triangle that shows its face to the eye stand before the point? The triangles are sorted by direction first"""
    o=np.zeros(len(P),bool)
    if not len(P) or not len(T): return o
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0])
    if not both: T=T[(n*(T[:,0]-cam)).sum(1)<0]
    a,e=angles(T,cam);wide=(np.ptp(a,axis=1)>math.pi)|(np.hypot(*(T[...,:2]-cam[:2]).transpose(2,0,1)).min(1)<1.5);a0,a1=np.where(wide,-9,a.min(1)),np.where(wide,9,a.max(1));pa,_=angles(P,cam);N=90;b=np.clip(((pa+math.pi)/(2*math.pi)*N).astype(int),0,N-1)
    for k in np.unique(b):
        lo=-math.pi+2*math.pi*k/N;hi=lo+2*math.pi/N;t=T[(a0<=hi)&(a1>=lo)]
        if not len(t): continue
        w=np.flatnonzero(b==k);e1,e2=t[:,1]-t[:,0],t[:,2]-t[:,0];s_=cam-t[:,0];q=np.cross(s_,e1);tn=(e2*q).sum(1)
        for x in range(0,len(w),600):
            c=w[x:x+600];d=P[c]-cam;p=np.cross(d[:,None],e2[None]);det=(e1[None]*p).sum(2);u=(s_[None]*p).sum(2)/det;v=d@q.T/det;r=tn[None]/det;o[c]=((np.abs(det)>1e-9)&(u>=-1e-3)&(v>=-1e-3)&(u+v<=1.001)&(r>.001)&(r<.997)).any(1)
    return o
EYES=[(x,y,1.7) for x,y in((0,2),(0,5),(-4,3),(4,3),(-9,5),(9,5),(-3,12),(3,12),(0,20),(-16,8),(16,8),(-12,18),(12,18),(-7,1.5),(7,1.5),(-25,14),(25,14))]+[(-6,8,4.5),(6,8,4.5)]
def opening(S,h,hi):
    """how far the hole in the house really reaches around the doorway: many are wider or higher than the way in -> x from, x to, top"""
    X=np.arange(-9,9.01,.15);Z=np.arange(.3,6.1,.15);g=np.array([[x,-.45,z] for z in Z for x in X]);free=np.ones(len(g),bool)
    for y in(.6,):                                         # straight through the wall, from just before it
        for k,p in enumerate(g):
            t=entrances.hit(S,np.array([p[0],y,p[2]]),np.array([0,-1.,0]));free[k]=not(t<y+.45).any()
    f=free.reshape(len(Z),len(X));c=len(X)//2;row=f[(Z>.9)&(Z<1.9)].mean(0)>.7
    if not row[c]: return -h,h,hi
    a=b=c
    while a>0 and row[a-1]: a-=1
    while b<len(X)-1 and row[b+1]: b+=1
    if a==0 or b==len(X)-1: return -h,h,hi                 # no end: not a hole in a wall
    col=f[:,max(a,c-3):min(b,c+3)+1].mean(1)>.7;k=int(np.searchsorted(Z,1.4))
    while k<len(Z)-1 and col[k+1]: k+=1
    return min(X[a]-.1,-h),max(X[b]+.1,h),max(Z[k]+.1,hi)
NEAR=[(0,2,1.7),(0,5,1.7),(-1.5,3,1.7),(1.5,3,1.7),(-1.5,6,1.7),(1.5,6,1.7),(0,7,2.2)]     # where the camera can be while the player stands right before the door (doors.rs: |x| < 1.6, y < 4)
def buried(cam,S,n):
    """does the eye stand inside something? Then nearly every look first meets the back of a face"""
    r=np.random.default_rng(1);b=h=0
    for _ in range(150):
        d=r.normal(size=3);d[2]=abs(d[2])*.5;d/=np.linalg.norm(d);t=entrances.hit(S,cam,d);k=int(np.argmin(t))
        if np.isfinite(t[k]): h+=1;b+=n[k]@d>0
    return h>40 and b>.8*h
def test(T,S,l_,h,hi):
    """-> leaks into the street, seen through the door from right before it, leaks even from there, area"""
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);m=np.cross(S[:,1]-S[:,0],S[:,2]-S[:,0]);leak=np.zeros(len(T),bool);nS,nL=np.zeros((2,len(T)));X=np.einsum('pk,tkc->tpc',PTS,T)
    for e in dict.fromkeys(NEAR+EYES):
        cam=np.array(e,float);door=np.array([[0,1.2,1.4]])
        if e[1]>2 and blocked(cam,door,S,True)[0]: continue                    # this eye stands behind something
        if buried(cam,S,m): continue
        f=(n*(T[:,0]-cam)).sum(1)<0;v=X-cam;t=-cam[1]/v[...,1];x=cam[0]+v[...,0]*t;z=cam[2]+v[...,2]*t;thru=(X[...,1]<0)&(x>l_)&(x<h)&(z>0)&(z<hi);near=e in NEAR
        if near:                                                       # how much of it shows through the opening, unhidden by the room itself or not
            nS+=f*thru.mean(1)
        w=(f&(near|~leak))[:,None]&~thru;a,b=np.nonzero(w)
        if len(a): g=~blocked(cam,X[a,b],S);leak[a[g]]=True;nL+=near*np.bincount(a[g],minlength=len(T))/len(PTS)
    return leak,nS>0,nL>4*nS,np.linalg.norm(n,axis=1)/2
def street_of(i):
    """-> the door, the triangles of the street around it in the doorway's space"""
    np.seterr(all='ignore');q=json.load(open(IN+'doors.json'))[i];d=airport.data();A=entrances.Near([d['P'][k] for k in d['near']],d['D'],Both())
    a=math.radians(q['deg']);R=np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]]);o=np.array(q['sa']);gone={(m,round(x,1),round(y,1)) for m,x,y,z in q['gone']};S=[];dark=whole.black()
    for k,t in A.around(o,60.):
        p=A.P[k];m=A.D[p[0]][0]
        if (m,round(p[2],1),round(p[3],1)) in gone or m=='carls_faux': continue
        if m in dark: c=np.round(((t-np.array(p[2:5]))@turn(p[5:9])).mean(1)*100).astype(int);t=t[[tuple(x) not in dark[m] for x in c.tolist()]]
        S.append((t-o)@R.T)
    return q,np.concatenate(S)
def one(i):
    g=Inner();CAST=pickle.load(open(IN+'cast.pickle','rb'));q,S=street_of(i);T,W=tris(q['room'],CAST,g);H=opening(S,q['half'],q['high']);l,s,c,ar=test(T,S,*H);todo=collections.defaultdict(list)
    for e,t in W[l].tolist(): todo[e].append(t)
    if not todo: return i,q['room'],float(ar.sum()),0.,0.,0.,{},H,q['half']
    T,W=tris(q['room'],CAST,g,todo);l,s,c,a2=test(T,S,*H);bad=collections.defaultdict(lambda:([],[]));two=l&s&~c           # second list: may stay while the player is right before the door
    for (e,t),b in zip(W[l].tolist(),two[l].tolist()): bad[e][b].append(t)
    return i,q['room'],float(ar.sum()),float(a2[l].sum()),float(a2[l&s&c].sum()),float(a2[two].sum()),{e:(todo[e],*bad[e]) for e in bad},H,q['half']
if __name__=='__main__':
    from multiprocessing import Pool
    N=[int(x) for x in ARGS] or range(len(json.load(open(IN+'doors.json'))))
    with Pool(7) as p: R=sorted(p.imap_unordered(one,N),key=lambda r:r[0])
    if not ARGS: json.dump([(r[0],r[1],r[6]) for r in R],open(IN+'leaks.json','w'))
    for r in R: print('%3d %-9s room %6.0f m2, leaks %6.1f, lost in the view through the door %6.1f, kept right before it %6.1f, in %d pieces | hole %.1f..%.1f, %.1f high, way in +-%.1f'%(*r[:6],len(r[6]),*r[7],r[8]))
