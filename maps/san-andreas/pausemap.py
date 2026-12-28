"""pausemap.py: the pause map of San Andreas in 3D, made of the game's own shapes. One file for each layer of each square of 1024 m.
terrain    ground of the collision, coloured by what is drawn there
routes     the drawn surfaces that lie under San Andreas' car paths (roadtex.py): bridges and flyovers keep their height, with a side wall
buildings  everything of the collision that stands higher than the ground around it
python pausemap.py [picture]      result work/whole/pausemap.json + work/whole/out; picture: only the drawing of it"""
import sys,json,re,time,glob,os
from whole import *
from v2vi import maptile,vi_body
SEA=.17;S=1024;SEEN=B+'mapseen.npz';SRC=B+'mapsource.npz'
CODE={k:bytes.fromhex(v) for k,v in dict(ground='00050000',beach='1e05001e',wild='14050014',green='0a05000a',road='0a23000a',rail='14280014',grey='28050028',white='3c05003c',desert='1e06001e').items()}
LIMIT=dict(terrain=24000,routes=24000,buildings=24000)
ROAD=re.compile(r'road|tar_|hiway|freew|junction|slipway|1line256|crossing_law|snpedtest|tramline|mounttrail|farmroad|dirttrack|skids|craproad')
RAIL=re.compile(r'traintrax|traintrack|railtrack|rail_?track')
NATURE=set(range(9,34))|set(range(35,36))|{37,40}|{75,76,77,79,80,83,85,109,111,113,118,123,128,147,149,150,156}|set(range(70,160))-{97,99}
def raster(tri,step,lowest=False,x0=-1300.,y0=2500.,size=6200.):
    from mapsource import top
    n=int(size/step);t=tri*np.array([1,1,-1.],np.float32) if lowest else tri
    H,W=top(t,step,x0,y0,n);return (np.where(W>=0,-H,1e9) if lowest else H),W
