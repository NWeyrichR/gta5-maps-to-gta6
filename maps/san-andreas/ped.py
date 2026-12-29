"""ped.py <sa model>: a person of San Andreas brought to the pose at rest of GTA VI's master skeleton.
Every bone of SA moves to its partner's joint, turned and stretched so that it ends at the next joint; the skin follows with SA's own weights."""
import sys,struct,json
import numpy as np
sys.path[:0]=['D:/SADLC/tools']
from sa import *
from dff import clump
W='D:/SADLC/work/ped/'
AX=np.array([[0,0,1],[0,-1,0],[1,0,0.]])        # the skin lies on its side: its x is up, its y the front, its z the left
ID={0:'Root',1:'Pelvis',2:'Spine',3:'Spine 1',4:'Neck',5:'Head',6:'R Brow',7:'L Brow',8:'Jaw',201:'Belly',301:'L breast',302:'R breast'}
for o,s in((20,'R'),(30,'L')): ID.update({o+1:'Bip01 %s Clavicle'%s,**{o+2+i:s+' '+x for i,x in enumerate(('UpperArm','ForeArm','Hand','Finger','Finger01'))}})
for o,s in((40,'L'),(50,'R')): ID.update({o+1+i:s+' '+x for i,x in enumerate(('Thigh','Calf','Foot','Toe0'))})
# SA bone -> (partner's joint, the next SA bone, the partner's next joint, turn it?)
PAIR={'Root':('SKEL_Pelvis',0,0,0),'Pelvis':('SKEL_Pelvis',0,0,0),'Spine':('SKEL_Spine0','Spine 1','SKEL_Spine3',0),'Belly':'Spine','Spine 1':('SKEL_Spine3','Neck','SKEL_Neck0',0),'Spine1':'Spine 1','R breast':'Spine 1','L breast':'Spine 1',
 'Neck':('SKEL_Neck0','Head','SKEL_Head',0),'Head':('SKEL_Head',0,0,0),'R Brow':'Head','L Brow':'Head','Jaw':'Head','Bip01 R Clavicle':'Spine 1','Bip01 L Clavicle':'Spine 1'}
for s in 'LR':
    PAIR.update({s+' UpperArm':('SKEL_%s_UpperArm'%s,s+' ForeArm','SKEL_%s_Forearm'%s,1),s+' ForeArm':('SKEL_%s_Forearm'%s,s+' Hand','SKEL_%s_Hand'%s,1),s+' Hand':('SKEL_%s_Hand'%s,s+' Finger','SKEL_%s_Finger11'%s,1),s+' Finger':('SKEL_%s_Finger11'%s,s+' Finger01','SKEL_%s_Finger12'%s,1),s+' Finger01':s+' Finger',
     s+' Thigh':('SKEL_%s_Thigh'%s,s+' Calf','SKEL_%s_Calf'%s,1),s+' Calf':('SKEL_%s_Calf'%s,s+' Foot','SKEL_%s_Foot'%s,1),s+' Foot':('SKEL_%s_Foot'%s,0,0,0),s+' Toe0':s+' Foot'})
def chunks(b,o,e):
    while o+12<=e: t,n,_=struct.unpack_from('<3I',b,o);yield t,o+12,o+12+n;o+=12+n
def find(b,o,e,want):
    for t,a,z in chunks(b,o,e):
        if t==want: yield a,z
        if t in(0x10,0xE,0x1A,0xF,3,0x14): yield from find(b,a,z,want)
def skin(b,i=0):
    a,z=list(find(b,0,len(b),0xF))[i];nt,nv=struct.unpack_from('<2I',b,a+12+4);o,_=list(find(b,0,len(b),0x116))[i];nb,nu=b[o],b[o+1];o+=4+nu
    J=np.frombuffer(b,'u1',4*nv,o).reshape(nv,4);w=np.frombuffer(b,'<f4',4*nv,o+4*nv).reshape(nv,4);M=np.frombuffer(b,'<f4',16*nb,o+20*nv).reshape(nb,4,4).copy();M[:,:,3]=[0,0,0,1]
    return J,w,np.array([np.linalg.inv(m.T.astype(float)) for m in M])       # each bone's place at rest in the mesh's space
