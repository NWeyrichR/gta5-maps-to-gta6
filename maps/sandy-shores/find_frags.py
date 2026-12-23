"""find_frags.py archive outdir start stop regex: fragments (.#ft: breakable or bending props) of the archive; all names -> <outdir>/names.txt, those that match the regex are saved as <name>@<offset>.res"""
import sys,re,os
sys.path.insert(0,'D:/VC2VI/tools');from carve_meta import zhead,read_resource
A,O,a,b=sys.argv[1],sys.argv[2],int(sys.argv[3],16),int(sys.argv[4],16);want=re.compile(sys.argv[5]);NAME=re.compile(rb'([a-z0-9_\-]{3,80})\.#ft\x00');size=os.path.getsize(A);n=kept=0
os.makedirs(O,exist_ok=True)
with open(A,'rb') as f,open(O+'/names.txt','a') as out:
    pos=a
    while pos<min(b,size):
        f.seek(pos);buf=f.read(1<<26)
        if not buf: break
        for i in range(0,len(buf)-32,4096):
            if any(buf[i:i+16]) or not zhead(buf[i+16:i+18]): continue
            try: s,g=read_resource(f,pos+i,size)[:2]
            except Exception: continue
            m=NAME.search(s)
            if not m: continue
            n+=1;nm=m[1].decode();out.write(f'{nm} {pos+i:012x} {len(s)} {len(g) if hasattr(g,"__len__") else 0}\n')
            if want.search(nm): kept+=1;open(f'{O}/{nm}@{pos+i:012x}.res','wb').write(s)
        pos+=len(buf);out.flush();print(hex(pos),n,kept,flush=True)
