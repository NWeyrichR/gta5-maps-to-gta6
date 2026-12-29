"""pedbody.py <sa model>: SA's person in the one-piece body of GTA VI's own old-style man, on the master skeleton -> work/ped/<model>_<n>.rsc
The converter replaces points and triangles; the bones and weights of each point are written here: those of the nearest points of the old body in the same region (head, torso, one arm, one leg)."""
import sys,json,struct,subprocess,zlib,collections
import numpy as np
from ped import *
from pedread import blocks,H
import mesh
sys.path.insert(0,'D:/VDLC/ext/v2vi')
from v2vi import vi_body
EXE='D:/VDLC/converter/target/release/openrage-cli.exe';PK=os.environ.get('GTAVI','C:/GTAVI/')+'packs.rpf';HOST='cs_ricky_diaz_legacypedcs_mr1_000_fullbody_ws00_full'
FILES=((1678487568,3088),(1678614544,1920),(1678680080,1856))
S=json.load(open(W+'skel.json'));BY={b['name']:b for b in S};HASH={b['hash'][0]:b for b in S}
def region(b):
    while b:
        n=b['name'] or ''
        if n in('SKEL_Head','SKEL_Neck0','SKEL_Neck1'): return 'head'
        if n in('SKEL_L_UpperArm','SKEL_R_UpperArm'): return 'arm'+n[5]
        if n in('SKEL_L_Thigh','SKEL_R_Thigh'): return 'leg'+n[5]
        b=S[b['parent']] if b['parent']>=0 else None
    return 'torso'
def sa_region(n): return 'head' if n in('Neck','Head','Jaw','L Brow','R Brow') else 'arm'+n[0] if n[2:] in('UpperArm','ForeArm','Hand','Finger','Finger01') else 'leg'+n[0] if n[2:] in('Thigh','Calf','Foot','Toe0') else 'torso'
HOSTPOINTS=1807
import tempfile,os,shutil
TMP=tempfile.mkdtemp(prefix='pedbody',dir=W).replace(os.sep,'/')+'/'                # several can run at the same time
PICS={q[0]:q[1] for q in json.load(open(W+'all.json'))}
def clean(name):
    shutil.rmtree(TMP)
    for f in [name+'.gltf',name+'.bin']+[name+'_%d.gltf'%k for k in range(3)]:
        if os.path.exists(W+f): os.remove(W+f)
R=('head','torso','armL','armR','legL','legR')
class Body:
    """the first level of detail of a body: its sections and where the streams of the points lie"""
    def __init__(s,B,root,lod=0):
        s.v,s.g=B[0],bytearray(b''.join(B[1:]));v=s.v;u=lambda f,o:struct.unpack_from('<'+f,v,o)[0];p=lambda o:u('Q',o)-0x50000000
        m=p(p(p(root+0x50+8*lod)));s.pal=struct.unpack_from('<%dI'%u('H',m+0x14),v,p(m+0x28));part=p(p(m+8));s.n=u('I',p(part+0x90)+4*78)>>10;s.o=u('Q',part+0x68)-0x60000000;s.h=struct.unpack_from('<23I',s.g,s.o)
    def at(s,k): return s.o+(s.h[k]>>8)*2
    def get(s,k): return np.frombuffer(s.g,'u1',4*s.n,s.at(k)).reshape(s.n,4)
    def put(s,k,a): s.g[s.at(k):s.at(k)+4*s.n]=a.astype('u1').tobytes()
    def pos(s):
        f=s.h[0]&255;assert f==0x42,hex(f);return np.frombuffer(s.g,'<f4',3*s.n,s.at(0)).reshape(s.n,3) if (s.at(1)-s.at(0)) in(12*s.n,) else None
def attr(js,i=0):
    d=json.load(open(js));b=open(js[:-5]+'.bin','rb').read();p=d['meshes'][i]['primitives'][0];o=[]
    for k in('POSITION','TEXCOORD_0'): a=d['accessors'][p['attributes'][k]];v=d['bufferViews'][a['bufferView']];n=3 if k=='POSITION' else 2;o.append(np.frombuffer(b,'<f4',n*a['count'],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,n))
    return o
