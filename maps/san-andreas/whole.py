"""whole.py <step> [...]: the whole of San Andreas as one GTA VI DLC pack. Steps, each can be repeated and goes on where it stopped:
  models [processes] [only this txd]   a dictionary for each SA texture file and all models that use it
  world                                 collision files, model types, maps
  pack                                  D:/SADLC/out/sa_map.rpf"""
import sys,os,json,shutil,struct,collections,re,time,math,pickle
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
from kit import *
from sa import *
from dff import *
import mesh,numpy as np
import doors,wires,breaks,signs,neons
def moving(): return {**{m:(l,signs.FLAGS) for m,l in signs.built().items()},**{m:(l,neons.FLAGS) for m,l in neons.built().items()}}      # {model: (clip dictionary, flags of the type)}
INSTEAD={'bonyrd_windsock'}                                # windsocks.py: VI's own, with cloth, stands there
from v2vi import models,maps,pack,vi_body,collision,chain,dictionary_file,lights,metafile
from v2vi.names import key64,joaat
NAME='sa_map';OFF=np.array([1800.,5600.,.3]);B=W+'whole/';OUT=B+'out/';NEUTRAL='sa_neutral';ND=W+'neutral/'
TILE,CTILE=256,256;SCALE,LEAST,FAR=2.5,120.,6000.
TWO_SIDED=0x200000                                     # SA's object flag "no backface culling"; VI's model type has 0x10000 for it
t0=time.time();say=lambda *a: print('%5.0f s'%(time.time()-t0),*a,flush=True)
dic=lambda x: 'sa_t_'+x
WATER=dict(sfw_waterfall='waterfall_sfw',vegaswaterfall02='vegaswaterfall')
clean=lambda t: 'sa_'+re.sub(r'[^a-z0-9_]','_',t)
def data():
    """what is placed, and which model and texture file it needs; kept in a file"""
    p=B+'data.pickle'
    if os.path.exists(p): return pickle.load(open(p,'rb'))
    ide,ipl=lists();g=Img(G+'models/gta3.img');D,par=defs(ide);P=places(ipl,g,D)
    ok={k for k,p in enumerate(P) if p[1]&0xFF in(0,13) and p[0] in D and D[p[0]][0]+'.dff' in g.d}
    far={p[9] for k,p in enumerate(P) if k in ok and p[9] in ok}|{k for k in ok if D[P[k][0]][0].startswith('lod')}
    r=dict(D=D,par=par,P=P,near=sorted(ok-far),far=sorted(far));os.makedirs(B,exist_ok=True);pickle.dump(r,open(p,'wb'));return r
def hollow(p):
    """v2vi gives each model a box as large as the model, and that box is solid, whatever its type words say. Our collision is in files of its own,
    so the model gets no box: the pointer at +0xC8 of the drawable is 0, as in VI's own drawables without one"""
    q=open(p,'rb').read();bl=vi_body.unstored(q);h=bl[0];at,=struct.unpack_from('<Q',h,0xC8)
    if at==0: return p,'had none'
    if at>>28!=5 or h[(at&0xFFFFFFF)+0x10]!=6: return p,'not a bound at +0xC8'
    bl[0]=h[:0xC8]+bytes(8)+h[0xD0:];new=vi_body.stored(bl)
    if vi_body.unstored(new)!=bl: return p,'does not read back'
    open(p+'~','wb').write(new);os.replace(p+'~',p);return p,'done'
def unshadow(p):
    """decals cast no shadow: seen on them, a patch looks as if it floated. Bit 0x0800 of the passes at +0x3C of a material's record (docs/NATIVE-MAP.md, 12)"""
    q=open(p,'rb').read();bl=[bytearray(b) for b in vi_body.unstored(q)];n=0;h=struct.pack('<I',0xE0B4C573)
    for b in bl:
        i=b.find(h)
        while i>=0:
            if i+0x40<=len(b) and b[i+0x39]==2: m,=struct.unpack_from('<I',b,i+0x3C);n+=1;struct.pack_into('<I',b,i+0x3C,m&~0x0800)
            i=b.find(h,i+4)
    if n: open(p+'~','wb').write(vi_body.stored([bytes(b) for b in bl]));os.replace(p+'~',p)
    return n
