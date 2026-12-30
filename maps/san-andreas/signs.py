"""signs.py [model ...]: San Andreas' moving things of the map (the leg of the doll at the casino, turning burgers, petrol signs, windmills, oil pumps) move, the way VI's own moving signs do: a model with
bones, and a clip dictionary the type names (+7C of its record; flags 80280), which plays by itself for ever.
The mould is a turning sign of VI (prop_am_sign_pasta_01a_slod: one mesh, four bones in a row, the last one moved by its clip in ss_72_clip). SA's thing is one still body and some parts; the body hangs on
bone 0, the parts on 3, 2, 1 (those get tracks of their own; more than three parts: the rest stand still). The points stand in the model as in SA's rest pose, so a part's bone has to carry rest to now: B(t) = W(t) W(rest)^-1, and stands at B(t) x its own rest.
Results: models in whole/out in place of the still ones, one clip dictionary each (sa_NN_clip), whole/signs.json for whole.py."""
import sys,json,os,shutil,subprocess
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
import numpy as np
B_='D:/SADLC/work/whole/';O_=B_+'out/'
V='D:/SADLC/work/vi/';HOST,CLIP=V+'pasta-host.rsc',V+'pasta-clip.bin';MAKER='D:/VDLC/clipmake/clipmake-1.exe';RATE=30
FLAGS=0x80280;CLIPS=0x43                                                      # flags of the type as VI's; type of a row of clips in an archive
BONES=((3,1522217881,(.000406,.000133,1.583547)),(2,4043286131,(.000116,.000038,0.)),(1,3224168744,(.000058,.000019,0.)))      # (number, hash of the name, place at rest in the model); each is the child of the next
def turn(q):
    x,y,z,w=np.array(q)/np.linalg.norm(q);M=np.eye(4);M[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]];return M
def quat(M):
    m=M[:3,:3];K=np.array([[m[0,0]-m[1,1]-m[2,2],0,0,0],[m[0,1]+m[1,0],m[1,1]-m[0,0]-m[2,2],0,0],[m[0,2]+m[2,0],m[1,2]+m[2,1],m[2,2]-m[0,0]-m[1,1],0],[m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],np.trace(m)]])/3
    w,v=np.linalg.eigh(K);return v[:,w.argmax()]
def pose(K,t,rest):
    """where the part stands at a time: SA goes straight from key to key"""
    i=next((n for n in range(1,len(K)) if K[n][0]>=t),len(K)-1);a,b=K[max(i-1,0)],K[i];s=0. if b[0]<=a[0] else min(max((t-a[0])/(b[0]-a[0]),0),1);p,q=np.array(a[1]),np.array(b[1]);p,q=p/np.linalg.norm(p),q/np.linalg.norm(q);c=p@q
    if c<0: q,c=-q,-c
    if c<.9999: h=np.arccos(min(c,1));p=(np.sin((1-s)*h)*p+np.sin(s*h)*q)/np.sin(h)
    else: p=(1-s)*p+s*q
    M=turn(p);M[:3,3]=rest[:3,3] if a[2] is None else (1-s)*np.array(a[2])+s*np.array(b[2]);return M
def clip(name,label,parts,keys,out,tmp):
    """parts: [(part, rest matrix)]"""
    T=max(K[-1][0] for K in keys);n=int(round(T*RATE))+1;U=BONES[:len(parts)];tr={h:([],[]) for _,h,_ in U}
    def rest(p): M=np.eye(4);M[:3,3]=p;return M
    for f in range(n):
        up=np.eye(4) if len(U)==3 else rest(BONES[len(U)][2])                      # from the outermost moved bone inwards
        for k in range(len(U)-1,-1,-1):
            K,F=keys[k],parts[k][1];Wn=pose(K,K[-1][0] if f==n-1 else f/RATE%max(K[-1][0],1e-6),F)@np.linalg.inv(F)@rest(U[k][2]);L=np.linalg.inv(up)@Wn;up=Wn;q=quat(L);R=tr[U[k][1]]
            if R[0] and np.dot(R[0][-1],q)<0: q=-q
            R[0].append(q.tolist());R[1].append([*L[:3,3].tolist(),0.])
    json.dump(dict(dictionary=label,animation=2,frames=n,clips=['pack:/%s%s.clip'%(name,x) for x in('_a','_b','_c','')],tracks=[dict(bone=h,track=t,values=tr[h][i]) for _,h,_ in U for i,t in enumerate(('boneRotation','boneTranslation'))]),open(tmp+'.json','w'))
    r=subprocess.run([MAKER,CLIP,tmp+'.json',tmp+'.bin'],capture_output=True,text=True);assert r.returncode==0,r.stderr[-900:]
    from v2vi import vi_body
    open(out,'wb').write(vi_body.stored([open(tmp+'.bin','rb').read()]));return T,n
