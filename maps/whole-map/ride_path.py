"""ride_path.py: the path of city_ride.luau from out/roads.bin: from a start always to the street node not used yet that lies straightest on -> out/city_ride.luau"""
import struct,math
d=open('D:/GTAV/out/roads.bin','rb').read();n=struct.unpack_from('<I',d)[0];o=4;N={};A={}
for _ in range(n):
    r,a,l=struct.unpack_from('<3I',d,o);o+=12
    for k in range(a): q=d[o+k*0x34:o+k*0x34+0x34];N[r,k]=struct.unpack_from('<3f',q);C=q[0x2B];A[r,k]=[] if C<5 else None
    o+=a*0x34
    for k in range(l): e=struct.unpack_from('<4H',d,o+32*k); A.get(e[:2]) is not None and A[e[:2]].append(e[2:4])
    o+=l*32
T={tuple(map(int,l.split())) for l in open('D:/GTAV/out/ny/tiles_core.txt')}
ok=lambda p:all((math.floor((p[0]+800+i)/200),math.floor((p[1]-9350+j)/200)) in T for i in(-60,60) for j in(-60,60))
G={k:[m for m in v if A.get(m) is not None and ok(N[m])] for k,v in A.items() if v and ok(N[k])}
k=min(G,key=lambda k:math.dist(N[k][:2],(1257,-1155)));P=[k];U={k:1};L=0
while L<2600:
    c=[m for m in G.get(P[-1],[]) if m!=(P[-2] if len(P)>1 else None)]
    if not c: P.append(P[-2]) if len(P)>1 else None;L+=1;continue
    def cost(m):
        a,b,e=N[P[-2]] if len(P)>1 else N[P[-1]],N[P[-1]],N[m];t=0
        if len(P)>1: t=abs(math.remainder(math.atan2(e[1]-b[1],e[0]-b[0])-math.atan2(b[1]-a[1],b[0]-a[0]),2*math.pi))
        return U.get(m,0)*3+t
    m=min(c,key=cost);L+=math.dist(N[P[-1]],N[m]);U[m]=U.get(m,0)+1;P.append(m)
s=open('D:/GTAV/tools/city_ride.luau',encoding='utf-8').read().replace('--PATH--','\n'.join('    { %.1f, %.1f, %.1f },'%N[k] for k in P))
open('D:/GTAV/out/city_ride.luau','w',encoding='utf-8',newline='\n').write(s);X=[N[k] for k in P];print(len(P),'points',round(L),'m; x %.0f..%.0f y %.0f..%.0f'%(min(p[0] for p in X),max(p[0] for p in X),min(p[1] for p in X),max(p[1] for p in X)))
