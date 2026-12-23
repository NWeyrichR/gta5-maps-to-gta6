"""water_state.py [slot]: the water pieces of our near map in the running game: made? model there? (read-only)"""
import sys,struct;sys.path.insert(0,'D:/SANDY/tools')
from gmem import Game
g=Game();S=g.base+0xA024230;pool=g.q(S+0x38);s=int(sys.argv[1]) if len(sys.argv)>1 else 1185
c=g.q(pool+0x30*s);m=g.d(c+0x10)&0xffff;L=struct.unpack(f'<{m}Q',g.rd(g.q(c+8),8*m));print('entities',m)
K={0xcd4709973b506cd2:'surface',0x3379f05dca9a6e90:'volume'}
for i,e in list(enumerate(L))[-22:]:
    if not e: print(i,'none');continue
    r=g.rd(e,0xE0);a=struct.unpack_from('<Q',r,0x20)[0];ar=g.rd(a,0x180) if a else None
    k=struct.unpack_from('<Q',ar,0x60)[0] if ar else 0
    print(i,K.get(k,'%016x'%k),'class img+%x'%(struct.unpack_from('<Q',r)[0]-g.base),'pos',[round(v,1) for v in struct.unpack_from('<3f',r,0x70)],'alpha',r[0xAB] if 0 else r[0x90:0xc0].hex(' ',4),'flags',r[0x28:0x3c].hex(' ',4),'arch+50',ar[0x50:0xc0].hex(' ',8) if ar else '')
