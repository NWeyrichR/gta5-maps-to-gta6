"""frag.py out_dir name [name ...]: GTA V props as GTA VI fragments (.zft): GTA V's mesh, shapes and weights in GTA VI's own physics records.
A stock fragment is the mould: its page is kept, the drawable is ours (ny_build), and groups, colliders and bounds are written anew.
loose(): one body that is pushed, carried and shot (bin, barrel, box). post(): a sign that bends and breaks at the foot (mould: prop_am_sign_road_reg_feed_01a).
Input: extract/props (cwx world2 with CWX_PROPS): mesh.txt with GTA V's bones (k), groups (j), parts (c) and bounds (h). See docs/PROPS.md."""
import sys,struct,math,glob,json,os,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import zdr,ny_build,v2vi
R=Path('D:/SANDY');EXP=R/'extract/props';TPL=str(R/'extract/zdr/prop_am_tv_cablebox_01a@001008690000.res')
V={**{i:'metal' for i in (55,56,57)},58:'can',59:'hollow',60:'hollow',61:'link',62:'link',63:'iron',64:'grille',65:'rail',66:'hollow',67:'hollow',68:'metal',**{i:'wood' for i in (69,70,71,72,73,77,78,79,80)},**{i:'crate' for i in (74,75,76)},
 81:'stone',82:'stone',83:'rubber',84:'plastic',85:'cloth',**{i:'plastic' for i in (86,87,88,89,90,91,92)},93:'rubber',94:'rubber',95:'plastic',96:'wood',97:'cloth',98:'cloth',99:'wood',100:'cloth',101:'stone',102:'stone',103:'card',104:'card',105:'card',106:'foam',107:'foam',108:'foam',109:'cloth',**{i:'plastic' for i in (110,111,115)},112:'glass',113:'glass',114:'glass',**{i:'stone' for i in range(1,17)}}
SURFACE=dict(metal=0x6E3A,can=0x7646,hollow=0x7646,link=0x774F,iron=0x3326,grille=0x7646,rail=0x1F06,wood=0x15B8,crate=0x1875,stone=0x9E0,plastic=0x437C,card=0x6423,rubber=0x25B9,cloth=0x5F53,foam=0x6D6F,glass=0x51D5,sign=0x505C,pole=0x295F,default=0x317B)
WEIGHT=dict(metal=900,can=250,hollow=250,link=60,iron=300,grille=200,rail=400,wood=420,crate=150,stone=2000,plastic=120,card=60,rubber=300,cloth=120,foam=30,glass=900,default=300)  # kg per cubic metre of the shape, where GTA V gives no weight
SKIN=dict(can=8,hollow=8,plastic=4,card=1,crate=7,iron=12,grille=8)  # hollow things: kg per square metre of their skin
half=lambda x:struct.pack('<e',x)

_at=None
def source(name):
    """the lines of one model of mesh.txt (index made once)"""
    global _at
    ix=EXP/'index.json'
    if _at is None:
        if not ix.exists():
            at,o,last={},0,None
            with open(EXP/'mesh.txt','rb') as f:
                for l in f:
                    if l[:2]==b'e ':
                        if last: at[last][1]=o
                        last=l.split()[1].decode();at[last]=[o,0]
                    o+=len(l)
            at[last][1]=o;ix.write_text(json.dumps(at))
        _at=json.loads(ix.read_text())
    a,b=_at[name]
    with open(EXP/'mesh.txt','rb') as f: f.seek(a);return f.read(b-a).decode('utf-8').splitlines()

