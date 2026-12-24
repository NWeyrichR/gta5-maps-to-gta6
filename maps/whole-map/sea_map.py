"""sea_map.py: the running game's water round the ported map, one letter per 128 m: # sea level (|z| < 0.5), o higher water, . none. The first line is the north. Saves the stock pieces -> out/stock_water.txt"""
import sys,struct
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from gmem import Game
g=Game();q=lambda a:struct.unpack('<Q',g.rd(a,8))[0];m=q(g.base+0x92DB3B0)+0x138;L=q(m-0x138);T=g.rd(m,60*68*12);P=[];free=0;row=0
for c in range(60*68):
    lo,hi,k,f=struct.unpack_from('<2f2h',T,12*c)
    if k<=0: continue
    if f==row: row+=k; free=c+1
    for i in range(k):
        d=g.rd(L+0x2C*(f+i),0x2C);x0,y0,x1,y1=struct.unpack_from('<4h',d,0);sl,of,z=struct.unpack_from('<3f',d,0x10);P.append((x0,y0,x1,y1,d[0x1C],round(z,3),d[0x29],tuple(d[8:12]),c))
open('D:/GTAV/out/stock_water.txt','w').writelines(' '.join(map(str,p))+'\n' for p in P);print(len(P),'pieces')
import collections;print('kinds (type, z, flags):',collections.Counter((p[4],p[5],p[6]) for p in P).most_common(8))
X0,X1,Y0,Y1=-3200,7600,-5000,9000;print('x from',X0,'to',X1)
for y in range(Y1,Y0-1,-256):
    s=''
    for x in range(X0,X1,128):
        h=[p for p in P if p[0]<=x+64<p[2] and p[1]<=y+64<p[3]];s+='.' if not h else '#' if abs(h[0][5])<.5 else 'o'
    print('%6d'%y,s)
