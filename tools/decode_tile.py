"""decode_tile.py tile.zdr: rebuild triangles from the GPU buffers, list pieces hanging high with nothing under them."""
import struct,sys,zlib,collections
def load(f):
    b=open(f,'rb').read(); _,sf,gf=struct.unpack_from('<III',b,4); S=(sf&0x7FFF0000)+(sf&0xFFF0); r=zlib.decompress(b[16:],-15); return r[:S],r[S:]
def geoms(f):
    s,g=load(f); Q=lambda o:struct.unpack_from('<Q',s,o)[0]; P=lambda o:Q(o)&0xFFFFFFF
    for L in range(4):
        if not Q(0x50+8*L): continue
        e=P(0x50+8*L)
        for mi in range(struct.unpack_from('<H',s,e+8)[0]):
            m=P(P(e)+8*mi)
            for gi in range(struct.unpack_from('<H',s,m+0x10)[0]):
                geo=P(P(m+8)+8*gi); vb=P(geo+0x68); ib=P(P(P(geo+0x40))+0x18)
                nm,_,nt,_,nr,_=struct.unpack_from('<6H',g,ib); w=ib+12; t0=w+16*nm; r0=t0+4*nt
                a=struct.unpack_from('<I',g,vb+0x6C)[0]; mn=struct.unpack_from('<3f',g,vb+0x60); st=struct.unpack_from('<3f',g,vb+0x70); po=(struct.unpack_from('<I',g,vb)[0]>>8)*2; od=((a+1)%3,(a+2)%3,a)
                T=[]
                for k in range(nt):
                    t=struct.unpack_from('<I',g,t0+4*k)[0]; ml=t>>21; rs=struct.unpack_from('<H',g,w+16*ml+4)[0]; tri=[]
                    for sh in (0,7,14):
                        i=struct.unpack_from('<H',g,r0+2*(rs+(t>>sh&127)))[0]; q=struct.unpack_from('<Q',g,vb+po+8*i)[0]
                        v=((q>>8)&0xFFFFFF,(q&0xFF)|((q>>32)&0xFFFF)<<8,q>>48); p=[0]*3
                        for j in range(3): p[od[j]]=mn[j]+v[j]*st[j]
                        tri.append(p)
                    T.append(tri)
                yield L,gi,T
if __name__=='__main__':
    for f in sys.argv[1:]:
        G=list(geoms(f)); hi=collections.Counter(); print(f[-22:],'LODs',collections.Counter(L for L,_,_ in G))
        for L,gi,T in G:
            z=[p[2] for t in T for p in t]; x=[p[0] for t in T for p in t]; y=[p[1] for t in T for p in t]
            deg=sum(1 for t in T if t[0]==t[1]==t[2])
            if L==0: print(' g%d tris %d x %.0f..%.0f y %.0f..%.0f z %.1f..%.1f'%(gi,len(T),min(x),max(x),min(y),max(y),min(z),max(z)))
            elif deg<len(T): print(' LOD',L,'draws',len(T)-deg)
