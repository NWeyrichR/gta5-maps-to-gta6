"""tex_by_file.py a b [...]: for the files of tile (a, b): how many of their textures the running game has, wants and has not; to see whether whole files are left out"""
import sys,glob,struct,zlib,os;sys.path.insert(0,'D:/GTAV/tools');import tex_slots as s
K={s.R[k][2]:k for k in s.R};P=struct.Struct('<Q')
def keys(f):
    b=open(f,'rb').read();d=zlib.decompressobj(-15).decompress(b[16:]);n=len(d)//8;return {v for v in struct.unpack(f'<{n}Q',d[:8*n]) if v in s.N},len(b)
if __name__=='__main__':
    A=list(map(int,sys.argv[1:]))
    for a,b in zip(A[::2],A[1::2]):
        for f in sorted(glob.glob(f'D:/GTAV/stream/vc2vi_ss/vc2vi_s?_{a}_m{-b}.zdr')+glob.glob(f'D:/GTAV/stream/vc2vi_ss/vc2vi_s?_{a}_m{-b}_*.zdr')):
            k,n=keys(f);g=[0]*3;names=[]
            for x in k:
                if x not in K: g[2]+=1
                else:
                    q=s.S[K[x]];ok=q[4]>0;g[0 if ok else 1]+=1
                    if not ok: names.append(s.N[x][:18]+('' if q[1]&31 else '*'))
            print('%-22s %8d bytes, textures %3d: there %3d, waiting %3d, no slot %3d  %s'%(os.path.basename(f)[:-4],n,len(k),*g,' '.join(names[:5])))
