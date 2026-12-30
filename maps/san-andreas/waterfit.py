"""waterfit.py: does vdlc_water.txt fit in the game's table? The same count as plugin/src/water.rs, on the table read from the running game (one that was not changed)"""
import struct
from mem import M
m=M();t=m.q(m.g+0x92DB3B0);c=m.r(t+0x140,60*68*12);C=[struct.unpack_from('<hh',c,12*i) for i in range(60*68)];T=max(n+f for n,f in C if n>0);P=m.r(m.q(t),0x2C*T);side=struct.unpack('<%dh'%T,m.r(m.q(m.q(t+0xC158)+0x10),2*T))
H,Q=[],[]
for l in open('D:/VDLC/mods/vdlc_water.txt'):
    v=l.split()
    if v: (H if v[0]=='hole' else Q).append([int(float(x)) for x in v[1:5]])
def cut(p,h):
    a,k=p;b=[max(a[0],h[0]),max(a[1],h[1]),min(a[2],h[2]),min(a[3],h[3])]
    if b[0]>=b[2] or b[1]>=b[3]: return [p]
    if k: return [] if b==list(a) else [p]
    return [(r,k) for r in([a[0],a[1],b[0],a[3]],[b[2],a[1],a[2],a[3]],[b[0],a[1],b[2],b[1]],[b[0],b[3],b[2],a[3]]) if r[0]<r[2] and r[1]<r[3]]
L={};J=[]
for i in range(60*68):
    x,y=(i//68)*512-19456,(i%68)*512-17408;ours=sum(q[0]>=x and q[2]<=x+512 and q[1]>=y and q[3]<=y+512 for q in Q)
    if not ours and not any(h[0]<x+512 and h[2]>x and h[1]<y+512 and h[3]>y for h in H): continue
    n,f=C[i];q=[(list(struct.unpack_from('<4h',P,0x2C*(f+j))),P[0x2C*(f+j)+0x1C]) for j in range(max(n,0))]
    # flat sea that fills the whole square in several pieces: one piece does
    z={P[0x2C*(f+j)+0x18:0x2C*(f+j)+0x1C] for j in range(max(n,0))};area=sum((p[0][2]-p[0][0])*(p[0][3]-p[0][1])/(2 if p[1] else 1) for p in q)
    if n>1: J.append((n,x,y,area/512**2,len(z)))
    if n>1 and len(z)==1 and abs(area-512**2)<1: q=[([x,y,x+512,y+512],0)]
    for h in H: q=[r for p in q for r in cut(p,h)]
    L[i]=(len(q)+ours,max(n,0),x,y)
def fits(edge):
    free=[False]*T
    for i,rep in [(i,1) for i in L]+[(i,0) for i in edge]:
        n,f=C[i]
        if n>0 and f>=0:
            for j in range(f,f+n): free[j]|=bool(rep or side[j]==-1)
    R=[]
    for j in range(T):
        if free[j]:
            if R and sum(R[-1])==j: R[-1][1]+=1
            else: R.append([j,1])
    print('need',sum(v[0] for v in L.values()),'free',sum(free),'longest free run',max(r[1] for r in R))
    for n,*_ in sorted(L.values(),reverse=True):
        if n:
            r=[r for r in R if r[1]>=n]
            if not r: return False
            r=min(r,key=lambda r:r[1]);r[0]+=n;r[1]-=n
    return True
print('several pieces: (pieces, x, y, part of the square, heights)',J);print('fullest squares (pieces after, before, x, y)',sorted(L.values(),reverse=True)[:8]);print('fits without the edge:',fits([]))
for k in(4,8,12): print('fits with',k,'columns of the edge:',fits([i for i in range(k*68) if C[i][0]>0 and i not in L]))
