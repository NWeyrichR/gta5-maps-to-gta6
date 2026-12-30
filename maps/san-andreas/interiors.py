"""interiors.py [models|world|pack] : San Andreas' interiors as GTA VI's own interiors: rooms that are seen through their doorway only (docs/INTERIORS.md).
Each has two files: its definition (rooms, the doorway as a portal, its pieces) and a small map that says where it stands. Result: pack sa_int"""
import aloft
import sys,subprocess
from airport import *
import airport,whole,doors
from v2vi import metafile
IN=W+'interiors/';SCHEMAS=W+'int/map_lo_shc/hash_691d59b212e02b26';ENT,ROOM,PORTAL,MLO,TYPES_,PTR,VEC,U32=0xCE501483,0x0B1811F1,0x995072CA,0x10506455,0xD98BB561,0x07,0x33,0x15
def rooms():
    """entrances.json -> (rooms, places). A room: its number, a point inside, the middle of the doorway's sill, half width, height, direction out of it, the door pieces that go. A place: (room, sill, direction the doorway looks, door pieces of the street that go).
    Where one side has two leaves and the other one, one leaf opens and the other stays shut"""
    I,A={},[]
    if not os.path.exists(IN+'entrances.json'): return I,A
    for r in json.load(open(IN+'entrances.json')):
        a,b=r['outside'],r['within']
        if isinstance(a,str) or isinstance(b,str) or r['real'] or (ONLY and r['name'] not in ONLY): continue
        def one(q):
            if q['half']<1.2: return q
            d=math.radians(q['deg']);side=np.array([math.cos(d),math.sin(d)]);g_=min(q['gone'],key=lambda g_: (np.array(g_[1:3])-q['at'][:2])@side);h=q['half']/2;c=np.array(q['at'][:2])-side*h
            near=[g_ for g_ in q['gone'] if ((np.array(g_[1:3])-q['at'][:2])@side)<-.01] or [g_];return dict(q,at=[float(c[0]),float(c[1]),q['at'][2]],half=h,gone=near)
        two=a['half']>1.2 and a['half']<1.8 and b['half']>1.2;k=r['name']+('_2' if two else '')
        if not two: a,b=one(a),one(b)
        I.setdefault(k,dict(n=r['n'],at=r['room'],sill=b['at'],half=min(b['half'],.75 if not two else 1.5),high=min(a['high'],b['high'])-.02,out=b['deg']+180.,gone=b['gone']));A.append((k,a['at'],a['deg'],a['gone'],a['half']))
    return I,A
ONLY=set()
I_,AT=rooms();AT=[a for i,a in enumerate(AT) if not any(b[0]==a[0] and math.dist(b[1],a[1])<.5 for b in AT[:i])]     # San Andreas has some doors twice, one for each way
WIDE=2.6                                                    # so far to each side of the doorway what lies beyond its plane is SA's painted street
def own_space(q): a=math.radians(-q['out']);return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]]),np.array(q['sill'])      # a room's own space: the sill is zero, out of the room is +y
class Inner(Both):
    """names with rm_ in front are the interior's own copies, with cutN_ the ones cut at the doorway of room N"""
    def get(s,n): return Both.get(s,plain_name(n.lower()))
def plain_name(n): return re.sub(r'^(rm|cut\d+|in\d+_\d+|out\d+_\d+|near\d+_\d+)_','',n)
def parts_of(name,reach=1.):
    """the pieces of one interior: those whose boxes hang together from the door on"""
    q=I_[name];d=inner();N=[p for p in d['P'] if p[1]&0xFF==q['n'] and p[0] in d['D'] and math.dist(p[2:5],q['at'])<150 and not any(d['D'][p[0]][0]==g_[0] and math.dist(p[2:5],g_[1:4])<.05 for g_ in q['gone'])];g=Inner();bx=[]
    for p in N:
        v=np.concatenate([np.asarray(r['pos']) for _,_,r in plain(g.get(d['D'][p[0]][0]+'.dff'))] or [np.zeros((1,3))])@turn(p[5:9]).T+np.array(p[2:5]);bx.append((v.min(0),v.max(0)))
    at=np.array(q['at']);todo=[k for k,(a,b) in enumerate(bx) if (a-reach<at).all() and (b+reach>at).all()];seen=set(todo)
    while todo:
        k=todo.pop();a,b=bx[k]
        for i,(u,v) in enumerate(bx):
            if i not in seen and (a-reach/4<v).all() and (b+reach/4>u).all(): seen.add(i);todo.append(i)
    return [N[k] for k in sorted(seen)]
def inner():
    p=IN+'data.pickle'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    ide,ipl=lists();D,par=defs(ide);r=dict(D=D,par=par,P=places(ipl,Img(G+'models/gta_int.img'),D));os.makedirs(IN,exist_ok=True);pickle.dump(r,open(p,'wb'));return r
def cuts(name,p,b):
    """does anything of this piece lie beyond the doorway?"""
    R,z=own_space(I_[name]);M=turn(p[5:9])
    for _,F,r in plain(b):
        v=((np.asarray(r['pos'])@M.T+np.array(p[2:5])-z)@R.T)[np.asarray(r['tri'])]
        if beyond(v,I_[name]['half'],I_[name]['high']).any(): return True
    return False