_flat=None
def groups(d):
    o=collections.defaultdict(dict)
    for k in d['near']+d['far']: m,x=d['D'][d['P'][k][0]][:2];o[x].setdefault(m,1)
    return {x:sorted(m) for x,m in o.items()}
_black=None
def black():
    """black.py: the triangles of the small dark rooms behind doorways where the real room stands now"""
    global _black
    if _black is None: f='D:/SADLC/work/interiors/black.json';_black={m:{tuple(x) for x in v} for m,v in json.load(open(f)).items()} if os.path.exists(f) else {}
    return _black
def dark_room(ge,out):
    t=np.asarray(ge['tri']);c=np.round(np.asarray(ge['pos'])[t].mean(1)*100).astype(int)
    w=np.array([not any((x+i,y+j,z+k) in out for i in(-1,0,1) for j in(-1,0,1) for k in(-1,0,1)) for x,y,z in c.tolist()],bool);return dict(ge,tri=t[w],tm=np.asarray(ge['tm'])[w])
_g=None
def group(a):
    """one texture file with its models -> (txd, seconds, {model: fault}, textures not found)"""
    global _g,_flat
    if _flat is None: _flat=json.load(open(B+'flat.json')) if os.path.exists(B+'flat.json') else {}
    x,ms,par,moving=a;t=time.time();done=B+'done/'+x+'.json'
    if os.path.exists(done): return None
    if _g is None: _g=Img(G+'models/gta3.img')
    g=_g;own=txd(g.get(x+'.txd')) if x+'.txd' in g.d else {};bad={};lost=set();box={}
    j=Kit('g_'+x,{'host.bin':W+'vi/host.bin'});rows=[];cut=set();names=set()
    for n,v in own.items():
        try: px=mesh.pixels(v)
        except Exception as e: bad['texture '+n]=repr(e)[:80];continue
        n=clean(n)
        if n in names: continue
        names.add(n);p=j.tmp('png/%s.png'%n);hole=(px[:,:,3]<250).mean()>.002;px=mesh.bleed(px) if hole else px;mesh.png(p,px.shape[1],px.shape[0],px.tobytes())
        if hole: cut.add(n)
        rows.append((n,p,'bc3' if hole else 'bc1'))
    if rows:
        dictionary_file.write(j,dic(x),rows,len(rows),'openrage',('--max-error','255','--mean-error','24'));shutil.copyfile(j.folder+'/out/'+dic(x)+'.stored.rsc',OUT+dic(x)+'.stored.rsc')
    y=par.get(x);seen={x}
    while y and y not in seen:                          # the parents' textures, only their names
        seen.add(y)
        for n,v in (txd(g.get(y+'.txd')) if y+'.txd' in g.d else {}).items():
            n=clean(n)
            if n in names: continue
            names.add(n)
            try:
                if (mesh.pixels(v)[:,:,3]<250).mean()>.002: cut.add(n)
            except Exception: pass
        y=par.get(y)
    m=j.tmp('own.manifest.tsv');open(m,'w',newline='\n').write('name\n'+''.join(n+'\n' for n in sorted(names)))
    I={'host.bin':W+'vi/host.bin',**{'template/'+f[9:-4]:W+'vi/'+f for f in os.listdir(W+'vi') if f.startswith('material-')},
       'dictionary0.stored.rsc':ND+NEUTRAL+'.stored.rsc','dictionary0.manifest.tsv':m,'dictionary1.stored.rsc':ND+NEUTRAL+'.stored.rsc','dictionary1.manifest.tsv':ND+NEUTRAL+'.manifest.tsv'}
    I={k:os.path.abspath(v) for k,v in I.items()};j._inputs.update(I);j._known|={os.path.normcase(v) for v in I.values()}
    j.params=models.params(I);mk=models.Maker(j,{},fill=True)       # fill: no slot stays empty. An empty relief slot reads as 0 in the game, a surface tilted as far as it goes
    for q in ms:
        n='sa_'+q;out=OUT+n+'.stored.rsc'
        try:
            parts=[a for a in clump(g.get(q+'.dff')) if not re.search(r'_dam$|_vlo$',a[0])]
            if q not in moving: parts=[(u,np.eye(4),v) for u,_,v in parts]       # San Andreas puts a plain object's parts at its middle and ignores the place written in the file; only moving ones (section anim) keep it
            parts=[(u,e,wires.strip(v)) for u,e,v in parts]            # wires.py: VI's own wires stand there instead
            if B.endswith('whole/') and q in black(): parts=[(u,e,dark_room(v,black()[q])) for u,e,v in parts]
            flat={clean(t) if t else 'cayo_neutral_white' for t in _flat.get(q,())}
            for _,_,ge in parts:
                for a in ge['mats']:
                    if a['tex']:
                        c=clean(a['tex'])
                        if c not in names: lost.add(a['tex']);c='cayo_neutral_diffuse'
                        a['tex']=c
            p=j.tmp('gltf/%s.gltf'%n);b=mesh.gltf(parts,p,cut,'cayo_neutral_white',flat)
            if b is None: bad[q]='no faces';continue
            lo,hi=b;thin=hi-lo<.02
            if thin.any():                              # VI's box needs a thickness: a triangle of 2 cm at one corner
                c=np.array([lo,lo+[.02,0,0],lo+[.02,.02,.02]],np.float32)
                parts.append(('thick',np.eye(4),dict(pos=c,tri=np.array([[0,1,2]]),tm=np.array([0]),uv=[np.zeros((3,2),np.float32)],col=None,mats=[parts[0][2]['mats'][0]])))
                lo,hi=mesh.gltf(parts,p,cut,'cayo_neutral_white',flat)
            mk.make(p,n,out);hollow(out);flat and unshadow(out);box[q]=(np.asarray(lo,float).tolist(),np.asarray(hi,float).tolist())
        except Exception as e: bad[q]=(repr(e) if not str(e) else str(e))[-160:]
    json.dump(dict(box=box,bad=bad,lost=sorted(lost),dictionary=bool(rows)),open(done+'~','w'));os.replace(done+'~',done)
    shutil.rmtree(j.folder,ignore_errors=True);return x,time.time()-t,bad,sorted(lost)
