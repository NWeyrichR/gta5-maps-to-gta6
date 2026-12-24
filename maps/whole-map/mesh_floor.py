"""mesh_floor.py zlo zhi area x,y [x,y ...] (GTA VI coordinates): which exported models have a surface above that point between two heights. Heights in the export files are 28 more than in the world"""
import sys,glob
z0,z1=float(sys.argv[1])+28,float(sys.argv[2])+28;P=[tuple(map(float,s.split(','))) for s in sys.argv[4:]];a=int((P[0][0]+800)//200);b=int((P[0][1]-9350)//200);k=int(sys.argv[3][-1]);f=f'D:/GTAV/extract/{sys.argv[3][:-1]}{k}/tiles/{a}_{b}.txt'
Q=[(x+800,y-9350) for x,y in P];e=g='';V=[];R=set()
for l in open(f):
    c=l[0]
    if c=='v': q=l.split(' ',4);V.append((float(q[1]),float(q[2]),float(q[3])))
    elif c=='f':
        i=l.split();p,q,r=V[int(i[1])],V[int(i[2])],V[int(i[3])]
        for n,(x,y) in enumerate(Q):
            if min(p[0],q[0],r[0])<=x<=max(p[0],q[0],r[0]) and min(p[1],q[1],r[1])<=y<=max(p[1],q[1],r[1]):
                d=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1])
                if abs(d)<1e-9: continue
                u=((q[1]-r[1])*(x-r[0])+(r[0]-q[0])*(y-r[1]))/d;w=((r[1]-p[1])*(x-r[0])+(p[0]-r[0])*(y-r[1]))/d
                if u>=0 and w>=0 and u+w<=1:
                    z=u*p[2]+w*q[2]+(1-u-w)*r[2]
                    if z0<=z<=z1: R.add((P[n],round(z-28,1),e,g))
    elif c=='g': g=' '.join(l.split()[1:3]);V=[]
    elif c=='e': e=' '.join(l.split()[1:])
for r in sorted(R): print(*r)
