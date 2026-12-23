"""road_route.py x0,y0 x1,y1: is there a way along our road regions (out/roads.bin), with the lanes' directions? Every class, and only 0-4 (streets)."""
import struct,math,heapq,sys,collections
d=open('D:/SANDY/out/roads.bin','rb').read();n=struct.unpack_from('<I',d)[0];o=4;N={};A=collections.defaultdict(list);stat=collections.Counter()
for _ in range(n):
    r,a,b=struct.unpack_from('<3I',d,o);o+=12
    for i in range(a): q=d[o:o+0x34];o+=0x34;N[r,i]=(*struct.unpack_from('<3f',q),struct.unpack_from('<I',q,0xc)[0],q[0x2b],struct.unpack_from('<H',q,0x26)[0],q[0x2c],struct.unpack_from('<HH',q,0x14))
    for i in range(b):
        q=d[o:o+0x20];o+=0x20;x=struct.unpack_from('<4H',q);A[x[0],x[1]].append(((x[2],x[3]),q[0x1a],q[0x1b],struct.unpack_from('<H',q,0x1c)[0]));stat[q[0x1a],q[0x1b]]+=1
P=[tuple(map(float,s.split(','))) for s in sys.argv[1:3]]
print('nodes',len(N),'links',sum(map(len,A.values())),'lanes there/back',stat.most_common(8),'links to nowhere',sum(k not in N for v in A.values() for k,*_ in v),'one-sided',sum(all(m[0]!=k for m in A[x[0]]) for k,v in A.items() for x in v))
for name,ok in (('all',lambda c:1),('streets',lambda c:c<=4)):
    s,e=[min((k for k in N if ok(N[k][4])),key=lambda k:math.dist(N[k][:2],p)) for p in P];Q=[(0,s)];D={s:0};B={}
    while Q:
        c,k=heapq.heappop(Q)
        if k==e: break
        if c>D[k]: continue
        for m,to,fro,l in A[k]:
            if m in N and to>0 and ok(N[m][4]) and c+l<D.get(m,1e9): D[m]=c+l;B[m]=k;heapq.heappush(Q,(c+l,m))
    if e in D:
        w=[e]
        while w[-1]!=s: w.append(B[w[-1]])
        w=w[::-1];print(name,'way of',D[e],'m,',len(w),'nodes:',' '.join('%.0f,%.0f/%d'%(N[k][0],N[k][1],N[k][4]) for k in w[:40]))
    else: print(name,'NO WAY; reached',len(D),'nodes')