def build(name):
    r=fit(name,None,PICS.get(name,name));code='0x%08x'%H(HOST);js=W+name+'.gltf'
    if r['tri'].max()>=len(r['pos']): raise SystemExit('bad triangles')
    # as many points as the old body has: then the converter keeps the streams it can't write (bones, weights, the light of the body on itself), and they are written here
    P,T,n=r['pos'],r['tri'],len(r['pos']);N=np.einsum('vij,vj->vi',np.linalg.inv(r['turn']).transpose(0,2,1),np.array(r['nrm'],float)@AX.T);N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9
    X=mesh.tangents(P,T,N[T],r['uv']);t=np.zeros((n,3));np.add.at(t,T.ravel(),X[...,:3].reshape(-1,3));t-=(t*N).sum(1,keepdims=True)*N;l=np.linalg.norm(t,axis=1,keepdims=True);t=np.where(l>1e-6,t/np.maximum(l,1e-9),np.cross(N,[0,0,1.]));g=np.ones(n);g[T.ravel()]=X[...,3].ravel()
    K=np.r_[np.arange(n),np.zeros(HOSTPOINTS-n,int)];D=bytearray();d=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],accessors=[],bufferViews=[],buffers=[{}]);p=dict(attributes={},mode=4);d['meshes']=[dict(primitives=[p])]
    def add(a,kind,ct=5126):
        a=np.ascontiguousarray(a,'<f4' if ct==5126 else '<u4');d['bufferViews'].append(dict(buffer=0,byteOffset=len(D),byteLength=a.nbytes));x=dict(bufferView=len(d['bufferViews'])-1,componentType=ct,count=len(a),type=kind);D.extend(a.tobytes())
        if kind=='VEC3': x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        d['accessors'].append(x);return len(d['accessors'])-1
    for k,a in dict(POSITION=P[K],NORMAL=N[K],TANGENT=np.c_[t,g][K],TEXCOORD_0=r['uv'][K]).items(): p['attributes'][k]=add(a,'VEC%d'%a.shape[1])
    for k,v in(('TEXCOORD_1',(0,1)),('TEXCOORD_2',(0,1)),('COLOR_0',(1,1,1,1)),('COLOR_1',(1,1,1,1)),('COLOR_2',(0,0,0,0))): p['attributes'][k]=add(np.tile(np.array(v,'<f4'),(HOSTPOINTS,1)),'VEC%d'%len(v))
    p['indices']=add(T.ravel(),'SCALAR',5125)
    h=json.load(open(W+'diaz.gltf'));p['extras']=h['meshes'][0]['primitives'][0]['extras'];d['materials']=h['materials'];p['material']=0;d['buffers'][0]['byteLength']=len(D);open(js[:-5]+'.bin','wb').write(D)
    HP,HU=attr(W+'diaz.gltf');done=[];hj=json.load(open(W+'diaz.gltf'));a=hj['accessors'][hj['meshes'][0]['primitives'][0]['indices']];o=hj['bufferViews'][a['bufferView']].get('byteOffset',0)+a.get('byteOffset',0)
    HT=np.frombuffer(open(W+'diaz.bin','rb').read(),{5123:'<u2',5125:'<u4'}[a['componentType']],a['count'],o).reshape(-1,3).astype(int);x=HP[HT].astype(float);u=HU[HT].astype(float);e,g_=u[:,1]-u[:,0],u[:,2]-u[:,0]
    RATIO=np.linalg.norm(np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0]),axis=1).sum()/np.abs(e[:,0]*g_[:,1]-e[:,1]*g_[:,0]).sum()
    dom=r['J'][np.arange(len(r['J'])),r['w'].argmax(1)];reg=np.array([R.index(sa_region(b)) for b in r['bones']])[dom]
    for f,(at,root) in enumerate(FILES):
        B=blocks(at);v=B[0];lods=[k for k in range(4) if struct.unpack_from('<Q',v,root+0x50+8*k)[0]];g=json.loads(json.dumps(d));g['meshes']=[];g['nodes']=[dict(h['nodes'][0]),dict(name=HOST+'.#dr',children=[])];g['nodes'][0]['children']=[1]
        for k in lods:
            m=json.loads(json.dumps(d['meshes'][0]));m['name']='%s.#dr_%s.#dr_lod%d_model0'%(HOST,HOST,k);m['primitives'][0]['extras']['rage']['lod']='lod%d'%k;g['meshes'].append(m);g['nodes'].append(dict(name=m['name'],mesh=len(g['meshes'])-1,extras=dict(rage=dict(lod='lod%d'%k))));g['nodes'][1]['children'].append(len(g['nodes'])-1)
        # the density word of the first texture channel (it only steers how sharp a texture is loaded) as the exact ratio of the old body, so that the converter can carry it over to the new one
        v=bytearray(v);tab=struct.unpack_from('<Q',v,root+0xB0)[0]-0x50000000;row=struct.unpack_from('<Q',v,tab)[0]-0x50000000
        for k in range(len(lods)):
            o=row+16*k;old=struct.unpack_from('<f',v,o)[0];q=RATIO;q*=4.**round(np.log(max(old,1e-9)/q)/np.log(4.));struct.pack_into('<f',v,o,q)
        host=TMP+'host_%d.rsc'%f;open(host,'wb').write(vi_body.stored([bytes(v)]+B[1:]))
        x=W+name+'_%d.gltf'%f;g['buffers'][0]['uri']=name+'.bin';json.dump(g,open(x,'w'));out=x[:-5]+'.rsc'
        t=subprocess.run([EXE,'rpf','scan-import',host,'0',x,out,'--fill-missing','--entry',code],capture_output=True,text=True);done.append(out)
        if t.returncode: raise SystemExit(t.stderr)
    return r,reg,HP,done