class Prop:
    def __init__(s,name):
        s.name,s.bones,s.groups,s.parts,s.shapes,s.lines=name,[],[],[],[],[]
        for l in source(name):
            p=l.split()
            if p[0]=='k': s.bones.append((int(p[1]),int(p[2]),int(p[3]),p[4],[float(x) for x in p[5:8]]))
            elif p[0]=='j': s.groups.append(p[1:])
            elif p[0]=='c': s.parts.append((int(p[1]),int(p[2]),float(p[3])))
            elif p[0]=='h':
                i=p.index('mat');f=p[i+3:];s.shapes.append(dict(path=[int(x) for x in p[1:i-1]],kind=p[i-1],mat=V.get(int(p[i+1]),'default'),mn=[float(x) for x in f[:3]],mx=[float(x) for x in f[3:6]],at=[float(x) for x in f[7:10]],ax=[float(x) for x in f[11:20]]))
            else: s.lines.append(l)
    def of_bone(s,want):
        """the lines with only the triangles whose vertices hang on GTA V's bones `want`"""
        out,vb=[],[]
        for l in s.lines:
            if l[0]=='g': vb=[]
            elif l[0]=='v': vb.append(int(l[l.rindex('b')+1:]))
            elif l[0]=='f' and vb[int(l.split()[1])] not in want: continue
            out.append(l)
        return out
    def mats(s,bone=lambda x,y,z:0,lines=None,tag=''):
        """materials of ny_build, one set per bone"""
        t=EXP/'one'/f'{s.name}{tag}.txt';t.write_text('\n'.join(lines or s.lines),encoding='utf-8')
        m=ny_build.read_tile(t,-100.0,-100.0,200.0);m=m[0] if isinstance(m,tuple) else m;out={}
        for key,(vs,ts) in m.items():
            for tri in ts:
                c=[sum(vs[i][k] for i in tri)/3 for k in range(3)];b=bone(*c);o,ot,ren=out.setdefault((*key[:3],b),([],[],{}))
                for i in tri:
                    if i not in ren: ren[i]=len(o);o.append(list(vs[i]))
                ot.append(tuple(ren[i] for i in tri))
        return readable({k:(v,t) for k,(v,t,_) in out.items() if t})
    def bone_group(s):
        """GTA V bone number -> physics group; bones without a part take their parent's"""
        tag={t:i for i,_,t,_,_ in s.bones};g={}
        for gi,t,_ in s.parts: g.setdefault(tag.get(t,0),gi)
        up={i:p for i,p,*_ in s.bones};out={}
        for i,*_ in s.bones:
            j=i
            while j not in g and j in up and up[j]>=0 and up[j]!=j: j=up[j]
            out[i]=g.get(j,0)
        return out

_fmt=None
def readable(mats):
    """only textures GTA VI's shader can read (as in ny_build.main)"""
    global _fmt
    if _fmt is None: _fmt={l.split()[0]:int(l.split()[4]) for l in open(EXP/'tex/textures.txt')}
    out={}
    for k,(vs,ts) in mats.items():
        if _fmt.get(k[0]) not in (71,77): continue
        a=out.setdefault((k[0],k[1] if _fmt.get(k[1]) in (71,77,80,83) else '-',*k[2:]),([],[]));o=len(a[0]);a[0].extend(vs);a[1].extend(tuple(i+o for i in t) for t in ts)
    return out

def cut(mats,z,low,high):
    """every triangle cut at height z: the lower side goes to bone `low`, the upper to `high`"""
    out={}
    for k,(vs,ts) in mats.items():
        for t in ts:
            P=[vs[i] for i in t]
            for side,b in ((-1,low),(1,high)):
                q=[]
                for i in range(3):
                    a,c=P[i],P[(i+1)%3];da,dc=(a[2]-z)*side,(c[2]-z)*side
                    if da>=0: q.append(a)
                    if da*dc<0: f=da/(da-dc);q.append([x+(y-x)*f for x,y in zip(a,c)])
                if len(q)<3 or max((v[2]-z)*side for v in q)<1e-5: continue
                o,ot=out.setdefault((*k[:3],b),([],[]));n=len(o);o.extend(list(v) for v in q);ot.extend((n,n+i,n+i+1) for i in range(1,len(q)-1))
    return out

def quat(m):
    """quaternion of a rotation given as three basis rows"""
    t=m[0]+m[4]+m[8]
    if t>0: s=math.sqrt(t+1)*2;q=[(m[5]-m[7])/s,(m[6]-m[2])/s,(m[1]-m[3])/s,s/4]
    elif m[0]>m[4] and m[0]>m[8]: s=math.sqrt(1+m[0]-m[4]-m[8])*2;q=[s/4,(m[1]+m[3])/s,(m[6]+m[2])/s,(m[5]-m[7])/s]
    elif m[4]>m[8]: s=math.sqrt(1+m[4]-m[0]-m[8])*2;q=[(m[1]+m[3])/s,s/4,(m[5]+m[7])/s,(m[6]-m[2])/s]
    else: s=math.sqrt(1+m[8]-m[0]-m[4])*2;q=[(m[6]+m[2])/s,(m[5]+m[7])/s,s/4,(m[1]-m[3])/s]
    n=math.sqrt(sum(x*x for x in q));return [x/n for x in q]

