"""sample_shader.py outdir step size part/parts name...: samples of levels.rpf (`size` MB in every `step` MB): drawables whose data name one of the shaders; only the first stream (the system part) is unpacked, so it is quick"""
import sys,os,zlib,struct,re
sys.path.insert(0,'D:/VC2VI/tools');from carve_meta import zhead,read_resource
def j(s):
    h=0
    for c in s.lower().encode(): h=(h+c)&0xffffffff;h=(h+(h<<10))&0xffffffff;h^=h>>6
    h=(h+(h<<3))&0xffffffff;h^=h>>11;return (h+(h<<15))&0xffffffff
O=sys.argv[1];step,size=int(sys.argv[2])<<20,int(sys.argv[3])<<20;p,P=map(int,sys.argv[4].split('/'));W={struct.pack('<I',j(n)):n for n in sys.argv[5:]}
A=os.path.expanduser('~/Documents/GTAVI/levels.rpf');T=os.path.getsize(A);os.makedirs(O,exist_ok=True);R=re.compile(rb'([a-z0-9_\-]{3,80})\.#[a-z]{2}\x00');n=0
with open(A,'rb') as f:
    for k in range(p,T//step+1,P):
        f.seek(k*step);b=f.read(size+(4<<20))
        for i in range(0,min(size,len(b)-32),4096):
            if any(b[i:i+16]) or not zhead(b[i+16:i+18]): continue
            try: s=zlib.decompressobj().decompress(b[i+16:i+16+(4<<20)],8<<20)
            except zlib.error: continue
            n+=1
            for h,w in W.items():
                q=s.find(h)
                while q>=0 and q%8: q=s.find(h,q+1)
                if q>=0:
                    m=R.search(s);nm=m[1].decode() if m else '?';a=k*step+i;print(w,nm,f'{a:012x}',len(s),hex(q),flush=True)
        if k%16==p%16: print('at %.1f GB, %d files'%(k*step/2**30,n),flush=True)
