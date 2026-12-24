"""side_table.py: the side value (table + 0xC158: +0x10 one i16 per piece) of the stock pieces, by the kind of cell they lie in"""
import sys,struct,collections
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from gmem import Game
g=Game();q=lambda a:struct.unpack('<Q',g.rd(a,8))[0];m=q(g.base+0x92DB3B0);L=q(m);T=g.rd(m+0x138,60*68*12)
o=q(m+0xC158);s=struct.unpack('<7232h',g.rd(q(o+0x10),2*7232))
z=collections.defaultdict(collections.Counter)
for c in range(60*68):
    lo,hi,k,f=struct.unpack_from('<2f2h',T,12*c)
    for i in range(max(k,0)):
        if f+i<len(s): z['sea' if abs(hi-.3)<.01 and k==1 else 'mixed' if abs(lo-.3)<.01 else 'inland'][s[f+i]]+=1
for a,b in z.items(): print(a,sum(b.values()),'different',len(b),b.most_common(8))