def bones(b):
    for x,_ in find(b,0,len(b),0x11E):
        k=struct.unpack_from('<3i',b,x)[2]
        if k: return [ID[struct.unpack_from('<3i',b,x+20+12*i)[0]] for i in range(k)]
def between(a,b):
    a,b=a/np.linalg.norm(a),b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
for i in range(303,308): ID[i]='P%d'%i;PAIR['P%d'%i]='Head'                    # extra bones of CJ's parts; no point hangs on them
UPRIGHT=np.array([[0,1,0],[-1,0,0],[0,0,1.]])    # CJ's parts stand: x front, y left, z up
# CJ is put together from parts, each with three builds: strong, fat, normal. Each part has a quarter of one picture: (column, row)
CJ=(('head',1,0),('hands',0,0),('vest',0,0),('jeans',0,1),('sneaker',1,1))
BUILD=2
def cj():
    from dff import geometry
    g=Img(G+'models/player.img');o=dict(pos=[],nrm=[],tri=[],uv=[],tm=[],J=[],w=[]);n=0
    for part,cx,cy in CJ:
        b=g.get(part+'.dff');a,z=list(find(b,0,len(b),0xF))[BUILD];q=geometry(b,a,z);J,w,r=skin(b,BUILD);k=bones(b)
        if n==0: rest,bn=r,k
        assert k==bn and np.abs(r[:,:3,3]-rest[:,:3,3]).max()<.02,part
        o['pos'].append(np.array(q['pos'],float)@UPRIGHT.T);o['nrm'].append(np.array(q['nrm'],float)@UPRIGHT.T);o['tri'].append(np.array(q['tri'])+n);o['tm'].append(np.array(q['tm']))
        o['uv'].append((np.array(q['uv'][0]).clip(.004,.996)+[cx,cy])/2);o['J'].append(J);o['w'].append(w);n+=len(q['pos'])
    o={k:np.concatenate(v) for k,v in o.items()};rest=rest.copy();rest[:,:3,3]=rest[:,:3,3]@UPRIGHT.T
    # from here on as a person that lies on its side, as all the others do
    q=dict(pos=o['pos']@AX,nrm=o['nrm']@AX,tri=o['tri'],tm=o['tm'],uv=[o['uv']],mats=[]);rest[:,:3,3]=rest[:,:3,3]@AX
    return q,o['J'],o['w'],rest,bn
def cj_picture():
    from PIL import Image
    import mesh
    from dff import txd
    g=Img(G+'models/player.img');p=lambda t,n: Image.fromarray(mesh.pixels(txd(g.get(t+'.txd'))[n])).convert('RGBA').resize((256,256),Image.LANCZOS)
    skin_,vest=p('player_torso','torso'),p('vest','vest');skin_.paste(vest,(0,0),vest);o=Image.new('RGBA',(512,512))
    for x,at in((skin_,(0,0)),(p('player_face','face'),(256,0)),(p('jeansdenim','legs'),(0,256)),(p('sneakerbincblk','sneakerbincblk'),(256,256))): o.paste(x,at)
    o.putalpha(255);return np.array(o)