def safe(a):
    try: return group(a)
    except Exception as e: return a[0],0,{'GROUP':str(e)[-250:]},[]
def step_models(n=5,only=None):
    from multiprocessing import Pool
    d=data();gr=groups(d);os.makedirs(OUT,exist_ok=True);os.makedirs(B+'done',exist_ok=True)
    for x in list(gr):                                  # a parent texture file without models of its own
        y=d['par'].get(x)
        while y: gr.setdefault(y,[]);y=d['par'].get(y)
    moving={v[0] for v in d['D'].values() if v[5]}
    todo=[(x,m,d['par'],moving) for x,m in sorted(gr.items(),key=lambda a:-len(a[1])) if (only is None or x==only) and not os.path.exists(B+'done/'+x+'.json')]
    say(len(gr),'groups,',sum(map(len,gr.values())),'models; to do',len(todo),'groups,',sum(len(a[1]) for a in todo),'models');k=q=0
    with Pool(int(n)) as p:
        for r in p.imap_unordered(safe,todo):
            if r is None: continue
            k+=1;q+=len(gr[r[0]])
            if r[2]: print('  ',r[0],str(r[2])[:300],flush=True)
            if k%40==0 or only: say(k,'groups',q,'models',r[0],'%.1f s'%r[1],'not found',r[3][:4])
    say('done')
def made():
    o={};D=set()
    for f in os.listdir(B+'done'):
        r=json.load(open(B+'done/'+f));o.update(r['box'])
        if r['dictionary']: D.add(f[:-5])
    return o,D
def turn(q):
    x,y,z,w=-q[0],-q[1],-q[2],q[3];n=math.sqrt(x*x+y*y+z*z+w*w) or 1;x,y,z,w=x/n,y/n,z/n,w/n
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
CUBE=np.array([[0,2,1],[1,2,3],[4,5,6],[5,7,6],[0,1,4],[1,5,4],[2,6,3],[3,6,7],[0,4,2],[2,4,6],[1,3,5],[3,7,5]])
SEE=1<<26                                              # the material's mark "one sees through": GTA VI takes still collision for what hides the things behind it, and does not draw them (docs/INTERIORS.md)
def seen_through():
    """SA's surfaces that do not hide what is behind them: the ones surfinfo.dat says so of, and all fences and glass"""
    L=[l.split() for l in open(G+'data/surfinfo.dat',encoding='latin1') if l.strip() and l[0] not in '#;'];return {i for i,w in enumerate(L) if len(w)>8 and(w[7]=='1' or 'FENCE' in w[0] or 'GLASS' in w[0])}
