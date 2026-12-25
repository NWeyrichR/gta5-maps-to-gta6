"""fn_at.py rva[,rva]: the whole function round an address of the running game (bounds from .pdata), only lines that touch +0x18/+0x20/+0x28 of an object, a constant 0x190, or a call"""
import sys,struct,re,capstone
sys.path.insert(0,'D:/VC2VI/tools');from gmem import Game
g=Game();pe=struct.unpack('<I',g.rd(g.base+0x3c,4))[0];dd=struct.unpack('<II',g.rd(g.base+pe+24+112+3*8,8));P=g.rd(g.base+dd[0],dd[1]);F=[struct.unpack_from('<III',P,i) for i in range(0,len(P)-11,12)]
md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
for r in sys.argv[1].split(','):
    r=int(r,16);f=next(((a,b) for a,b,_ in F if a<=r<b),None);print('==',hex(r),[hex(x) for x in f] if f else None)
    if f:
        for i in md.disasm(g.rd(g.base+f[0],f[1]-f[0]),g.base+f[0]):
            if re.search(r'(?<!rsp) \+ 0x(18|20|28)\]|0x190|0x18f|int3',i.op_str+' '+i.mnemonic) or '*2]' in i.op_str: print(' %x %s %s'%(i.address-g.base,i.mnemonic,i.op_str))
