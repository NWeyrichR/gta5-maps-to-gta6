"""dis_dll.py rva[,rva]: the whole function round an address, from the game's image file on disk (the game need not run)"""
import sys,struct,glob,os,capstone,mmap
F=os.environ["IMG"]
f=open(F,'rb');d=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);pe,=struct.unpack_from('<I',d,0x3c);n,=struct.unpack_from('<H',d,pe+6);o,=struct.unpack_from('<H',d,pe+20)
S=[struct.unpack_from('<IIII',d,pe+24+o+i*40+8) for i in range(n)];off=lambda r:next(p+r-v for vs,v,rs,p in S if v<=r<v+max(vs,rs))
a,z=struct.unpack_from('<II',d,pe+24+112+24);P=d[off(a):off(a)+z];T=[struct.unpack_from('<III',P,i) for i in range(0,len(P)-11,12)];md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
for r in sys.argv[1].split(','):
    r=int(r,16);b,e=next(((b,e) for b,e,_ in T if b<=r<e),(r,r+120));print('== %x..%x'%(b,e))
    for i in md.disasm(d[off(b):off(b)+e-b],b): print(('>' if i.address==r else ' ')+'%x %s %s'%(i.address,i.mnemonic,i.op_str))
