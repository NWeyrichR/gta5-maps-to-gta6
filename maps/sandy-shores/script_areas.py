"""script_areas.py [out.txt]: the game's script areas from the running game (read only). Table {u32 id, pointer} at image + 0xAB5D230, capacity at 0xAB5D228.
Area: +0x10 name hash, +0x14 id, +0x18 shape, +0x24 count and +0x28 list of parts; the kind of a part is what the function at +0x20 of its vtable returns (mov eax, kind)."""
import sys,struct,collections;sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();b=g.base;cap=g.d(b+0xAB5D228);T=g.rd(g.q(b+0xAB5D230),16*cap);K={}
def kind(p):
    v=g.q(p)
    if v not in K:
        f=g.q(v+0x20);c=g.rd(f,16) or bytes(16)
        while c[0]==0xe9: f+=5+struct.unpack_from('<i',c,1)[0];c=g.rd(f,16)
        K[v]=struct.unpack_from('<I',c,1)[0] if c[0]==0xb8 else -(f-b)
    return K[v]
A=[]
for i in range(cap):
    k=struct.unpack_from('<I',T,16*i)[0];p=struct.unpack_from('<Q',T,16*i+8)[0]
    if not k or not p: continue
    r=g.rd(p,0xe0)
    if not r: continue
    n=struct.unpack_from('<I',r,0x24)[0];L=g.rd(struct.unpack_from('<Q',r,0x28)[0],8*min(n,64)) if n else b''
    P=[struct.unpack_from('<Q',L or b'',8*j)[0] for j in range(len(L or b'')//8)];A.append((k,p,struct.unpack_from('<I',r,0x10)[0],struct.unpack_from('<Q',r,0x18)[0],[(kind(q),q) for q in P if q]))
if __name__=='__main__':
    C=collections.Counter(k for a in A for k,_ in a[4]);print(cap,'places in the table,',len(A),'areas');print('kinds',{hex(k):n for k,n in C.most_common(60)})
    W=[a for a in A if any(k==0x91 for k,_ in a[4])];print(len(W),'with a district part (0x91)')
    for a in W[:12]:
        q=dict(a[4])[0x91];s=a[3];r=g.rd(q,0x30);sh=g.rd(s,0x40) if s else None
        print('id %08x name %08x'%(a[0],a[2]),'parts',[hex(k) for k,_ in a[4]],'0x91:',r[8:0x30].hex(' ',4));print('    shape vt img+%x'%(g.q(s)-b) if s else '    no shape',[round(x,1) for x in struct.unpack_from('<12f',sh,0x10)] if sh else '')
