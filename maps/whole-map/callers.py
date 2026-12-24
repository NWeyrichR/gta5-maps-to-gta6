"""callers.py rva ...: functions of the game that call or jump to these addresses (from D:/SANDY/out/code.bin)"""
import sys,bisect,pickle,collections;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
b=np.fromfile('D:/SANDY/out/code.bin','u1');T=pickle.load(open('D:/SANDY/out/pdata.pkl','rb'));S=[x[0] for x in T];W=[int(a,16) for a in sys.argv[1:]];F=collections.defaultdict(list);Z=1<<24
for s in range(0,len(b)-8,Z):
    c=b[s:s+Z+8];o=np.flatnonzero((c[:Z]&0xFE)==0xE8);o=o[o+5<=len(c)];d=(c[o+1].astype('i8')|c[o+2].astype('i8')<<8|c[o+3].astype('i8')<<16|c[o+4].astype('i8')<<24);d=np.where(d>=1<<31,d-(1<<32),d);t=o+s+5+d
    for w in W:
        for i in np.flatnonzero(t==w): a=int(o[i])+s;k=bisect.bisect_right(S,a)-1;F[w].append((T[k] if k>=0 and T[k][0]<=a<T[k][1] else (a,a),a))
for w in W: print(hex(w),'called from',[(hex(f[0]),hex(f[1]-f[0]),hex(a)) for f,a in F[w]])
