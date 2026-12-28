"""mapsource.py: every triangle of San Andreas' own collision in the place it has in our world, with its kind of ground. For the pause map.
Result work/whole/mapsource.npz: tri (n,3,3) metres in our world, mat (n) San Andreas' surface number, model (n) index in names"""
import sys
from whole import *
NPZ=B+'mapsource.npz'
def gather():
    d=data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');C={}
    for f in g.d:
        if f.endswith('.col'):
            for c in cols(g.get(f)): C[c[0]]=c
    soup=pickle.load(open(B+'colsoup.pickle','rb'));lo=collections.defaultdict(list)
    for s in soup: lo[s[0]].append(s[1])
    tri=[];mat=[];mod=[];names={};off=[]
    for k in d['near']:
        p=P[k];m=D[p[0]][0];c=C.get(m)
        if c is None or not len(c[6]) or p[4]>900: continue
        v=c[5]@turn(p[5:9]).T+np.array(p[2:5])+np.array([1800,5600,0.]);t=v[c[6]]
        if m in lo and len(off)<4000: off.append(np.abs(np.array(lo[m])-t.reshape(-1,3).min(0)).max(1).min())
        tri.append(t.astype(np.float32));mat.append(c[7].astype(np.uint8));mod.append(np.full(len(t),names.setdefault(m,len(names)),np.int32))
    print('distance to the finished collision: median %.3f, 95%% %.3f m'%tuple(np.percentile(off,(50,95))))
    np.savez(NPZ,tri=np.concatenate(tri),mat=np.concatenate(mat),model=np.concatenate(mod),names=np.array(list(names)))
