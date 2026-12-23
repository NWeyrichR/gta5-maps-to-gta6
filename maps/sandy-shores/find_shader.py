"""find_shader.py archive outdir start stop name [name ...]: drawables that use a shader (by name) -> <outdir>/<shader>/<drawable>@<offset>.res, at most 6 smallest per shader"""
import sys,re,struct,os
sys.path.insert(0,'D:/VC2VI/tools');from carve_meta import zhead,read_resource,inflate_at
def j(s):
    h=0
    for c in s.lower().encode(): h=(h+c)&0xffffffff;h=(h+(h<<10))&0xffffffff;h^=h>>6
    h=(h+(h<<3))&0xffffffff;h^=h>>11;return (h+(h<<15))&0xffffffff
A,O,a,b=sys.argv[1],sys.argv[2],int(sys.argv[3],16),int(sys.argv[4],16);W={struct.pack('<I',j(n)):n for n in sys.argv[5:]};got={n:[] for n in sys.argv[5:]}
NAME=re.compile(rb'([a-z0-9_\-]{3,80})\.#dr\x00');size=os.path.getsize(A);seen=0
with open(A,'rb') as f:
    pos=a
    while pos<min(b,size):
        f.seek(pos);buf=f.read(1<<26)
        if not buf: break
        for i in range(0,len(buf)-32,4096):
            if any(buf[i:i+16]) or not zhead(buf[i+16:i+18]): continue
            try: r=read_resource(f,pos+i,size)
            except Exception: continue
            s=r[0];m=NAME.search(s)
            if not m: continue
            seen+=1
            for h,n in W.items():
                k=s.find(h)
                while k>=0 and k%16: k=s.find(h,k+1)
                if k>=0:
                    got[n].append((len(s),m[1].decode(),pos+i));os.makedirs(f'{O}/{n}',exist_ok=True)
                    if sorted(got[n])[:6].count(got[n][-1]): open(f'{O}/{n}/{m[1].decode()}@{pos+i:012x}.res','wb').write(s)
        pos+=len(buf)
        print(hex(pos),seen,{n:len(v) for n,v in got.items()},flush=True)
for n,v in got.items(): print(n,len(v),[(q[1],hex(q[2]),q[0]) for q in sorted(v)[:8]])
