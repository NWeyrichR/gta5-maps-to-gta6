"""xref_state.py rva...: code that refers to an address of the image by a rip-relative 32-bit displacement"""
import sys,struct,capstone,glob,array
E=glob.glob('C:/Users/nic/Documents/GTAVI/game_scarlett_master*.exe')[0];f=open(E,'rb');h=f.read(4096);pe=struct.unpack_from('<I',h,0x3c)[0];n=struct.unpack_from('<H',h,pe+6)[0];o=pe+24+struct.unpack_from('<H',h,pe+20)[0]
S=[struct.unpack_from('<8sIIIIIIHHI',h,o+40*i) for i in range(n)]
T={int(a,16) for a in sys.argv[1:]}; md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
for s in S:
    if not s[9]&0x20000000: continue
    va,rs,raw=s[2],s[3],s[4]; f.seek(raw); d=f.read(rs)
    for sh in range(4):
        a=array.array('i'); a.frombytes(d[sh:sh+(len(d)-sh)//4*4]); b=va+sh+4
        for i,v in enumerate(a):
            if v+b+4*i in T:
                p=sh+4*i
                ins=list(md.disasm(d[p-3:p+60],va+p-3))[:11]
                print(hex(va+p-3),' | '.join(f'{x.mnemonic} {x.op_str}' for x in ins)[:300])
