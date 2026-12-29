"""wires.py lines|build|map: San Andreas' wires as VI's own wires.
San Andreas has no wires, only pictures of wires on flat strips. lines: every wire of such a picture (LINES, places in the picture) is laid through the strips' triangles and becomes a line in the
world; pieces are joined, doubles (strips have two sides) dropped, a span between two poles hangs through. build: one model with VI's shader `cable` for each square (docs/WIRES.md).
map: types and placements -> whole/wires.json, which step pack of whole.py adds. strip(): what whole.py leaves out of the models."""
import sys,os,math,json,pickle,collections,struct,re
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
import numpy as np
W_='D:/SADLC/work/wires/'
def _long():                                             # telewireslong, 256 x 32: one wire, drawn as an arc; the middle of its black in each column
    t=[(.012,.0),(.05,.18),(.1,.36),(.15,.51),(.2,.63),(.25,.72),(.3,.79),(.35,.84),(.4,.87),(.45,.885),(.5,.88),(.55,.86),(.6,.83),(.65,.78),(.7,.72),(.75,.65),(.8,.56),(.86,.42),(.92,.25),(.99,.0)]
    return [t]
up=lambda *u: [[(x,0.),(x,1.)] for x in u]
LINES={                                                  # picture -> (radius in metres, wires: places (u, v))
 'telewires_law':(.018,up(.156,.531,.781)),'vgntelewires1':(.018,up(.03,.345,.655,.955)),'ws_telwiresnew1':(.018,up(.068,.332,.676,.94)),'des_powerlines':(.03,up(.008,.242,.758,.992)),
 'telewireslong':(.018,_long()),'telewireslong2':(.018,_long()),
 'hangingwires2':(.03,[[(0,.1),(.15,.12),(.35,.27),(.45,.42),(.55,.62),(.67,.78),(.75,.75),(.85,.5),(.95,.2),(1,.1)],[(0,.1),(.15,.27),(.3,.5),(.42,.6),(.55,.57),(.7,.42),(.85,.22),(1,.1)],[(0,.1),(.1,.3),(.25,.75),(.37,.92),(.5,.82),(.62,.65),(.75,.42),(.88,.22),(1,.1)]]),
 'dt_overwire_t':(.015,[[(0,.36),(.25,.12),(.5,.02),(.75,.12),(1,.36)],[(0,.36),(.25,.2),(.5,.13),(.75,.2),(1,.36)],[(0,.45),(.25,.6),(.5,.68),(.75,.6),(1,.45)],[(0,.66),(.25,.82),(.5,.88),(.75,.82),(1,.66)]])}
LINES['hangingwires1']=LINES['hangingwires2']
SCALE=.01;TILE=256
def strip(g):
    """a geometry without its strips of wires"""
    k=[i for i,m in enumerate(g['mats']) if m['tex'] in LINES]
    if not k: return g
    w=~np.isin(g['tm'],k);return dict(g,tri=np.asarray(g['tri'])[w],tm=np.asarray(g['tm'])[w])
def cut(a,b,inv,o):
    """the part of the line a-b (in the picture) that lies in a triangle -> its ends' weights, or None"""
    p,q=inv@(a-o),inv@(b-o);p=np.array([1-p.sum(),*p]);q=np.array([1-q.sum(),*q]);s,e=0.,1.
    for x,y in zip(p,q):
        if x<-1e-6 and y<-1e-6: return None
        if abs(y-x)<1e-12: continue
        t=-x/(y-x)
        if y>x: s=max(s,t)
        else: e=min(e,t)
    return (p+(q-p)*s,p+(q-p)*e) if e-s>1e-5 else None