def fit(name,img=None,pics=None):
    """pics: the name of the .txd, if the picture is wanted too"""
    img=img or (None if name=='cj' else Img(G+'models/gta3.img'))
    if name=='cj': q,J,w,rest,bn=cj()
    else: b=img.get(name+'.dff');J,w,rest=skin(b);bn=bones(b);q=clump(b)[0][2]
    i=bn.index('Head')
    if name!='cj' and (AX@rest[i][:3,3])[2]<.3:                              # seven of SA's people (bfori, wmori, swmotr1, ...) were saved standing, as CJ's parts are
        q=dict(q,pos=np.array(q['pos'],float)@UPRIGHT.T@AX,nrm=np.array(q['nrm'],float)@UPRIGHT.T@AX);rest=rest.copy();rest[:,:3,3]=rest[:,:3,3]@UPRIGHT.T@AX
    vi={x['name']:np.array(x['at']) for x in json.load(open(W+'skel.json'))}
    if {'Spine','Spine 1'}<=set(bn):                                         # in hern.dff the two bones of the back have each other's number: the lower one is 'Spine'
        i,k=bn.index('Spine'),bn.index('Spine 1')
        if (AX@rest[i][:3,3])[2]>(AX@rest[k][:3,3])[2]: bn[i],bn[k]=bn[k],bn[i]
    at={n:AX@rest[i][:3,3] for i,n in enumerate(bn)};P=np.array(q['pos'],float)@AX.T
    X=[]
    for n in bn:
        r=PAIR.get(n);n2=n
        while isinstance(r,str): n2=r;r=PAIR.get(r)
        if n2 not in at: n2={'Spine 1':'Spine1'}.get(n2,n2)
        j,k,l,turn=r;a=at[n2];M=np.eye(4)
        k=k if k in at else {'Spine 1':'Spine1'}.get(k,k)
        if k:
            d,e=at[k]-a,vi[l]-vi[j];s=np.linalg.norm(e)/np.linalg.norm(d)
            if turn: u=d/np.linalg.norm(d);M[:3,:3]=between(d,e)@(np.eye(3)+(s-1)*np.outer(u,u))
            else: M[2,2]=e[2]/d[2]
        M[:3,3]=vi[j]-M[:3,:3]@a;X.append(M)
    if name=='cj':                                                           # the neck of the skeleton is longer than CJ's: he keeps his own, and the head hangs a little under its joint
        k,i=bn.index('Head'),bn.index('Neck');down=(vi['SKEL_Head'][2]-vi['SKEL_Neck0'][2])-(at['Head'][2]-at['Neck'][2])
        for m,n in enumerate(bn):
            if n=='Neck': X[m][2,2]=1.;X[m][:3,3]=vi['SKEL_Neck0']-X[m][:3,:3]@at['Neck']
            elif n==('Head') or PAIR.get(n)=='Head': X[m][2,3]-=down
    X=np.array(X);T=np.einsum('vk,vkij->vij',w/w.sum(1,keepdims=True),X[J]);V=np.einsum('vij,vj->vi',T,np.c_[P,np.ones(len(P))])[:,:3]
    o=dict(pos=V,sa=P,J=J,w=w,bones=bn,tri=np.array(q['tri']),tm=np.array(q['tm']),uv=np.array(q['uv'][0]),mats=q['mats'],turn=T[:,:3,:3],nrm=q['nrm'])
    if name=='cj': return dict(o,picture=cj_picture())
    if not pics: return o
    import mesh
    from dff import txd
    return dressed_up(o,{k:mesh.pixels(v) for k,v in txd(img.get(pics+'.txd')).items()})
