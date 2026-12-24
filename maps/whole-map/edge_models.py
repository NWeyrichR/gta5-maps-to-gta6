"""edge_models.py x0 y0 x1 y1 zlo zhi area (GTA VI coordinates): models of the export with triangles in that box, with the map they come from"""
import sys,glob,collections
from concurrent.futures import ProcessPoolExecutor
x0,y0,x1,y1,z0,z1=map(float,sys.argv[1:7]);a,b=int(((x0+x1)/2+800)//200),int(((y0+y1)/2-9350)//200)
def one(f):
    C=collections.defaultdict(lambda:[0,1e9,1e9,-1e9,-1e9]);e=''
    for l in open(f):
        if l[0]=='e': e=l[2:].strip()
        elif l[0]=='v':
            q=l.split(' ',4);x=float(q[1])-800;y=float(q[2])+9350;z=float(q[3])
            if x0<=x<=x1 and y0<=y<=y1 and z0<=z<=z1: c=C[e];c[0]+=1;c[1]=min(c[1],x);c[2]=min(c[2],y);c[3]=max(c[3],x);c[4]=max(c[4],y)
    return dict(C)
if __name__=='__main__':
    with ProcessPoolExecutor(3) as p:
        for d in p.map(one,sorted(glob.glob(f'D:/GTAV/extract/{sys.argv[7]}?/tiles/{a}_{b}.txt'))):
            for k,c in sorted(d.items(),key=lambda t:-t[1][0]): print(c[0],k,[round(x) for x in c[1:]])
