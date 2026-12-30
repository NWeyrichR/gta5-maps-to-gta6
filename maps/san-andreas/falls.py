"""falls.py: San Andreas' falling water as VI's own. SA rolls a picture over a few triangles; VI has a material for falls (effect 735D2DE6: layers that run down by themselves, foam, relief). Its model
fh_shl_04_vfx_waterfall (a fall made by people, 6 x 9 m, all water; the others are mostly wet rock) is the mould (work/vi/falls-host.rsc, from vifind + vicut), SA's triangles go in, cut finer, and the model takes the place of whole.py's. The pictures stay VI's, in VI's own dictionary
(DICTIONARY, which whole.py writes into the type). The water runs the way v grows, so v must grow downhill, .11 for a metre, u .095. In the mould: second coordinate 0..1 over the
sheet, alpha of colour 0 fades the edges out, g and b of colour 2 grow from 0 at the top to 1 at the bottom (foam)."""
import sys,json,os,subprocess
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
import numpy as np
MODELS=('sfw_waterfall','vegaswaterfall02');DICTIONARY=0xA1FF1C06D8AD71BB
HOST='D:/SADLC/work/vi/falls-host.rsc';SHEET=HOST[:-14]+'falls.gltf'
EDGE,V_METRE,U_METRE=.6,.11,.095
def finer(P,U,T,most):
    """every edge longer than `most` halved, again and again; the same edge gets the same middle in both its triangles"""
    P,U,T=list(map(tuple,P)),list(map(tuple,U)),[tuple(t) for t in T]
    while True:
        mid={};o=[]
        def m(a,b):
            k=(min(a,b),max(a,b))
            if np.linalg.norm(np.subtract(P[a],P[b]))<=most: return None
            if k not in mid: P.append(tuple(np.add(P[a],P[b])/2));U.append(tuple(np.add(U[a],U[b])/2));mid[k]=len(P)-1
            return mid[k]
        for a,b,c in T:
            x,y,z=m(a,b),m(b,c),m(c,a);n=sum(v is not None for v in(x,y,z))
            if n==0: o.append((a,b,c))
            elif n==3: o+=[(a,x,z),(x,b,y),(z,y,c),(x,y,z)]
            else:
                while x is None or (n==2 and y is None): a,b,c,x,y,z=b,c,a,y,z,x
                o+=[(a,x,c),(x,b,c)] if n==1 else [(x,b,y),(a,x,y),(a,y,c)]
        T=o
        if not mid: return np.array(P),np.array(U),np.array(T)
def mould():
    """the mould with its four words of picture density (metres of surface for one of picture; how fine a picture is loaded) at the plain ratio, so that openRAGE can reckon ours -> path"""
    import struct
    from v2vi import vi_body
    f=HOST[:-4]+'.even.rsc';bl=[bytearray(b) for b in vi_body.unstored(open(HOST,'rb').read())];v=bl[0];J=json.load(open(SHEET));B=open(HOST[:-14]+J['buffers'][0]['uri'],'rb').read()
    def acc(i,n,t):
        a=J['accessors'][i];w=J['bufferViews'][a['bufferView']];o=w.get('byteOffset',0)+a.get('byteOffset',0);z=w.get('byteStride') or n*4;return np.stack([np.frombuffer(B,t,n,o+k*z) for k in range(a['count'])]) if n>1 else np.frombuffer(B,{5123:np.uint16,5125:np.uint32}[a['componentType']],a['count'],o)
    q=lambda o:struct.unpack_from('<Q',v,o)[0]&0xfffffff
    row=q(q(0xB0))
    for g,p in enumerate(p for M in J['meshes'] for p in M['primitives']):
        A=p['attributes'];P=acc(A['POSITION'],3,np.float32).astype(float);T=acc(p['indices'],1,None).reshape(-1,3)
        for c in(0,1):
            U=acc(A['TEXCOORD_%d'%c],2,np.float32).astype(float);w=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1).sum();a,b=U[T[:,1]]-U[T[:,0]],U[T[:,2]]-U[T[:,0]];r=w/np.abs(a[:,0]*b[:,1]-a[:,1]*b[:,0]).sum()
            o=row+16*g+4*c;print('  density',g,c,'was',round(struct.unpack_from('<f',v,o)[0],3),'plain',round(r,3));struct.pack_into('<f',v,o,r)
    open(f,'wb').write(vi_body.stored([bytes(b) for b in bl]));return f