class Shape:
    """box (3), capsule (1), cylinder (9), all symmetric about their own centre"""
    def __init__(s,kind,half_,at,ax,mat,mass=0):
        s.kind,s.h,s.at,s.ax,s.mat,s.mass=kind,[max(x,.008) for x in half_],list(at),list(ax),mat,mass;x,y,z=s.h
        if kind==3: s.vol=8*x*y*z;s.i=[(y*y+z*z)/3,(x*x+z*z)/3,(x*x+y*y)/3]
        else:
            r,L=(x+z)/2,2*y;s.vol=math.pi*r*r*L;a=r*r/4+L*L/12;s.i=[a,r*r/2,a]
            if kind==1: s.vol=math.pi*r*r*(max(L-2*r,0)+4/3*r)
    def record(s):
        b=bytearray(0x70);r=(s.h[0]+s.h[2])/2;m=r if s.kind==1 else min(min(s.h)/4,.04)
        b[0x10:0x14]=bytes([s.kind,1,0,0]);struct.pack_into('<f',b,0x14,s.h[1] if s.kind==1 else math.sqrt(sum(x*x for x in s.h)) if s.kind==3 else math.hypot(r,s.h[1]))
        struct.pack_into('<4f',b,0x20,*s.h,m);struct.pack_into('<3fI',b,0x30,*[-x for x in s.h],2);struct.pack_into('<H',b,0x4C,SURFACE[s.mat]);struct.pack_into('<4f',b,0x60,*s.i,s.vol);return bytes(b)
    def extent(s):
        e=[sum(abs(s.ax[3*i+k])*s.h[i] for i in range(3)) for k in range(3)];return [s.at[k]-e[k] for k in range(3)],[s.at[k]+e[k] for k in range(3)]

def shape_of(d,mass=0):
    c=[(a+b)/2 for a,b in zip(d['mn'],d['mx'])];h=[(b-a)/2 for a,b in zip(d['mn'],d['mx'])];at=[d['at'][k]+sum(c[i]*d['ax'][3*i+k] for i in range(3)) for k in range(3)]
    return Shape({'Capsule':1,'Cylinder':9}.get(d['kind'],3),h,at,d['ax'],d['mat'],mass)

def mesh_box(mats):
    v=[x for vs,_ in mats.values() for x in vs];return [min(x[k] for x in v) for k in range(3)],[max(x[k] for x in v) for k in range(3)]

