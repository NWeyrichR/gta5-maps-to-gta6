"""mesh.py: a San Andreas model as the glTF that v2vi's model writer takes, and its textures as pictures.
San Andreas keeps no normals for map models: they are computed here, smooth over edges below 40 degrees."""
import json,struct,zlib,os,numpy as np
GLOW='8F245469';OPAQUE,CUTOUT,DECAL='E4DF46D5','4FA432A7','A4F28A79'                 # V shaders that v2vi's table turns into VI's standard and cut-out materials
def normals(P,T,angle=40.):
    """-> corner normals (faces x 3 x 3): the area-weighted mean of the faces at one place that lie within the angle"""
    a,b,c=P[T[:,0]],P[T[:,1]],P[T[:,2]];F=np.cross(b-a,c-a);L=np.linalg.norm(F,axis=1);U=F/np.maximum(L,1e-12)[:,None]
    _,w=np.unique(np.round(P*1000).astype(np.int64),axis=0,return_inverse=True);w=w.reshape(-1)[T]
    at={}
    for f in range(len(T)):
        for k in range(3): at.setdefault(int(w[f,k]),[]).append(f)
    out=np.repeat(U[:,None],3,1);lim=np.cos(np.radians(angle))
    for f in range(len(T)):
        for k in range(3):
            q=np.array(sorted(set(at[int(w[f,k])])))
            if len(q)>1:
                q=q[U[q]@U[f]>=lim];n=F[q].sum(0) if len(q) else U[f];l=np.linalg.norm(n)
                if l>1e-9: out[f,k]=n/l
    return out
def tangents(P,T,N,UV):
    a,b,c=(P[T[:,k]] for k in range(3));u,v,w=(UV[T[:,k]] for k in range(3))
    d1,d2=v-u,w-u;det=d1[:,0]*d2[:,1]-d2[:,0]*d1[:,1];s=np.where(np.abs(det)<1e-12,1,det)
    t=((b-a)*d2[:,1:2]-(c-a)*d1[:,1:2])/s[:,None];bi=((c-a)*d1[:,0:1]-(b-a)*d2[:,0:1])/s[:,None]
    t=np.repeat(t[:,None],3,1);t=t-(t*N).sum(2,keepdims=True)*N;l=np.linalg.norm(t,axis=2,keepdims=True)
    alt=np.cross(N,np.where(np.abs(N[...,2:3])<.9,[0,0,1.],[1.,0,0]));alt/=np.maximum(np.linalg.norm(alt,axis=2,keepdims=True),1e-9)
    t=np.where(l<1e-6,alt,t/np.maximum(l,1e-9));h=np.where((np.cross(N,t)*bi[:,None]).sum(2)<0,-1.,1.)
    return np.concatenate([t,h[...,None]],2)
def png(p,w,h,rgba):
    part=lambda k,b: struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
    r=np.frombuffer(rgba,np.uint8).reshape(h,w*4);raw=np.concatenate([np.zeros((h,1),np.uint8),r],1).tobytes()
    open(p,'wb').write(b'\x89PNG\r\n\x1a\n'+part(b'IHDR',struct.pack('>2I5B',w,h,8,6,0,0,0))+part(b'IDAT',zlib.compress(raw,6))+part(b'IEND',b''))
