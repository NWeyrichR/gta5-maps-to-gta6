"""sunken.py: ground of San Andreas below the level of the sea where its own water.dat has no water (car parks under police stations, underpasses, storm drains): there the sea of GTA VI must be cut out.
-> work/sunken.pickle: a grid of 2 m, and a list of the places"""
import pickle,sys
import numpy as np
import collections
W='D:/SADLC/work/';OFF=(1800,5600,.3);SEA=.3;S=2.;LO=(-1300,2500);N=3150              # our world: 6300 m from LO
def water():
    """where San Andreas has its sea, as a grid"""
    m=np.zeros((N,N),bool)
    for l in open('E:/SteamLibrary/steamapps/common/Grand Theft Auto San Andreas/data/water.dat').read().split('\n')[1:]:
        v=[float(x) for x in l.split()]
        if len(v)<22: continue
        p=np.array([v[7*i:7*i+3] for i in range(len(v)//7)])
        if abs(p[:,2]).max()>.5: continue
        x=(p[:,0]+OFF[0]-LO[0])/S;y=(p[:,1]+OFF[1]-LO[1])/S;a,b,c,d=[int(round(t)) for t in(max(x.min(),0),max(y.min(),0),min(x.max(),N),min(y.max(),N))]
        if c<=a or d<=b: continue
        if len(p)==4: m[b:d,a:c]=1
        else:
            X,Y=np.meshgrid(np.arange(a,c)+.5,np.arange(b,d)+.5);q=list(zip(x,y));f=lambda i,j:(q[j][0]-q[i][0])*(Y-q[i][1])-(q[j][1]-q[i][1])*(X-q[i][0]);e=[f(0,1),f(1,2),f(2,0)];m[b:d,a:c]|=((e[0]>=0)&(e[1]>=0)&(e[2]>=0))|((e[0]<=0)&(e[1]<=0)&(e[2]<=0))
    return m
def low():
    """lowest walkable ground in each cell, only what lies below the sea"""
    t=np.concatenate([q[3] for q in pickle.load(open(W+'whole/colsoup.pickle','rb'))]).astype(float);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);t=t[(l>1e-4)&(abs(n[:,2])>.5*l)&(t[:,:,2].min(1)<SEA)&(t[:,:,2].min(1)>-80)]
    z=np.full((N,N),9.);print(len(t),'triangles of floor below the sea')
    for a,b,c in t:
        x0,y0=[int(max(0,np.floor((min(a[k],b[k],c[k])-LO[k])/S))) for k in(0,1)];x1,y1=[int(min(N-1,np.ceil((max(a[k],b[k],c[k])-LO[k])/S))) for k in(0,1)]
        if x1<x0 or y1<y0: continue
        X,Y=np.meshgrid(LO[0]+S*(np.arange(x0,x1+1)+.5),LO[1]+S*(np.arange(y0,y1+1)+.5));D=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(D)<1e-9: continue
        u=((b[1]-c[1])*(X-c[0])+(c[0]-b[0])*(Y-c[1]))/D;v=((c[1]-a[1])*(X-c[0])+(a[0]-c[0])*(Y-c[1]))/D;h=u*a[2]+v*b[2]+(1-u-v)*c[2];k=(u>=-.02)&(v>=-.02)&(u+v<=1.02)&(h<SEA+.05);q=z[y0:y1+1,x0:x1+1];q[k]=np.minimum(q[k],h[k])
    return z
if __name__=='__main__':
    w=water();z=low();dry=(z<9)&~w;left={(int(y),int(x)) for y,x in zip(*np.nonzero(dry))};out=[]
    while left:                                                                # places: cells not more than 3 apart
        q=[left.pop()];P=[]
        while q:
            y,x=q.pop();P.append((y,x))
            for i in range(-3,4):
                for j in range(-3,4):
                    if (y+i,x+j) in left: left.remove((y+i,x+j));q.append((y+i,x+j))
        if len(P)*S*S<30: continue
        P=np.array(P);y,x=P[:,0],P[:,1];out.append((len(P)*S*S,LO[0]+S*x.min(),LO[1]+S*y.min(),LO[0]+S*x.max()+S,LO[1]+S*y.max()+S,z[y,x].min()))
    out.sort(reverse=True);print('sea covers %.1f km2 of the grid;'%(w.sum()*S*S/1e6),len(out),'dry places below the sea')
    for q in out[:60]: print('%7.0f m2  x %.0f..%.0f  y %.0f..%.0f  lowest %.1f'%(q[0],q[1],q[3],q[2],q[4],q[5]))
    pickle.dump((dry,w,z,out),open(W+'sunken.pickle','wb'))