def near(P,reg,host,HP,n=4):
    rg=np.array([R.index(region(HASH['%08x'%x])) for x in host.pal]);J=host.get(8);w=host.get(6).astype(float)
    if host.h[9]>>8: J=np.c_[J,host.get(9)];w=np.c_[w,host.get(7)]
    k=J.shape[1];i=np.repeat(np.arange(host.n),k);M=np.zeros((host.n,6));np.add.at(M,(i,rg[J].ravel()),w.ravel());A=np.zeros((host.n,len(host.pal)));np.add.at(A,(i,J.ravel()),w.ravel());A/=A.sum(1,keepdims=True)+1e-9
    d=np.linalg.norm(P[:,None]-HP[None],axis=2)+.25*(reg[:,None]!=M.argmax(1)[None]);q=np.argsort(d,1)[:,:n];c=1/(np.take_along_axis(d,q,1)+.004)**2;return q,c/c.sum(1,keepdims=True),A,k
def finish(name,r,reg,done):
    for f,(at,root) in enumerate(FILES):
        code='0x%08x'%H(HOST);back=TMP+'back.gltf';B=vi_body.unstored(open(done[f],'rb').read());old=blocks(at);src=TMP+'old.gltf'
        for a,b,c in((PK,at,src),(done[f],0,back)):
            t=subprocess.run([EXE,'rpf','scan-export',a,str(b),c,'--entry',code,'--every-lod'],capture_output=True,text=True)
            if t.returncode: raise SystemExit(t.stderr)
        g=None
        for k in range(len(json.load(open(back))['meshes'])):
            host=Body(old,root,k);new=Body(B if g is None else [B[0],bytes(g)],root,k);HP,_=attr(src,k);P,_=attr(back,k);P,HP=P.astype(float),HP.astype(float)
            d=np.linalg.norm(P[:,None]-r['pos'][None],axis=2);m=d.argmin(1);assert new.pal==host.pal and d.min(1).max()<.002,d.min(1).max()
            q,c,A,n=near(P,reg[m],host,HP);F=np.einsum('ik,ikb->ib',c,A[q]);b=np.argsort(-F,1)[:,:n];w=np.take_along_axis(F,b,1);w/=w.sum(1,keepdims=True);w=np.floor(w*255+1e-6).astype(int);w[:,0]+=255-w.sum(1)
            new.put(8,b[:,:4]);new.put(6,w[:,:4])
            if n>4: new.put(9,b[:,4:]);new.put(7,w[:,4:])
            ty,z=('<u2',4) if new.h[17]&255==0x4b else ('u1',16);old17=np.frombuffer(host.g,ty,z*host.n,host.at(17)).reshape(-1,z).astype(float);x=np.einsum('ik,ikb->ib',c,old17[q]).round().astype(ty).tobytes();new.g[new.at(17):new.at(17)+len(x)]=x
            g=new.g;bone=lambda i: HASH['%08x'%new.pal[i]]['name'];top=collections.Counter(bone(i) for i in b[:,0]);print(' file',f,'level',k,'points',new.n,'bones each',n,'heaviest',top.most_common(8))
        cut=np.cumsum([0]+[len(x) for x in B[1:]]);open(done[f],'wb').write(vi_body.stored([B[0]]+[bytes(g[a:b]) for a,b in zip(cut,cut[1:])]))
if __name__=='__main__':
    try:
        for n in sys.argv[1:]: r,reg,HP,done=build(n);mesh.png(W+n+'.png',r['picture'].shape[1],r['picture'].shape[0],np.ascontiguousarray(r['picture']).tobytes());finish(n,r,reg,done);print('BUILT',n)
    finally: clean(n)
