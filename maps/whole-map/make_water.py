"""make_water.py: GTA V's water.xml -> out/waterquads.txt, the water people can swim in, for the plugin vc2vi_map (WATER_TABLE).

GTA VI keeps the water of the world in the same table as GTA V: rectangles or right triangles (type 1-4) of one height, in a grid of 512 m cells.
    hole x0 y0 x1 y1                           the stock sea is taken away here
    quad x0 y0 x1 y1 type slope offset z a1 a2 a3 a4 flags    (triangle: the line y = slope * x + offset; flags 41 = inland, 45 = sea)
Every piece stays inside one cell."""
import re,math
DX,DY,DZ=2400,150,0;HOLE=(-1700,-4100,7000,8500)   # the whole map; the ocean is GTA VI's own, only lakes and rivers become pieces
W=open('D:/GTAV/out/0_water.xml').read().split('</WaterQuads>')[0]
def corner(t): return {1:(0,0),2:(0,1),3:(1,1),4:(1,0)}[t]   # the right angle: 0 = low side, 1 = high side (x, y)
def cut(q,axis,c):
    """a piece cut in two at c; a triangle becomes a triangle and a rectangle beside another triangle"""
    x0,y0,x1,y1,t=q;lo,hi=(x0,x1) if axis==0 else (y0,y1)
    if not lo+1e-6<c<hi-1e-6: return [q]
    if t==0: return [(x0,y0,c,y1,0),(c,y0,x1,y1,0)] if axis==0 else [(x0,y0,x1,c,0),(x0,c,x1,y1,0)]
    a=corner(t);f=(c-lo)/(hi-lo);f=1-f if a[axis]==0 else f   # part of the other side that is left at the cut
    if axis==0:
        L=y1-y0;m=y0+L*f if a[1]==0 else y1-L*f;near=(x0,c) if a[0]==0 else (c,x1);far=(c,x1) if a[0]==0 else (x0,c)
        r=(near[0],y0,near[1],m,0) if a[1]==0 else (near[0],m,near[1],y1,0);n=(near[0],m,near[1],y1,t) if a[1]==0 else (near[0],y0,near[1],m,t)
        return [r,n,(far[0],y0,far[1],m,t) if a[1]==0 else (far[0],m,far[1],y1,t)]
    L=x1-x0;m=x0+L*f if a[0]==0 else x1-L*f;near=(y0,c) if a[1]==0 else (c,y1);far=(c,y1) if a[1]==0 else (y0,c)
    r=(x0,near[0],m,near[1],0) if a[0]==0 else (m,near[0],x1,near[1],0);n=(m,near[0],x1,near[1],t) if a[0]==0 else (x0,near[0],m,near[1],t)
    return [r,n,(x0,far[0],m,far[1],t) if a[0]==0 else (m,far[0],x1,far[1],t)]
def split(q):
    P=[q]
    for axis,org in ((0,-19456),(1,-17408)):
        for c in range(org,20000,512): P=[r for p in P for r in cut(p,axis,c)]
    return P
out=['hole %d %d %d %d'%HOLE];area=[0,0];n=0;skipped=0;SEA=[]
for s in re.findall(r'<Item>(.*?)</Item>',W,re.S):
    v=dict(re.findall(r'<(\w+) value="([^"]*)"',s));x0,x1,y0,y1=[float(v[k]) for k in ('minX','maxX','minY','maxY')];z=float(v['z']);t=int(v['Type'])
    q=(x0+DX,y0+DY,x1+DX,y1+DY,t);cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
    if not(q[2]>HOLE[0] and q[0]<HOLE[2] and q[3]>HOLE[1] and q[1]<HOLE[3]): continue
    if z<20: skipped+=1;SEA.append([round(a) for a in q]);continue
    n+=1;area[0]+=(x1-x0)*(y1-y0)/(1 if t==0 else 2)
    for p in split(q):
        a=[round(k) for k in p[:4]]
        if a[0]>=a[2] or a[1]>=a[3]: continue
        k=m=0.0
        if t and p[4]:
            k=(a[3]-a[1])/(a[2]-a[0])*(1 if t in (2,4) else -1);m=a[1]-k*a[0] if t in (2,4) else a[3]-k*a[0]
        area[1]+=(a[2]-a[0])*(a[3]-a[1])/(2 if p[4] else 1)
        out.append('quad %d %d %d %d %d %.6f %.4f %.3f %s 41'%(*a,p[4],k,m,round(z+DZ,2),' '.join(v['a%d'%i] for i in (1,2,3,4))))
def merge(rows):
    """rectangles side by side in the same cell, with the same height and opacity, become one: numbers are scarce"""
    R=[r.split() for r in rows];again=True
    while again:
        again=False
        for i in range(len(R)):
            for j in range(len(R)):
                p,q=R[i],R[j]
                if i==j or p[5]!='0' or q[5]!='0' or p[8:]!=q[8:]: continue
                P,Q=[[int(k) for k in r[1:5]] for r in (p,q)]
                if (P[0],P[2])==(Q[0],Q[2]) and P[3]==Q[1] or (P[1],P[3])==(Q[1],Q[3]) and P[2]==Q[0]:
                    u=[P[0],P[1],Q[2],Q[3]]
                    if (u[0]+19456)//512!=(u[2]-1+19456)//512 or (u[1]+17408)//512!=(u[3]-1+17408)//512: continue
                    R[i]=[p[0],*map(str,u),*p[5:]];del R[j];again=True;break
            if again: break
    return [' '.join(r) for r in R]
def size(rows): return sum((int(p[3])-int(p[1]))*(int(p[4])-int(p[2]))/(1 if p[5]=='0' else 2) for p in (r.split() for r in rows))
b=size(out[1:]);k=len(out)-1;out=out[:1]+merge(out[1:]);print('merged',k,'->',len(out)-1,'same area',b==size(out[1:]))
open('D:/GTAV/out/waterquads.txt','w',newline='\n').write('\n'.join(out)+'\n');print(n,'quads of GTA V ->',len(out)-1,'pieces; square metres before and after',round(area[0]),round(area[1]),'sea left out',skipped)
H={};C={}
for l in out[1:]: p=l.split();H[p[8]]=H.get(p[8],0)+1;k=((int(p[1])+19456)//512,(int(p[2])+17408)//512);C[k]=C.get(k,0)+1
print('pieces at each height',H,'cells',len(C),'most in one cell',max(C.values()),'of 172 numbers')
