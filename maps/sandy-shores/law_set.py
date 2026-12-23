"""law_set.py id: the 16 byte handles in one of the game's item sets (made by a script), as hexadecimal; and what stands behind each: address, place."""
import sys,struct
sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();c=int(sys.argv[1]);P=g.q(g.base+0x98f84a0);o=g.q(g.q(P)+(c>>8)*g.d(P+8)+0x18)
n=g.d(o+0x2c);a=g.q(o+0x20);print('object',hex(o),'items',n)
for i in range(n):
    r=g.rd(a+16*i,16);q=struct.unpack('<QQ',r);b=g.rd(q[0],0x200) if q[0]>0x10000 else None
    print(i,r.hex(),('-> '+b[:0x40].hex(' ',8)) if b else '')
