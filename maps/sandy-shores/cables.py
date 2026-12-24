"""cables.py read | build [a_b ...]: GTA V's wires as GTA VI's own wires (shader "cable": a ribbon that always faces the camera, swings in the wind and fades by width).
read:  extract/hd?/tiles/*.txt -> out/cables/<a>_<b>.txt (only the wires, one pass over everything)
build: -> out/cables/zdr/vc2vi_ss_<a>_m<b>_w.zdr, one drawable per 200 m tile, made from a stock wire (out/cable/cables_0.res)
Vertex: place, direction of the wire, colour = two phases of the wind, place along the wire 0..255, 255; uv0 = side (+-radius / radiusScale), sag; uv1 = side 1/0, metres along."""
import sys,os,glob,struct,math,collections
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib']
os.environ.setdefault('RAD_ADD','0.5')   # true bounds plus the swing in the wind, so the game can leave out what is not in view
R='D:/SANDY/';O=R+'out/cables/';SYS=2000;SCALE=0.01;VIEW=0x690;TILE=lambda a,b:(a*200.0,b*200.0)
def read(files):
    os.makedirs(O,exist_ok=True)
    for f in files:
        t=os.path.basename(f)[:-4];p=os.path.basename(os.path.dirname(os.path.dirname(f)));on=False;n=0;out=[]
        with open(f,'rb',buffering=1<<22) as h:
            for l in h:
                c=l[:1]
                if c in b'ge': on=l.startswith(b'g cable');n+=on
                if on: out.append(l)
        if out: open(f'{O}{t}.{p}.part','wb').writelines(out)
        print(t,p,n,flush=True)
def load(t):
    V,T,seen=[],[],set()
    for f in sorted(glob.glob(f'{O}{t}.*.part')):
        for b in open(f).read().split('g cable')[1:]:
            L=[l.split() for l in b.split('\n')[1:] if l[:2] in ('v ','f ')];v=[l for l in L if l[0]=='v'];k=tuple(v[0][1:4]+v[-1][1:4]+[str(len(v))]) if v else None
            if not v or k in seen: continue
            seen.add(k);o=len(V)
            for q in v:
                c=[int(x) for x in q[9].split(',')] if q[9]!='-' else [0,0,0,255]
                V.append(([float(x) for x in q[1:4]],[float(x) for x in q[4:7]],c[:3]+[255],float(q[7]),float(q[8])))
            T+=[tuple(o+int(i) for i in q[1:4]) for q in L if q[0]=='f']
    return V,T
def along(W):
    """metres along the wire, from GTA V's order: the points of a ribbon follow each other with one wind phase"""
    out,d,last=[],0.0,None
    for v in W:
        if last is None or v[2][:2]!=last[2][:2] or math.dist(v[0],last[0])>60: d=0.0
        else: d+=math.dist(v[0],last[0]) if v[2][2]>=last[2][2] else 0.0
        out.append(d);last=v
    return out
