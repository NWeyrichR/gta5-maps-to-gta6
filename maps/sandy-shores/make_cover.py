"""make_cover.py tile...|all: more plants than GTA V had: GTA VI's grass and weeds sown on the ground itself -> out/cover/<a>_<b>.npz (name, position, 3 x 3 with scale)
Where: triangles of GTA V's collision with a surface of grass, soil, clay or sand, flatter than 40 degrees, nothing above them (no roof, bridge, car park), 1.2 m from any other surface."""
import sys,os,glob,zlib
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/pylib']
import numpy as np
from surfaces import V
O='D:/SANDY/out/cover/'
# surface -> plants per 100 m2, choices
KIND={'GRASS_LONG':(7,'grass_tall_dry_01 grass_tall_thin_dry_01 weed_brush_tall_dry_01 grass_dry_lrg_01'),'GRASS':(6,'grass_dry_lrg_01 grass_small_scrub_dry_01 grass_graze_tall_dry_01 weed_drymix_01'),'GRASS_SHORT':(4,'grass_dry_sml_01 grass_graze_dry_01 grass_drymix_med_01'),
 'SOIL':(2.5,'grass_small_scrub_dry_01 grass_dry_sml_01 weed_deadmix_01 grass_clump_sml_dry_01'),'CLAY_HARD':(1.2,'grass_clump_sml_dry_01 weed_dry_01 grass_small_scrub_dry_01'),'CLAY_SOFT':(1.2,'grass_clump_sml_dry_01 weed_dry_01 grass_small_scrub_dry_01'),'MUD_HARD':(1.2,'grass_clump_sml_dry_01 weed_dry_01'),
 'GRAVEL_LARGE':(1.1,'grass_clump_sml_dry_01 grass_small_scrub_dry_01 weed_deadmix_01'),'SANDSTONE_BRITTLE':(.6,'grass_clump_sml_dry_01 weed_dry_01'),'SAND_DRY_DEEP':(.7,'grass_clump_sml_dry_01 weed_dry_01'),'DIRT_TRACK':(.8,'grass_clump_sml_dry_01 weed_dry_01 grass_small_scrub_dry_01'),'ROCK':(.25,'grass_clump_sml_dry_01'),
 'SAND_COMPACT':(.8,'grass_clump_sml_dry_01 weed_dry_01'),'SAND_LOOSE':(.7,'grass_clump_sml_dry_01 weed_deadmix_01'),'LEAVES':(3,'grass_small_scrub_dry_01 weed_deadmix_01'),'TWIGS':(3,'grass_small_scrub_dry_01 weed_deadmix_01')}
def points(T,n,rng):   # n[i] random points on triangle i
    k=np.repeat(np.arange(len(T)),n); a,b=rng.random((2,len(k),1)); f=(a+b)>1; a=np.where(f,1-a,a); b=np.where(f,1-b,b); t=T[k]; return k,t[:,0]+a*(t[:,1]-t[:,0])+b*(t[:,2]-t[:,0])
_R=None
def roads():
    """GTA V's road network as points every 2 m, GTA VI coordinates (also dirt roads: their surface is DIRT_TRACK like the open desert)"""
    global _R
    if _R is None:
        import area; N={};L=[]
        for l in open('D:/SANDY/out/nodes_all.txt'):
            q=l.split()
            if q[0]=='n': N[q[1],q[2]]=(float(q[3])+2400,float(q[4])+150)
            elif q[0]=='l': L.append(((q[1],q[2]),(q[3],q[4])))
        P=[]
        for a,b in L:
            if a in N and b in N and a<b or (b,a) not in N and a in N and b in N:
                x,y=np.array(N[a]),np.array(N[b]); k=int(np.hypot(*(y-x))/2)+1
                if k<400: P.append(x+(y-x)*np.linspace(0,1,k+1)[:,None])
        _R=np.concatenate(P)
    return _R
