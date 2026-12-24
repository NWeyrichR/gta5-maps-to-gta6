"""tex_reads.py [name part ...]: plugins/vc2vi_reads.log (every read of our textures) by texture: when, which levels (bytes), where to. Without names: totals, most read, and places of the buffer used by several textures"""
import sys,struct,collections,bisect
LOG='C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_reads.log'
def table():
    """(pool, place in k.bin) -> texture. Places come from the index: the added records in order of their data"""
    N={int(q[2],16):q[0] for q in (l.split() for l in open('D:/GTAV/out/pool/names.txt'))};out={}
    for k in range(4):
        b=open(f'D:/GTAV/out/pool/{k}.idx','rb').read();n=struct.unpack_from('<I',b,4)[0];o=8+n;fs,vs,end,et=struct.unpack_from('<4Q',b,o);sc,cnt,nc,gap=struct.unpack_from('<4I',b,o+32);o+=48+16
        R=b[o:o+16*cnt];K=struct.unpack_from(f'<{cnt}Q',b,o+16*cnt);L=[]
        for i in range(cnt):
            if K[i] in N: a,bb,c,d=struct.unpack_from('<4I',R,16*i);L.append(((c&0x1FFFFF)*4096-vs-gap,N[K[i]],(a&0x3fff)+1,(a>>14&0x3fff)+1,a>>28,bb&7))
        out[k]=sorted(L)
    return out
if __name__=='__main__':
    T=table();S={k:[x[0] for x in v] for k,v in T.items()};E=[];miss=0
    for l in open(LOG):
        t,k,at,size,dst,page,opt=l.split();k,at=int(k),int(at);i=bisect.bisect_right(S[k],at)-1
        if i<0: miss+=1;continue
        E.append((int(t),T[k][i][1],at-S[k][i],int(size),dst,int(page,16),T[k][i][2:]))
    t0=E[0][0];print(len(E),'reads in',(E[-1][0]-t0)//1000,'s, unknown',miss,'MB',sum(e[3] for e in E)>>20,'buffers',collections.Counter(e[4] for e in E).most_common(4))
    if sys.argv[1:]:
        for e in E:
            if any(e[1].startswith(a) for a in sys.argv[1:]): print('%7.1f s %-26s +%-8d %7d bytes to %s %x  %s'%((e[0]-t0)/1000,*e[1:6],e[6]))
    else:
        print('most read',collections.Counter(e[1] for e in E).most_common(12))
