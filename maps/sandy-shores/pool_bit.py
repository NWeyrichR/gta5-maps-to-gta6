"""pool_bit.py in_dir out_dir: a tile that names a texture of the game's pools must have bit 0 set in the pointer of the reference (164,539 of 164,539 stock references do).
Writes corrected copies; textures the tile carries itself stay as they are, and so do the names left over from the mould
(the soda machine): with the bit they load, and its panels appear as rectangles on every surface."""
import sys,struct,zlib,glob,os
from multiprocessing import Pool
OURS={int(l.split()[3],16) for l in open('D:/SANDY/out/pool/names.txt')}|{0xDFA95041,0x1D6309AA,0xEBD8A562}   # and the beach sand
def one(a):
    f,o=a;b=open(f,'rb').read();full=bytearray(zlib.decompress(b[16:],-15));s=full;Q=lambda x:struct.unpack_from('<Q',s,x)[0];P=lambda x:Q(x)&0xfffffff
    sg=P(0x10);td=P(sg+8);n=struct.unpack_from('<H',s,td+0x28)[0];own=set(struct.unpack_from('<%dI'%n,s,P(td+0x20))) if n else set();c=0;seen=set()
    for i in range(struct.unpack_from('<H',s,sg+0x18)[0]):
        sh=P(P(sg+0x10)+8*i);pt=P(sh+0x20)
        for k in range(s[pt+1]):
            p2,d=struct.unpack_from('<II',s,pt+8+8*k);sl=Q(P(sh+0x10)+8*(d//4))
            if sl>>28!=5: continue
            r=P((sl&0xfffffff)+0x30)
            if r in seen or Q(r)>>28!=5: continue
            seen.add(r)
            key=struct.unpack_from('<I',s,(Q(r)&0xffffffc)+4)[0]
            if key in own or key not in OURS: continue
            if not Q(r)&1: struct.pack_into('<Q',s,r,Q(r)|1);c+=1
    z=zlib.compressobj(6,zlib.DEFLATED,-15);d=b[:16]+z.compress(bytes(s))+z.flush();assert zlib.decompress(d[16:],-15)==bytes(s)
    open(os.path.join(o,os.path.basename(f)),'wb').write(d);return os.path.basename(f),len(seen),c,len(own)
if __name__=='__main__':
    o=sys.argv[2];os.makedirs(o,exist_ok=True)
    with Pool(4) as p: R=p.map(one,[(f,o) for f in sorted(glob.glob(sys.argv[1]+'/*.zdr'))])
    print(len(R),'tiles, references',sum(r[1] for r in R),'corrected',sum(r[2] for r in R)); print(R[:3])