def boned(f,host_gltf,sheet):
    """v2vi's writer leaves the bones out: puts them back into its file f, by place and picture coordinate, out of our own sheet; the skin as the mould has it"""
    def load(p):
        J=json.load(open(p));D=open(os.path.join(os.path.dirname(p),J['buffers'][0]['uri']),'rb').read();return J,D
    def acc(J,D,i):
        a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];n=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)[a['type']];t={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8}[a['componentType']];o=v.get('byteOffset',0)+a.get('byteOffset',0);z=v.get('byteStride') or n*t().nbytes
        return np.stack([np.frombuffer(D,t,n,o+k*z) for k in range(a['count'])])
    key=lambda P,U:[tuple(x) for x in np.round(np.c_[P,U]*2000).astype(int).tolist()]
    J,D=load(sheet);own={}
    for p in J['meshes'][0]['primitives']:
        A=p['attributes']
        for k,b in zip(key(acc(J,D,A['POSITION']),acc(J,D,A['TEXCOORD_0'])),acc(J,D,A['JOINTS_0'])[:,0].tolist()): own[k]=b
    G,D=load(f);D=bytearray(D);H,HD=load(host_gltf)
    def add(a,kind,ct):
        a=np.ascontiguousarray(a);D.extend(bytes(-len(D)%4));G['bufferViews'].append(dict(buffer=0,byteOffset=len(D),byteLength=a.nbytes));D.extend(a.tobytes());G['accessors'].append(dict(bufferView=len(G['bufferViews'])-1,componentType=ct,count=len(a),type=kind));return len(G['accessors'])-1
    for M in G['meshes']:
        for p in M['primitives']:
            if np.abs(acc(G,D,p['attributes']['TEXCOORD_0'])).max()>3.9: G['materials'][p['material']].setdefault('extras',{}).setdefault('rage',{})['floatUvChannels']=[28]      # too far for the mould's 16 bits
            A=p['attributes'];k=key(acc(G,D,A['POSITION']),acc(G,D,A['TEXCOORD_0']));q=np.zeros((len(k),4),np.uint16);q[:,0]=[own[x] for x in k];w=np.zeros((len(k),4),np.float32);w[:,0]=1;A['JOINTS_0']=add(q,'VEC4',5123);A['WEIGHTS_0']=add(w,'VEC4',5126)
    G['nodes'],G['scenes'],G['scene']=H['nodes'],H['scenes'],H.get('scene',0);G['skins']=[dict(s,**({'inverseBindMatrices':add(acc(H,HD,s['inverseBindMatrices']),'MAT4',5126)} if 'inverseBindMatrices' in s else {})) for s in H['skins']]
    G['buffers'][0]['byteLength']=len(D);open(os.path.join(os.path.dirname(f),G['buffers'][0]['uri']),'wb').write(D);json.dump(G,open(f,'w'))
def host(mk,j):
    """the model maker (v2vi) with the sign with an arm in place of its own host"""
    from v2vi import slots
    mk.host=HOST;f=j.tmp('vi/bones.gltf');j.tool('openrage',['rpf','scan-export',HOST,'0',f,'--every-lod'])
    if not hasattr(slots,'write_'):                      # v2vi's host has two shaders of its own before ours, this one has one
        slots.write_=slots.write;slots.write=lambda l,p:slots.write_([(x[0]-1,*x[1:]) for x in l if x[0]>=2],p)
    return f
def built():
    """{model: clip dictionary} of the things made so far"""
    f=B_+'signs.json';return {m:l for m,l in json.load(open(f)).items() if os.path.exists(O_+l+'.stored.rsc')} if os.path.exists(f) else {}
def types(b,L):
    """a types file (stored) with the records (+B0: 1 stands still, 2 plays its clip, 3 has a body that moves) of the moving things L {model: (clip dictionary, flags)} as VI's; and how many"""
    import struct
    from v2vi import vi_body
    from v2vi.names import key64,joaat
    v=[bytearray(x) for x in vi_body.unstored(b)];n=0
    for m,(l,F) in L.items():
        k=struct.pack('<Q',key64('sa_'+m))
        for x in v:
            i=x.find(k)
            if i<0: continue
            i-=8;assert x[i+0x20:i+0x28]==k;f,=struct.unpack_from('<I',x,i+0x30);x[i+0x30:i+0x34]=x[i+0x68:i+0x6C]=struct.pack('<I',F|f&0x10000);x[i+0x7C:i+0x80]=struct.pack('<I',joaat(l));x[i+0xB0:i+0xB4]=struct.pack('<I',2);n+=1
    return (vi_body.stored([bytes(x) for x in v]) if n else b),n
