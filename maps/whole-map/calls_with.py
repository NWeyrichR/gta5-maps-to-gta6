"""calls_with.py rva [n]: every direct call or jump to a function, with the last instructions before it that set ecx, edx or r8 (to see with which value it is called)"""
import sys,struct,bisect,pickle;sys.path[:0]=['D:/VC2VI/pylib'];import capstone,numpy as np
b=open('D:/SANDY/out/code.bin','rb').read();md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);T=pickle.load(open('D:/SANDY/out/pdata.pkl','rb'));S=[x[0] for x in T]
r=int(sys.argv[1],16);a=np.frombuffer(b,np.uint8);p=np.flatnonzero((a[:-5]==0xE8)|(a[:-5]==0xE9))
d=a[p+1].astype(np.int64)|a[p+2].astype(np.int64)<<8|a[p+3].astype(np.int64)<<16|a[p+4].astype(np.int64)<<24;d=np.where(d>=1<<31,d-(1<<32),d);H=p[p+5+d==r]
print(len(H),'places')
for h in H.tolist():
    k=bisect.bisect_right(S,h)-1;s,e=T[k]
    if not s<=h<e: print(hex(h),'no function');continue
    I=list(md.disasm(b[s:h],s));w=[f'{i.mnemonic} {i.op_str}' for i in I[-14:] if i.op_str.split(',')[0] in('edx','dx','rdx','r8d','r8')]
    print('%x in %x: %s'%(h,s,' | '.join(w[-3:])))
