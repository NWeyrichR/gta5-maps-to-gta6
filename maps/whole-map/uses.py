"""uses.py lo[-hi] ...: functions of the game that use these addresses (hex, rip-relative), from the saved code D:/SANDY/out/code.bin; seconds"""
import sys,bisect,pickle,collections;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
b=np.fromfile('D:/SANDY/out/code.bin','u1');T=pickle.load(open('D:/SANDY/out/pdata.pkl','rb'));S=[x[0] for x in T]
R=[(int(a.split('-')[0],16),int(a.split('-')[-1],16)+(0 if '-' in a else 1)) for a in sys.argv[1:]];F=collections.defaultdict(set);Z=1<<24
for s in range(0,len(b)-8,Z):
    c=b[s:s+Z+8];o=np.flatnonzero((c[:Z]&0xC7)==5);o=o[o+5<=len(c)];d=(c[o+1].astype('i8')|c[o+2].astype('i8')<<8|c[o+3].astype('i8')<<16|c[o+4].astype('i8')<<24);d=np.where(d>=1<<31,d-(1<<32),d);t=o+s+5+d
    for lo,hi in R:
        for i in np.flatnonzero((t>=lo)&(t<hi)): a=int(o[i])+s;k=bisect.bisect_right(S,a)-1;F[T[k][0] if k>=0 and T[k][0]<=a<T[k][1] else a].add(int(t[i]))
for f in sorted(F): print(hex(f),[hex(x) for x in sorted(F[f])][:10])
