"""hole_map.py x0 y0 x1 y1 zlo zhi [step] (GTA VI coordinates; SPLIT=folder): draws where the collision has a floor between two heights: # floor, . none. North is up"""
import sys,os;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
x0,y0,x1,y1,zl,zh=map(float,sys.argv[1:7]);st=float(sys.argv[7]) if len(sys.argv)>7 else 2;S=os.environ.get('SPLIT','D:/GTAV/out/vb/split');P=[]
for a in range(int((x0+800)//200)-1,int((x1+800)//200)+2):
    for b in range(int((y0-9350)//200)-1,int((y1-9350)//200)+2):
        f=f'{S}/{a}_{b}.npy'
        if os.path.exists(f):
            v=np.load(f,mmap_mode='r')['v'].astype('f8');lo,hi=v.min(1),v.max(1);P.append(v[(lo[:,0]<x1)&(hi[:,0]>x0)&(lo[:,1]<y1)&(hi[:,1]>y0)&(lo[:,2]<zh)&(hi[:,2]>zl)])
v=np.concatenate(P);X=np.arange(x0+.137,x1,st);Y=np.arange(y1-.137,y0,-st)
print(len(v),'triangles; x from',x0,'step',st)
p,q,r=v[:,0],v[:,1],v[:,2];D=(q[:,1]-r[:,1])*(p[:,0]-r[:,0])+(r[:,0]-q[:,0])*(p[:,1]-r[:,1]);k=abs(D)>1e-6;p,q,r,D=p[k],q[k],r[k],D[k]
for y in Y:
    s=''
    for x in X:
        u=((q[:,1]-r[:,1])*(x-r[:,0])+(r[:,0]-q[:,0])*(y-r[:,1]))/D;w=((r[:,1]-p[:,1])*(x-r[:,0])+(p[:,0]-r[:,0])*(y-r[:,1]))/D;z=u*p[:,2]+w*q[:,2]+(1-u-w)*r[:,2]
        s+='#' if ((u>=0)&(w>=0)&(u+w<=1)&(z>=zl)&(z<=zh)).any() else '.'
    print(f'{y:8.0f}',s)
