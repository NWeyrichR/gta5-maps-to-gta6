"""func.py rva [more rva]: the whole function around each address, from out/code.bin (start and end by the game's own unwind table)"""
import sys,struct,bisect;sys.path[:0]=['D:/VC2VI/pylib','D:/VC2VI/tools'];import capstone,os,pickle
b=open('D:/SANDY/out/code.bin','rb').read();md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);P='D:/SANDY/out/pdata.pkl'
if not os.path.exists(P):
    from gmem import Game
    g=Game();h=g.rd(g.base,4096);pe=struct.unpack_from('<I',h,0x3c)[0];rv,sz=struct.unpack_from('<II',h,pe+24+112+3*8)
    d=b''.join((g.rd(g.base+rv+o,min(4096,sz-o)) or bytes(min(4096,sz-o))) for o in range(0,sz,4096));pickle.dump(sorted(struct.unpack_from('<III',d,i)[:2] for i in range(0,sz//12*12,12) if d[i:i+4]!=bytes(4)),open(P,'wb'))
T=pickle.load(open(P,'rb'));S=[x[0] for x in T]
for r in sys.argv[1:]:
    r=int(r,16);k=bisect.bisect_right(S,r)-1;s,e=T[k]
    if not s<=r<e: s,e=r,r+0x80
    print('### %x..%x (asked %x)'%(s,e,r))
    for i in md.disasm(b[s:e],s):
        t=''
        if 'rip' in i.op_str:
            import re;m=re.search(r'rip ([+-]) 0x([0-9a-f]+)',i.op_str)
            if m: t=' ; %x'%(i.address+i.size+int(m[2],16)*(1 if m[1]=='+' else -1))
        print('%x %s %s%s'%(i.address,i.mnemonic,i.op_str,t))