class Mould:
    def __init__(s,name):
        r=open(glob.glob(f'{R}/out/frags/{name}@*.res')[0],'rb').read();e=struct.unpack_from('<Q',r,8)[0]&0xFFFFFFF
        while r[e:e+4]!=b'\x42\x40\0\0': e+=16   # where the geometry pages start: header of the first vertex buffer
        s.s=bytearray(r[:e])
    Q=lambda s,o:struct.unpack_from('<Q',s.s,o)[0]
    P=lambda s,o:s.Q(o)&0xFFFFFFF
    H=lambda s,o:struct.unpack_from('<H',s.s,o)[0]
    def put(s,d,al=16): s.s+=bytes(-len(s.s)%al);a=len(s.s);s.s+=d;return a
    def ptr(s,o,a): struct.pack_into('<Q',s.s,o,0x50000000|a if a is not None else 0)
    def drawable(s,mats,name):
        """our drawable behind the mould's page: every pointer of its page moves by the base"""
        t=R/f'out/zft/{name}.tmp';ny_build.build(mats,TPL,EXP,t,name);b=t.read_bytes();t.unlink();raw=zlib.decompress(b[16:],-15);sf=struct.unpack_from('<I',b,8)[0]
        n=(struct.unpack_from('<Q',raw,8)[0]&0xFFFFFFF);n=ny_build.LAST_SYS;d,g=bytearray(raw[:n]),raw[n:]
        base=s.put(b'',0x1000) if False else (len(s.s)+0xFFF)&~0xFFF;s.s+=bytes(base-len(s.s))
        for o in range(0,len(d)-7,8):
            q=struct.unpack_from('<Q',d,o)[0]
            if q>>28==5 and (q&0xFFFFFFF)<n: struct.pack_into('<Q',d,o,q+base)
        old=s.P(0x18);struct.pack_into('<Q',d,8,0);d[0x18:0x20]=s.s[old+0x18:old+0x20];s.s+=d;s.g=g   # a fragment's drawable has a longer header (0x110 bytes): from +B8 on it is the mould's
        s.ptr(0x18,s.put(bytes(s.s[base:base+0xB8])+bytes(s.s[old+0xB8:old+0x110])))
        bones=s.H(s.P(old+0x18)+0x74)
        for L in range(4):
            if not s.Q(base+0x50+8*L): continue
            e=s.P(base+0x50+8*L)
            for mi in range(s.H(e+8)):
                m=s.P(s.P(e)+8*mi);n=bones if bones>1 else 0;struct.pack_into('<I',s.s,m+0x14,n);s.s[m+0x30],s.s[m+0x31]=n,0x21 if n else 0x20
                for gi in range(s.H(m+0x10)): struct.pack_into('<H',s.s,s.P(s.P(m+8)+8*gi)+0x2C,n)
        return base
    def bodies(s,groups,flags=None):
        """groups: list of lists of Shape, in the order of the mould's groups (bone positions already taken off for the collider)"""
        shapes=[x for g in groups for x in g];n=len(shapes);C0=bytes(s.s[s.P(0x28):s.P(0x28)+0x50]);comp=s.P(s.P(0x10)+0x20);F0=flags or bytes(s.s[s.P(comp+0x88):s.P(comp+0x88)+16]);rec=s.P(0x10)
        bounds=[s.put(x.record()) for x in shapes];col=bytearray();tr=bytearray();i=0
        for gi,g in enumerate(groups):
            G=s.P(0x20)+0x70*gi;struct.pack_into('<HHH',s.s,G+0x1A,i,i+len(g),i+len(g));bone=s.bone_at(s.H(G+0x10))
            for x in g:
                c=bytearray(C0);struct.pack_into('<4f',c,0,*quat(x.ax));struct.pack_into('<3f',c,0x10,*[x.at[k]-bone[k] for k in range(3)]);struct.pack_into('<4f',c,0x20,*[x.mass*v for v in x.i],x.mass);struct.pack_into('<Q',c,0x30,0x50000000|bounds[i]);struct.pack_into('<HH',c,0x48,gi,i);col+=c
                for r in (x.ax[:3],x.ax[3:6],x.ax[6:9],x.at): tr+=struct.pack('<4f',*r,4*r[1]-3*r[2])
                i+=1
        s.ptr(0x28,s.put(col));struct.pack_into('<H',s.s,0x36,n);s.ptr(comp+0x70,s.put(b''.join(struct.pack('<Q',0x50000000|b) for b in bounds)));t=s.put(tr);s.ptr(comp+0x78,t);s.ptr(comp+0x80,t);s.ptr(comp+0x88,s.put(F0*n));s.ptr(comp+0x90,s.put(bytes(16*n)));struct.pack_into('<HH',s.s,comp+0x98,n,n);s.ptr(comp+0xA0,None)
        ex=[x.extent() for x in shapes];mn=[min(e[0][k] for e in ex) for k in range(3)];mx=[max(e[1][k] for e in ex) for k in range(3)];M=sum(x.mass for x in shapes);cg=[sum(x.mass*x.at[k] for x in shapes)/M for k in range(3)];cen=[(a+b)/2 for a,b in zip(mn,mx)]
        I=[0,0,0]
        for x in shapes:
            d=[x.at[k]-cg[k] for k in range(3)]
            for k in range(3): I[k]+=x.mass*(sum(x.ax[3*a+k]**2*x.i[a] for a in range(3))+sum(d[j]**2 for j in range(3) if j!=k))
        struct.pack_into('<f',s.s,comp+0x14,math.dist(cen,mx));struct.pack_into('<3f',s.s,comp+0x20,*mx);struct.pack_into('<3f',s.s,comp+0x30,*mn);struct.pack_into('<3f',s.s,comp+0x40,*cen);struct.pack_into('<3f',s.s,comp+0x50,*cg);struct.pack_into('<4f',s.s,comp+0x60,*[v/M for v in I],sum(x.vol for x in shapes))
        struct.pack_into('<4f',s.s,rec+0x40,*I,M);struct.pack_into('<4f',s.s,rec+0x50,*[1/v for v in I],1/M);struct.pack_into('<3f',s.s,0x60,*cg)
        d=s.P(0x18);s.s[0x80:0x90]=s.s[d+0x20:d+0x30];return M
    def bone_at(s,i):
        k=s.P(s.P(0x18)+0x18);b=s.P(k+0x28);p=[0,0,0]
        while i!=0xFFFF: p=[a+c for a,c in zip(p,struct.unpack_from('<3f',s.s,b+0x50*i+0x10))];i=s.H(b+0x50*i+0x46)
        return p
    def save(s,path): Path(path).write_bytes(zdr.rsc8_loose(0x62,bytes(s.s),bytes(s.g)))

