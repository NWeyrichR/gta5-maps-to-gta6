"""sa.py: reads GTA San Andreas (PC): IMG archives, IDE definitions, IPL placements (text and binary). Reads only."""
import struct,os,re,collections
G='E:/SteamLibrary/steamapps/common/Grand Theft Auto San Andreas/'
class Img:
    def __init__(s,p):
        s.f=open(p,'rb');h=s.f.read(8);assert h[:4]==b'VER2',h[:4];s.d={}
        t=s.f.read(32*struct.unpack('<I',h[4:])[0])
        for i in range(0,len(t),32):
            o,a,b,n=struct.unpack_from('<IHH24s',t,i);n=n.split(b'\0')[0].decode('latin1').lower();s.d.setdefault(n,(o*2048,(a or b)*2048))
    def get(s,n): o,z=s.d[n.lower()];s.f.seek(o);return s.f.read(z)
def lists():
    ide=[];ipl=[]
    for f in('default.dat','gta.dat'):
        for l in open(G+'data/'+f,encoding='latin1'):
            q=l.split('#')[0].split()
            if len(q)==2 and q[0]in('IDE','IPL'): (ide if q[0]=='IDE' else ipl).append(G+q[1].replace('\\','/'))
    return ide,ipl
def sections(p):
    s=None
    for l in open(p,encoding='latin1'):
        l=l.split('#')[0].strip()
        if not l: continue
        if s is None: s=l.lower();continue
        if l.lower()=='end': s=None;continue
        yield s,[x.strip() for x in re.split(r'[,\s]+',l) if x.strip()]
def defs(ide):
    """id -> (model, txd, draw distance, flags, hours or None); txd parents"""
    D={};par={}
    for p in ide:
        for s,q in sections(p):
            if s in('objs','tobj','anim'):
                try:
                    i=int(q[0])
                    if s=='anim': D[i]=(q[1].lower(),q[2].lower(),float(q[4]),int(q[5]) if len(q)>5 else 0,None,q[3].lower())
                    else:
                        r=q[3:-2] if s=='tobj' else q[3:]
                        if len(r)>2: r=r[1:1+int(q[3])]+[r[-1]]
                        D[i]=(q[1].lower(),q[2].lower(),max(float(x) for x in r[:-1]),int(r[-1]),tuple(map(int,q[-2:])) if s=='tobj' else None,None)
                except Exception as e: print('BAD',p[-24:],q,e)
            elif s=='txdp': par[q[0].lower()]=q[1].lower()
    return D,par
def places(ipl,img,D):
    """[(id, interior, x,y,z, qx,qy,qz,qw, lod index into this list or -1, source file)]; binary streams' lod points into the text file they belong to"""
    out=[];byname={}
    for p in ipl:
        b=len(out);n=os.path.basename(p).lower()[:-4]
        for s,q in sections(p):
            if s!='inst': continue
            i=int(q[0]);v=q[2:] if not re.match(r'^-?\d+$',q[1]) else q[1:]
            l=int(v[8]);out.append((i,int(v[0]),*map(float,v[1:8]),b+l if l>=0 else -1,n))
        byname[n]=b
    for n in sorted(img.d):
        m=re.match(r'(.+)_stream\d+\.ipl$',n)
        if not m: continue
        d=img.get(n);assert d[:4]==b'bnry',n
        c=struct.unpack_from('<I',d,4)[0];o=struct.unpack_from('<I',d,0x1C)[0];b=byname.get(m[1])
        if b is None: print('no text file for',n);continue
        for k in range(c):
            x,y,z,a,e,f,w,i,t,l=struct.unpack_from('<7fIIi',d,o+40*k)
            out.append((i,t,x,y,z,a,e,f,w,b+l if l>=0 else -1,n))
    return out
if __name__=='__main__':
    import time;t=time.time()
    ide,ipl=lists();g=Img(G+'models/gta3.img');gi=Img(G+'models/gta_int.img')
    D,par=defs(ide);P=places(ipl,g,D);print(len(g.d),'files;',collections.Counter(n.rsplit('.')[-1] for n in g.d))
    print('definitions',len(D),'txd parents',len(par),'placements',len(P),'unknown ids',sum(p[0] not in D for p in P))
    O=[p for p in P if p[1]&0xFF==0 and p[0] in D];print('interior values',collections.Counter(p[1] for p in P).most_common(12))
    print('outside',len(O),'models',len({p[0] for p in O}),'without dff',len({D[p[0]][0] for p in O if D[p[0]][0]+'.dff' not in g.d}),'without txd',len({D[p[0]][1] for p in O if D[p[0]][1]+'.txd' not in g.d}))
    lod={p[9] for p in P if p[9]>=0};print('lods',len(lod))
    for k,a in(('x',2),('y',3),('z',4)): print(k,min(p[a] for p in O),max(p[a] for p in O))
    c=collections.Counter((int(p[2]//500),int(p[3]//500)) for p in O);print('most in one 500 m square',c.most_common(5))
    c=collections.Counter(D[p[0]][0] for p in O);print('used most',c.most_common(12),'over 100 times:',sum(v>=100 for v in c.values()),sum(v for v in c.values() if v>=100));print(round(time.time()-t,1),'s')