def beyond(v,half=.75,high=2.4):
    """triangles (in the room's own space) of the painted street behind the doorway. The room's own front wall stands there too: upright, close to the doorway's plane and beside or above the opening"""
    a,b=v.min(1),v.max(1);street=(a[:,1]>.02)&(np.abs(v[:,:,0]).min(1)<WIDE);n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n=np.abs(n)/np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None]
    wall=(b[:,1]<.7)&(n[:,2]<.2);h=half-.06;over=(b[:,0]>-h)&(a[:,0]<h)&(b[:,2]>.05)&(a[:,2]<high-.1)      # over: its box covers the opening; then its real shape decides
    for k in np.flatnonzero(street&wall&over):
        P=[(x,z) for x,_,z in v[k]]                         # what is left of it inside the opening
        for ax,lim,s in((0,-h,1),(0,h,-1),(1,.05,1),(1,high-.1,-1)):
            Q=[]
            for i,p in enumerate(P):
                q=P[(i+1)%len(P)];d,e=(p[ax]-lim)*s,(q[ax]-lim)*s
                if d>=0: Q.append(p)
                if d*e<0: t=d/(d-e);Q.append((p[0]+(q[0]-p[0])*t,p[1]+(q[1]-p[1])*t))
            P=Q
            if not P: break
        over[k]=len(P)>2 and abs(sum(P[i][0]*P[i-1][1]-P[i-1][0]*P[i][1] for i in range(len(P))))>.02
    return street&~(wall&~over)
def cut(name,p,b):
    """a piece's meshes without what lies outside of the doorway: SA put a small room with a painted street behind it"""
    R,z=own_space(I_[name]);M=turn(p[5:9]);o=[]
    for nm,F,r in plain(b):
        w=~beyond(((np.asarray(r['pos'])@M.T+np.array(p[2:5])-z)@R.T)[np.asarray(r['tri'])],I_[name]['half'],I_[name]['high']);r=dict(r,tri=np.asarray(r['tri'])[w],tm=np.asarray(r['tm'])[w])
        if w.any(): o.append((nm,F,r))
    return o
def cast(name,g):
    """[(piece, name of the model it uses)]"""
    k=sorted(I_).index(name);o=[]
    for p in parts_of(name):
        m=inner()['D'][p[0]][0]
        try: o.append((p,('cut%d_'%k if cuts(name,p,g.get(m+'.dff')) else 'rm_')+m))
        except Exception as e: print('  no model',m,str(e)[:60])
    return o
def mesh_of(name,p,m,g,f=None): b=g.get((f or plain_name(m))+'.dff');return cut(name,p,b) if m.startswith('cut') else plain(b)
APART=150.                                            # metres: two doors of one room that are nearer get a copy of the room each, since the plugin cuts a room as seen from one place
def places():
    """[(room, place, number of the copy)] in the order of the doors"""
    o=[]
    for name in sorted(I_):
        mine=[]
        for a in (x for x in AT if x[0]==name):
            near={c for q,c in mine if math.dist(q,a[1])<APART};c=next(k for k in range(99) if k not in near);mine.append((a[1],c));o.append((name,a,c))
    return o
def room_models(CAST):
    """a room is one mesh for each of its texture files, its pieces in their final places (room space: x right, y out, z up, 0 = the sill) -> {model: (room, number in D for the texture file and the flags, pieces)}"""
    D=inner()['D'];o={};C=collections.defaultdict(set)
    for name,_,c in places(): C[name].add(c)
    for r,name in enumerate(sorted(I_)):
        gr=collections.defaultdict(list)
        for p,m in CAST[name]: gr[D[p[0]][1],bool(D[p[0]][3]&TWO_SIDED)].append((p,m))
        for c in sorted(C[name]):
            for k,(_,L) in enumerate(sorted(gr.items())): o['r%d_%d_%d'%(r,c,k)]=(name,L[0][0][0],L)
            o['r%d_%d_b'%(r,c)]=(name,min(gr.items())[1][0][0][0],None)      # the back: portal.rs shows it only from outside
    return o
def back_of(name,g):
    """a dark box around the room, open towards the street: where a room is smaller than the hole in the house, one would see the sky behind it"""
    lo,hi=np.full(3,1e9),np.full(3,-1e9)
    for p,m in CAST_(name,g):
        for _,_,r in merged((name,0,[(p,m)]),g): lo,hi=np.minimum(lo,np.asarray(r['pos']).min(0)),np.maximum(hi,np.asarray(r['pos']).max(0))
    a,b,d,u,v=min(lo[0]-.3,-7),max(hi[0]+.3,7),min(lo[1]-.3,-2),-.06,max(hi[2]+.3,5);P=np.array([[x,y,z] for x in(a,b) for y in(d,0.) for z in(u,v)],np.float32);c=P.mean(0);t=[]
    for f in ((0,1,3,2),(4,5,7,6),(0,1,5,4),(0,2,6,4),(1,3,7,5)):           # left, right, back, floor, ceiling, all looking in
        for k in((0,1,2),(0,2,3)):
            w=[f[i] for i in k];n=np.cross(P[w[1]]-P[w[0]],P[w[2]]-P[w[0]]);t.append(w if n@(c-P[w[0]])>0 else w[::-1])
    return [('back',np.eye(4),dict(pos=P,tri=np.array(t),tm=np.zeros(len(t),int),uv=[np.zeros((8,2),np.float32)],col=None,mats=[dict(tex=FLAT%(10,10,11),col=(10,10,11,255))]))]
_cast={}
def CAST_(name,g):
    if name not in _cast: _cast[name]=cast(name,g)
    return _cast[name]