def tile(t):
    d=np.load(f'D:/SANDY/out/vb/split/{t}.npy'); a,b=map(int,t.split('_')); rng=np.random.default_rng(zlib.crc32(t.encode())); d=d[(d['cf']&0x80000)==0]
    T=d['v'].astype('f8'); n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); A=np.linalg.norm(n,axis=1)/2; up=np.abs(n[:,2])/np.maximum(A*2,1e-9); q=np.array([V[i] if i<len(V) else '' for i in range(256)],object)[d['mat']]
    x0,y0=a*200-800,b*200+9350; cell=lambda p:(np.clip(((p[:,0]-x0)/.8).astype(int),0,249),np.clip(((p[:,1]-y0)/.8).astype(int),0,249))
    top=np.full((250,250),-1e9); soft=np.array([x in KIND for x in q]); k,p=points(T,np.minimum(np.ceil(A*np.maximum(up,.05)*5),40000).astype(int),rng); i,j=cell(p); np.maximum.at(top,(i,j),p[:,2])
    h=~soft[k]&(p[:,2]>top[i,j]-.4); hard=np.zeros((250,250),bool); hard[i[h],j[h]]=1; g=hard.copy()   # what is not soil, as the highest surface, one cell wider
    g[1:]|=hard[:-1]; g[:-1]|=hard[1:]; g[:,1:]|=hard[:,:-1]; g[:,:-1]|=hard[:,1:]
    r=roads(); r=r[(np.abs(r[:,0]-x0-100)<110)&(np.abs(r[:,1]-y0-100)<110)]; way=np.zeros((250,250),bool)   # 4 m to each side of a road stays free
    if len(r):
        o=np.array([(i,j) for i in range(-5,6) for j in range(-5,6) if i*i+j*j<=25])*.8; c=(r[:,None]+o[None]).reshape(-1,2); c=c[(c[:,0]>=x0)&(c[:,0]<x0+200)&(c[:,1]>=y0)&(c[:,1]<y0+200)]; way[cell(c)]=1
    g|=way; out={}
    for s,(per,names) in KIND.items():
        m=np.flatnonzero((q==s)&(up>.77))
        if not len(m): continue
        w=A[m]*per/100; k,p=points(T[m],np.floor(w).astype(int)+(rng.random(len(m))<w%1),rng)
        if not len(k): continue
        i,j=cell(p); ok=(p[:,2]>top[i,j]-.35)&~g[i,j]&(p[:,2]>.6)&(p[:,0]>=x0)&(p[:,0]<x0+200)&(p[:,1]>=y0)&(p[:,1]<y0+200); k,p=k[ok],p[ok]
        N=n[m][k]; N*=np.sign(N[:,2:]); N/=np.linalg.norm(N,axis=1,keepdims=True); c=rng.random(len(k))*6.283; nm=np.array(names.split())[rng.integers(0,len(names.split()),len(k))]; sc=.75+.6*rng.random(len(k))
        import make_veg
        R=make_veg.rot(c,N)*sc[:,None,None] if len(k) else np.zeros((0,3,3))
        for u in np.unique(nm): out.setdefault('veg_'+str(u),[]).append(np.concatenate([R,p[:,:,None]-[[[0],[0],[.03]]]],2)[nm==u])
    out={k:np.concatenate(v).astype('f4') for k,v in out.items()}; os.makedirs(O,exist_ok=True); np.savez_compressed(O+t+'.npz',**out); return sum(map(len,out.values()))
def load(only=None):
    r=[]
    for f in glob.glob(O+'*.npz'):
        t=tuple(map(int,os.path.basename(f)[:-4].split('_')))
        if only is None or t in only:
            z=np.load(f); r+=[(k,z[k][:,:,3].astype('f8'),z[k][:,:,:3].astype('f8')) for k in z.files]
    return r
if __name__=='__main__':
    for t in sys.argv[1:]: print(t,tile(t),flush=True)