def pixels(t):
    """RGBA array of the first level of a texture of dff.txd()"""
    W,H,f,al,L,_=t
    if f=='RGBA': return np.frombuffer(L[0],np.uint8,W*H*4).reshape(H,W,4).copy()
    n=8 if f=='DXT1' else 16;bw,bh=max(1,(W+3)//4),max(1,(H+3)//4);b=np.frombuffer(L[0],np.uint8,bw*bh*n).reshape(-1,n);c=b[:,n-8:]
    c0,c1=(c[:,k].astype(np.uint32)|c[:,k+1].astype(np.uint32)<<8 for k in(0,2))
    rgb=lambda v: np.stack([(v>>11)*255//31,(v>>5&63)*255//63,(v&31)*255//31],1).astype(np.int32)
    a,d=rgb(c0),rgb(c1);four=(c0>c1)|(f!='DXT1');q=np.zeros((len(b),4,4),np.int32);q[:,:,3]=255;q[:,0,:3]=a;q[:,1,:3]=d
    q[:,2,:3]=np.where(four[:,None],(2*a+d)//3,(a+d)//2);q[:,3,:3]=np.where(four[:,None],(a+2*d)//3,0);q[:,3,3]=np.where(four,255,0)
    ix=c[:,4:8].copy().view(np.uint32).reshape(-1,1)>>np.arange(0,32,2,dtype=np.uint32)&3
    o=q[np.arange(len(b))[:,None],ix].astype(np.uint8)
    if f=='DXT3':
        x=b[:,:8];o[:,0::2,3]=(x&15)*17;o[:,1::2,3]=(x>>4)*17
    elif f=='DXT5':
        a0,a1=b[:,0].astype(int),b[:,1].astype(int);z=np.zeros((len(b),8),int);z[:,0]=a0;z[:,1]=a1
        for k in range(1,7): z[:,k+1]=np.where(a0>a1,((7-k)*a0+k*a1)//7,((5-k)*a0+k*a1)//5 if k<5 else (0 if k==5 else 255))
        bits=sum(b[:,2+k].astype(np.uint64)<<np.uint64(8*k) for k in range(6));i=(bits[:,None]>>np.arange(0,48,3,dtype=np.uint64)&np.uint64(7)).astype(int)
        o[:,:,3]=z[np.arange(len(b))[:,None],i]
    if f=='DXT1' and not al: o[:,:,3]=255
    return o.reshape(bh,bw,4,4,4).transpose(0,2,1,3,4).reshape(bh*4,bw*4,4)[:H,:W].copy()
def bleed(px):
    """RGBA picture with holes: what stands behind the holes gets the colour of the nearest drawn part. The smaller copies of a picture mix both,
    so San Andreas' beige or black behind the leaves made far trees pale or dark. The holes stay as they are"""
    w=(px[:,:,3:4]>=128).astype(np.float64)
    if not w.any(): return px
    L=[(px[:,:,:3]*w,w)]
    while max(L[-1][1].shape[:2])>1:
        q=[]
        for x in L[-1]:
            if x.shape[0]>1: x=x[:x.shape[0]//2*2];x=x[0::2]+x[1::2]
            if x.shape[1]>1: x=x[:,:x.shape[1]//2*2];x=x[:,0::2]+x[:,1::2]
            q.append(x)
        L.append(tuple(q))
    c=L[-1][0]/np.maximum(L[-1][1],1e-9)
    for a,b in L[-2::-1]:                               # from the smallest copy up: own colour where there is one, else that of the copy below
        i=np.minimum(np.arange(b.shape[0])*c.shape[0]//b.shape[0],c.shape[0]-1);k=np.minimum(np.arange(b.shape[1])*c.shape[1]//b.shape[1],c.shape[1]-1)
        c=np.where(b>0,a/np.maximum(b,1e-9),c[i][:,k])
    o=px.copy();h=px[:,:,3]<128;o[h,:3]=np.clip(np.round(c[h]),0,255).astype(np.uint8);return o
def gltf(parts,out,cut,none,flat=(),bones=None,glow={}):
    """parts: dff.clump(); cut: textures drawn with holes; none: texture for a material without one; flat: textures whose see-through faces are decals (flat.py); bones: {part: number of the bone it hangs on} (signs.py); glow: {texture: strength, or (strength, channel 0..3 of the clip that slides it); strength (V shader, bucket): that material, does not shine} of those that shine by themselves (neons.py) -> box (min, max)"""
    G=dict(asset={'version':'2.0'},scene=0,scenes=[{'nodes':[0]}],nodes=[{'mesh':0}],materials=[],accessors=[],bufferViews=[]);D=bytearray();pr=[];lo,hi=[],[];M={}
    def add(a,kind,ct=5126):
        a=np.ascontiguousarray(a,{5126:np.float32,5123:np.uint16}.get(ct,np.uint32));D.extend(bytes(-len(D)%4));o=len(D);D.extend(a.tobytes())
        G['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes));x=dict(bufferView=len(G['bufferViews'])-1,componentType=ct,count=len(a),type=kind)
        if kind=='VEC3': x.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        G['accessors'].append(x);return len(G['accessors'])-1
    for name,F,g in parts:
        P=(np.c_[g['pos'],np.ones(len(g['pos']))]@F)[:,:3];T,tm=g['tri'],g['tm']
        ok=np.linalg.norm(np.cross(P[T[:,1]]-P[T[:,0]],P[T[:,2]]-P[T[:,0]]),axis=1)>1e-7;T,tm=T[ok],tm[ok]
        if not len(T): continue
        UV=g['uv'][0] if g['uv'] else np.zeros((len(P),2),np.float32);N=normals(P,T);X=tangents(P,T,N,UV)
        A=g['col'][:,3]/255. if g['col'] is not None else np.ones(len(P))
        low=A[T].min(1)<.98
        for m,de in [(m,de) for m in np.unique(tm) for de in(0,1)]:
            t=g['mats'][m]['tex'] or none;q=(tm==m)&((low|(t in cut)) if de else ~(low|(t in cut))) if t in flat else (tm==m)&(de==0)
            if not q.any(): continue
            i=T[q].reshape(-1)
            V=np.concatenate([P[i],N[q].reshape(-1,3),X[q].reshape(-1,4),UV[i],A[i,None]],1).astype(np.float32);U,inv=np.unique(V,axis=0,return_inverse=True)
            k=(t,2 if de else 3 if t in cut else 0)
            if k not in M:
                M[k]=len(M);G['materials'].append(dict(pbrMetallicRoughness=dict(baseColorFactor=[1.,1.,1.,1.],metallicFactor=0.,roughnessFactor=1.),doubleSided=False,name='shader_'+{0:OPAQUE,2:DECAL,3:CUTOUT}[k[1]],extras=dict(rage=dict(shader='shader_'+{0:OPAQUE,2:DECAL,3:CUTOUT}[k[1]],drawBucket=k[1],textures=[dict(parameter='DiffuseTex',texture=t)]))))
                if t in glow and isinstance(glow[t],tuple) and isinstance(glow[t][0],tuple): x=G['materials'][-1];w_,b_=glow[t][0];x['name']='shader_'+w_;x['extras']['rage'].update(shader='shader_'+w_,drawBucket=b_,parameters={'0x98C98378':[[float(glow[t][1]),0,0,0]]})       # see-through and sliding: falling water
                elif t in glow: x=G['materials'][-1];x['name']='shader_'+GLOW;x['extras']['rage'].update(shader='shader_'+GLOW,parameters={'0x5EEBED48':[[glow[t],0,0,0]]} if not isinstance(glow[t],tuple) else {'0x5EEBED48':[[glow[t][0],0,0,0]],'0x98C98378':[[float(glow[t][1]),0,0,0]]})
            at=dict(POSITION=add(U[:,:3],'VEC3'),NORMAL=add(U[:,3:6],'VEC3'),TANGENT=add(U[:,6:10],'VEC4'),TEXCOORD_0=add(U[:,10:12],'VEC2'))
            if (U[:,12]<1).any(): at['COLOR_0']=add(np.c_[np.ones((len(U),3)),U[:,12]],'VEC4')
            if bones is not None: q_=np.zeros((len(U),4));q_[:,0]=bones.get(name,0);w_=np.zeros((len(U),4));w_[:,0]=1;at.update(JOINTS_0=add(q_,'VEC4',5123),WEIGHTS_0=add(w_,'VEC4'))
            pr.append(dict(attributes=at,indices=add(inv.reshape(-1),'SCALAR',5125),material=M[k],mode=4));lo.append(U[:,:3].min(0));hi.append(U[:,:3].max(0))
    if not pr: return None
    G['meshes']=[dict(name='a_lod0',primitives=pr)];G['buffers']=[dict(uri=os.path.basename(out)[:-5]+'.bin',byteLength=len(D))]
    open(out[:-5]+'.bin','wb').write(D);json.dump(G,open(out,'w'));return np.min(lo,0),np.max(hi,0)
