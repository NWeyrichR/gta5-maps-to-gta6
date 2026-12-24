"""visible.py [n]: the game's list of what the views see (image+0x940BFF0, items of 0x20: u64 entity, float, u32, u64 view mask << 8, u64 marks), ends image+..: names ours by the ball of the drawable ([entity+0x28]+8, +0x20)"""
import sys,struct,glob,zlib,collections;sys.path.insert(0,'D:/GTAV/tools');import gmem
G=gmem.Game();B=G.base;A=B+0x940BFF0
def names():
    F={}
    for f in glob.glob('D:/GTAV/stream/vc2vi_ss/vc2vi_s*.zdr'):
        q=f.replace('\\','/').split('/')[-1][:-4];p=q.split('_')
        if p[1][:3]=='sar' or (p[2].isdigit() and 6<=int(p[2])<=13 and p[3][1:].isdigit() and 49<=int(p[3][1:])<=57): F[struct.unpack('<4I',zlib.decompressobj(-15).decompress(open(f,'rb').read(65536)[16:],64)[32:48])]=q
    return F
if __name__=='__main__':
    F=names();raw=G.rd(A,0x20*int(sys.argv[1] if len(sys.argv)>1 else 9000));O=[];n=0;last=0
    for i in range(len(raw)//32):
        e,f,m,v,k=struct.unpack_from('<QfIQQ',raw,32*i)
        if not 0x10000<e<1<<47: continue
        n+=1;last=i
        try:
            q=G.u('Q',e+0x28)[0];d=G.u('Q',q+8)[0];b=G.u('4I',d+0x20)
        except Exception: continue
        if b in F: O.append((F[b],i,'%.1f'%f,hex(m),hex(v),hex(k)))
    print('items',n,'last',last)
    C=collections.defaultdict(list)
    for o in O: C[o[0]].append(o[1:])
    for q in sorted(C): print(q,len(C[q]),C[q][:3])
