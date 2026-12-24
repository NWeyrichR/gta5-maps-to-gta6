"""bit_split.py [kind]: which bytes of the entity, its type and the type's running info separate the visible things with node bit 0x40 from those without"""
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');K=int(sys.argv[1]) if len(sys.argv)>1 else 1;sys.argv=['x']
import visible as v
G,B=v.G,v.B;raw=G.rd(v.A,0x20*6000);S={}
for i in range(6000):
    e,f,mm,w,k=struct.unpack_from('<QfIQQ',raw,32*i)
    if 0x10000<e<1<<47 and k>>33&15==K: S[e]=(k>>43&1,f)
D={}
for e,(on,f) in S.items():
    try:
        x=G.rd(e,0x140);a=struct.unpack_from('<Q',x,0x20)[0];D[e]=dict(ent=x,type=G.rd(a,0x120),dist=f)
        dr=struct.unpack_from('<Q',x,0x28)[0];D[e]['draw']=G.rd(dr,0xC0) if 0x10000<dr<1<<47 else bytes(0xC0)
    except Exception: pass
on=[e for e in D if S[e][0]];off=[e for e in D if not S[e][0]];print(len(on),'with',len(off),'without')
for part in ('ent','type','draw'):
    R=[];n=len(D[on[0]][part])
    for o in range(n):
        for bit in range(8):
            p=sum(D[e][part][o]>>bit&1 for e in on)/len(on);q=sum(D[e][part][o]>>bit&1 for e in off)/len(off);R.append((abs(p-q),o,bit,p,q))
    R.sort(reverse=True);print(part);[print('  +%02X bit %d: with %.2f without %.2f'%(o,b,p,q)) for d,o,b,p,q in R[:14]]
