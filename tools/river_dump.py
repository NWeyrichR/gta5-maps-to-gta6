"""river_dump.py slot...: loaded stock map files: their entities (archetype key, place, size) and the first bytes, from the running game (read-only)"""
import sys,struct,os;sys.path.insert(0,'D:/SANDY/tools')
from gmem import Game
g=Game();S=g.base+0xA024230;pool=g.q(S+0x38);O='D:/SANDY/out/rivers/';os.makedirs(O,exist_ok=True)
for s in range(int(sys.argv[1]),int(sys.argv[2])+1):
    c=g.q(pool+0x30*s)
    if not c: continue
    h=g.rd(c,0x200);open(f'{O}map_{s}.bin','wb').write(h or b'')
    m=g.d(c+0x10)&0xffff;L=g.rd(g.q(c+8),8*m) if m else None
    print('slot',s,'entities',m,'data',hex(g.q(c)),h[:0x40].hex(' ',8) if h else '')
    for e in struct.unpack(f'<{m}Q',L)[:6] if L else ():
        if not e: print('   -');continue
        r=g.rd(e,0x200);a=struct.unpack_from('<Q',r,0x20)[0];ar=g.rd(a,0x180) if a else b''
        vt=struct.unpack_from('<Q',r)[0];print('   ent',hex(e),'class img+%x'%(vt-g.base),'pos',['%.1f'%v for v in struct.unpack_from('<3f',r,0xD0)],'arch',hex(a),'alpha',r[0x90],'drawable',hex(struct.unpack_from('<Q',r,0x68)[0]))
        if ar: print('      arch',ar[:0xC0].hex(' ',8))
        open(f'{O}ent_{s}_{e:x}.bin','wb').write(r+(ar or b''))
