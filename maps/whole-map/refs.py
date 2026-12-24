"""refs.py rva ...: every place of the code that calls, jumps to or takes the address of these functions (rip-relative), with the function it is in"""
import sys,bisect,pickle;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
b=open('D:/SANDY/out/code.bin','rb').read();T=pickle.load(open('D:/SANDY/out/pdata.pkl','rb'));S=[x[0] for x in T]
def fn(x): k=bisect.bisect_right(S,x)-1;return hex(T[k][0]) if T[k][0]<=x<T[k][1] else '-'
D=[]
for z in range(4): D.append((z,np.frombuffer(b[z:z+(len(b)-z)//4*4],'<i4').astype('i8')))
for a in sys.argv[1:]:
    t=int(a,16);r=[]
    for z,d in D:
        p=np.arange(len(d))*4+z
        for i in p[d+p+4==t]: i=int(i);r.append((i,{0xE8:'call',0xE9:'jmp'}.get(b[i-1],'lea/other'),fn(i)))
    print(a,[(hex(i),k,f) for i,k,f in sorted(r)][:30])