def boxes(p,mats,most=5):
    """GTA V's own shapes with weights; at most `most` (more would need a search tree), a box round the mesh where GTA V has none"""
    s=[x for x in p.shapes if x['kind'] not in ('Sphere',)];w=[c[2] for c in p.parts];out=[]
    for i,x in enumerate(s):
        o=shape_of(x,w[i] if len(w)==len(s) else 0);out.append(o)
    if len(out)>most:
        lo=[min(o.extent()[0][k] for o in out) for k in range(3)];hi=[max(o.extent()[1][k] for o in out) for k in range(3)];big=max(out,key=lambda o:o.vol);out=[Shape(3,[(b-a)/2 for a,b in zip(lo,hi)],[(a+b)/2 for a,b in zip(lo,hi)],[1,0,0,0,1,0,0,0,1],big.mat,sum(o.mass for o in out))]
    if not out: lo,hi=mesh_box(mats);out=[Shape(3,[(b-a)/2 for a,b in zip(lo,hi)],[(a+b)/2 for a,b in zip(lo,hi)],[1,0,0,0,1,0,0,0,1],'default')]
    if any(o.mass<=0 for o in out):
        for o in out:
            x,y,z=o.h;skin=8*(x*y+y*z+x*z);o.mass=max(.2,min(2000,skin*SKIN[o.mat] if o.mat in SKIN else o.vol*WEIGHT[o.mat]))
    return out

def move_bone(m,i,at):
    """bone i of the mould's skeleton to `at` (its parent's space; no turns)"""
    k=m.P(m.P(0x18)+0x18);struct.pack_into('<3f',m.s,m.P(k+0x28)+0x50*i+0x10,*at);struct.pack_into('<4f',m.s,m.P(k+0x38)+0x40*i+0x30,*at,4*at[1]-3*at[2])
    for j in range(m.H(k+0x74)): struct.pack_into('<3f',m.s,m.P(k+0x30)+0x40*j+0x30,*[-x for x in m.bone_at(j)])

ID=[1,0,0,0,1,0,0,0,1]
def post(name,out):
    """a sign on a post: foot (stays), joint (breaks at 500), post (bends), plate (comes off)"""
    p=Prop(name);m=Mould('prop_am_sign_road_reg_feed_01a');g=p.bone_group();pole=[i for i in g if g[i]==0];plate=[i for i in g if g[i]!=0]
    S=[shape_of(x,p.parts[i][2]) for i,x in enumerate(p.shapes)];ps=[x for x,c in zip(S,p.parts) if c[0]==0];ss=[x for x,c in zip(S,p.parts) if c[0]!=0]
    if not plate or not ss: return loose(name,out)
    a=p.mats(lines=p.of_bone(pole),tag='_p');b=p.mats(lambda *c:5,p.of_bone(plate),'_s');z0=.05;z1=.16
    a=cut(a,z0,2,3);low={k:v for k,v in a.items() if k[3]==2};mats={**low,**cut({k:v for k,v in a.items() if k[3]==3},z1,3,4),**b}
    m.drawable(mats,name);lo,hi=mesh_box(b);c=[(u+v)/2 for u,v in zip(lo,hi)];main=max(ps,key=lambda x:x.extent()[1][2]);e0,e1=main.extent();w=[(e1[k]-e0[k])/2 for k in (0,1)];mid=[(e1[k]+e0[k])/2 for k in (0,1)];top=e1[2]
    move_bone(m,4,[mid[0],mid[1],z1]);move_bone(m,5,[c[0]-mid[0],c[1]-mid[1],c[2]-z1]);bx=lambda za,zb,mass:Shape(3,[*w,(zb-za)/2],[*mid,(za+zb)/2],ID,'pole',mass)
    for x in ss: x.mat='sign';x.mass=4/len(ss)
    m.bodies([[bx(0,z0,.1)],[bx(z0,z1,.12)],[bx(z1,top,10)],ss]);m.save(Path(out)/f'{name}.zft');return f'{name}: post {top:.2f} m, {len(ss)} plate(s) at {[round(x,2) for x in c]}'

def loose(name,out,most=5):
    p=Prop(name);m=Mould('prop_am_barrel_metal_01a');mats=p.mats();m.drawable(mats,name);s=boxes(p,mats,most);M=m.bodies([s]);m.save(Path(out)/f'{name}.zft');return f'{name}: {len(s)} shapes, {M:.1f} kg, {s[0].mat}'

if __name__=='__main__':
    import re
    for n in sys.argv[2:]: print((post if re.match(r'prop_sign_road',n) else loose)(n,sys.argv[1]))