def at(R,p,step,x0=-1300.,y0=2500.):
    n=len(R);c=((p[:,0]-x0)//step).astype(int).clip(0,n-1);r=((p[:,1]-y0)//step).astype(int).clip(0,n-1);return R[r,c]
def shape(t):
    a=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(a,axis=1);return l/2,a/np.maximum(l,1e-9)[:,None]
def streets():
    q=json.load(open(B+'roadtex.json'));f=np.load(SEEN);names=[str(x) for x in f['names']]
    road=np.zeros(len(names),bool);rail=road.copy()
    for n,i,k,ha in q:
        if k>=20 and k/max(ha,.05)>12 or ROAD.search(n) and k>2: road[i]=True
    for i,n in enumerate(names):
        if RAIL.search(n): rail[i]=True;road[i]=False
        elif ROAD.search(n) and not re.search('sign|blend|barrier|light|side',n): road[i]=True
    for w in('golf_fairway1','golf_heavygrass','sw_crops','newcrop3','snpdwargrn1','golf_gravelpath','sw_skids_a','ws_carpark2','ws_carparknew2','ws_carpark1','ws_airpt_concrete','greyground256','heliconcrete'):
        for i,n in enumerate(names):
            if n==w: road[i]=False
    return f,road,rail
def gather():
    f,road,rail=streets();tri,tex,C=f['tri'],f['tex'],f['colour'];solid=C[:,3]>.95
    A,N=shape(tri);flat=np.abs(N[:,2])>.6;print('drawn',len(tri),'road textures',road.sum(),'rail',rail.sum())
    R={}
    for k,w in(('road',road),('rail',rail)):
        i=np.nonzero(w[tex]&flat&(A>.05))[0];t=tri[i].astype(float);d=N[i,2]<0;t[d]=t[d][:,[0,2,1]];R[k]=t
    # colours of the ground: the highest drawn solid surface near the collision's height
    Hc,Wc=raster(tri[flat&solid[tex]&~road[tex]],4.);col=C[tex[np.nonzero(flat&solid[tex]&~road[tex])[0]]][:,:3]
    g=np.load(SRC);t=g['tri'][:,[0,2,1]].astype(float);m=g['mat'];mo=g['model'];A,N=shape(t);S_=np.zeros(len(g['names']));np.add.at(S_,mo,A)
    lo=np.full(len(S_),1e9);hi=-lo;np.minimum.at(lo,mo,t[...,2].min(1));np.maximum.at(hi,mo,t[...,2].max(1))
    tree=np.array([bool(re.search(r'tree|veg_|vegv|fir_|redwood|palm|bush|lamp|pylon|telgrph|fence|sign|bollard|cable',str(x))) for x in g['names']])
    k=(N[:,2]>-.2)&(t[...,2].max(1)>SEA)&(m!=97)&(m!=99)&~tree[mo]&(S_[mo]>80)
    t,m,A,N,mo=t[k],m[k],A[k],N[k],mo[k];low,_=raster(t[N[:,2]>.6].astype(np.float32),8.,True);c=t.mean(1);under=at(low,c,8.)
    nature=np.isin(m,list(NATURE));flat=N[:,2]>.6
    # a model is land when nearly all that looks up in it is the lowest thing there; a building's roof is not
    q=len(S_);u=np.bincount(mo,A*flat,q);l=np.bincount(mo,A*(flat&(c[:,2]<under+5)),q);side=np.bincount(mo,A*((np.abs(N[:,2])<.5)&~nature),q);nat=np.bincount(mo,A*nature,q);al=np.bincount(mo,A,q)
    land=(l>.75*np.maximum(u,1e-9))&(u>400)&((side<.3*u)|(nat>.5*al))
    wide=np.pad(low,3,mode='edge');wide=np.minimum.reduce([wide[a:a+len(low),b:b+len(low)] for a in range(0,7) for b in range(0,7)])        # the lowest within 24 m: a roof with no floor below stands above it
    ground=land[mo]|flat&(c[:,2]<under+2.5)&(c[:,2]<at(wide,c,8.)+3.5);wall=~ground
    w=at(Wc,c,4.);near=np.abs(at(Hc,c,4.)-c[:,2])<4;rgb=np.where((near&(w>=0))[:,None],col[w],np.nan)
    # buildings whose collision is only a plain box: their drawn shape, where the collision leaves the map open
    Hg,_=raster(t[N[:,2]>.5].astype(np.float32),4.);dm=f['model'];AA,NN=shape(tri);u=(NN[:,2]>.5)|(NN[:,2]<-.5);cc=tri.mean(1);hole=at(Hg,cc,4.)<SEA;big=int(dm.max())+1
    al=np.bincount(dm,AA*u*solid[tex],big);op=np.bincount(dm,AA*u*solid[tex]*hole,big);pick=(op>60)&(op>.5*al);i=np.nonzero(pick[dm]&solid[tex]&~road[tex]&(AA>.4)&(cc[:,2]>SEA))[0];x=tri[i].astype(float);print('models without collision mesh',pick.sum(),'triangles',len(i))
    extra=x[NN[i,2]>-.2]
    print('ground',ground.sum(),'buildings',wall.sum(),'colour known',np.isfinite(rgb[ground,0]).mean().round(3))
    return dict(near=(Hc,np.where((Wc>=0)[...,None],col[Wc],np.nan)),road=R['road'],rail=R['rail'],ground=t[ground],gmat=m[ground],grgb=rgb[ground],build=np.concatenate([t[wall&(A>.4)],extra]),low=low)
def ground_code(m,rgb):
    r,g,b=np.nan_to_num(rgb,nan=128.).T;mx=np.maximum(np.maximum(r,g),b);mn=np.minimum(np.minimum(r,g),b);sat=(mx-mn)/np.maximum(mx,1)
    k=np.full(len(m),'grey ground',object);k[:]='grey'
    k[(sat>.12)&(r>=g)]='ground';k[(sat>.2)&(r>=g)&(mx>135)]='beach';k[(g>r*1.0)&(g>b*1.12)]='wild';k[(g>r*1.12)&(g>b*1.25)&(mx>80)]='green'
    k[np.isnan(rgb[:,0])&np.isin(m,range(9,23))]='green';k[np.isin(m,(28,29,30,31,32,33))]='beach'
    return k
def skirts(t,low):
    """walls down from the free edges of streets that stand clear of the ground"""
    p=np.round(t.reshape(-1,3)*4).astype(np.int64);_,i=np.unique(p,axis=0,return_inverse=True);i=i.reshape(-1,3)
    e=np.concatenate([i[:,[0,1]],i[:,[1,2]],i[:,[2,0]]]);q=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]);_,b,n=np.unique(np.sort(e,1),axis=0,return_inverse=True,return_counts=True)
    o=q[(n[b.reshape(-1)]==1)];c=o.mean(1);u=at(low,c,8.);o=o[(c[:,2]>u+4)&(np.linalg.norm(o[:,1]-o[:,0],axis=1)>1)];d=np.array([0,0,2.5])
    a,b=o[:,0],o[:,1];return np.concatenate([np.stack([a,a-d,b-d],1),np.stack([a,b-d,b],1),np.stack([a,b-d,a-d],1),np.stack([a,b,b-d],1)])
