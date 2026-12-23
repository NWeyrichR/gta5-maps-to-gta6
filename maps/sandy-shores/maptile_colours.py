"""maptile_colours.py [n|s w|e ranges]: palette codes of the stock pause-map tiles loaded now, by layer, with mean normal and height (read-only, game running)"""
import struct,sys,collections
sys.path.insert(0,'D:/SANDY/tools');sys.path.insert(0,'D:/VC2VI/pylib')
from gmem import Game
from mm3 import mm3_64
import maptile as M
g=Game();T=g.base+0xA92E780;nb=g.d(T+0x18);B=struct.unpack(f'<{nb}I',g.rd(g.q(T+0x10),4*nb));ent=g.q(T);al=g.q(T-0x48)
def find(k):
    i=B[k%nb]
    while i!=0xFFFFFFFF:
        r=g.rd(ent+16*i,16)
        if not r: return
        a,ix,nx=struct.unpack('<QII',r)
        if a==k: return ix
        i=nx
tot=collections.defaultdict(collections.Counter);seen=0
for ly in ('water_std','terrain_std','routes_std','buildings_std','buildings_individual','reflections','terrain_low','vegetation_std','parks_std'):
    for n in range(-12,12):
        for e in range(-14,7):
            x0,y0=e*1024,n*1024;name=M.tile_name(x0,y0,'X').replace('_3d01_X_std','_3d01_'+ly);ix=find(mm3_64(name))
            if ix is None: continue
            x=g.q(al+8*ix)
            if not x or x>>47: continue
            seen+=1
            try:
                for d in (g.q(g.q(x+0x30)+8*j) for j in range(g.u('H',x+0x38)[0])):
                    m=g.q(g.q(g.q(d+0x50)))
                    for j in range(g.u('H',m+0x36)[0]):
                        ge=g.q(g.q(m+8)+8*j);vb=g.rd(g.q(ge+0x68),4*g.d(ge+0x58));P,a,nr,c=M.blob_parts(vb)
                        k=collections.Counter(v.hex() for v in c);tot[ly].update(k)
                        if ly=='terrain_std' and len(sys.argv)>1: print(name,len(P),k.most_common(6),'white' if set(a)=={b'\xff'*4} else collections.Counter(v.hex() for v in a).most_common(3),len(set(nr)),'normals')
            except Exception as q: print(name,repr(q)[:80])
print(seen,'tiles loaded');[print(k,v.most_common(24)) for k,v in tot.items()]
