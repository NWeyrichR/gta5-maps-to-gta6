"""wall_between.py x0 y0 x1 y1 z (GTA VI coordinates): what of the collision a straight line at that height goes through"""
import sys,os;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
x0,y0,x1,y1,z=map(float,sys.argv[1:6]);A=np.array([x0,y0,z]);D=np.array([x1-x0,y1-y0,0.]);S='D:/GTAV/out/vb/split';H=[]
a=int(((x0+x1)/2+800)//200);b=int(((y0+y1)/2-9350)//200)
for i in(a-1,a,a+1):
    for j in(b-1,b,b+1):
        f=f'{S}/{i}_{j}.npy'
        if not os.path.exists(f): continue
        m=np.load(f,mmap_mode='r');v=m['v'].astype('f8');lo,hi=v.min(1),v.max(1);k=(lo[:,0]<=max(x0,x1))&(hi[:,0]>=min(x0,x1))&(lo[:,1]<=max(y0,y1))&(hi[:,1]>=min(y0,y1))&(lo[:,2]<=z)&(hi[:,2]>=z);v=v[k];cf=m['cf'][k]
        e1=v[:,1]-v[:,0];e2=v[:,2]-v[:,0];p=np.cross(D,e2);d=(e1*p).sum(1);g=abs(d)>1e-9;v,e1,e2,p,d,cf=v[g],e1[g],e2[g],p[g],d[g],cf[g]
        t=A-v[:,0];u=(t*p).sum(1)/d;q=np.cross(t,e1);w=(q@D)/d;s=(e2*q).sum(1)/d
        for n in np.flatnonzero((u>=0)&(w>=0)&(u+w<=1)&(s>=0)&(s<=1)): H.append((s[n],hex(cf[n])))
for s,c in sorted(H): print('at %.1f %.1f'%(x0+s*D[0],y0+s*D[1]),'kind',c)
print(len(H),'walls')