def tile_mesh(t,codes,cap):
    """flat-shaded triangles as v2vi's mesh. The largest ones stay when there are too many; near ones come together so that the parts are small"""
    A,N=shape(t);k=(A>.2)&(N[:,2]>-.02);t,codes,A,N=t[k],codes[k],A[k],N[k];N[:,2]=N[:,2].clip(0)
    lost=max(0,len(t)-cap)
    if lost: k=np.sort(np.argsort(-A,kind='stable')[:cap]);t,codes,N=t[k],codes[k],N[k]
    c=t.mean(1);x=((c[:,0]//32).astype(int)&63);y=((c[:,1]//32).astype(int)&63);key=np.zeros(len(t),int)
    for b in range(6): key|=(x>>b&1)<<2*b|(y>>b&1)<<2*b+1
    o=np.lexsort((np.round(N[:,0],1),np.round(N[:,2],1),key));M=maptile.Mesh()
    for i in o: n=tuple(np.round(N[i],1)) if abs(N[i]).max()<.999 else tuple(N[i]);M.add([tuple(p) for p in t[i].tolist()],CODE[codes[i]],[n if n[2]>=0 and any(n) else (0,0,1)]*3)
    return M.clean(),lost
def fit(t,codes,cap):
    """fewer triangles until the parts are within the game's limit"""
    while True:
        M,lost=tile_mesh(t,codes,cap);n=len(maptile.parts_of(M[1]))
        if n<=maptile.MOST_PARTS: return M,lost,n
        cap=int(min(cap,len(M[1]))*min(.97,maptile.MOST_PARTS/n*.99))
G8=8;X0,Y0,NG=-1280,2496,784                              # grid of the smooth ground: metres, corner (whole steps of a tile's grid), points
def blur(a,n=1):
    for _ in range(n):
        p=np.pad(a,((1,1),(1,1))+((0,0),)*(a.ndim-2),mode='edge');a=(4*p[1:-1,1:-1]+2*(p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:])+p[:-2,:-2]+p[:-2,2:]+p[2:,:-2]+p[2:,2:])/16
    return a
def spread(v,ok,turns=400):
    """values for the places without one, from those around them"""
    v=np.where(ok if v.ndim==2 else ok[...,None],v,0.).astype(float);ok=ok.astype(float)
    for _ in range(turns):
        if ok.all(): break
        p=np.pad(v,((1,1),(1,1))+((0,0),)*(v.ndim-2));q=np.pad(ok,1);n=q[:-2,1:-1]+q[2:,1:-1]+q[1:-1,:-2]+q[1:-1,2:];t=p[:-2,1:-1]+p[2:,1:-1]+p[1:-1,:-2]+p[1:-1,2:]
        w=(ok==0)&(n>0);v[w]=t[w]/(n[w] if v.ndim==2 else n[w][:,None]);ok[w]=1
    return v
def pools(w):
    """number of the connected piece of each true cell, by spreading the smallest number"""
    L=np.where(w,np.arange(w.size).reshape(w.shape)+1,0)
    while True:
        o=L.copy()
        for ax in(0,1):
            for f in(1,-1):
                M=np.flip(L,ax) if f<0 else L;W_=np.flip(w,ax) if f<0 else w;M=M if ax==0 else M.T;W_=W_ if ax==0 else W_.T;M=M.copy()
                for r in range(1,len(M)): u=W_[r]&W_[r-1];M[r]=np.where(u,np.minimum(M[r],M[r-1]),M[r])
                M=M if ax==0 else M.T;L=np.flip(M,ax) if f<0 else M
        if (L==o).all(): return L
KIND=['grey','ground','beach','wild','green','sea','desert']
def smooth_ground(g):
    """height, direction and a vote for each colour at every grid point; sea is one of the colours, so the coast is a smooth line as well"""
    pts=lambda t,low=False:raster(t.astype(np.float32),G8,low,X0-G8/2,Y0-G8/2,NG*G8)[0]
    A,N=shape(g['ground']);up=N[:,2]>.35;H=pts(g['ground'][up]);have=H>SEA;A,N=shape(g['road']);Hr=pts(g['road']);Hb=pts(g['build'])
    land=have|(Hr>SEA)&(Hr<np.where(have,H,0)+6)|(Hb>SEA)
    L=pools(~land);n=np.bincount(L.ravel());small=(L>0)&(n[L]*G8*G8<25000);land|=small         # water smaller than 2.5 ha is a hole in the data
    Z=spread(np.where(have,H,0),have);m=np.stack([np.roll(np.roll(Z,a,0),b,1) for a in(-1,0,1) for b in(-1,0,1)]);med=np.median(m,0);Z=np.where(np.abs(Z-med)>3,med,Z);Z=blur(Z)
    R4=raster(g['road'].astype(np.float32),4.,False,X0-6,Y0-6,(2*NG+1)*4.)[0]                          # the ground stays under the streets: the lowest street point around each grid point
    for a in range(3):
        for b in range(3): h=R4[a:a+2*NG:2,b:b+2*NG:2][:NG,:NG];Z=np.where((h>-1e8)&(h<Z+1.5)&(h>Z-4),np.minimum(Z,h-.5),Z);Z=np.where(land,np.maximum(Z,.6),.6)
    Hc,C=g['near'];step=4.;yy,xx=np.mgrid[0:NG,0:NG];q=np.c_[(X0+xx.ravel()*G8),(Y0+yy.ravel()*G8)];c=at(C,q,step).reshape(NG,NG,3);h=at(Hc,q,step).reshape(NG,NG);ok=np.isfinite(c[...,0])&(np.abs(h-Z)<5)&land
    k=ground_code(np.zeros(NG*NG,int),np.where(ok[...,None],c,np.nan).reshape(-1,3)).reshape(NG,NG)
    X=X0+xx*G8;Y=Y0+yy*G8;k[((k=='beach')|(k=='ground'))&((Y>6050)&(X>750)|(Y>7250)&(X>-400))]='desert'
    v=np.stack([(k==x)&ok for x in KIND],-1).astype(float);v=blur(spread(v,ok),3);v=v/np.maximum(v.sum(-1,keepdims=True),1e-9)
    s=blur((~land).astype(float));v=v*(1-s[...,None]);v[...,5]=s*1.0;v[...,5]=np.where(s>.5,2.,0)+s*0 if False else np.where(s>=.5,s*2,s)      # the sea wins where half is sea
    gy,gx=np.gradient(blur(Z),G8);n=np.stack([-gx,-gy,np.ones_like(gx)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
    return Z,v,n,land
def cut(poly,f):
    o=[]
    for (p,a),(q,b) in zip([(p,f(p)) for p in poly],[(p,f(p)) for p in poly[1:]+poly[:1]]):
        if a>=0: o.append(p)
        if a*b<0: t=a/(a-b);o.append(tuple(x+(y-x)*t for x,y in zip(p,q)))
    return o
def ground_mesh(S_,x,y):
    """the ground of a square: large plain pieces where it is flat and of one colour, a grid of 8 m elsewhere, cut along the lines where one colour overtakes another"""
    Z,V_,N_,_=S_;n=S//G8;i0=(x*S-X0)//G8;j0=(y*S-Y0)//G8;ix=lambda a:min(max(a,0),NG-1);M=maptile.Mesh();best=V_.argmax(-1);done=np.zeros((n,n),bool)
    def P(i,j): a,b=ix(j0+j),ix(i0+i);return (float(x*S+i*G8),float(y*S+j*G8),float(Z[a,b]),*N_[a,b].tolist(),*V_[a,b].tolist())
    def put(poly,k): M.add([(p[0],p[1],p[2]) for p in poly],CODE[KIND[k]],[tuple(np.round(np.array(p[3:6]),2).tolist()) for p in poly])
    for size in(32,16,8,4,2):
        for j in range(0,n,size):
            for i in range(0,n,size):
                if done[j:j+size,i:i+size].any(): continue
                a=slice(ix(j0+j),ix(j0+j+size)+1);b=slice(ix(i0+i),ix(i0+i+size)+1);z=Z[a,b];k=best[a,b]
                if z.shape!=(size+1,size+1) or (k!=k[0,0]).any(): continue
                if k[0,0]==5: done[j:j+size,i:i+size]=True;continue
                u=np.linspace(0,1,size+1);f=(z[0,0]*(1-u)[:,None]*(1-u)+z[0,-1]*(1-u)[:,None]*u+z[-1,0]*u[:,None]*(1-u)+z[-1,-1]*u[:,None]*u)
                if np.abs(f-z).max()>.25: continue
                done[j:j+size,i:i+size]=True;put([P(i,j),P(i+size,j),P(i+size,j+size),P(i,j+size)],k[0,0])
    for j,i in zip(*np.nonzero(~done)):
        c=[P(i,j),P(i+1,j),P(i+1,j+1),P(i,j+1)]
        for t in((c[0],c[1],c[2]),(c[0],c[2],c[3])):
            ks=sorted({int(np.argmax(p[6:])) for p in t})
            if len(ks)==1:
                if ks[0]!=5: put(list(t),ks[0])
                continue
            for k in ks:
                if k==5: continue
                q=list(t)
                for l in range(7):
                    if l!=k and q: q=cut(q,lambda p:p[6+k]-p[6+l])
                if len(q)>2: put(q,k)
    return M.clean()
def welded(t):
    """directions shared by the triangles that meet in a point: no edges in the shading of a street"""
    A,N=shape(t);p=np.round(t.reshape(-1,3)*2).astype(np.int64);_,i=np.unique(p,axis=0,return_inverse=True);i=i.reshape(-1);n=np.zeros((i.max()+1,3))
    np.add.at(n,i,np.repeat(N*A[:,None],3,0));n/=np.maximum(np.linalg.norm(n,axis=1),1e-9)[:,None];return n[i].reshape(-1,3,3)
def layers():
    g=gather();up=np.array([0,0,1.5]);r=np.concatenate([g['road']+up,g['rail']+up*1.2]);sk=skirts(g['road']+up,g['low']);G_=smooth_ground(g)
    return dict(ground=G_,routes=(np.concatenate([r,sk]),np.array(['road']*len(g['road'])+['rail']*len(g['rail'])+['ground']*len(sk),object),np.concatenate([welded(r),np.repeat(shape(sk)[1][:,None],3,1)])),buildings=(g['build'],np.full(len(g['build']),'ground',object),None))
MOST=dict(terrain=400,routes=400,buildings=500)      # parts; VI's own tiles have up to 222, the format holds 2047
def smooth_mesh(t,codes,N3,most):
    """triangles with a direction at every corner, near ones together; the smallest go first when there are too many parts"""
    A,N=shape(t);k=(A>.05)&(N[:,2]>-.02);t,codes,A,N=t[k],codes[k],A[k],N[k];N3=N3[k] if N3 is not None else np.repeat(N[:,None],3,1);N3=N3.copy();N3[...,2]=N3[...,2].clip(.0);order=np.argsort(-A,kind='stable');n=len(t)
    while True:
        k=np.sort(order[:n]);c=t[k].mean(1);x=((c[:,0]//32).astype(int)&63);y=((c[:,1]//32).astype(int)&63);key=np.zeros(len(k),int)
        for b in range(6): key|=(x>>b&1)<<2*b|(y>>b&1)<<2*b+1
        o=k[np.lexsort((np.round(N[k,0],1),np.round(N[k,2],1),key))];M=maptile.Mesh();R=np.round(N3,2)
        for i in o: M.add([tuple(p) for p in t[i].tolist()],CODE[codes[i]],[tuple(q) if any(q) else (0,0,1) for q in R[i].tolist()])
        m=M.clean();p=len(maptile.parts_of(m[1]))
        if p<=most and len(m[0])<65000: return m,len(t)-n,p
        n=int(n*min(.97,most/p*.99,64500/len(m[0])))
def one(a):
    x,y,k,t,c,N3=a
    if k=='terrain':
        global GROUND
        if GROUND is None: z=np.load(B+'ground.npz');GROUND=[z[q] for q in'zvnl']
        M,lost=ground_mesh(GROUND,x,y),0;n=len(maptile.parts_of(M[1]))
    else: M,lost,n=smooth_mesh(t,c,N3,MOST[k])
    if not M[1]: return None
    maptile.MOST_PARTS=2000;name='minimap_n%02de%02d'%(y+1,x+1) if x>=0 else 'minimap_n%02dw%02d'%(y+1,-x);name+='_3d01_%s_std'%k
    model={'terrain':'terrain','routes':'roads','buildings':'buildings'}[k];tpl=vi_body.read(W+'vi/map-tile-template.bin');s=maptile.build(tpl,[(model,*M)]);b=maptile.read(b''.join(s),len(s[0]))
    assert len(b['triangles'])==len(M[1]) and b['inside'] and b['colours']==M[2],name
    s=tinted(s)
    open(OUT+name+'.stored.rsc','wb').write(vi_body.stored(s));return name,len(M[1]),len(M[0]),n,lost,sum(map(len,s))
GROUND=None
TINT={'desert':((255,176,118,255),'1e05001e')}        # the second colour of a point multiplies the first (swatch.py): VI's sand, made orange
def tinted(s):
    """gives the points of these kinds their second colour and their real first one"""
    import struct
    a,b=bytes(s[0]),bytearray(s[1]);f=maptile.Frame(a);o=f.vertex_at;at=lambda k:o+(struct.unpack_from('<I',b,o+4*k)[0]>>8)*2
    white,code=at(1),at(12)
    for k,(t,real) in TINT.items():
        for i in range(f.vertices):
            if b[code+4*i:code+4*i+4]==CODE[k]: b[white+4*i:white+4*i+4]=bytes(t);b[code+4*i:code+4*i+4]=bytes.fromhex(real)
    return a,bytes(b)
def picture(L,to,x=1,y=7,px=3):
    """one square and its neighbours, seen from above with the light from the upper left"""
    from PIL import Image,ImageDraw
    K=dict(desert=(222,150,84),ground=(178,168,150),beach=(226,206,150),wild=(116,150,88),green=(136,180,104),road=(235,235,245),rail=(110,90,90),grey=(172,174,186),white=(240,240,240));inv={CODE[k]:v for k,v in K.items()};w=S*2//px*2;I=Image.new('RGB',(w,w),(92,150,190));D=ImageDraw.Draw(I);T=[]
    for u in(0,1):
        for v in(0,1):
            for k in('terrain','routes','buildings'):
                if k=='terrain': M=ground_mesh(L['ground'],x+u,y+v)
                else: t,c,n=L[k];q=(np.floor(t.mean(1)[:,:2]/S).astype(int)==(x+u,y+v)).all(1);M=smooth_mesh(t[q],c[q],None if n is None else n[q],MOST[k])[0]
                print(k,len(M[1]),'triangles',len(maptile.parts_of(M[1])),'parts')
                for f in M[1]:
                    p=[M[0][i] for i in f];n=[(M[3][f[0]][z]/127.5-1) for z in(0,1)];s=1+(-n[0]+n[1])*.5;c=(205,205,222) if k=='buildings' else inv[M[2][f[0]]];T.append((max(q[2] for q in p),[((q[0]-x*S)*2/px,w-(q[1]-y*S)*2/px) for q in p],tuple(int(min(255,max(0,a*min(1.25,max(.55,s))))) for a in c)))
    for _,p,c in sorted(T,key=lambda q:q[0]): D.polygon(p,fill=c)
    I.save(to)
if __name__=='__main__':
    t0=time.time();L=layers();print({k:len(v[0]) for k,v in L.items()},round(time.time()-t0),'s')
    if 'picture' in sys.argv: picture(L,'E:/Temp/claude/s/570737819820/scratchpad/pausemap.png');print(round(time.time()-t0),'s');sys.exit()
    J=[];g=L.pop('ground');np.savez(B+'ground.npz',z=g[0],v=g[1],n=g[2],l=g[3])
    for x in range(-2,5):
        for y in range(2,9): J.append((x,y,'terrain',None,None,None))
    for k,(t,c,n) in L.items():
        q=np.floor(t.mean(1)[:,:2]/S).astype(int)
        for x,y in np.unique(q,axis=0).tolist(): w=(q==(x,y)).all(1);J.append((x,y,k,t[w],c[w],None if n is None else n[w]))
    import multiprocessing as mp
    for f in glob.glob(OUT+'minimap_*'): os.remove(f)
    with mp.Pool(6) as p: r=[x for x in p.imap_unordered(one,sorted(J,key=lambda j:-(len(j[3]) if j[3] is not None else 20000))) if x]
    json.dump(sorted(x[0] for x in r),open(B+'pausemap.json','w'));print(len(r),'files',round(sum(x[5] for x in r)/1e6),'MB, triangles',sum(x[1] for x in r),'left out',sum(x[4] for x in r))
    for k in('terrain','routes','buildings'): print(k,'most parts',max(x[3] for x in r if k in x[0]),'left out',sum(x[4] for x in r if k in x[0]))
    print(round(time.time()-t0),'s')
