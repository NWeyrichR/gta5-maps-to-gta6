"""make_map_veg.py: a map file with objects AND prop instance lists (plants). The pattern is a stock map that holds both (0x23d884000); name, parent, flags come from the stock file whose place it takes.
    write(offset of that file, entities, near or far lists of make_veg, stream box, box of what is in it, 'near' | 'far') -> bytes of the .zmap
The instances (64 bytes each) lie in the second page of the file (graphics memory), everything else in the first."""
import struct,sys,zlib
sys.path[:0]=['D:/VC2VI/tools','D:/SANDY/tools','D:/VC2VI/pylib']
from make_map import stock_page,entity,plain,keep_pages,Meta,ENT,RPF
from carve_meta import inflate_at
import make_veg,zdr
ROOT,LIST,INST,BITS=0xD3593FA6,0xBA049770,0xEA6B3A96,0x15
def blocks(m): return {b['hash']:bytearray(m.data(b['ptr'],b['size'])) if b['ptr']>>28==5 else bytearray() for b in m.blocks}
def write(slot,ents,lists,stream,inner,kind):
    with open(RPF,'rb') as f: old=bytes(inflate_at(f,0x23d884000+16)[0])
    m=Meta(old); order=[b['hash'] for b in m.blocks]; B=blocks(m); no={h:i+1 for i,h in enumerate(order)}; S=blocks(Meta(bytes(stock_page(slot)))); r,s=B[ROOT],S[ROOT]
    for a,b in ((8,0x20),(0x28,0x30),(0x48,0x58),(0x68,0x90)): r[a:b]=s[a:b]
    for h in (0x4F,0x4A): assert len(S[h])==len(B[h]),hex(h); B[h]=S[h]
    struct.pack_into('<I',r,0x84,struct.unpack_from('<I',r,0x84)[0]|0x400)
    for a,v in zip((0x90,0xA0,0xB0,0xC0),(stream[:3],stream[3:],inner[:3],inner[3:])): struct.pack_into('<4f',r,a,*v,v[0])
    E=[bytes(S[ENT][i:i+0x90]) for i in range(0,len(S[ENT]),0x90)]+[entity(plain(),e) for e in ents]
    B[ENT]=b''.join(E); B[7]=b''.join(struct.pack('<Q',i*0x90<<20|no[ENT]) for i in range(len(E))); struct.pack_into('<QHHI',r,0xD0,no[7],len(E),len(E),0)
    recs=[];gfx=bytearray();bits=bytearray()
    for i,l in enumerate(lists): a,g,w=make_veg.record(l,i,(no[INST],len(gfx)),(no[BITS],len(bits)),kind); recs.append(a); gfx+=g; bits+=w
    B[LIST]=b''.join(recs); B[BITS]=bytes(bits); assert len(recs)<65536; struct.pack_into('<QHHI',r,0x148,no[LIST],len(recs),len(recs),0)
    first=struct.unpack_from('<Q',old,8)[0]&0xFFFFFFF; head=min(first,min(b['ptr']&0xFFFFFFF for b in m.blocks if b['ptr']>>28==5),struct.unpack_from('<Q',old,0x38)[0]&0xFFFFFFF); out=bytearray(old[:head]); rows=b''
    for h in order:
        if h==INST: rows+=struct.pack('<IIQ',h,len(gfx),0x60000000); continue
        out+=bytes(-len(out)%16); rows+=struct.pack('<IIQ',h,len(B[h]),0x50000000+len(out)); out+=B[h]
    out+=bytes(-len(out)%16); at=len(out); out+=rows; move=len(out)-first; tables=bytearray(old[first:])
    for buf,n in ((tables,len(tables)-7),(out,head-7)):
        for k in range(0,n,8):
            v=struct.unpack_from('<Q',buf,k)[0]
            if 0x50000000+first<=v<0x50000000+len(old): struct.pack_into('<Q',buf,k,v+move)
    out+=tables; out+=bytes(-len(out)%16); struct.pack_into('<Q',out,0x38,0x50000000+at); struct.pack_into('<H',out,0x4E,keep_pages(first+move,len(out)))
    # stored, not squeezed: VISE refuses a map file smaller than its pages; and whole 64 KB steps, or a list that runs across the last step is torn
    for b in (out,gfx): b+=bytes(-len(b)%(0x10000 if len(b)>0x10000 else 16))
    z=zlib.compressobj(0,zlib.DEFLATED,-15); return b'RSC8'+struct.pack('<III',3,zdr.page_flags(len(out)),(zdr.page_flags(len(gfx)) if gfx else 0)|3)+z.compress(bytes(out)+bytes(gfx))+z.flush(),bytes(out),bytes(gfx)
def check(sysb,gfx):
    """reads the file back: every pointer inside its block, one bit per plant"""
    m=Meta(sysb,gfx); B=m.blocks; r=m.data(B[0]['ptr'],0x460); p,n=struct.unpack_from('<QH',r,0x148); d=m.data(B[(p&0xFFFFF)-1]['ptr'],n*368); t=0
    for i in range(n):
        q,c=struct.unpack_from('<QH',d,i*368+0x90); b=B[(q&0xFFFFF)-1]; assert b['hash']==INST and (q>>20)+c*64<=b['size']; q,w,c2=struct.unpack_from('<QHH',d,i*368+0x148); b=B[(q&0xFFFFF)-1]; assert b['hash']==BITS and (q>>20)+w*4<=b['size'] and c==c2; t+=c
    return n,t