def merged(q,g):
    """the pieces as parts in room space"""
    name,_,L=q;Q,z=own_space(I_[name]);o=[]
    if L is None: return back_of(name,g)
    for p,m in L:
        A=Q@turn(p[5:9]);at=Q@(np.array(p[2:5])-z)
        for nm,F,r in mesh_of(name,p,m,g):
            if not re.search(r'_dam$|_vlo$',nm): o.append((nm,np.eye(4),dict(r,pos=(np.asarray(r['pos'],float)@A.T+at).astype(np.float32),mats=[dict(a) for a in r['mats']])))
    return o
def spare(n): return 14 if n<=2 else min(126 if n<=400 else 252,6*n+2)       # triangles kept free in a mesh of n: the plugin puts there what it cuts at the doorway
def gltf(parts,out,cut_,none,flat=()):
    """like mesh.gltf(), but one mesh for each material, and with the spare triangles: specks of 1 mm with corners of their own, at the end"""
    G=dict(asset={'version':'2.0'},scene=0,scenes=[{'nodes':[0]}],nodes=[{'mesh':0}],materials=[],accessors=[],bufferViews=[]);D_=bytearray();pr=[];B=collections.defaultdict(list)
    def add(a,kind,ct=5126):
        a=np.ascontiguousarray(a,np.float32 if ct==5126 else np.uint32);D_.extend(bytes(-len(D_)%4));o=len(D_);D_.extend(a.tobytes());G['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes))
        x=dict(bufferView=len(G['bufferViews'])-1,componentType=ct,count=len(a),type=kind)
        if kind=='VEC3': x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        G['accessors'].append(x);return len(G['accessors'])-1
    for _,F,g in parts:
        P=np.asarray(g['pos'],np.float64);T,tm=np.asarray(g['tri']),np.asarray(g['tm']);ok=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)>1e-6;T,tm=T[ok],tm[ok]
        if not len(T): continue
        UV=g['uv'][0] if g['uv'] else np.zeros((len(P),2),np.float32);N=mesh.normals(P,T);X=mesh.tangents(P,T,N,UV);A=g['col'][:,3]/255. if g['col'] is not None else np.ones(len(P));low=A[T].min(1)<.98
        for m,de in [(m,de) for m in np.unique(tm) for de in(0,1)]:
            t=g['mats'][m]['tex'] or none;q=(tm==m)&((low|(t in cut_)) if de else ~(low|(t in cut_))) if t in flat else (tm==m)&(de==0)
            if q.any(): i=T[q].reshape(-1);B[t,2 if de else 3 if t in cut_ else 0].append(np.concatenate([P[i],N[q].reshape(-1,3),X[q].reshape(-1,4),UV[i],A[i,None]],1).astype(np.float32))
    if not B: return None
    lo,hi=[],[]
    for (t,b),L in sorted(B.items()):
        V=np.concatenate(L);k=8000*3                                   # so many triangles in one mesh at most: its own spare ones stay with it
        for o in range(0,len(V),k):
            v=V[o:o+k];U,inv=np.unique(v,axis=0,return_inverse=True);n=spare(len(v)//3);S=np.repeat(U[:1],3*n,0);h=np.arange(3*n);S[:,0]+=.0004*(h%3==1);S[:,1]+=.0004*(h%3==2);S[:,2]+=0
            lo.append(U[:,:3].min(0));hi.append(U[:,:3].max(0));U=np.concatenate([U,S]);inv=np.concatenate([inv.reshape(-1),len(U)-3*n+h]);s_='shader_'+{0:mesh.OPAQUE,2:mesh.DECAL,3:mesh.CUTOUT}[b]
            if not any(x['key']==(t,b) for x in G['materials']): G['materials'].append(dict(key=(t,b),pbrMetallicRoughness=dict(baseColorFactor=[1.,1.,1.,1.],metallicFactor=0.,roughnessFactor=1.),doubleSided=False,name=s_,extras=dict(rage=dict(shader=s_,drawBucket=b,textures=[dict(parameter='DiffuseTex',texture=t)]))))
            at=dict(POSITION=add(U[:,:3],'VEC3'),NORMAL=add(U[:,3:6],'VEC3'),TANGENT=add(U[:,6:10],'VEC4'),TEXCOORD_0=add(U[:,10:12],'VEC2'))
            if (U[:,12]<1).any(): at['COLOR_0']=add(np.c_[np.ones((len(U),3)),U[:,12]],'VEC4')
            pr.append(dict(attributes=at,indices=add(inv,'SCALAR',5125),material=next(k for k,x in enumerate(G['materials']) if x['key']==(t,b)),mode=4))
    for x in G['materials']: del x['key']
    G['meshes']=[dict(name='a_lod0',primitives=pr)];G['buffers']=[dict(uri=os.path.basename(out)[:-5]+'.bin',byteLength=len(D_))];open(out[:-5]+'.bin','wb').write(D_);json.dump(G,open(out,'w'));return np.min(lo,0),np.max(hi,0)
def make(a):
    """the models of one texture file"""
    x,ms=a
    if os.path.exists(IN+'done/'+x+'.json'): return None
    g=Inner();now={};whole.B,whole.OUT,whole._flat=IN,IN+'out/',{}
    for n in list(ms): g.d[n+'.dff']=1
    g.d.update({'rm_'+n:i for n,i in list(g.d.items()) if n.endswith('.txd')})
    class One:                                           # the model that is being made: its pieces are cut at the doorway
        d=g.d
        def get(s,n): now['m']=n;return b'' if n[:-4] in ms else g.get(n)
    whole._g=One();whole.clump=lambda b: merged(ms[now['m'][:-4]],g);mesh_g=mesh.gltf;mesh.gltf=gltf
    flat={a_['tex']:a_['col'] for m in ms for _,_,q in merged(ms[m],g) for a_ in q['mats'] if a_['tex'].startswith('plain_')}
    whole.txd=lambda b,f=flat: {**airport._txd(b),**{n:n for n in f}}
    px=mesh.pixels;mesh.pixels=lambda t: np.tile(np.array([*(int(t[6+2*k:8+2*k],16) for k in range(3)),255],np.uint8),(16,16,1)) if isinstance(t,str) else px(t)
    try: return group((x,sorted(ms),{},set()))
    except Exception as e: return (x,'FAILED',str(e)[-300:],1)
    finally: mesh.pixels,mesh.gltf=px,mesh_g
def step_models(n=5):
    from multiprocessing import Pool
    d=inner();g=Inner();gr=collections.defaultdict(dict);os.makedirs(IN+'done',exist_ok=True);os.makedirs(IN+'out',exist_ok=True);C={}
    for name in I_:
        C[name]=cast(name,g)
    pickle.dump(C,open(IN+'cast.pickle','wb'));ML=room_models(C);pickle.dump(ML,open(IN+'models.pickle','wb'))
    for m,q in ML.items(): gr['rm_'+d['D'][q[1]][1]][m]=q
    say(len(I_),'rooms',len(gr),'texture files',sum(map(len,gr.values())),'models')
    with Pool(int(n)) as pool:
        for r in pool.imap_unordered(make,sorted(gr.items(),key=lambda a:-len(a[1]))):
            if r and (r[2] or r[3]): print('  ',str(r)[:300],flush=True)
    say('models made')
def have():
    o={};D=set()
    for f in os.listdir(IN+'done'):
        r=json.load(open(IN+'done/'+f));o.update(r['box'])
        if r['dictionary']: D.add(f[:-5])
    return o,D
SET=0xd6a799f9
def spin(deg): a=math.radians(deg)/2;return (0.,0.,math.sin(a),math.cos(a))
def times(a,b):
    x,y,z,w=a;X,Y,Z,W_=b;return (w*X+x*W_+y*Z-z*Y,w*Y-x*Z+y*W_+z*X,w*Z+x*Y-y*X+z*W_,w*W_-x*X-y*Y-z*Z)
def definition(name,ents,lo,hi,n_=None,extra=(),sets=(),aloft_=False):
    """the types file with the one interior. ents: [(model, place in its own space, SA's turn)]"""
    q=I_[name];n_=n_ or 'sa_int_'+name.lower();m=metafile.parse(vi_body.read(W+'int/plg/in/hash_281566833493519d'));T={k:b for k,b in reversed(m.blocks)}
    e=b''
    for k,(mo,at,r) in enumerate([*ents,*extra]):
        x=bytearray(T[ENT][:0x90]);struct.pack_into('<Q',x,8,key64('%s/%d'%(n_,k)));struct.pack_into('<4f',x,0x10,*r);struct.pack_into('<Q',x,0x20,key64(mo));struct.pack_into('<3f',x,0x38,*at);struct.pack_into('<I',x,0x44,joaat(mo));e+=bytes(x)
    rooms=b''
    for k in(0,1):
        x=bytearray(T[ROOM][0x70*k:][:0x70]);struct.pack_into('<I',x,0,joaat('limbo') if k==0 else joaat(n_+'_room'));struct.pack_into('<4f4f',x,0x10,*lo,lo[0],*hi,hi[0])
        if k: struct.pack_into('<fII',x,0x30,1.,0xD3312364,0);struct.pack_into('<QHH',x,0x50,8,len(ents),len(ents))
        rooms+=bytes(x)
    s=np.array([1.,0.,0.])*q['half'];u=np.array([0,0,q['high']]);c=np.zeros(3)      # the doorway is the interior's own zero. Seen from outside its corners run against the clock
    co=[c+s,c-s,c-s+u,c+s+u]
    if aloft_: co=[np.array(v,float) for v in((hi[0],0,lo[2]),(lo[0],0,lo[2]),(lo[0],0,hi[2]),(hi[0],0,hi[2]))]      # through the windows too: outside is only drawn where a portal shows it, and up there the whole front may be one
    po=bytearray(T[PORTAL][:88]);struct.pack_into('<Q',po,0,key64(n_+'/door'));struct.pack_into('<4I',po,8,1,0,0,0);assert struct.unpack_from('<Q',po,0x38)[0]==10;struct.pack_into('<QHH',po,0x38,7,4,4)
    x=bytearray(T[MLO][:0x220]);h=joaat(n_);struct.pack_into('<Q',x,8,key64(n_))
    for o in(0x74,0x78,0x80): assert struct.unpack_from('<I',x,o)[0]==0xF240B845;struct.pack_into('<I',x,o,h)
    struct.pack_into('<3f3f3ff',x,0x40,*lo,*hi,*[(i+j)/2 for i,j in zip(lo,hi)],math.dist(lo,hi)/2);struct.pack_into('<f',x,0x38,80.)
    for o in range(0x90,0x220,8):
        v,c_=struct.unpack_from('<QI',x,o)if o<0x214 else(0,0)
        if v==0xDE62E8CA0406CEF5: struct.pack_into('<Q',x,o,key64(n_+'/guid'))
        if c_ and c_>>16==c_&0xFFFF:
            z={0x09000004:(3,len(ents)),0x07:(5,2),0x0C:(6,1),0x0B:(11,len(set(sets))) if extra else (0,0)}.get(v)
            if z: struct.pack_into('<QHH',x,o,z[0],z[1],z[1])
    root=bytearray(T[TYPES_]);struct.pack_into('<QHH',root,0x18,9,1,1);struct.pack_into('<I',root,0x28,joaat(n_+'.ityp'));cz=b''.join(struct.pack('<4f',*v,0.) for v in co)
    m.blocks=[[TYPES_,bytes(root)],[MLO,bytes(x)],[PTR,b''.join(struct.pack('<Q',4|0x90*k<<20) for k in range(len(ents)))],[ENT,e],[ROOM,rooms],[PORTAL,bytes(po)],[VEC,cz],[U32,struct.pack('<%dI'%len(ents),*range(len(ents)))],[PTR,struct.pack('<Q',2)]]
    if extra:                                               # {name, rooms of its pieces, pieces}
        n=len(extra);own=[sum(1 for x in sets if x==k) for k in range(len(LEAK))];S=b'';a=0      # extra is in the order of the sets
        for k,c in enumerate(own):
            if c: S+=struct.pack('<Q',joaat(LEAK[k]))+struct.pack('<QHHI',12|4*a<<20,c,c,0)+struct.pack('<QHHI',10|8*a<<20,c,c,0)
            a+=c
        m.blocks+=[[PTR,b''.join(struct.pack('<Q',4|0x90*(len(ents)+k)<<20) for k in range(n))],[SET,S],[U32,struct.pack('<%dI'%n,*[1]*n)]]
    m.root=1;m.guids=b'';open(IN+'out/'+n_+'.ityp.stored.rsc','wb').write(vi_body.stored([metafile.build(m)]));return n_
def volume(n_,lo,hi):
    """the file of the rooms' insides (.zmt, class 0x0B), by which the game knows which room a point is in: a closed mesh and a tree over its triangles for each room. Here boxes: the room up to
    the doorway's plane, and what it has beyond that plane to the left and right of the doorway"""
    m=metafile.parse(vi_body.read(W+'int/bnd/hash_cbeba592b65ea1c9'));lo,hi=np.array(lo,float)-.05,np.array(hi,float)+.05;X=[(lo,np.array([hi[0],0.,hi[2]]))]
    if hi[1]>.5:
        if lo[0]<-WIDE: X.append((np.array([lo[0],0.,lo[2]]),np.array([-WIDE,hi[1],hi[2]])))
        if hi[0]>WIDE: X.append((np.array([WIDE,0.,lo[2]]),hi))
    else: hi[1]=0.
    V=np.frombuffer(m.blocks[5][1],'<f4').reshape(-1,4)[:,:3];T_=np.frombuffer(m.blocks[4][1],'<u2').reshape(-1,3).astype(int);sign=float((V-V.mean(0))[T_[:,0]].ravel()@np.cross((V-V.mean(0))[T_[:,1]],(V-V.mean(0))[T_[:,2]]).ravel())>0;vs,ts=[],[]
    for a,b in X:
        v=np.array([[(a,b)[c>>k&1][k] for k in range(3)] for c in range(8)]);t=whole.CUBE.copy()
        for k,(p,q,r) in enumerate(t):                      # all faces to one side, the one VI's have
            if (np.cross(v[q]-v[p],v[r]-v[p])@(v[p]-(a+b)/2)>0)!=sign: t[k]=(p,r,q)
        ts.append(t+8*len(vs));vs.append(v)
    v,t=np.concatenate(vs),np.concatenate(ts)
    def tree(a,n):                                          # nodes in the order the game walks them: an inner one says how many are below it with itself, a leaf which triangles
        if n<=4: return [a|n<<16]
        h=(n//4+1)//2*4;l=tree(a,h)+tree(a+h,n-h);return [len(l)+1]+l
    N=tree(0,len(t));nodes=len(N);q=lambda *a: struct.pack('<4f',*a);mid=(lo+hi)/2;room=bytearray(m.blocks[6][1])
    for o,c in((0x18,nodes),(0x28,nodes),(0x38,nodes),(0x48,len(v)),(0x58,len(t))): struct.pack_into('<HH',room,o,c,c)
    room[0x60:0x80]=q(*lo,lo[0])+q(*hi,hi[0]);root=bytearray(m.blocks[3][1]);root[:0x20]=q(*(lo-.01),lo[0])+q(*(hi+.01),hi[0])
    B={0:q(*mid,1e30)*nodes,1:bytes(64*nodes),2:struct.pack('<%dI'%nodes,*N),3:bytes(root),4:t.astype('<u2').tobytes(),5:b''.join(q(*a,0.) for a in v),6:bytes(room)}      # 1e30: always down to the triangles, so the far-away sums (block 1) are never used
    for k,b in B.items(): m.blocks[k][1]=b
    open(IN+'out/'+n_+'.zmt.stored.rsc','wb').write(vi_body.stored([metafile.build(m)]))
class Rooms(lights.Longer):
    """an interior's definition as lights.hang() takes a map: its pieces are the ones of the interior"""
    def array(s,at,sizes):
        if at!=0xD0: return super().array(at,sizes)
        s.pointers=2;n=s.blocks[2][1]//8;assert s.blocks[2][0]==PTR and s.blocks[3][0]==ENT;return [s.blocks[3][2]-lights.BASE+0x90*k for k in range(n)]
def bulbs(T,lo,hi,step=3.2):
    """places for lamps: under every ceiling, over a floor one can stand on. SA painted the light of its rooms on their walls, VI lights them with lamps. T: triangles in the interior's space -> [(place, height)]"""
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=T[:,0,:2];e1=T[:,1,:2]-A;e2=T[:,2,:2]-A;D=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];ok=np.abs(D)>1e-5;o=[]
    X=[np.linspace(lo[k],hi[k],max(1,round((hi[k]-lo[k])/step))*2+1)[1::2] for k in(0,1)]
    for x in X[0]:
        for y in X[1]:
            r=np.array([x,y])-A
            with np.errstate(all='ignore'): a=(r[:,0]*e2[:,1]-r[:,1]*e2[:,0])/D;b=(e1[:,0]*r[:,1]-e1[:,1]*r[:,0])/D
            w=ok&(np.nan_to_num(a,nan=-1.)>=0)&(np.nan_to_num(b,nan=-1.)>=0)&(np.nan_to_num(a+b,nan=9.)<=1);z=T[w,0,2]+a[w]*(T[w,1,2]-T[w,0,2])+b[w]*(T[w,2,2]-T[w,0,2]);up=n[w,2]>0;last=-1e9
            for f in np.sort(z[up]):
                c=z[(~up)&(z>f+1.9)]
                if len(c) and c.min()-f<12 and f-last>1.9: o.append((np.array([x,y,c.min()-.7]),c.min()-f));last=f
    return o
def house_lamps(n_,E,T,box,lo,hi,classes,light=.26):
    """hangs the lamps on the largest piece; -> its model's hash (its type gets an empty light effect). E: [(model, place, turn)], T: the triangles in the room's own space"""
    step=max(3.2,math.sqrt((hi[0]-lo[0])*(hi[1]-lo[1])/40.));L=bulbs(T,lo,hi,step)
    while len(L)>60: step*=1.25;L=bulbs(T,lo,hi,step)
    L=[l for l in L if l[0][1]<-.4]                          # not out in the street
    if not L: L=[(np.array([(lo[0]+hi[0])/2,min(-1.5,(lo[1]+hi[1])/2),2.4]),2.5)]
    k=max(range(len(E)),key=lambda k: float(np.prod(np.subtract(box[E[k][0][3:]][1],box[E[k][0][3:]][0]))));m,at,r=E[k];w=dict(LAMP,intensity=LAMP['intensity']*(step/3.2)**1.6*min(1.1,max(.4,.26/light))*.85,falloff=LAMP['falloff']*step/3.2)
    v=[dict(airport.bulb(tuple(((p-np.array(at))@turn(r)).tolist()),h),**dict(w,intensity=w['intensity']*max(1.,h/3.2)**1.5,falloff=max(w['falloff'],h*2.2)),timeFlags=0xFFFFFF) for p,h in L];
    if os.environ.get('SHOWLAMPS'): print('LAMPS',n_,'step %.1f'%step,[(p.round(1).tolist(),round(h,1),round(x['intensity']),round(x['falloff'],1)) for (p,h),x in sorted(zip(L,v),key=lambda a:abs(a[0][0][0])-a[0][0][1])[:7]],flush=True)
    f=IN+'out/'+n_+'.ityp.stored.rsc'
    old=lights.Longer;lights.Longer=Rooms;b=lights.hang(open(f,'rb').read(),[[k,joaat(m),at,0,(0.,0.,0.),v]],1.,classes);lights.Longer=old;open(f,'wb').write(b);return joaat(m),len(L)
LAMP=dict(intensity=5000.,falloff=10.,colour=(255,226,190))
def standing(n_,at,deg,lo,hi,nm):
    """the map that holds nothing but the interior"""
    m=metafile.parse(vi_body.read(W+'int/map_lo_shc/in/hash_85e2883da6cdea5f'));r,x=bytearray(m.blocks[0][1]),bytearray(m.blocks[1][1])
    struct.pack_into('<I',r,8,joaat(nm));struct.pack_into('<Q',r,0x10,key64(nm));M=turn(tuple(-v for v in spin(deg)[:3])+(spin(deg)[3],));c=np.array([[(lo,hi)[b>>k&1][k] for k in range(3)] for b in range(8)])@M.T+np.array(at);a,b=c.min(0),c.max(0)
    for o,v in((0x90,a-90),(0xA0,b+90),(0xB0,a),(0xC0,b)): struct.pack_into('<4f',r,o,*v,v[0])
    struct.pack_into('<Q',x,8,key64(nm+'/0'));struct.pack_into('<4f',x,0x10,*spin(deg));struct.pack_into('<Q',x,0x20,key64(n_));struct.pack_into('<3f',x,0x38,*at);struct.pack_into('<I',x,0x44,joaat(n_));struct.pack_into('<Q',x,0x98,key64(n_));struct.pack_into('<I',x,0xB0,1)
    m.blocks[0][1],m.blocks[1][1]=bytes(r),bytes(x);open(IN+'out/'+nm+'.stored.rsc','wb').write(vi_body.stored([metafile.build(m)]));return nm
def step_world():
    d=inner();D=d['D'];box,dicts=have();g=Inner();C={};gi=Img(G+'models/gta_int.img');whole.OUT=IN+'out/';CAST=pickle.load(open(IN+'cast.pickle','rb'));ML=pickle.load(open(IN+'models.pickle','rb'));PL=places();RN=sorted(I_)
    for im in(Img(G+'models/gta3.img'),gi):
        for f in im.d:
            if f.endswith('.col'):
                for c in cols(im.get(f)): C[c[0].lower()]=c
    T_={'types-am_beach.bin':W+'vi/types-am_beach.bin'};classes=lights.classes_of(Kit('lt_i',T_),list(T_));lit=set();MORE={};R=dict(models=set(),types=[],maps={},cols=[]);ty={};MOULD={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};DO=[];conj=lambda q: (-q[0],-q[1],-q[2],q[3])
    ALB=json.load(open(IN+'albedo.json'))
    for num,(name,(_,at0,deg,gone,half),copy) in enumerate(PL):
        q=I_[name];Q,zero=own_space(q);co=[];E=[];lo,hi=np.full(3,1e9),np.full(3,-1e9);tr=[];none=0
        for m,q_ in ML.items():
            if m.startswith('r%d_%d_'%(RN.index(name),copy)) and m in box: ty[m]=q_[1];E.append(('sa_'+m,[0.,0.,0.],(0.,0.,0.,1.)))
        for p,m in CAST[name]:
            M=turn(p[5:9]);at=Q@(np.array(p[2:5])-zero);r=conj(times(spin(-q['out']),conj(p[5:9])))
            tt=[(((np.asarray(k['pos'])@M.T+np.array(p[2:5])-zero)@Q.T)[np.asarray(k['tri'])]) for _,F,k in mesh_of(name,p,m,g)]
            if tt: tt=np.concatenate(tt);tr.append(tt);lo,hi=np.minimum(lo,tt.min((0,1))),np.maximum(hi,tt.max((0,1)))
            c=C.get(plain_name(m))
            if c is None or not(len(c[6]) or c[3] or c[4]): none+=1;continue
            c=list(c)
            if len(c[6]):                                   # the ground of the little room behind the doorway goes as its walls do
                f=np.asarray(c[6]).reshape(-1,3);f=f[~beyond(((np.asarray(c[5])@M.T+np.array(p[2:5])-zero)@Q.T)[f],q['half'],q['high'])]
                T=((np.asarray(c[5])@M.T+np.array(p[2:5])-zero)@Q.T)[f];over=T[:,:,1].max(1)>.05       # the room ends at its doorway's plane, as its picture does (portal.rs): beyond it is the street
                far=[t for a_,b_ in((-1e4,-WIDE),(WIDE,1e4)) for t in doors.split(T[over],(a_,.05,-1e4),(b_,1e4,1e4))[1]] if over.any() else []      # but for what the room has beyond that plane to the left and right of the doorway
                T=list(T[~over])+(doors.split(T[over],(-1e4,-1e4,-1e4),(1e4,.05,1e4))[1] if over.any() else [])+far
                c[5]=(np.array(T).reshape(-1,3)@Q+zero-np.array(p[2:5]))@M;c[6]=np.arange(3*len(T)).reshape(-1,3)
            c[4]=[b for b in c[4] if not (lambda v: v[:,1].min()>.02 and np.abs(v[:,0]).min()<WIDE)((np.array([[b[i>>k&1][k] for k in range(3)] for i in range(8)])@M.T+np.array(p[2:5])-zero)@Q.T)]
            co.append((c,r,at))                             # its own space and its own name: the game finds the collision of an interior by the interior's name (0x1744930) and puts a copy where it stands
        if not E: print(name,'EMPTY');continue
        up=aloft.height(at0) if aloft.chosen(at0) else 0.
        if up: co.append((['','','',[],[((-q['half']-.8,-.2,-.2),(q['half']+.8,1.5,-.01),0)],np.zeros((0,3)),np.zeros((0,3),int),np.zeros(0,int)],(0.,0.,0.,1.),np.zeros(3)))      # aloft: a doorstep
        hi=np.maximum(hi,[.8,0,2.6]);lo=np.minimum(lo,[-.8,-1.,0.]);nm='sa_int_%s_%d'%(name.lower(),num);n_=definition(name,E,lo.tolist(),hi.tolist(),nm,aloft_=bool(up));h,nl=house_lamps(n_,E,np.concatenate(tr),box,lo,hi,classes,ALB[name]);lit.add(h);volume(n_,lo,hi);r=cell((n_,co),1)
        print('%3d %-9s %3d pieces, %d without collision, %d lamps, collision %s'%(num,name,len(E),none,nl,r[1:]),flush=True)
        R['types'].append(n_+'.ityp');R['models']|={a[3:] for a,_,_ in E};R['cols'].append(n_)
        nm=standing(n_,np.array(at0)+OFF+[0,0,up],deg,lo,hi,n_+'_at');R['maps'][nm]=1
        if up:                                              # aloft.py: the room stands high above; at the door is its picture, the same without collision and without a file of its inside
            pic=definition(name,E,lo.tolist(),hi.tolist(),n_+'_p');h,_=house_lamps(pic,E,np.concatenate(tr),box,lo,hi,classes,ALB[name]);lit.add(h);R['types'].append(pic+'.ityp');R['maps'][standing(pic,np.array(at0)+OFF,deg,lo,hi,pic+'_at')]=1;MORE[pic+'_at']=pic+'.ityp'
        DO.append(dict(up=up,room=name,map=nm,types=n_+'.ityp',at=(np.array(at0)+OFF).tolist(),deg=deg,half=q['half'],high=q['high'],lo=lo.tolist(),hi=hi.tolist(),gone=gone,sa=at0))
    df=[]
    for m,i in sorted(ty.items()):
        if m not in R['models']: continue
        lo,hi=box[m];n_='sa_'+m;x='rm_'+D[i][1]
        df.append(dict(name=n_,texture_dictionary='0x%016X'%key64(dic(x) if x in dicts else NEUTRAL),lodDist=120.,hdTextureDist=60.,flags=maps.TYPE_FLAGS|(0x10000 if D[i][3]&TWO_SIDED else 0),specialAttribute=0,bbMin=lo,bbMax=hi,bsCentre=[(u+v)/2 for u,v in zip(lo,hi)],bsRadius=math.dist(lo,hi)/2,physicsDictionary='0x%08X'%joaat(n_),assetType=maps.DRAWABLE))
    j=Kit('types_int',MOULD);b,_=lights.carriers(open(maps._types(j,'sa_types_int.ityp',df),'rb').read(),lit,classes);open(IN+'out/sa_types_int.ityp.stored.rsc','wb').write(b);R['types'].append('sa_types_int.ityp')
    used={'rm_'+D[i][1] for m,i in ty.items()};json.dump(dict(R,needs={**{d['map']:[d['types'],'sa_types_int.ityp'] for d in DO},**{k:[v,'sa_types_int.ityp'] for k,v in MORE.items()}},models=sorted(R['models']),dicts=sorted(x for x in dicts if x in used),par={}),open(IN+'world.json','w'));json.dump(DO,open(IN+'doors.json','w'));say(len(R['cols']),'rooms',len(DO),'places',len(R['models']),'models')
def step_pack():
    whole.B,whole.OUT,whole.NAME=IN,IN+'out/','sa_int';whole.NEUTRAL='sa_int_neutral'
    shutil.copyfile(ND+'sa_neutral.stored.rsc',IN+'out/sa_int_neutral.stored.rsc');_c=shutil.copyfile
    shutil.copyfile=lambda a,b: b if 'neutral' in b else _c(a,b)
    pack.Archive.records=lambda x,L: x.do('set-map-meta-many','--list',x._list('%s\t%s\t%s\n'%(r['key'],x.job.input(r['body']),r['types']) for r in L),'--schema-from',SCHEMAS)      # VI's list of record kinds that has the one for interiors
    whole.step_pack()
    # the archive's record of a map with an interior has a column of its own: without it the game has no place for the interior and stops (docs/INTERIORS.md)
    f='D:/SADLC/out/sa_int.rpf';top='hash_%016x'%key64('levels/americas/props/sa_int_metadata')
    def rpf(verb,*more):
        q=subprocess.run([EXE,'rpf9',verb,f,top,*more,'--out',f+'~','--exe',GAME+'game_scarlett_master.exe'],capture_output=True,text=True);assert q.returncode==0,q.stdout+q.stderr;os.replace(f+'~',f)
    w=json.load(open(IN+'world.json'));L=[];K=0
    def put(e,column,v): nonlocal K;K+=1;c=IN+'cells/%d.bin'%K;open(c,'wb').write(v);L.append('%s\t0x%X\t%s\n'%(e,column,c))
    os.makedirs(IN+'cells',exist_ok=True);open(IN+'list.tsv','w',newline='\n').writelines('%s\t%s\t0x0B\n'%(n_,IN+'out/'+n_+'.zmt.stored.rsc') for n_ in w['cols']);rpf('add-many','--list',IN+'list.tsv')
    at={}
    for l in subprocess.run([EXE,'rpf9','list',f,top,'--exe',GAME+'game_scarlett_master.exe'],capture_output=True,text=True).stdout.splitlines():
        a=l.split()
        if len(a)>2 and a[0].isdigit() and 'headerless metadata' in l: at[a[1].upper()]=a[0]
    for n_ in w['cols']: put(at['0X%016X'%key64(n_)],0x14BB5EE5D9F29CA6,struct.pack('<Q',key64(n_)))
    for nm in w['maps']:
        if not nm.endswith('_at'): continue                 # a street aloft (aloft.py): no interior
        m=metafile.parse(b''.join(vi_body.unstored(open(IN+'out/'+nm+'.stored.rsc','rb').read())));r,x=m.blocks[0][1],m.blocks[1][1];a,b,t,k,g=r[0xB0:0xBC],r[0xC0:0xCC],x[0x10:0x20],x[0x20:0x28],x[8:16]
        cell_=g+bytes(8)+x[0xB0:0xB4]+x[0x44:0x48]+k+x[0x38:0x44]+a+b+t+struct.pack('<3I',0xC718,0,1)
        # the first word: 1 = the interior goes to a second list, which the question "which room is this" (0x4DECEA0) leaves out
        rec=struct.pack('<I',0)+a[:4]+b[4:8]+bytes(8)+t[:4]+b[8:]+b[:4]+a[8:]+x[0x40:0x44]+x[0x44:0x48]+x[0x38:0x40]+x[0xB0:0xB4]+t[8:12]+t[12:]+a[4:8]+bytes(8)+t[4:8]+k+g+k;assert len(cell_)==0x60 and len(rec)==0x68
        e='hash_%016x'%key64(nm);put(e,0x938FA71DA04CF30D,cell_);put(e,0x5A9C2ED48D5E0959,rec)
    open(IN+'list.tsv','w',newline='\n').writelines(L);rpf('set-columns','--list',IN+'list.tsv');say(K,'cells')
if __name__=='__main__': {'models':step_models,'world':step_world,'pack':step_pack}[sys.argv[1]](*sys.argv[2:])
