"""breaks.py: things of San Andreas that can be knocked down, as GTA VI's own fragments (docs/PROPS.md). San Andreas lists them itself in data/object.dat, with their mass and the force that tears them off the ground.
A fragment here is one body: the page of VI's barrel is the mould, the drawable is ours (whole.py models), the shapes are boxes from San Andreas' collision. At +0xBC of the page stands the force needed to set it loose; VI's chain-link fence has 500.
  breaks.py [model ...]   writes work/whole/out/<name>.frag.rsc; whole.py world and pack use them"""
import sys,os,re,struct,json,math,collections
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
import numpy as np
from sa import *
from dff import clump,cols
from v2vi import vi_body
MOULD='D:/SADLC/work/frag/vi/prop_am_barrel_metal_01a.zft';END=0x2900;OUT='D:/SADLC/work/whole/out/';FRAGMENT=0x03;TYPES='sa_types_break.ityp'
MOVES,PLACE=0x01120000,0x180090      # flags of the type (as VI's lamp posts and fences; 20000 = can move, in every one of its 225,699 fragment records) and of the place (no 4: stays put). Without them the thing is drawn but has no body at all
WANT=re.compile(r'lamp|light|traffic|sign|fence|mesh|f_wood|f_r_wood|f_iron|bollard|bench|bin\d|^bin|dump|bag|box|hydrant|newstand|crate|cone|pal+et|barrel|barrier|woodpanel|spkrs|_panel|trolly|drum|sprunk|candy|wastebin|streetl|roadwarn|hairpin|bustop|parktable|lounger|chr_tbl|haybreak|traincross|banner|papermachn|dyn_(post|gaz|aircon|scaf|cor|ladder|wood)|noodlecart|icescart|chillidog')
NOT=re.compile(r'veg_|tree|palm|door|carshow|portakabin|phonebooth|petrol|gaspump|floodbeam|canopy|life|grasshouse|warewin|striptlight|gate|car[12]$|ship|container|a51_sci')
METAL,WOOD,LINK,PLASTIC,STONE=0x7646,0x15B8,0x774F,0x437C,0x09E0
def surface(n): return LINK if re.search(r'mesh|fence',n) else WOOD if re.search(r'wood|bench|box|crate|pal|table|chr_tbl',n) else PLASTIC if re.search(r'bag|cone|lounger',n) else STONE if re.search(r'bollard|barrier',n) else METAL
def listed():
    o={}
    for l in open(G+'data/object.dat',encoding='latin1'):
        q=[x for x in re.split(r'[,\s]+',l.split(';')[0].strip()) if x]
        if l[0] not in ';*' and len(q)>12 and re.match(r'[\d.]+$',q[1]): o[q[0].lower()]=dict(mass=float(q[1]),force=float(q[6]))
    return o
def chosen(d):
    """the models of the map that become fragments: listed, near, without hours, never the parent of others"""
    D,P=d['D'],d['P'];L=listed();far={D[P[k][0]][0] for k in d['far']}
    return {D[P[k][0]][0] for k in d['near'] if (m:=D[P[k][0]][0]) in L and WANT.search(m) and not NOT.search(m) and m not in far and not D[P[k][0]][4]}
def weight(n,q,size):
    """San Andreas writes 50000 for things it only breaks and never moves: those by their size"""
    if q['mass']<5000: return max(q['mass'],1.)
    x,y,z=size;return float(np.clip(min(x*y,y*z,x*z,key=lambda a:-a)*18,15,600))
def force(q): return 0. if q['force']<=1 else float(np.clip(q['force']*2.,60,500))      # a lamp post (240) as VI's fence (500); 9999, "breaks where it stands", too
def shapes(n,V,c):
    """[(half size, middle)], at most four: a tall thing stands on a slim box round its foot, everything else has San Andreas' boxes or the hull of each piece"""
    lo,hi=V.min(0),V.max(0);size=hi-lo;foot=V[V[:,2]<lo[2]+max(.6,size[2]*.25)];a,b=foot.min(0),foot.max(0)
    if size[2]>2.2 and max(b[0]-a[0],b[1]-a[1])<1.3 and re.search(r'lamp|light|traffic|sign|post',n):
        w=np.maximum((b-a)[:2]/2,.05);w=np.minimum(w,.35);m=(a+b)[:2]/2;o=[((w[0],w[1],size[2]/2),(m[0],m[1],(lo[2]+hi[2])/2))]
        top=V[V[:,2]>lo[2]+size[2]*.75];p,q=top.min(0),top.max(0)
        if max((q-p)[:2])>1.2: h=np.maximum((q-p)/2,.05);h[2]=min(h[2],.2);o.append((tuple(h),((p[0]+q[0])/2,(p[1]+q[1])/2,q[2]-h[2])))       # the arm
        return o
    B=[(np.array(x[0]),np.array(x[1])) for x in c[4]] if c else []
    if c and not B and len(c[6]):                                                           # pieces of the mesh that hang together
        F=np.asarray(c[6]).reshape(-1,3);up=list(range(len(c[5])))
        def root(i):
            while up[i]!=i: up[i]=up[up[i]];i=up[i]
            return i
        for t in F: a_,b_,d_=(root(int(x)) for x in t);up[b_]=a_;up[root(d_)]=a_
        g=collections.defaultdict(list)
        for i in np.unique(F): g[root(int(i))].append(c[5][int(i)])
        B=[(np.min(v,0),np.max(v,0)) for v in g.values()]
    if not B or len(B)>4: B=[(lo,hi)]
    return [(tuple(np.maximum((b-a)/2,.03)),tuple((a+b)/2)) for a,b in B]