def top(tri,step=4.,x0=-1300.,y0=2500.,n=1550):
    """height and triangle number of the highest up-facing surface in each cell, by points on the triangles"""
    H=np.full(n*n,-1e9,np.float32);W=np.full(n*n,-1,np.int32)
    a=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);A=np.linalg.norm(a,axis=1)/2;up=np.abs(a[:,2])>.5*2*A;ids=np.nonzero(up)[0]
    L=np.maximum(np.linalg.norm(tri[:,1]-tri[:,0],axis=1),np.linalg.norm(tri[:,2]-tri[:,0],axis=1));L=np.maximum(L,np.linalg.norm(tri[:,2]-tri[:,1],axis=1));N=np.ceil(L/(step*.7)).astype(int).clip(1,200)
    for q in np.unique(N[ids]):
        w=ids[N[ids]==q];u,v=np.meshgrid(np.arange(q+1),np.arange(q+1));o=u+v<=q;u=u[o]/q;v=v[o]/q
        for s in range(0,len(w),max(1,3000000//len(u))):
            i=w[s:s+max(1,3000000//len(u))];t=tri[i];p=(t[:,None,0]*(1-u-v)[None,:,None]+t[:,None,1]*u[None,:,None]+t[:,None,2]*v[None,:,None]).reshape(-1,3);k=np.repeat(i,len(u))
            c=((p[:,0]-x0)//step).astype(int);r=((p[:,1]-y0)//step).astype(int);g=(c>=0)&(c<n)&(r>=0)&(r<n);e=r[g]*n+c[g];z=p[g,2];k=k[g]
            od=np.argsort(z,kind='stable');e=e[od];z=z[od];k=k[od];b=z>H[e];e=e[b];H[e]=z[b];W[e]=k[b]
    return H.reshape(n,n),W.reshape(n,n)
def seen():
    """the same for the drawn models: triangle, mean colour of its texture, name of the texture. Result work/whole/mapseen.npz"""
    d=data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');TX={};names={};col=[];M={};o=[[],[],[]];bad=collections.Counter()
    def tx(x):
        if x not in TX:
            TX[x]={}
            if x+'.txd' in g.d:
                for n,v in txd(g.get(x+'.txd')).items():
                    try: q=mesh.pixels(v)[::4,::4].reshape(-1,4).astype(float);w=q[:,3]>=128;TX[x][n]=(*(q[w,:3].mean(0) if w.any() else (0,0,0)),w.mean())
                    except Exception: bad['texture']+=1
        return TX[x]
    for k in d['near']:
        p=P[k];m,x=D[p[0]][:2]
        if p[4]>900: continue
        if m not in M:
            T=[];K=[]
            try:
                for n,F,q in clump(g.get(m+'.dff')):
                    if not len(q['tri']): continue
                    v=(np.c_[q['pos'],np.ones(len(q['pos']))]@F)[:,:3];ks=np.zeros(len(q['mats'])+1,np.int32)
                    for i,a in enumerate(q['mats']):
                        y=x;t=a['tex'];s=set()
                        while y and y not in s and t not in tx(y): s.add(y);y=d['par'].get(y)
                        c=tx(y)[t] if y and t in tx(y) else (128,128,128,1.);z=(t or '',tuple(np.round(c,3)))
                        if z not in names: names[z]=len(names);col.append(c)
                        ks[i]=names[z]
                    T.append(v[q['tri']]);K.append(ks[q['tm']])
            except Exception as e: bad[type(e).__name__]+=1
            M[m]=(np.concatenate(T),np.concatenate(K)) if T else None
        if M[m] is None: continue
        t,c=M[m];t=t@turn(p[5:9]).T+np.array(p[2:5])+np.array([1800,5600,0.]);o[0].append(t.astype(np.float32));o[1].append(c);o[2].append(np.full(len(t),p[0],np.int32))
    print('faults',dict(bad));np.savez(B+'mapseen.npz',tri=np.concatenate(o[0]),tex=np.concatenate(o[1]),model=np.concatenate(o[2]),names=np.array([n for n,_ in names]),colour=np.array(col))
if __name__=='__main__' and sys.argv[1:]==['seen']:
    t=time.time();seen();f=np.load(B+'mapseen.npz');tri,tex,C=f['tri'],f['tex'],f['colour'];print(len(tri),'triangles',len(C),'textures',round(time.time()-t),'s')
    w=C[tex][:,3]>.95;tri=tri[w];tex=tex[w];H,W=top(tri);I=np.where((W>=0)[...,None],C[tex[W]][...,:3],np.array([40,80,130.]));gy,gx=np.gradient(np.where(W>=0,H,0));s=np.clip(1+(-gx+gy)*.12,.6,1.35)[...,None]
    from PIL import Image;Image.fromarray(np.clip(I*s*1.25,0,255).astype(np.uint8)[::-1]).save('E:/Temp/claude/s/570737819820/scratchpad/seen.png');print(round(time.time()-t),'s')
elif __name__=='__main__':
    t=time.time();gather();f=np.load(NPZ);tri,mat,mod,names=f['tri'],f['mat'],f['model'],f['names'];print(len(tri),'triangles',round(time.time()-t),'s')
    print('by ground:',collections.Counter(mat.tolist()).most_common(30))
    H,W=top(tri);print('seen from above',round(time.time()-t),'s')
    K=np.zeros((256,3),np.uint8)+np.array([150,150,150],np.uint8)
    for r,c in(((1,2,3),(60,60,66)),((4,5,7,8),(190,186,176)),(range(9,23),(96,146,70)),((23,80,81,82,83,84,85,86,115,116),(70,120,60)),(range(24,28),(150,118,82)),(range(28,35),(222,200,140)),(range(35,38),(140,122,104)),((38,39),(80,130,170)),(range(42,64),(170,90,70))): K[list(r)]=c
    I=np.where((W>=0)[...,None],K[mat[W]],np.array([40,80,130],np.uint8));gy,gx=np.gradient(np.where(W>=0,H,0));s=np.clip(1+(-gx+gy)*.12,.6,1.35)[...,None]
    from PIL import Image;Image.fromarray(np.clip(I*s,0,255).astype(np.uint8)[::-1]).save('E:/Temp/claude/s/570737819820/scratchpad/top.png');print(round(time.time()-t),'s')
