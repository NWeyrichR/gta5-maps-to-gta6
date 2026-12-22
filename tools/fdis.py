"""fdis.py rva[,rva...] [n]: disassembles the running game (read only), follows jmp thunks; reads the bytes behind rip-relative operands."""
import sys, capstone
sys.path.insert(0,'D:/VC2VI/tools'); from gmem import Game
g=Game(); md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64); md.detail=True
n=int(sys.argv[2]) if len(sys.argv)>2 else 40
for r in sys.argv[1].split(','):
    a=g.base+int(r,16); print('==',r)
    for hop in range(4):
        c=g.rd(a,900); i=next(md.disasm(c,a))
        if i.mnemonic=='jmp' and i.operands[0].type==2: a=i.operands[0].imm; print('  -> %x'%(a-g.base)); continue
        break
    k=0
    for i in md.disasm(c,a):
        x=''
        for o in i.operands:
            if o.type==3 and o.mem.base==capstone.x86.X86_REG_RIP: t=i.address+i.size+o.mem.disp; x+=' ; [%x] = %s'%(t-g.base,(g.rd(t,8) or b'').hex())
            elif o.type==2 and i.mnemonic in('call','jmp'): x+=' ; %x'%(o.imm-g.base)
        print('  %x %s %s%s'%(i.address-g.base,i.mnemonic,i.op_str,x)); k+=1
        if k>=n or i.mnemonic in('ret','int3'): break