KEYS=[0x3D7E4858,0xBD11F160,0x88FB8943,0x04D1691D]                                         # names of shapes, taken from VI's own things
def named(n):
    """name of a shape -> its number: two groups of 16 marks (the name's low 7 bits, 80: free) and 16 pairs; the group is the name >> 7, odd or even"""
    g=[bytearray(b'\x80'*16+bytes(128)) for _ in range(2)];u=[0,0]
    for i,k in enumerate(KEYS[:n]): w=k>>7&1;g[w][u[w]]=k&0x7F;struct.pack_into('<II',g[w],16+8*u[w],k,i);u[w]+=1
    return bytes(g[0]+g[1])
def build(n,V,c,q):
    m=bytearray(open(MOULD,'rb').read()[:END]);Q=lambda o: struct.unpack_from('<Q',m,o)[0];P=lambda o: Q(o)&0xFFFFFFF
    def put(d): m.extend(bytes(-len(m)%16));a=len(m);m.extend(d);return a
    ptr=lambda o,a: struct.pack_into('<Q',m,o,0x50000000|a)
    lo,hi=V.min(0),V.max(0);S=shapes(n,V,c);mass=weight(n,q,hi-lo);vol=[8*h[0]*h[1]*h[2] for h,_ in S];su=surface(n)
    B=[];C=bytearray();T=bytearray();I=np.zeros(3);W=[mass*v/sum(vol) for v in vol];cg=sum(w*np.array(a) for w,(_,a) in zip(W,S))/mass
    stock=bytes(m[P(0x28):P(0x28)+0x50]);comp=P(P(0x10)+0x20);phys=P(0x10);F0=bytes(m[P(comp+0x88):P(comp+0x88)+16])
    for k,((h,at),w,v) in enumerate(zip(S,W,vol)):
        x,y,z=h;i=np.array([(y*y+z*z)/3,(x*x+z*z)/3,(x*x+y*y)/3]);b=bytearray(0x70);b[0x10:0x14]=bytes([3,1,0,0]);struct.pack_into('<I',b,0x18,KEYS[k]);struct.pack_into('<f',b,0x14,math.sqrt(x*x+y*y+z*z));struct.pack_into('<4f',b,0x20,x,y,z,min(min(h)/4,.04));struct.pack_into('<3fI',b,0x30,-x,-y,-z,2)
        struct.pack_into('<H',b,0x4C,su);struct.pack_into('<4f',b,0x60,*i,v);B.append(put(b));e=bytearray(stock);struct.pack_into('<4f',e,0,0,0,0,1);struct.pack_into('<3f',e,0x10,*at);struct.pack_into('<4f',e,0x20,*(w*i),w);struct.pack_into('<Q',e,0x30,0x50000000|B[-1]);struct.pack_into('<HH',e,0x48,0,k);C+=e
        for r in ((1,0,0),(0,1,0),(0,0,1),at): T+=struct.pack('<4f',*r,4*r[1]-3*r[2])
        d=np.array(at)-cg;I+=w*i+w*np.array([d[1]**2+d[2]**2,d[0]**2+d[2]**2,d[0]**2+d[1]**2])
    N=len(S);ptr(0x28,put(C));struct.pack_into('<H',m,0x36,N);g=P(0x20);struct.pack_into('<4H',m,g+0x1A,0,N,N,N)      # where the group's shapes begin and where each kind ends: all four, or a hit on the second shape finds no piece and the game falls (5452E6B)
    ptr(comp+0x70,put(struct.pack('<%dQ'%N,*[0x50000000|b for b in B])));t=put(T);ptr(comp+0x78,t);ptr(comp+0x80,t);ptr(comp+0x88,put(F0*N));ptr(comp+0x90,put(struct.pack('<IIQ',2,N,0x50000000|put(named(N)))))
    mn=np.min([np.array(a)-h for h,a in S],0);mx=np.max([np.array(a)+h for h,a in S],0);cen=(mn+mx)/2;struct.pack_into('<HH',m,comp+0x98,N,N)
    struct.pack_into('<f',m,comp+0x14,float(np.linalg.norm(mx-cen)));struct.pack_into('<3f',m,comp+0x20,*mx);struct.pack_into('<3f',m,comp+0x30,*mn);struct.pack_into('<3f',m,comp+0x40,*cen);struct.pack_into('<3f',m,comp+0x50,*cg);struct.pack_into('<4f',m,comp+0x60,*(I/mass),sum(vol))
    struct.pack_into('<4f',m,phys+0x40,*I,mass);struct.pack_into('<4f',m,phys+0x50,*(1/I),1/mass);struct.pack_into('<3f',m,0x60,*cg);struct.pack_into('<f',m,0xBC,force(q))
    m[P(8)+9]=1                                                                             # the page's map of blocks: one for the graphics (the barrel has two), else no packer takes the file
    # the drawable: our page behind the mould's, every pointer of its own moved; the graphics part stays as it is
    bl=vi_body.unstored(open(OUT+'sa_%s.stored.rsc'%n,'rb').read());assert len(bl)==2,len(bl);d=bytearray(bl[0]);m.extend(bytes(-len(m)%0x1000));base=len(m);size=len(d)
    for o in range(0,size-7,8):
        v,=struct.unpack_from('<Q',d,o)
        if v>>28==5 and v&0xFFFFFFF<size: struct.pack_into('<Q',d,o,v+base)
    old=P(0x18);struct.pack_into('<Q',d,8,0);struct.pack_into('<Q',d,0xC8,0);d[0x18:0x20]=m[old+0x18:old+0x20];m.extend(d);a=put(bytes(m[base:base+0xB8])+bytes(m[old+0xB8:old+0x110]));ptr(0x18,a);m[0x80:0x90]=m[a+0x20:a+0x30]
    m.extend(bytes(-len(m)%16));open(OUT+'sa_%s.frag.rsc'%n,'wb').write(vi_body.stored([bytes(m),bl[1]]));return N,mass,force(q)
