"""water.py: San Andreas' lakes, ponds and pools (water.dat, everything above the sea) as pieces of GTA VI's own water table -> mods/vdlc_water.txt (plugin: water.rs). The sea stays GTA VI's.
Piece: inside one cell of 512 m, or the game does not find it (docs/WATER.md)"""
import collections
G='E:/SteamLibrary/steamapps/common/Grand Theft Auto San Andreas/data/water.dat';MOVE=(1800,5600,.3)
R=[];left=collections.Counter()
for l in open(G).read().split('\n')[1:]:
    v=[float(x) for x in l.split()]
    if len(v)<22: continue
    kind=int(v[-1]);p=[v[7*i:7*i+3] for i in range(len(v)//7)];z={round(q[2],2) for q in p}
    if z=={0.0} or min(z)<0: left['sea']+=1;continue
    if max(z)>900: left['interior']+=1;continue
    if not kind&1: left['not visible in San Andreas']+=1;continue
    if len(p)!=4 or len(z)!=1: left['sloping or triangle']+=1;continue
    x0,x1=min(q[0] for q in p)+MOVE[0],max(q[0] for q in p)+MOVE[0];y0,y1=min(q[1] for q in p)+MOVE[1],max(q[1] for q in p)+MOVE[1];x=[x0]+[c for c in range(-19456,20000,512) if x0<c<x1]+[x1];y=[y0]+[c for c in range(-17408,20000,512) if y0<c<y1]+[y1]
    R+=[[round(a),round(b),round(c),round(d),z.copy().pop()+MOVE[2]] for a,c in zip(x,x[1:]) for b,d in zip(y,y[1:])]
again=True
while again:                                                            # neighbours of one height in one cell become one: numbers are scarce
    again=False;cell=lambda a: ((a[0]+19456)//512,(a[1]+17408)//512)
    for i in range(len(R)):
        for j in range(len(R)):
            p,q=R[i],R[j]
            if i!=j and p[4]==q[4] and cell(p)==cell(q) and((p[0],p[2])==(q[0],q[2]) and p[3]==q[1] or (p[1],p[3])==(q[1],q[3]) and p[2]==q[0]): R[i]=[p[0],p[1],q[2],q[3],p[4]];del R[j];again=True;break
        if again: break
assert all(a<c and b<d and (a+19456)//512==(c-1+19456)//512 and (b+17408)//512==(d-1+17408)//512 for a,b,c,d,_ in R)
open('D:/VDLC/run/water.life','w',newline='\n').write(''.join('quad %d %d %d %d 0 0 0 %.3f 26 26 26 26 41\n'%tuple(r) for r in R));print(len(R),'pieces, heights',sorted(collections.Counter(round(r[4],1) for r in R).items()),'left out',dict(left))