def segments(P,T,UV,wires):
    o=[]
    for t in T:
        u=UV[t].astype(float);p=P[t]
        if not np.isfinite(u).all(): continue
        m=np.array([u[1]-u[0],u[2]-u[0]]).T
        if abs(np.linalg.det(m))<1e-9: continue
        inv=np.linalg.inv(m);lo,hi=np.floor(u.min(0)+1e-6),np.ceil(u.max(0)-1e-6)
        if (hi-lo>400).any(): continue
        for i,w in enumerate(wires):
            for x in range(int(lo[0]),int(hi[0])):
                if w[0][0]==w[-1][0]: S=[(np.array([x+w[0][0],lo[1]]),np.array([x+w[0][0],hi[1]]))]      # straight through all rows
                else: S=[(np.array([x+a[0],y+a[1]]),np.array([x+b[0],y+b[1]])) for y in range(int(lo[1]),int(hi[1])) for a,b in zip(w,w[1:])]
                for a,b in S:
                    c=cut(a,b,inv,u[0])
                    if c is not None: o.append((c[0]@p,c[1]@p))
    return o
def join(S,near=.12):
    """pieces -> lines; a piece that is there twice counts once"""
    S=[(a,b) for a,b in S if np.linalg.norm(a-b)>.02]
    if not S: return []
    key=lambda p:tuple(np.round(p/near).astype(int));N={};pts=[]
    def node(p):
        k=key(p)
        for d in np.ndindex(3,3,3):
            i=N.get((k[0]+d[0]-1,k[1]+d[1]-1,k[2]+d[2]-1))
            if i is not None and np.linalg.norm(pts[i]-p)<near: return i
        N[k]=len(pts);pts.append(p);return len(pts)-1
    E={tuple(sorted((node(a),node(b)))) for a,b in S};E={e for e in E if e[0]!=e[1]};A=collections.defaultdict(set)
    for a,b in E: A[a].add(b);A[b].add(a)
    left=set(E);out=[]
    def go(a,b):
        l=[a,b];left.discard(tuple(sorted((a,b))))
        while True:
            d=pts[l[-1]]-pts[l[-2]];d/=np.linalg.norm(d);best=None
            for c in A[l[-1]]:
                if tuple(sorted((l[-1],c))) not in left: continue
                e=pts[c]-pts[l[-1]];s=float(e@d/np.linalg.norm(e))
                if s>.3 and (best is None or s>best[0]): best=(s,c)
            if best is None: return l
            left.discard(tuple(sorted((l[-1],best[1]))));l.append(best[1])
    for a in sorted(A,key=lambda k:len(A[k])!=1):
        for b in list(A[a]):
            if tuple(sorted((a,b))) in left:
                l=go(a,b);l=l[::-1]
                for c in list(A[l[-1]]):
                    if tuple(sorted((l[-1],c))) in left:
                        d=pts[l[-1]]-pts[l[-2]];e=pts[c]-pts[l[-1]]
                        if e@d/np.linalg.norm(e)/np.linalg.norm(d)>.3: l+=go(l[-1],c)[1:];break
                out.append(np.array([pts[i] for i in l]))
    return out
def spans(l):
    """cut where a pole is: there the wire comes up and goes down again, or turns"""
    c=[0]
    for i in range(1,len(l)-1):
        a,b=l[i]-l[i-1],l[i+1]-l[i];ha,hb=np.linalg.norm(a[:2]),np.linalg.norm(b[:2])
        if ha<.05 or hb<.05: c.append(i);continue
        if a[2]/ha-b[2]/hb>.02 or (a[:2]@b[:2])/ha/hb<.999: c.append(i)
    c.append(len(l)-1);return [l[a:b+1] for a,b in zip(c,c[1:]) if b>a]
def hang(l):
    """one span as a smooth arc through its ends; as deep as San Andreas' own, and 1.5 % of its length if that one is straight"""
    a,b=l[0],l[-1];d=np.linalg.norm((b-a)[:2])
    if d<3: return l
    t=np.linalg.norm((l-a)[:,:2],axis=1)/d;w=4*t*(1-t);m=w>.1;sag=float(((a[2]+(b[2]-a[2])*t-l[:,2])[m]/w[m]).mean()) if m.any() else 0.
    if sag<.004*d: sag=.015*d if d>8 else 0.
    n=max(2,min(14,int(d/2.5)+1)) if sag else 1;s=np.linspace(0,1,n+1);p=a+(b-a)*s[:,None];p[:,2]-=4*s*(1-s)*sag;return p
