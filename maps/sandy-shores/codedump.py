"""codedump.py: copies the running game's code to out/code.bin once (never goes in git), so that searches take seconds.
xref: codedump.py x rva[,rva]   displacement: codedump.py d lo hi   bytes: codedump.py b hex"""
import sys,os,re
F='D:/SANDY/out/code.bin';N=0x5C00000
def dump():
    sys.path.insert(0,'D:/VC2VI/tools');from gmem import Game
    g=Game()
    with open(F,'wb') as f:
        for o in range(0,N,1<<20): f.write(g.rd(g.base+o,1<<20) or b''.join((g.rd(g.base+o+p,4096) or bytes(4096)) for p in range(0,1<<20,4096)))
if not os.path.exists(F): dump()
if len(sys.argv)>1:
    sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np,capstone
    b=open(F,'rb').read();md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);md.detail=True;m=sys.argv[1]
    if m=='b':
        print(' '.join('%x'%x.start() for x in re.finditer(re.escape(bytes.fromhex(sys.argv[2])),b)));sys.exit()
    H=[]
    for sh in range(4):
        a=np.frombuffer(b,'<i4',offset=sh,count=(len(b)-4)//4).astype('i8');p=np.arange(len(a))*4+sh
        if m=='x':
            for t in [int(x,16) for x in sys.argv[2].split(',')]:
                for tail in (4,5,6,8): H+=[(int(q),t,tail) for q in p[a+p+tail==t]]
        else:
            lo,hi=int(sys.argv[2],16),int(sys.argv[3],16);H+=[(int(q),None,4) for q in p[(a>=lo)&(a<=hi)]]
    for q,t,tail in sorted(H):
        for back in ((1,2,3,4,5) if t else (3,2,4,5,6)):
            i=next(md.disasm(b[q-back:q+12],q-back),None)
            if i and (i.size==back+tail and ('rip' in i.op_str or back==1 and i.mnemonic in ('call','jmp')) if t else i.size>=back+4 and i.disp_offset==back): print(('%x: '%t if t else '')+'%x %s %s'%(q-back,i.mnemonic,i.op_str));break