def build(t):
    import v2vi,zdr,ny_build,area
    from pathlib import Path
    a,b=map(int,t.split('_'));V,T=load(t);ZBASE=101+area.bases().get((a,b),0.0)
    if not T: return
    # the tile the wire's triangle lies in; the centre as in ny_build
    x0,y0=TILE(a,b);cx,cy=x0+100,y0+100;keep=[];ix={};W=[]
    for q in T:
        m=[sum(V[i][0][k] for i in q)/3 for k in (0,1)]
        if not (x0<=m[0]<x0+200 and y0<=m[1]<y0+200): continue
        for i in q:
            if i not in ix: ix[i]=len(W);W.append(V[i])
        keep.append(tuple(ix[i] for i in q))
    if not keep: return
    assert len(W)<65000,(t,len(W))
    P=[(v[0][0]-cx,v[0][1]-cy,v[0][2]-ZBASE) for v in W];n=len(W)
    res=open(R+'out/cable/cables_0.res','rb').read();s=bytearray(res[:SYS]);head=bytearray(res[SYS:SYS+0x60]);g=bytearray(0x60);at=[]
    for part in (b''.join(struct.pack('<3f',*p) for p in P),b''.join(struct.pack('<3f',*v[1]) for v in W),b''.join(bytes(v[2]) for v in W),
                 b''.join(struct.pack('<2f',v[3]/SCALE,v[4]) for v in W),b''.join(struct.pack('<2f',float(v[3]>0),-d) for v,d in zip(W,along(W)))): at.append(len(g));g+=part
    pos,nrm,col,uv0,uv1=at
    for k,(o,f) in enumerate(((pos,0x63),(col,0x26),(nrm,0x63),(uv0,0x42),(uv1,0x42))): struct.pack_into('<I',head,4*k,o//2<<8|f)
    g[:0x60]=head;vsize=len(g);assert vsize%4==0;g+=bytes(-len(g)%16);ioff=len(g)
    buf,nm,nt,nr=v2vi.meshlet_buffer(keep,P,max_half=float(os.environ.get('WIRE_HALF',9)) or None)
    g+=buf
    W4=lambda o,x: struct.pack_into('<I',s,o,x)
    # vertices: size, table of offsets; indices: size, address, numbers of the view
    W4(0x518,vsize//4)
    T0=0xe0
    for k,o in ((4,nrm),(24,col),(28,uv0),(29,uv1)): W4(T0+4*k,o)
    W4(T0+4*78,n*4<<8|0xb1);W4(0x378,(len(buf)+3)//4);struct.pack_into('<Q',s,0x388,0x60000000|ioff)
    struct.pack_into('<HH',s,VIEW+8,nm,nt);W4(VIEW+12,nr<<8)
    mn=[min(p[k] for p in P)-.05 for k in range(3)];mx=[max(p[k] for p in P)+.05 for k in range(3)]
    struct.pack_into('<4f',s,0x20,*[(p+q)/2 for p,q in zip(mn,mx)],math.dist(mn,mx)/2);struct.pack_into('<3f',s,0x30,*mn);struct.pack_into('<3f',s,0x40,*mx)
    struct.pack_into('<3f',s,0x560,*mn);struct.pack_into('<3f',s,0x570,*mx);struct.pack_into('<4f',s,0x670,*mn,mn[0]);struct.pack_into('<4f',s,0x680,*mx,mx[0])
    struct.pack_into('<3f',s,0x228,SCALE,0.6,1.0);struct.pack_into('<3f',s,0x238,.12,.12,.12);struct.pack_into('<3f',s,0x248,.12,.12,.12)
    # textures of one colour, in the file itself
    box=open(R+'extract/zdr/prop_am_tv_cablebox_01a@001008690000.res','rb').read();q=lambda d,o: struct.unpack_from('<Q',d,o)[0]&0xfffffff
    td=q(box,q(box,0x10)+8);s+=bytes(-len(s)%16);here=len(s);s+=box[td:td+0x40];struct.pack_into('<Q',s,q(s,0x10)+8,0x50000000|here)
    v2vi.TEX_PREFIX=f'ss_w_{a}_{-b}'   # a name of its own for every file: with one name for all, only the first tile that loads is drawn
    ny_build.embed_shared(s,g,{Path('D:/SANDY/extract/gtav/spec/vc2vi_spec_white.bin'):[(0,0xC8E8C282)],Path('D:/SANDY/extract/gtav/soda_tex/vc2vi_flat_n.bin'):[(0,0x1E77BF4C)],Path('D:/SANDY/extract/gtav/spec/vc2vi_spec_black.bin'):[(0,0xA5392933)]})
    # every geometry of the game has a number of its own (+0x30, lowest byte 0)
    import hashlib;s[0x4F0:0x4F8]=b'\0'+hashlib.sha256(f'vc2vi_ss_{a}_m{-b}_w'.encode()+bytes(g)).digest()[:7]
    os.makedirs(O+'zdr',exist_ok=True);f=f'{O}zdr/vc2vi_ss_{a}_m{-b}_w.zdr';open(f,'wb').write(zdr.rsc8_loose(0xB1,bytes(s),bytes(g)));print(os.path.basename(f),n,'points',len(keep),'triangles',nm,'meshlets',[round(x) for x in mn+mx],flush=True)
if __name__=='__main__':
    if sys.argv[1]=='read': read(sys.argv[2:] or sorted(glob.glob(R+'extract/hd[0-9]/tiles/*.txt')))
    else:
        for t in sys.argv[2:] or sorted({os.path.basename(f).split('.')[0] for f in glob.glob(O+'*.part')}): build(t)
