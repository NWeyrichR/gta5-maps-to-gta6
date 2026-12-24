"""make_vi_types.py: out/ny/vc2vi_sv_all.ztyp: the types of the GTA VI models that make_props.py places (out/vi_types.bin, from vi_types.py), stock records as they are;
only the pointer to the extensions is emptied and the number of the copy (+0xA0, +0xA8: every stock type file has its own) is new."""
import sys,struct
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib']
from pathlib import Path
import make_ny_ztyp as Z
from make_ny_ztyp import Meta,archetypes,mm3_64,joaat,zdr,ARCH
OUT=Path('D:/SANDY/out/ny/vc2vi_sv_all.ztyp')
def main():
    tpl=bytearray(Path('D:/SANDY/extract/ztyp_known/001009ad5000.sys').read_bytes()); m=Meta(bytes(tpl)); stride=m.structs[ARCH]['size']; assert stride==0xB8,stride
    d=open('D:/SANDY/out/vi_types.bin','rb').read(); N=[l.split()[0] for l in open('D:/SANDY/out/vi_types.txt')]; A=list(archetypes(m)); assert len(A)>=len(N)==len(d)//0xB8
    for i,a in enumerate(A):
        o=(a['block_ptr']&0xFFFFFFF)+a['index']*stride
        if i<len(N):
            r=bytearray(d[i*0xB8:(i+1)*0xB8]); assert struct.unpack_from('<I',r,0x78)[0]==joaat(N[i]) and struct.unpack_from('<Q',r,8)[0]==mm3_64(N[i]),N[i]
            own=mm3_64(N[i]+'_vc2vi'); r[0x90:0xA0]=bytes(16); struct.pack_into('<QQ',r,0xA0,own,own); tpl[o:o+0xB8]=r
        else: n=f'{OUT.stem}_t{i:03d}'; struct.pack_into('<Q',tpl,o+8,mm3_64(n)); struct.pack_into('<I',tpl,o+0x78,joaat(n))
    root=next(b for b in m.blocks if b['hash']==0xD98BB561); struct.pack_into('<I',tpl,(root['ptr']&0xFFFFFFF)+0x28,joaat(OUT.stem))
    OUT.write_bytes(zdr.rsc8_loose(0x7A,bytes(tpl),b'')); print('types',len(N),OUT)
main()
