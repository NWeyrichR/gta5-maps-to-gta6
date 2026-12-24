"""split_seen.py: after types built with ZSPLIT=1: for our visible models, by group (0 none, 1 texture name, 2 physics name, 3 both): node bit 0x40 and the type's +0x84 / +0x98"""
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');sys.path.insert(0,'D:/VC2VI/tools');sys.argv=['x']
import visible as v
from make_test_zmap import joaat
G,B=v.G,v.B;F=v.names();raw=G.rd(v.A,0x20*6000);C=collections.Counter();S=set()
for i in range(6000):
    e,f,mm,w,k=struct.unpack_from('<QfIQQ',raw,32*i)
    if not 0x10000<e<1<<47 or e in S: continue
    try: b=G.u('4I',G.u('Q',G.u('Q',e+0x28)[0]+8)[0]+0x20);t=G.u('Q',e+0x20)[0];a=G.u('I',t+0x84)[0];c=G.u('I',t+0x98)[0]
    except Exception: continue
    if b in F: S.add(e);C[F[b].split('_')[1],joaat(F[b])&3,'bit43 %d'%(k>>43&1),'+84&20 %d'%(a>>5&1),'+98&10 %d'%(c>>4&1)]+=1
for a,n in sorted(C.items()): print(a,n)
