"""find_bytes.py regex [...]: places in the game's code (D:/SANDY/out/code.bin) where the bytes match, with the function and the instruction"""
import re,sys,bisect,pickle;sys.path.insert(0,'D:/VC2VI/pylib');import capstone
b=open('D:/SANDY/out/code.bin','rb').read();T=pickle.load(open('D:/SANDY/out/pdata.pkl','rb'));S=[x[0] for x in T];md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
for r in sys.argv[1:]:
    for m in re.finditer(r.encode(),b,re.S):
        k=bisect.bisect_right(S,m.start())-1;i=next(md.disasm(b[m.start():m.start()+15],m.start()),None)
        if i: print(hex(T[k][0]) if T[k][0]<=m.start()<T[k][1] else '-',hex(m.start()),i.mnemonic,i.op_str)