def main(only):
    import whole,ifp,mesh,re,collections
    from v2vi import parts as parts_
    from whole import Img,G,OUT,B,W,ND,NEUTRAL,Kit,models,clean,dic,txd,clump
    d=whole.data();D=d['D'];g=Img(G+'models/gta3.img');c=collections.Counter(p[0] for p in d['P']);L={};n=0
    for i,v in sorted(D.items()):
        if not v[5] or not c[i]: continue
        m,x=v[0],v[1];label='sa_%02d_clip'%n;n+=1;a=ifp.anims(g.get(v[5]+'.ifp')).get(m)
        if not a: print(m,'no movement');continue
        if only and m not in only: L[m]=label;continue
        parts=[(f,F,q) for f,F,q in clump(g.get(m+'.dff')) if not re.search(r'_dam$|_vlo$',f)];mv=[(f,F.T.copy()) for f,F,_ in parts if f in a][:3];lost=[f for f in a if f not in {k for k,_ in mv}]
        bones={f:0 for f,_,_ in parts};bones.update({f:BONES[k][0] for k,(f,_) in enumerate(mv)})
        names=set();cut=set();y=x
        while y:
            if y+'.txd' in g.d:
                for t,px in txd(g.get(y+'.txd')).items():
                    t=clean(t)
                    if t in names: continue
                    names.add(t)
                    try:
                        if (mesh.pixels(px)[:,:,3]<250).mean()>.002: cut.add(t)
                    except Exception: pass
            y=d['par'].get(y)
        for _,_,ge in parts:
            for q in ge['mats']:
                if q['tex']: t=clean(q['tex']);q['tex']=t if t in names else 'cayo_neutral_diffuse'
        j=Kit('s_'+m,{'host.bin':W+'vi/host.bin'});f=j.tmp('own.manifest.tsv');open(f,'w',newline='\n').write('name\n'+''.join(t+'\n' for t in sorted(names)))
        I={'host.bin':W+'vi/host.bin',**{'template/'+t[9:-4]:W+'vi/'+t for t in os.listdir(W+'vi') if t.startswith('material-')},'dictionary0.stored.rsc':ND+NEUTRAL+'.stored.rsc','dictionary0.manifest.tsv':f,'dictionary1.stored.rsc':ND+NEUTRAL+'.stored.rsc','dictionary1.manifest.tsv':ND+NEUTRAL+'.manifest.tsv'}
        I={k:os.path.abspath(t) for k,t in I.items()};j._inputs.update(I);j._known|={os.path.normcase(t) for t in I.values()};j.params=models.params(I);mk=models.Maker(j,{},fill=True);bn=host(mk,j);tool=j.tool
        def tool_(n,args,*r,**k):                       # the mould has no box of collision of its own to write, and the map has its collision apart
            if args[1]!='scan-bound-write': return tool(n,args,*r,**k)
            shutil.copyfile(args[2],args[args.index('--out')+1]);return ''
        j.tool=tool_
        p=j.tmp('gltf/sa_%s.gltf'%m);lo,hi=mesh.gltf(parts,p,cut,'cayo_neutral_white',(),bones);out=OUT+'sa_'+m+'.stored.rsc'
        if os.path.exists(out) and not os.path.exists(out+'.still'): shutil.copyfile(out,out+'.still')
        write=parts_.write;parts_.write=lambda v,h,o,change=None:(write(v,h,o,change),boned(o,bn,p))[0]
        try: mk.make(p,'sa_'+m,out)
        finally: parts_.write=write
        T,k=clip('sa_'+m,label,mv,[a[f_][1] for f_,_ in mv],OUT+label+'.stored.rsc',j.tmp('clip'));L[m]=label;print(m,label,len(mv),'parts',round(T,2),'s',k,'frames',os.path.getsize(out),'bytes','LOST %s'%lost if lost else '',flush=True)
    json.dump(L,open(B+'signs.json','w'))
def place(b,names,flags):
    """a map (stored) with the placements of these models marked so, and how many"""
    import struct
    from v2vi import vi_body
    from v2vi.names import key64
    v=[bytearray(x) for x in vi_body.unstored(b)];n=0
    for m in names:
        k=struct.pack('<Q',key64('sa_'+m))
        for x in v:
            i=x.find(k)
            while i>=0:
                if x[i+0x28:i+0x2C]!=struct.pack('<I',flags): x[i+0x28:i+0x2C]=struct.pack('<I',flags);n+=1
                i=x.find(k,i+8)
    return (vi_body.stored([bytes(x) for x in v]) if n else b),n
if __name__=='__main__': a=sys.argv[1:];sys.argv=['x'];main(a)