def by_sight(c,T):
    """a collision -> the part that hides what is behind it and the one that does not, whose third word is SEE"""
    c=list(c);n=len(np.asarray(c[6]).reshape(-1,3));k=np.isin(np.asarray(c[7]).reshape(-1)[:n],list(T)) if n else np.zeros(0,bool);o=[]
    for w in(0,1):
        q=c[:];q[2]='SEE' if w else c[2];q[3]=[x for x in c[3] if(x[2] in T)==bool(w)];q[4]=[x for x in c[4] if(x[2] in T)==bool(w)];q[6]=np.asarray(c[6]).reshape(-1,3)[k==bool(w)];q[7]=np.asarray(c[7]).reshape(-1)[:n][k==bool(w)]
        if len(q[6]) or q[3] or q[4]: o.append(q)
    return o
def for_whom(path,word):
    """0x02 bullets and camera, 0x04 people, 0x20 vehicles, 0x3E all"""
    bl=vi_body.unstored(open(path,'rb').read());d=bytearray(bl[0]);n,=struct.unpack_from('<H',d,0x98);at=struct.unpack_from('<Q',d,0x88)[0]&0xFFFFFFF
    for k in range(n): assert struct.unpack_from('<Q',d,at+16*k)[0]==0x3E;struct.pack_into('<Q',d,at+16*k,word)
    bl[0]=bytes(d);open(path,'wb').write(vi_body.stored(bl))      # block by block, as it was: a large file has more than one
MARK={'SEE':1,'WALL':2}      # WALL: seen through, and the camera goes through as well
def cell(a,room=0):
    """one square of collision in world coordinates"""
    name,items=a;V=[];F=[];PR=[];nv=0;FM=[]
    for c,q,at0 in items:
        M=turn(q);at=lambda v: np.asarray(v,float).reshape(-1,3)@M.T+at0
        if len(c[6]): V.append(at(c[5]));F.append(np.asarray(c[6]).reshape(-1,3)[:,::-1]+nv);nv+=len(c[5]);FM.append(np.full(len(F[-1]),MARK.get(c[2],0)))   # SA's faces run clockwise, VI's (as V's) the other way
        for lo,hi,_ in c[4]: V.append(at([[(lo,hi)[b>>k&1][k] for k in range(3)] for b in range(8)]));F.append(CUBE+nv);nv+=8;FM.append(np.full(12,MARK.get(c[2],0)))
        for ce,r,_ in c[3]: V.append(at([ce]));PR.append(dict(kind='sphere',vertices=[nv],radius=float(r),material=MARK.get(c[2],0)));nv+=1
    if not V: return name,0,0,'empty'
    V=np.concatenate(V);F=np.concatenate(F) if F else np.zeros((0,3),int);FM=np.concatenate(FM) if FM else np.zeros(0,int)
    if len(F): ok=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)>1e-6;F,FM=F[ok],FM[ok]
    used=sorted({*FM.tolist(),*(x['material'] for x in PR)});FM=[used.index(x) for x in FM.tolist()]
    for x in PR: x['material']=used.index(x['material'])
    try:
        j=Kit('c_'+name,{'template':W+'vi/bound-template.bin'});s=collision.store(j,'start',collision.template(vi_body.read(W+'vi/bound-template.bin')))
        p=j.tmp('col.json');json.dump(dict(vertices=V.tolist(),triangles=F.tolist(),materials=['v:%d'%x for x in used],triangle_materials=FM,primitives=PR),open(p,'w'))
        m=j.tmp('mat.tsv');open(m,'w',newline='\n').writelines('v:%d\t0x%X\n'%(x,collision.SURFACE|room<<16|(SEE if x or room else 0)|(1<<30 if x==2 else 0)) for x in used)      # a room lies in the street beside its doorway, where it must hide nothing
        j.tool('openrage',['rpf','scan-bound-mesh',s,'0','--mesh',p,'--out',OUT+name+'.stored.rsc','--materials',m,'--primitive-extent','128'])
        shutil.rmtree(j.folder,ignore_errors=True)
        if room: for_whom(OUT+name+'.stored.rsc',0x1E)      # the cars in the street do not hit the furniture
        elif name[:5]=='sa_d_': shutil.copyfile(OUT+name+'.stored.rsc',OUT+'sa_v_'+name[5:]+'.stored.rsc');for_whom(OUT+name+'.stored.rsc',0x1E);for_whom(OUT+'sa_v_'+name[5:]+'.stored.rsc',0x20)      # the street's part where a room is: it goes for people, never for vehicles
    except Exception as e: return name,len(F),len(PR),str(e)[-300:]
    return name,len(F),len(PR),None