def types(stored,names):
    """the records of a types file made for drawables: asset type 1, and the key at +0x28 instead of +0x20 (0xB8 bytes each)"""
    from v2vi import metafile
    m=metafile.parse(b''.join(vi_body.unstored(stored)));n=0
    for b in m.blocks:
        if b[0]!=0x82D6FC83: continue
        x=bytearray(b[1])
        for o in range(0,len(x),0xB8):
            assert x[o+0x84]==2;x[o+0x84]=1;x[o+0x28:o+0x30]=x[o+0x20:o+0x28];x[o+0x20:o+0x28]=bytes(8);n+=1
            old,=struct.unpack_from('<I',x,o+0x30);new=MOVES|old&0x10000                       # 10000: seen from both sides
            for at in (0x30,0x68): struct.pack_into('<I',x,o+at,new)
            struct.pack_into('<I',x,o+0xB0,3)
        b[1]=bytes(x)
    assert n==names,(n,names);return vi_body.stored([metafile.build(m)])
def main(only=()):
    import pickle
    d=pickle.load(open('D:/SADLC/work/whole/data.pickle','rb'));L=listed();M=sorted(chosen(d));g=Img(G+'models/gta3.img');C={};o={};bad=[]
    for f in g.d:
        if f.endswith('.col'):
            for c in cols(g.get(f)): C[c[0]]=c
    for n in only or M:
        try:
            V=[]
            for nm,X,ge in clump(g.get(n+'.dff')):
                if re.search(r'_dam$|_vlo$',nm): continue
                v=np.asarray(ge['pos'],float).reshape(-1,3);V.append(np.c_[v,np.ones(len(v))]@X)
            o[n]=build(n,np.concatenate(V)[:,:3],C.get(n),L[n])
        except Exception as e: bad.append((n,repr(e)[:90]))
    if not only: json.dump(sorted(o),open('D:/SADLC/work/whole/breaks.json','w'))
    print(len(o),'things that break, at',sum(d['D'][d['P'][k][0]][0] in o for k in d['near']),'places; left:',len(bad),bad[:8]);print(list(o.items())[:12])
if __name__=='__main__': main(sys.argv[1:])