def lines():
    import whole
    from sa import Img,G
    d=whole.data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');moving={v[0] for v in D.values() if v[5]};K=collections.defaultdict(list)
    for k in d['near']:
        if not D[P[k][0]][0].startswith('lod'): K[D[P[k][0]][0]].append(k)
    R=[];M=[]
    for m,ks in sorted(K.items()):
        b=g.get(m+'.dff')
        if not any(t.encode() in b.lower() for t in LINES): continue
        S=collections.defaultdict(list)
        for n,F,q in whole.clump(b):
            if re.search(r'_dam$|_vlo$',n): continue
            F=F if m in moving else np.eye(4);V=(np.c_[q['pos'],np.ones(len(q['pos']))]@F)[:,:3]
            for i,a in enumerate(q['mats']):
                if a['tex'] in LINES and q['uv']:
                    r,w=LINES[a['tex']];S[r,a['tex']]+=segments(V,q['tri'][q['tm']==i],q['uv'][0],w)
        if not S: continue
        M.append(m)
        for (r,t),s in S.items():
            for l in join(s):
                arc='long' in t or t.startswith(('hang','dt_'))
                for x in ([l] if arc else [hang(y) for y in spans(l)]):
                    for k in ks: R.append((r,m,x@whole.turn(P[k][5:9]).T+np.array(P[k][2:5])+whole.OFF))
    pickle.dump(R,open(W_+'lines.pickle','wb'));json.dump(M,open(W_+'models.json','w'))
    L=np.array([np.linalg.norm(np.diff(x,axis=0),axis=1).sum() for _,_,x in R]);print(len(M),'models',len(R),'wires',round(L.sum()/1000,1),'km; metres of one',np.percentile(L,(0,10,50,90,100)).round(1),'points',sum(len(x) for _,_,x in R))
    T=collections.Counter()
    for _,_,x in R: T[tuple((x.mean(0)[:2]//TILE).astype(int))]+=len(x)
    print(len(T),'squares, most points in one',T.most_common(3))
def mould():
    from kit import Kit,tables,vi_fetch,GAME,W
    import glob,shutil
    f=W+'vi/cable-host.bin'
    if os.path.exists(f): return f
    r=tables.read_file(glob.glob('D:/VDLC/ext/v2vi/tables/**/vi-pieces.tsv',recursive=True)[[('cable' in x) for x in glob.glob('D:/VDLC/ext/v2vi/tables/**/vi-pieces.tsv',recursive=True)].index(True)]);j=Kit('fetch_w',{a:GAME+a for a in {x['archive'] for x in r}},[{c:x[c] for c in('id','key64','kind','archive','inner_archive','take')} for x in r]);vi_fetch.fetch(j)
    for x in os.listdir(j.folder+'/out'): shutil.copyfile(j.folder+'/out/'+x,W+'vi/'+x)
    return f
def one(a):
    """one square -> model sa_w_x_y; its middle is the model's origin"""
    from kit import Kit,W,vi_body
    from v2vi import cables,slots
    import shutil,whole
    (x,y),ws=a;n='sa_wire_%d_%d'%(x+20,y+20);c=np.array([(x+.5)*TILE,(y+.5)*TILE,0.]);z=np.concatenate([w for _,w in ws])[:,2];c[2]=round(float((z.min()+z.max())/2),1);P=[];N=[];C=[];U=[];V=[];I=[]
    rnd=np.random.default_rng((x+20)*1000+y+20)
    for r,l in ws:
        d=np.gradient(l,axis=0);d/=np.maximum(np.linalg.norm(d,axis=1),1e-6)[:,None];m=np.r_[0,np.cumsum(np.linalg.norm(np.diff(l,axis=0),axis=1))];b=(m/m[-1]) if m[-1] else m;ph=rnd.random(2);o=len(P)*1
        for k in range(len(l)):
            for s in(-1.,1.): P.append(l[k]-c);N.append(d[k]);C.append((ph[0],ph[1],b[k],1.));U.append((s*r/SCALE,float(4*b[k]*(1-b[k]))));V.append((float(s>0),1.-m[k]))
            if k: q=o+2*(k-1);I+=[q,q+1,q+2,q+1,q+3,q+2]
    P=np.array(P,np.float32);assert len(P)<65000,(n,len(P));j=Kit('w_'+n,{'mould':W+'vi/cable-host.bin','neutral.stored.rsc':whole.ND+whole.NEUTRAL+'.stored.rsc'});D=bytearray();G=dict(asset={'version':'2.0'},scene=0,scenes=[{'nodes':[0]}],nodes=[{'mesh':0}],accessors=[],bufferViews=[],materials=[{'name':'m0_cable','pbrMetallicRoughness':{'metallicFactor':0.,'roughnessFactor':1.}}])
    def add(a,kind,ct=5126):
        a=np.ascontiguousarray(a,np.float32 if ct==5126 else np.uint32);G['bufferViews'].append(dict(buffer=0,byteOffset=len(D),byteLength=a.nbytes,target=34962 if ct==5126 else 34963));D.extend(a.tobytes());e=dict(bufferView=len(G['bufferViews'])-1,componentType=ct,count=len(a),type=kind)
        if kind=='VEC3': e.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        G['accessors'].append(e);return len(G['accessors'])-1
    up=lambda a:np.asarray(a,np.float32)[:,[0,2,1]]*np.array([1,1,-1],np.float32)      # glTF has y upwards
    at=dict(POSITION=add(up(P),'VEC3'),NORMAL=add(up(N),'VEC3'),COLOR_0=add(C,'VEC4'),TEXCOORD_0=add(U,'VEC2'),TEXCOORD_1=add(V,'VEC2'));f=j.tmp('parts.gltf')
    G['meshes']=[dict(name='a_lod0_model0',primitives=[dict(attributes=at,indices=add(I,'SCALAR',5125),mode=4,material=0)])];G['buffers']=[dict(uri='parts.bin',byteLength=len(D))];open(f[:-5]+'.bin','wb').write(D);json.dump(G,open(f,'w'))
    q='const:.1,.1,.1';slots.write([(0,s,t) for s,t in cables.TEXTURES.items()]+[(0,cables.RADIUS,'const:%g'%SCALE),(0,cables.WIND,'const:1'),(0,cables.DIFFUSE,q),(0,cables.DIFFUSE2,q)],j.tmp('slots.tsv'))
    j.tool('openrage',['rpf','scan-import',vi_body.store(j,'cable-host',vi_body.read(j.input('mould'))),'0',f,j.tmp('points.rsc')])
    j.tool('openrage',['rpf','scan-identity',j.tmp('points.rsc'),'0',j.tmp('named.rsc'),'--name',n,'--slots',j.tmp('slots.tsv'),'--dictionary',j.input('neutral.stored.rsc')])
    b=cables.numbered(vi_body.read(j.tmp('named.rsc')),n);q=struct.unpack_from('<8f',vi_body.unstored(b)[0],0x30);w=max(np.abs(np.array(q[:3])-P.min(0)).max(),np.abs(np.array(q[4:7])-P.max(0)).max())
    assert w<.05,'the box is %.2f m off'%w
    open(whole.OUT+n+'.stored.rsc','wb').write(b);shutil.rmtree(j.folder,ignore_errors=True)
    return n,c.tolist(),(P.min(0)-.05).tolist(),(P.max(0)+.05).tolist(),len(P)
TYPE_FLAGS,PLACE_FLAGS,SEEN=0x20000080,0x180014,500.
def map():
    import whole
    from whole import Kit,W,maps,key64,joaat,NEUTRAL,B,OUT,vi_body
    o=json.load(open(W_+'tiles.json'));I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};j=Kit('types_wires',I);df=[];e=[]
    for n,c,lo,hi,_ in o:
        r=math.dist(lo,hi)/2;df.append(dict(name=n,texture_dictionary='0x%016X'%key64(NEUTRAL),lodDist=SEEN,hdTextureDist=60.,flags=TYPE_FLAGS,specialAttribute=0,bbMin=lo,bbMax=hi,bsCentre=[(u+v)/2 for u,v in zip(lo,hi)],bsRadius=r,physicsDictionary='0x%08X'%joaat(n),assetType=maps.DRAWABLE))
        e.append(dict(archetype_word='0x%016X'%key64(n),archetype_name32='0x%08X'%joaat(n),position=c,rotation=[0.,0.,0.,1.],scaleXY=1.,scaleZ=1.,lodDist=SEEN,lodLevel='ORPHANHD',flags=PLACE_FLAGS,tintValue=0,archetype_lodDist=SEEN,bbMin=lo,bbMax=hi))
    b=bytearray(open(maps._types(j,'sa_types_wires.ityp',df),'rb').read());bl=[bytearray(x) for x in vi_body.unstored(bytes(b))];v=bl[0];k=0
    for n,*_ in o:                                       # +B0 is 1 in all of VI's wires (3 = drawn only now and then), +A0 and +A8 a number of its own
        q=struct.pack('<I',joaat(n));i=v.find(q)
        while i>=0:
            t=i-0x78
            if t>=0 and struct.unpack_from('<I',v,t+0x30)[0]==TYPE_FLAGS: struct.pack_into('<QQI',v,t+0xA0,key64(n),key64(n),1);k+=1
            i=v.find(q,i+4)
    print(k,'types of',len(o));assert k==len(o);open(OUT+'sa_types_wires.ityp.stored.rsc','wb').write(vi_body.stored([bytes(x) for x in bl]))
    M={}
    G=collections.defaultdict(list)
    for x in e: G[int(x['position'][0]//1024)+9,int(x['position'][1]//1024)+9].append(x)
    for (x,y),es in G.items():
        n='sa_wires_%d_%d'%(x,y);j=Kit('m_'+n,I);base=dict(name=n,flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=es));c=[(u+v)/2 for u,v in zip(*outer)];h=max((v-u)/2 for u,v in zip(*outer))+SEEN+300
        maps._build(j,'out',dict(base,entities=es,entitiesExtents=inner,streamingExtents=[[u-h for u in c],[u+h for u in c]]));open(OUT+n+'.stored.rsc','wb').write(open(j.folder+'/out/%s.stored.rsc'%n,'rb').read());M[n]=len(es)
    json.dump(dict(models=[n[3:] for n,*_ in o],types=['sa_types_wires.ityp'],maps=M,dicts=[]),open(B+'wires.json','w'));print(len(M),'maps')
def safe(a):
    try: return one(a)
    except Exception as e: return 'sa_wire_%d_%d'%a[0],str(e)[-300:]
def build(only=None):
    from multiprocessing import Pool
    mould();T=collections.defaultdict(list)
    seen=set()
    for r,_,l in pickle.load(open(W_+'lines.pickle','rb')):
        k=tuple(sorted(tuple(np.round(p*50).astype(int).tolist()) for p in(l[0],l[-1])))+(len(l),)      # some strips are there once for each side
        if k in seen: continue
        seen.add(k)
        if len(l)>1: T[tuple((l.mean(0)[:2]//TILE).astype(int).tolist())].append((r,l))
    t=sorted(T.items());t=t[:int(only)] if only else t;o=[]
    with Pool(5) as p:
        for r in p.imap_unordered(safe,t):
            if len(r)==2: print(r)
            else: o.append(r)
    if not only: json.dump(sorted(o),open(W_+'tiles.json','w'))
    print(len(seen),'wires',len(o),'of',len(t),'squares',o[0] if o else '')
if __name__=='__main__': globals()[sys.argv[1]](*sys.argv[2:])