HOURS=0x76B0C56C;PLAIN=0x82D6FC83
def hours(h):
    """(20, 6) -> VI's word with one bit for each hour"""
    a,b=h[0]%24,h[1]%24;r=0
    while a!=b: r|=1<<a;a=(a+1)%24
    return r
NIGHT=hours((20,6));DAY=0xFFFFFF
def with_hours(stored,at):
    """a types file whose definitions all become VI's kind with hours. at: {name32: hours}"""
    m=metafile.parse(b''.join(vi_body.unstored(stored)));own=metafile.parse(vi_body.read(W+'vi/types-am_beach.bin')).class_of(HOURS);grown=set()
    for i,b in enumerate(m.blocks):
        if b[0]!=PLAIN: continue
        d=b''
        for o in range(0,len(b[1]),0xB8): x=b[1][o:o+0xB8];d+=x+struct.pack('<II',at[struct.unpack_from('<I',x,0x78)[0]],0)
        b[0],b[1]=HOURS,d;grown.add(i+1)
    for b in m.blocks:
        if b[0]!=lights.POINTERS: continue
        v=list(struct.unpack('<%dQ'%(len(b[1])//8),b[1]))
        for k,x in enumerate(v):
            if x&0xFFFFF in grown: o=x>>20;assert o%0xB8==0;v[k]=(o//0xB8*0xC0)<<20|x&0xFFFFF
        b[1]=struct.pack('<%dQ'%len(v),*v)
    assert grown;m.classes=[own if c.name==PLAIN else c for c in m.classes];return vi_body.stored([metafile.build(m)])
def lamp(x):
    """a light of an SA model (2dfx) as v2vi's light record takes it; None: not shown. Values as VI's own lamps and beacons have them"""
    c,rng,show=x['col'][:3],x['range'],x['show']
    if show in(8,10): return None                       # level crossings and rain only
    if show==7 and not(c[0]>200 and c[1]<60): return None # of a traffic light only the red lamp: nothing switches them yet
    small=rng<=0 or show==7;low=x['p'][2]<1.5;plane=not small and not low
    return dict(posn=tuple(x['p']),colour=c,intensity=120. if small else 150. if low else 900.,falloff=5. if small else 8. if low else max(20.,rng*2.2),falloffExponent=8.,
        flags=(0x180 if not small and not low else 0)|(lights.HAS_PLANE if plane else 0),cullingPlane=(0.,0.,-1.,.15),timeFlags=DAY if x['flags']&0x20 else NIGHT,
        volIntensity=0.,volSizeScale=1.,volOuterIntensity=0.,coronaSize=min(2.,x['size']),volOuterExponent=1.,shadowNearClip=.1,coronaIntensity=.5 if x['size'] else 0.,coronaZBias=.1,
        direction=(0.,0.,-1.),tangent=(1.,0.,0.),coneInnerAngle=10.,coneOuterAngle=80.,extents=(1.,0.,0.),shadowFadeDistance=36 if not small and not low else 0,
        volOuterColour=(255,255,255),flashiness={1:1,2:2,3:3,4:3}.get(show,0),lightFadeDistance=0,specularFadeDistance=0,volumetricFadeDistance=0,lightType=1,groupId=0,lightHash=0)
def lamps(g,ms):
    o={}
    for m in ms:
        b=g.get(m+'.dff')
        if b.find(struct.pack('<I',0x253F2F8))<0: continue
        r=[]
        for n_,M,ge in clump(b):
            if re.search(r'_dam$|_vlo$',n_): continue
            for x in ge['fx']:
                if x['t']==0:
                    y=lamp(dict(x,p=(np.append(np.array(x['p']),1.)@M)[:3].tolist()))
                    if y: r.append(y)
        if r: o[m]=r
    return o
def step_world(n=5):
    from multiprocessing import Pool
    d=data();D,P=d['D'],d['P'];box,dicts=made();g=Img(G+'models/gta3.img');C={};BR=set(json.load(open(B+'breaks.json'))) if os.path.exists(B+'breaks.json') else set()      # breaks.py: things that can be knocked down carry their own collision
    for f in g.d:
        if f.endswith('.col'):
            for c in cols(g.get(f)): C[c[0]]=c
    use=lambda k: D[P[k][0]][0] in box and D[P[k][0]][0] not in INSTEAD and not doors.closed(D[P[k][0]][0],P[k])      # doors.py: open doorways
    near,far=[k for k in d['near'] if use(k)],[k for k in d['far'] if use(k)];say('near',len(near),'far',len(far),'left out',len(d['near'])+len(d['far'])-len(near)-len(far))
    cells=collections.defaultdict(list);ST=seen_through()
    for k in near+far:                                  # a few far copies are the only ones there and have collision too
        p=P[k];c=C.get(D[p[0]][0])
        if c is None or D[p[0]][0] in BR: continue
        for patch,c_,q_,at in(x for w in by_sight(c,ST) for x in doors.parted(w,p,turn)): cells[doors.key(patch) if patch is not None else 'sa_c_%d_%d'%((p[2]+3200)//CTILE,(p[3]+3200)//CTILE)].append((c_,q_,at+OFF))      # doors.py: what lies where a room is
    for c_,q_,at in doors.sills(): cells['sa_c_%d_%d'%((at[0]+3200)//CTILE,(at[1]+3200)//CTILE)].append((c_,q_,at+OFF))
    good=[];tr=0
    with Pool(int(n)) as pool:
        for m,a,b,e in pool.imap_unordered(cell,sorted(cells.items(),key=lambda x:-len(x[1]))):
            tr+=a
            if e: print('  ',m,a,b,e,flush=True)
            else: good+=[m,'sa_v_'+m[5:]] if m[:5]=='sa_d_' else [m]
    say(len(good),'collision files,',tr,'triangles')
    doors.write('D:/VDLC/run/doors.life',key64,set(good));say(sum(m.startswith('sa_d_') for m in good),'patches for',len(doors.D),'doorways')
    # model types
    draw=lambda i: max(LEAST,D[i][2]*SCALE)
    ty={};far_models={D[P[k][0]][0] for k in far}
    for k in near+far: ty.setdefault(D[P[k][0]][0],P[k][0])
    ms=sorted(ty);I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};TY=[];LT='types-am_beach.bin';I[LT]=W+'vi/'+LT
    L=lamps(g,{D[P[k][0]][0] for k in near});classes=lights.classes_of(Kit('lt',I),[LT]);timed=[m for m in ms if D[ty[m]][4]];brk=[m for m in ms if m in BR];rest=[m for m in ms if not D[ty[m]][4] and m not in BR]
    for a,(nm,part) in enumerate([('sa_types_%d.ityp'%(a//2500),rest[a:a+2500]) for a in range(0,len(rest),2500)]+[('sa_types_hours.ityp',timed)]+([(breaks.TYPES,brk)] if brk else [])):
        j=Kit('types_%d'%a,I);df=[]
        for m in part:
            i=ty[m];lo,hi=box[m];n_='sa_'+m;x=D[i][1]
            while x not in dicts and x in d['par']: x=d['par'][x]
            df.append(dict(name=n_,texture_dictionary='0x%016X'%(key64(dic(x) if x in dicts else NEUTRAL)),lodDist=FAR if m in far_models else draw(i),hdTextureDist=60.,flags=maps.TYPE_FLAGS|(0x10000 if D[i][3]&TWO_SIDED else 0),specialAttribute=0,
                bbMin=lo,bbMax=hi,bsCentre=[(u+v)/2 for u,v in zip(lo,hi)],bsRadius=math.dist(lo,hi)/2,physicsDictionary='0x%08X'%joaat(n_),assetType=maps.DRAWABLE))
        b=open(maps._types(j,nm,df),'rb').read()
        if part is timed: b=with_hours(b,{joaat('sa_'+m):hours(D[ty[m]][4]) for m in part})
        if part is brk: b=breaks.types(b,len(brk))
        b,have=lights.carriers(b,{joaat('sa_'+m) for m in part if m in L},classes);b,_=signs.types(b,moving());open(OUT+nm+'.stored.rsc','wb').write(b);TY.append(nm)
    say('types',len(ms),TY,'with hours',len(timed),'with lights',len(L))
    # maps: one for all far copies, near ones by square
    row={k:r for r,k in enumerate(far)};kids=collections.Counter(P[k][9] for k in near if P[k][9] in row);reach=collections.defaultdict(float)
    for k in near:
        if P[k][9] in row: reach[P[k][9]]=max(reach[P[k][9]],draw(P[k][0]))
    def ent(k,dist,level,**more):
        p=P[k];m=D[p[0]][0];lo,hi=box[m];n_='sa_'+m
        return dict(sa=m,archetype_word='0x%016X'%key64(n_),archetype_name32='0x%08X'%joaat(n_),position=(np.array(p[2:5])+OFF).tolist(),rotation=list(p[5:9]),scaleXY=1.,scaleZ=1.,lodDist=dist,lodLevel=level,flags=breaks.PLACE if m in BR or m in MV else 0,tintValue=0,
                    archetype_lodDist=FAR if m in far_models else draw(ty[m]),bbMin=lo,bbMax=hi,**more)
    MP={};MV=moving()                  # things that move stand as VI's do, else they are drawn still
    NL=[]
    def one(name,e0,flags,parent):
        e=[{k:v for k,v in x.items() if k!='sa'} for x in e0]
        j=Kit('m_'+name,I);base=dict(name=name,flags=0,contentFlags=flags,**({'parentMaps':[parent]} if parent else {}))
        inner,outer=maps._build(j,'alone',dict(base,entities=e));c=[(u+v)/2 for u,v in zip(*outer)]
        h=max(max((v-u)/2 for u,v in zip(*outer)),max(math.dist(x['position'][:2],c[:2])+x['lodDist']+math.dist(x['bbMin'],x['bbMax']) for x in e))
        maps._build(j,'out',dict(base,entities=e,entitiesExtents=inner,streamingExtents=[[u-h for u in c],[u+h for u in c]]))
        b=open(j.folder+'/out/%s.stored.rsc'%name,'rb').read()
        own=[[r_,int(x['archetype_name32'],16),x['position'],0,(0.,0.,0.),L[x['sa']]] for r_,x in enumerate(e0) if x['sa'] in L] if name!='sa_far' else []
        if own: b=lights.hang(b,own,1.,classes);NL.append((sum(len(o[5]) for o in own),name))
        open(OUT+name+'.stored.rsc','wb').write(b);shutil.rmtree(j.folder,ignore_errors=True);MP[name]=len(e)
    one('sa_far',[ent(k,FAR,'LOD' if kids[k] else 'ORPHANHD',**(dict(externalChildren=kids[k],numChildren=kids[k],childLodDist=reach[k]) if kids[k] else {})) for k in far],maps.LOD_MAP,'')
    T=collections.defaultdict(list)
    for k in near: T['sa_n_%d_%d'%((P[k][2]+3200)//TILE,(P[k][3]+3200)//TILE)].append(k)
    def tile(a):
        n_,ks=a;one(n_,[ent(k,reach[P[k][9]],'HD',parentMap=0,parentIndex=row[P[k][9]]) if P[k][9] in row else ent(k,draw(P[k][0]),'ORPHANHD') for k in ks],maps.NEAR_MAP,'sa_far')
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(int(n)) as ex: list(ex.map(tile,sorted(T.items())))
    json.dump(dict(cols=sorted(good),types=TY,maps=MP,models=ms,dicts=sorted(dicts),breaks=sorted(BR&set(ms)),par={x:d['par'].get(x) for x in dicts}),open(B+'world.json','w'));say(len(MP),'maps, the largest',max(MP.values()),'lights',sum(a for a,_ in NL),'most in one map',max(NL))
def step_pack():
    w=json.load(open(B+'world.json'))
    if os.path.exists(B+'airport.json'):                # airport.py: an interior alone in the sea
        q=json.load(open(B+'airport.json'));w['maps'].update(q['maps'])
        for k in('models','types','dicts'): w[k]=w[k]+[x for x in q[k] if x not in w[k]]
    if os.path.exists(B+'windsocks.json'):              # windsocks.py
        q=json.load(open(B+'windsocks.json'));w['maps'].update(q['maps']);w['types']=w['types']+[x for x in q['types'] if x not in w['types']]
    if os.path.exists(B+'fountains.json'): w['maps'].update(json.load(open(B+'fountains.json'))['maps'])      # fountains.py
    if os.path.exists(B+'wires.json'):                  # wires.py
        q=json.load(open(B+'wires.json'));w['maps'].update(q['maps'])
        for k in('models','types'): w[k]=w[k]+[x for x in q[k] if x not in w[k]]
    tys=','.join('0x%08X'%h for h in sorted(joaat(t) for t in w['types']))
    assert 'needs' in w or len(w['types'])<=32      # the game takes about 32 types files for a map and leaves out the rest
    BR=set(w.get('breaks',()))
    rows=[('sa_'+m,pack.MODEL if m not in BR else breaks.FRAGMENT) for m in w['models']]+[(dic(x),pack.TEXTURES) for x in w['dicts']]+[(NEUTRAL,pack.TEXTURES)]+[(c,pack.COLLISION) for c in w['cols']]+[(m,pack.MAP) for m in w['maps']]+[(t,pack.TYPES) for t in w['types']]
    if os.path.exists(B+'roads.json'): rows+=[(n,0x0B) for n in json.load(open(B+'roads.json'))]
    rows+=[(l,signs.CLIPS) for l,_ in moving().values()]
    if os.path.exists(B+'pausemap.json'): rows+=[(n,pack.DICTIONARY) for n in json.load(open(B+'pausemap.json'))]      # pausemap.py
    shutil.copyfile(ND+NEUTRAL+'.stored.rsc',OUT+NEUTRAL+'.stored.rsc')
    assert len({key64(n) for n,_ in rows})==len(rows)==len({joaat(n) for n,_ in rows}),'two names with one key'
    rows=[dict(key='0x%016x'%key64(n),name=n,type='0x%02X'%k,types=(','.join('0x%08X'%h for h in sorted(joaat(t) for t in w['needs'][n])) if 'needs' in w else tys) if k==pack.MAP else '',body=n) for n,k in rows];rows.sort(key=lambda r:r['key'])
    j=Kit('pack',{'seed':W+'vi/record-schema.bin',**{r['name']:OUT+r['name']+('.frag.rsc' if r['type']=='0x03' else '.stored.rsc') for r in rows}});x=pack.Archive(j,j.input('seed'));near=[r for r in rows if r['type']=='0x49'];x.add(near)
    for k in pack.SEED_FIRST: x.do('remove','--entry',k)
    x.do('drop-column','--entry',pack.SEED_COLUMN[0],'--column',pack.SEED_COLUMN[1])
    for k in pack.SEED_LAST: x.do('remove','--entry',k)
    x.records(near);say('records of',len(near),'maps');x.add([r for r in rows if r['type']!='0x49']);x.do('defrag');say(len(rows),'entries')
    with open(x.now,'r+b') as f: f.seek(16);f.write(bytes(8))
    top=j.tmp('top/x')[:-2]
    for n,f in {'setup2.xml':'setup2.xml','content.xml':'content.xml','changesets/ccs_%s.meta'%NAME:'changeset.meta'}.items():
        open(j.tmp('top/'+n),'w',encoding='utf-8',newline='\n').write(open(T+'pack/'+f,encoding='utf-8').read().replace('mapport_cayo',NAME))
    os.replace(x.now,j.tmp('top/levels/americas/props/%s_metadata'%NAME))
    def up(x):
        y=w['par'].get(x);seen=set()
        while y and y not in w['dicts'] and y not in seen: seen.add(y);y=w['par'].get(y)
        return dic(y) if y and y in w['dicts'] and y!=x else NEUTRAL
    open(B+'chain','wb').write(chain.body([(dic(x),up(x)) for x in w['dicts']]))
    x=pack.Archive(j,j.input('seed'));x.now=top;x.do('build','--key-from',j.input('seed'));x.do('add','--name','data/%s_txdchain'%NAME,'--with',B+'chain','--class',pack.DATA_FILE);x.do('defrag')
    o='D:/SADLC/out/%s.rpf'%NAME;shutil.move(x.now,o);say('pack',os.path.getsize(o)>>20,'MB');shutil.rmtree(j.folder,ignore_errors=True)
if __name__=='__main__': {'models':step_models,'world':step_world,'pack':step_pack}[sys.argv[1]](*sys.argv[2:])