def make(m):
    import whole,mesh
    from whole import Img,G,clump,OUT
    q=clump(Img(G+'models/gta3.img').get(m+'.dff'))[0][2];P,U,T=np.asarray(q['pos'],float)[:,:3],np.asarray(q['uv'][0],float),np.asarray(q['tri'])
    E=np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]);d=P[E[:,1]]-P[E[:,0]];l=np.linalg.norm(d,axis=1);u=np.abs(U[E[:,1]]-U[E[:,0]]);down=np.sum((U[E[:,1],1]-U[E[:,0],1])*d[:,2])<0
    along=np.median((u[:,1]/l)[u[:,1]>u[:,0]]) if (u[:,1]>u[:,0]).any() else V_METRE;across=np.median((u[:,0]/l)[u[:,0]>u[:,1]]) if (u[:,0]>u[:,1]).any() else U_METRE
    U1=np.zeros_like(U);W=U*[U_METRE/across,V_METRE/along*(1 if down else -1)]
    r=list(range(len(P)))                                                                              # the format holds coordinates from -4 to 4: each piece of water about its own middle
    def root(i):
        while r[i]!=i: i=r[i]
        return i
    for t in T: r[root(t[1])]=root(t[0]);r[root(t[2])]=root(t[0])
    R=np.array([root(i) for i in range(len(P))])
    for i in set(R.tolist()):
        w=R==i;U1[w]=(W[w]-W[w].min(0))/np.maximum(np.ptp(W[w],axis=0),1e-6);h=np.ptp(W[w],axis=0);W[w]-=(W[w].max(0)+W[w].min(0))/2;W[w]*=np.minimum(1,3.95/np.maximum(h/2,1e-6));print('   piece of',int(w.sum()),'points, box',np.ptp(P[w],axis=0).round(1),'coordinates over',h.round(1))
    print(m,len(T),'triangles; v runs','down' if down else 'up','| for a metre v',round(along,3),'u',round(across,3))
    n=len(P);P,B,T=finer(P,np.c_[W,U1],T,EDGE);W,U1=B[:,:2],B[:,2:];N=mesh.normals(P,T);N=N if N.shape==P.shape else None
    if N is None:
        f=np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]);N=np.zeros_like(P);[np.add.at(N,T[:,k],f) for k in range(3)];N/=np.maximum(np.linalg.norm(N,axis=1),1e-9)[:,None]
    if N[:,2].mean()<0: T=T[:,::-1];N=-N
    a,b,c=(P[T[:,k]] for k in range(3));p,r,s=(W[T[:,k]] for k in range(3));e1,e2,w1,w2=b-a,c-a,r-p,s-p;D=w1[:,0]*w2[:,1]-w2[:,0]*w1[:,1];D=np.where(np.abs(D)<1e-9,1e-9,D)
    t=(e1*w2[:,1:2]-e2*w1[:,1:2])/D[:,None];X=np.zeros_like(P);[np.add.at(X,T[:,k],t) for k in range(3)];X-=N*(X*N).sum(1)[:,None];X/=np.maximum(np.linalg.norm(X,axis=1),1e-9)[:,None]
    up=lambda v:np.asarray(v,np.float32)                                           # the mould's sheet has z upwards already, its root node turns it
    k=len(P)
    full=dict(POSITION=up(P),NORMAL=up(N),TANGENT=np.c_[up(X),-np.ones(k)],TEXCOORD_0=W,TEXCOORD_1=U1,COLOR_0=np.c_[np.ones((k,2)),np.zeros(k),np.clip(np.minimum(U1[:,0],1-U1[:,0])*7,0,1)*np.clip(U1[:,1]*12+.3,0,1)],COLOR_1=np.tile([0,0,0,1.],(k,1)),COLOR_2=np.c_[np.zeros(k),U1[:,1],U1[:,1],np.zeros(k)])
    dot={q_:v[T[0]].copy() for q_,v in full.items()};dot['POSITION']=dot['POSITION'][:1]+np.array([[0,0,0],[.01,0,0],[0,.01,0]])      # the mould's second geometry (foam in the air): one grain
    J=json.load(open(SHEET));J['accessors'],J['bufferViews']=[],[];D_=bytearray()
    def add(v,ct):
        v=np.ascontiguousarray(v,np.float32 if ct==5126 else np.uint32);v=v.reshape(-1,1) if v.ndim==1 else v;J['bufferViews'].append(dict(buffer=0,byteOffset=len(D_),byteLength=v.nbytes));D_.extend(v.tobytes())
        x=dict(bufferView=len(J['bufferViews'])-1,componentType=ct,count=len(v),type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[v.shape[1]])
        if v.shape[1]==3: x.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        J['accessors'].append(x);return len(J['accessors'])-1
    pr=[p_ for M in J['meshes'] for p_ in M['primitives']];assert len(pr)==2
    for p_,(g_,tt) in zip(pr,((full,T.reshape(-1)),(dot,np.arange(3)))):
        assert set(p_['attributes'])==set(g_),(set(p_['attributes'])^set(g_));p_['attributes']={q_:add(v,5126) for q_,v in g_.items()};p_['indices']=add(tt,5125)
    from kit import Kit
    j=Kit('falls_'+m,{'mould':mould()});f=j.tmp('parts.gltf');J['buffers']=[dict(uri='parts.bin',byteLength=len(D_))];open(f[:-5]+'.bin','wb').write(D_);json.dump(J,open(f,'w'))
    j.tool('openrage',['rpf','scan-import',j.input('mould'),'0',f,j.tmp('points.rsc'),'--fill-missing'])
    out=OUT+'sa_'+m+'.stored.rsc';j.tool('openrage',['rpf','scan-identity',j.tmp('points.rsc'),'0',j.tmp('named.rsc'),'--name','sa_'+m]);b=open(j.tmp('named.rsc'),'rb').read()
    if not os.path.exists(out+'.still'): os.replace(out,out+'.still')
    open(out,'wb').write(b);print('  ',len(T),'triangles,',len(b),'bytes; box',P.min(0).round(2),P.max(0).round(2))
if __name__=='__main__':
    a=sys.argv[1:] or MODELS;sys.argv=['x']
    for m in a: make(m)
