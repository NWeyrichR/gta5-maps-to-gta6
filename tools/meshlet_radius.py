import sys,struct,zlib
sys.path.insert(0,'D:/VC2VI/tools')
def radii(f):
    b=open(f,'rb').read(); _,sf,gf=struct.unpack_from('<III',b,4); raw=zlib.decompress(b[16:],-15); S=(sf&0x7FFF0000)+(sf&0xFFF0); s,G=raw[:S],raw[S:]
    Q=lambda o:struct.unpack_from('<Q',s,o)[0];P=lambda o:Q(o)&0xFFFFFFF
    m=P(P(P(0x50))); out=[]
    for gi in range(struct.unpack_from('<H',s,m+0x10)[0]):
        io=Q(P(P(P(P(m+8)+8*gi)+0x40))+0x18)&0xFFFFFFF; n=struct.unpack_from('<H',G,io)[0]
        out.append([struct.unpack_from('<e',G,io+14+16*k)[0] for k in range(n)])
    return out
for f in sys.argv[1:]:
    r=radii(f); a=sorted(x for g in r for x in g)
    print(f.split('/')[-1],'meshlets',len(a),'mediana %.1f p90 %.1f max %.1f m'%(a[len(a)//2],a[len(a)*9//10],a[-1]),'| >30 m:',sum(x>30 for x in a))
