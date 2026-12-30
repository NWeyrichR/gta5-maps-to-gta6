"""roofed.py: for each hole of the sea: how much of the low ground lies open to the sky, and how high the lowest floor above it is"""
import pickle,numpy as np
from sunken import LO,S,N,W
dry,w,z,out=pickle.load(open(W+'sunken.pickle','rb'))
t=np.concatenate([q[3] for q in pickle.load(open(W+'whole/colsoup.pickle','rb'))]).astype(np.float32);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);t=t[(l>1e-4)&(abs(n[:,2])>.3*l)&(t[:,:,2].max(1)>.3)]
lo,hi=t[:,:,:2].min(1),t[:,:,:2].max(1);rng=np.random.default_rng(1)
for l in open('D:/VDLC/mods/vdlc_water.txt'):
    v=l.split()
    if not v or v[0]!='hole': continue
    h=[float(x) for x in v[1:]];y0,x0=int((h[1]-LO[1])/S),int((h[0]-LO[0])/S);k=dry[y0:int((h[3]-LO[1])/S),x0:int((h[2]-LO[0])/S)];Y,X=np.nonzero(k)
    if not len(Y): continue
    q=t[(lo<=h[2:]).all(1)&(hi>=h[:2]).all(1)];s=rng.choice(len(Y),min(60,len(Y)),replace=False);up=[]
    for a in s:
        x,y=LO[0]+S*(X[a]+x0)+1.03,LO[1]+S*(Y[a]+y0)+1.07;c=q[((q[:,:,0].min(1)<=x)&(q[:,:,0].max(1)>=x)&(q[:,:,1].min(1)<=y)&(q[:,:,1].max(1)>=y))];best=99.
        if len(c):
            A,B,C=c[:,0],c[:,1],c[:,2];D=(B[:,1]-C[:,1])*(A[:,0]-C[:,0])+(C[:,0]-B[:,0])*(A[:,1]-C[:,1]);D[abs(D)<1e-6]=1e-6;u=((B[:,1]-C[:,1])*(x-C[:,0])+(C[:,0]-B[:,0])*(y-C[:,1]))/D;v_=((C[:,1]-A[:,1])*(x-C[:,0])+(A[:,0]-C[:,0])*(y-C[:,1]))/D;i=(u>=0)&(v_>=0)&(u+v_<=1);H=(u*A[:,2]+v_*B[:,2]+(1-u-v_)*C[:,2])[i];H=H[H>.6]
            if len(H): best=H.min()
        up.append(best)
    up=np.array(up);g=z[Y[s]+y0,X[s]+x0];r=up<99;print(' '.join(v[1:]),'| %6d m2 low %.1f | open to the sky %3.0f%% | room under the roof %s'%(len(Y)*4,np.median(g),100*(~r).mean(),'%.1f'%np.median((up-g)[r]) if r.any() else '-'))
