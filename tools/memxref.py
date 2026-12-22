"""memxref.py rva[,rva]: instructions in the running game that use these addresses (rip-relative)"""
import sys, numpy as np, capstone
sys.path.insert(0,'D:/VC2VI/tools'); from gmem import Game
g=Game(); T=[int(x,16) for x in sys.argv[1].split(',')]; md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
S=1<<24; size=g.end-g.base; print('image %x'%size)
for off in range(0,min(size,0xA000000),S):
    b=b''.join((g.rd(g.base+off+p,4096) or bytes(4096)) for p in range(0,S+4096,4096)) if g.rd(g.base+off,S+16) is None else g.rd(g.base+off,S+16)
    for sh in range(4):
        a=np.frombuffer(b[sh:sh+(len(b)-sh)//4*4],'<i4').astype('i8'); pos=np.arange(len(a))*4+sh+off
        for t in T:
            for tail in (4,5,6,8):   # displacement, then 0/1/2/4 bytes of immediate
                for q in pos[a+pos+tail==t]:
                    for back in range(1,6):
                        c=g.rd(g.base+int(q)-back,16); i=next(md.disasm(c,g.base+int(q)-back),None)
                        if i and i.size==back+tail and ('rip' in i.op_str or back==1 and i.mnemonic in ('call','jmp')): print('%x: %x %s %s'%(t,int(q)-back,i.mnemonic,i.op_str)); break