def dressed_up(r,T):
    """one picture for a person that uses several (a chain, a watch, glasses): the others go beside the biggest. A body has no see-through parts here, so where a chain's picture
    is empty it gets the colour of the body behind it. T: name -> picture"""
    T={k.lower():v for k,v in T.items()};n=[(m['tex'] or '').lower() for m in r['mats']];count={}
    for i,k in enumerate(n): count[k]=count.get(k,0)+int((r['tm']==i).sum())
    main=max((k for k in count if count[k]),key=lambda k: T[k].size);more=[k for k in count if count[k] and k!=main];rgba=lambda a: a if a.shape[2]==4 else np.dstack([a,np.full(a.shape[:2],255,'u1')])
    A=rgba(T[main])
    if not more: return dict(r,picture=np.dstack([A[...,:3],np.full(A.shape[:2],255,'u1')]))
    more=[k for k in more if k!='earing'];which=np.array([n[i] for i in r['tm']]);keep=np.isin(which,[main]+more)   # an earring is two nearly empty squares: left out
    tri,which,tm=r['tri'][keep],which[keep],r['tm'][keep];at,uv,new,H_,W_=[],[],np.zeros_like(tri),A.shape[0],A.shape[1];S=np.zeros((H_,2*W_,4),'u1');S[:,:W_]=A;S[...,3]=255
    q=np.unique(tri[which==main]);q0=r['uv'][q]%1.;body=A[(q0[:,1]*(H_-1)).astype(int),(q0[:,0]*(W_-1)).astype(int),:3].astype(float);BP=r['pos'][q];y=0;n0=0
    for k in [main]+more:
        f=np.where(which==k)[0]
        if not len(f): continue
        v,i=np.unique(tri[f],return_inverse=True);i=i.reshape(-1,3);u=r['uv'][v];u=(u-np.floor(np.median(u,0))).clip(.004,.996);new[f]=i+n0;n0+=len(v);at.append(v)
        if k==main: uv.append(u*[.5,1.]);continue
        a=rgba(T[k]).astype(float);h,w=a.shape[:2];under=np.tile(body.mean(0),(h,w,1));gy,gx=np.mgrid[:h,:w];pt=np.stack([(gx+.5)/w,(gy+.5)/h],-1)
        for t in i:
            x,yv,z=u[t];d=(yv[0]-x[0])*(z[1]-x[1])-(yv[1]-x[1])*(z[0]-x[0])
            if abs(d)<1e-9: continue
            e=pt-x;b=(e[...,0]*(z[1]-x[1])-e[...,1]*(z[0]-x[0]))/d;c=(e[...,1]*(yv[0]-x[0])-e[...,0]*(yv[1]-x[1]))/d;m=(b>-.05)&(c>-.05)&(b+c<1.05)
            if m.any(): X=r['pos'][v[t]];p=X[0]+b[m][:,None]*(X[1]-X[0])+c[m][:,None]*(X[2]-X[0]);under[m]=body[np.linalg.norm(p[:,None]-BP[None],axis=2).argmin(1)]
        o=a[...,3:]/255;a=(a[...,:3]*o+under*(1-o)).clip(0,255).astype('u1');step=max(1,int(np.ceil(w/W_)));a=a[::step,::step];h,w=a.shape[:2];assert y+h<=H_,'no room beside the picture';S[y:y+h,W_:W_+w,:3]=a
        uv.append((u*[w,h]+[W_,y])/[2*W_,H_]);y+=h
    at=np.concatenate(at);o=dict(r,tri=new,tm=tm,uv=np.concatenate(uv),picture=S)
    for k in('pos','sa','J','w','nrm','turn'): o[k]=np.asarray(r[k])[at]
    return o
def draw(sets,to,px=520):
    """people side by side, front and side, as a small shaded picture"""
    from PIL import Image
    from mapsource import top
    row=[]
    for V,T,tint in sets:
        for F in(np.array([[1,0,0],[0,0,1],[0,-1,0.]]),np.array([[0,1,0],[0,0,1],[1,0,0.]])):
            t=(V@F.T)[T].astype(np.float32);step=2.1/px;H_,k=top(t,step,-1.05,-1.1,px);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
            im=np.full((px,px,3),40,np.uint8);w=k>=0;im[w]=(np.array(tint)*(.35+.65*np.abs(n[k[w],2:3]*.7+n[k[w],1:2]*.5))).clip(0,255);row.append(im[::-1])
    Image.fromarray(np.concatenate(row,1)).save(to)
if __name__=='__main__':
    n=sys.argv[1];r=fit(n);print(n,'as in SA',r['sa'].min(0).round(3),r['sa'].max(0).round(3),'now',r['pos'].min(0).round(3),r['pos'].max(0).round(3),'materials',[m['tex'] for m in r['mats']],'uv',len(r['uv']))
    import base64
    d=json.load(open(W+'jason0.gltf'));bb=open(W+'jason0.bin','rb').read();A=d['accessors'];BV=d['bufferViews'];p=d['meshes'][0]['primitives'][0]
    def acc(i): a=A[i];v=BV[a['bufferView']];return np.frombuffer(bb,{5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],a['count']*(3 if a['type']=='VEC3' else 1),v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(a['count'],-1)
    V=acc(p['attributes']['POSITION']).astype(float);V=V if np.ptp(V[:,2])>1 else np.c_[V[:,0],-V[:,2],V[:,1]]
    draw([(r['sa'],r['tri'],(230,200,150)),(r['pos'],r['tri'],(150,200,240)),(V,acc(p['indices']).reshape(-1,3).astype(int),(180,230,180))],W+'draw.png')
