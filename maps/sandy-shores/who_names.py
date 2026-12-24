"""who_names.py outdir part/parts names.txt [max]: every metadata resource of levels.rpf (types, maps) that holds the joaat or the 64-bit key of one of the names -> outdir/<offset>.sys and a line"""
import sys,os,zlib,struct
import array
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from carve_meta import zhead,inflate_at
from make_test_zmap import joaat
from mm3 import mm3_64
O=sys.argv[1];k,K=map(int,sys.argv[2].split('/'));N=[l.strip() for l in open(sys.argv[3]) if l.strip()];most=int(sys.argv[4]) if len(sys.argv)>4 else 40
A=os.path.expanduser('~/Documents/GTAVI/levels.rpf');T=os.path.getsize(A);os.makedirs(O,exist_ok=True);W=1<<26
name={**{joaat(n):n for n in N},**{mm3_64(n)&0xffffffff:n for n in N}};want=set(name);Z=bytes(16);seen=n=0
with open(A,'rb') as f,open(A,'rb') as g:
    for w in range(k,T//W+1,K):
        f.seek(w*W);b=f.read(W+4128)
        for p in range(0,min(W,len(b)-32),4096):
            if b[p+16]!=0x78 or b[p:p+16]!=Z: continue
            try: h=zlib.decompressobj().decompress(b[p+16:p+4112],64)
            except zlib.error: continue
            if h[0x10:0x14]!=b'0DRP': continue
            try: s,_=inflate_at(g,w*W+p+16)
            except Exception: continue
            seen+=1;v=array.array('I',bytes(s[:len(s)&~3]));hit=want.intersection(v)
            if len(hit):
                u=sorted({name[int(x)] for x in hit});n+=1
                if n<=most: open(f'{O}/{w*W+p:012x}.sys','wb').write(s)
                print('%012x'%(w*W+p),h[0x14:0x16].hex(),len(s),len(u),u[:3],flush=True)
print('resources',seen,'hits',n)
