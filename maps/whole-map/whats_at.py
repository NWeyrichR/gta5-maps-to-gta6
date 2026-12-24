"""whats_at.py X Y Z0 Z1 [radius] (GTA VI coordinates): the models and materials whose triangles stand there, in the full tiles and in the far models"""
import sys,glob,collections
X,Y,Z0,Z1=map(float,sys.argv[1:5]);R=float(sys.argv[5]) if len(sys.argv)>5 else 3.;x,y=X+800,Y-9350;a,b=int(x//200),int(y//200);D='D:/GTAV/'
for f in sorted(glob.glob(f'{D}extract/beach?/tiles/{a}_{b}.txt'))+[D+'extract/beach_lod/mesh.txt',D+'extract/beach_slod/mesh.txt']:
    e=g='';V=[];C=collections.Counter()
    for l in open(f):
        c=l[0]
        if c=='e': e=l.split()[1]
        elif c=='g': g=l.strip()[:90];V=[]
        elif c=='v': V.append(tuple(map(float,l.split()[1:4])))
        elif c=='f':
            t=[V[int(i)] for i in l.split()[1:4]];z=[p[2]-28 for p in t]
            if min(p[0] for p in t)<=x+R and max(p[0] for p in t)>=x-R and min(p[1] for p in t)<=y+R and max(p[1] for p in t)>=y-R and max(z)>=Z0 and min(z)<=Z1: C[e,g]+=1
    for k,n in C.most_common(12): print(f[16:44],n,*k)
