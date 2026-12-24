"""make_veg.py: GTA V's plants and rocks as GTA VI's own, the way GTA VI stores them: prop instance lists (rage__fwPropInstanceListDef BA049770) inside the map files.
    near map: a list per plant and 200 m tile (the 3D plant); far map: the same lists in the same order with the plant's "imposter" (its picture from afar), linked by +0x5C.
Fields of a list (0x170), checked on 127 stock lists: +8 own number, +0x20 model key, +0x38 middle of the positions, +0x44 joaat, +0x48 0 (imposter 0x4000), +0x5C place of the
imposter list in the parent map, counted after that file's entities (-1 none), +0x60 distance of the list = +0x168 + half the diagonal of the box, +0x68 children, +0x7C 0 (0, 0, 0): with a parent, (0, 0, 1, ff) imposter,
(0, 0, 5, ff) alone, +0x90 instances, +0xA0 box, w = smallest and largest x of a position, +0xC0 1024 bits: cells of the box with a plant (+0x140 cell size, +0x144 columns, rows, bits per row),
+0x148 one bit per instance (all set), +0x160 smallest and largest scale, +0x168 distance of one plant, +0x16C 1 for the 3D plant.
Instance (64): 3 x 4 matrix with the scale in it, 1 / scale, colour of the ground, 1 / scale, 0, two bytes of shade.
lists(only=None) -> (near, far): lists of dict(name, d, M (n, 3, 4), up=index in far or -1). only: set of tiles"""
import sys,struct,re,zlib,collections,os,math
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib']
import numpy as np,area
from make_test_zmap import joaat
from mm3 import mm3_64
R='D:/SANDY/'; T=lambda s:s.split()
# GTA V model (regular expression) -> GTA VI models to choose from; 'h' height counts, 'w' width counts; 'u' stands upright (trees)
MAP=[(r'prop_bush_med_0[12]$','w','bush_brush_dead_med_01 bush_scrub_med_01 bush_rosemary_med_01'),(r'prop_bush_med_03','w','bush_scrub_med_01 bush_brush_green_med_01 bush_low_dry_med_01'),(r'prop_bush_med_05','w','bush_low_dry_med_01 bush_dry_thin_02'),
 (r'prop_bush_med_06','w','bush_brush_green_med_01 bush_dry_thin_01 bush_rosemary_med_02'),(r'prop_bush_med_07','w','bush_dry_thin_01 bush_brush_dead_med_01 bush_scrub_med_01'),
 (r'prop_bush_lrg_01$','w','bush_rosemary_lrg_01 bush_waxweed_lrg_01'),(r'prop_bush_lrg_01[bcde]','w','bush_rosemary_lrg_01 bush_sea_lavander_lrg_01 bush_bram_med_01'),(r'prop_bush_lrg_02b?$','h','bush_cypress_lrg_01 tree_myrtle_oak_sml_01 tree_cal_juniper_lrg_02'),
 (r'prop_bush_lrg_03','w','bush_waxweed_lrg_01 bush_leafy_lrg_01'),(r'prop_bush_lrg_04','hu','tree_eng_oak_med_01 tree_live_oak_med_01'),(r'prop_bush_dead','w','bush_bram_dead_med_01'),(r'prop_bush_grape|prop_bush_neat','w','bush_neat_med_03'),
 (r'prop_skunk_bush','w','bush_brush_green_med_01 bush_low_med_01'),(r'prop_creosote','w','bush_dry_thin_01 bush_scrub_med_01'),
 (r'prop_tree_cedar_s_0[14]','hu','tree_pine_slash_sml_01 tree_pine_slash_sml_02'),(r'prop_tree_cedar_s_0[256]','hu','tree_pine_slash_sml_01 bush_cypress_lrg_01'),(r'prop_w_r_cedar_01','hu','tree_pine_slash_lrg_02 tree_pine_slash_lrg_if_01 tree_pine_norfolk_lrg_02'),
 (r'prop_w_r_cedar_dead','hu','tree_eucalyptus_dead_if_lrg_01'),(r'prop_tree_cedar_0|test_tree_cedar_trunk|test_tree_forest','hu','tree_pine_slash_lrg_01 tree_pine_slash_lrg_02 tree_pine_australian_lrg_01'),(r'prop_tree_pine_0','hu','tree_pine_slash_lrg_01 tree_pine_australian_lrg_01'),
 (r'prop_tree_birch_04','hu','tree_maple_med_03 tree_maple_med_05'),(r'prop_tree_birch','hu','tree_maple_sap_02 tree_boxelder_maple_sap_01'),(r'prop_rus_olive','hu','tree_slv_buttonwood_med_01 tree_live_oak_sml_ur_01'),(r'prop_tree_mquite','hu','tree_myrtle_oak_sml_01 tree_pigeonplum_med_01'),
 (r'prop_tree_eng_oak','hu','tree_eng_oak_med_01'),(r'prop_tree_eucalip','hu','tree_eucalyptus_lrg_01'),(r'prop_tree_olive','hu','tree_live_oak_sml_ur_01'),(r'prop_tree_oak|prop_tree_maple|prop_tree_jacada|prop_tree_lficus','hu','tree_live_oak_med_ur_01'),(r'prop_tree_cypress','hu','tree_cypress_med_01'),
 (r'prop_joshua','hu','tree_yucca_lrg_01'),(r'prop_cactus_01|prop_cactus_03','hu','bush_cactus_cereus_med_01 bush_cactus_cereus_med_02'),(r'prop_cactus_02','w','bush_aloe_med_01'),(r'prop_agave','w','bush_agave_med_01 bush_agave_lrg_01'),(r'prop_aloevera','w','bush_aloe_med_01'),
 (r'prop_palm_fan_0[234]|prop_fan_palm','hu','tree_palm_fan_med_01 tree_palm_fan_med_02 tree_palm_fan_sml_01'),(r'prop_palm_huge','hu','tree_palm_fan_lrg_01'),(r'prop_palm_sm','hu','tree_palm_sabal_med_01'),
 (r'prop_grass_dry_02','w','grass_pampas_dry_med_01 weed_brush_tall_dry_01'),(r'prop_grass_dry_03','w','grass_dry_lrg_01 grass_tall_dry_01'),(r'prop_veg_grass','w','grass_wildgrass_med_01 grass_tall_thin_dry_01'),
 (r'prop_weeddry_nxg0[1235]b?$','line','grass_tall_dry_01 grass_tall_thin_dry_01 weed_brush_tall_dry_01'),(r'prop_weeddry_nxg04','w','grass_dry_lrg_01 weed_deadmix_01'),(r'prop_weeddead','line','weed_deadmix_01 grass_graze_tall_dry_01'),
 (r'prop_weeds_nxg0[1234]b?$','line','weed_greenmix_01 grass_weed_01'),(r'prop_weeds','w','weed_greenmix_01 grass_weed_sml_01'),(r'prop_weed_0','w','weed_greenmix_01'),
 (r'prop_plant_base','w','grass_small_scrub_dry_01 bush_low_dry_sml_01'),(r'prop_plant_group_06','group','bush_low_dry_med_01 grass_tall_dry_01 bush_scrub_med_01 weed_brush_tall_dry_01'),(r'prop_plant_group_0[1245]','line','bush_low_med_02 bush_neat_red_sml_01'),(r'prop_plant_fern','w','bush_fern_med_01 bush_fern_med_02'),
 (r'prop_plant_cane','hu','bush_reeds_lrg_02 bush_cat_tail_med_01'),(r'prop_plant_01','w','bush_leafy_lrg_01'),(r'prop_tree_stump','w','tree_stump_pine_med_01')]
MAP=[(a,h,' '.join('veg_'+x for x in b.split())) for a,h,b in MAP]+[(r'prop_rock_[1345]_(?!smash)','rock','rock_field_stone_single_01a rock_field_stone_single_02a rock_field_stone_single_03a rock_granite_smooth_sml_01 rock_granite_rough_sml_01 rock_granite_eroded_sml_01 rock_granite_eroded_med_01 rock_granite_flat_med_01 rock_granite_flat_med_02 rock_granite_rough_lrg_01 rock_granite_rough_lrg_02 rock_granite_rough_lrg_03 rock_granite_eroded_lrg_01'),
 (r'prop_rock_5_smash','w','rock_granite_rough_scr_med_01 rock_field_stone_small_scattered_01a')]   # rocks: the three that are closest in size and shape
RX=[(re.compile(a),h,b.split()) for a,h,b in MAP]
SIZE={}; ALL=set()
for l in [*open(R+'out/veg_vi.txt'),*open(R+'out/rock_vi.txt')]:
    p=l.split(); ALL.add(p[0]); b=[float(x) for x in p[2:8]]
    if float(p[9])>1 and all(b[i]<b[i+3] for i in range(3)): SIZE[p[0]]=b
def rule(v):
    for r,h,b in RX:
        if r.match(v): return h,[x for x in b if x in SIZE]
def quat(q):
    x,y,z,w=q.T; return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],1).reshape(-1,3,3)
def rot(yaw,up):   # a plant turned by yaw whose z axis is up
    c,s=np.cos(yaw),np.sin(yaw); x=np.stack([c,s,0*c],1); x-=up*(x*up).sum(1,keepdims=True); x/=np.linalg.norm(x,axis=1,keepdims=True); return np.stack([x,np.cross(up,x),up],2)
def dist(n):   # metres: the 3D plant, its picture
    b=SIZE[n]; h=b[5]
    if n.startswith('rock'): w=max(b[3]-b[0],b[4]-b[1]); return min(400.,60+90*w),0.
    if '_tree_' in n: return (110. if h<8 else 150.),(450. if h<8 else 900.)
    if '_bush_' in n: return (70. if h<1.5 else 90.),(220. if h<1.5 else 330.)
    return (75. if h>.8 else 55.),0.
def ground(p,low):
    """p (n, 3): places from GTA V, low: how far GTA V's model reaches below its origin (many have it in their middle, GTA VI's stand on it).
    -> the same places on the highest level surface of the collision between low - 0.6 and + 0.5 m; nothing there: as before, or the lowest point of GTA V's model"""
    q=p.copy(); T=np.floor((p[:,:2]-[-800,9350])/200).astype(int); hit=np.zeros(len(p),bool); C=2.
    for t in np.unique(T,axis=0):
        f=R+f'out/vb2/split/{t[0]}_{t[1]}.npy'; k=np.flatnonzero((T==t).all(1))
        if not os.path.exists(f): continue
        if f not in _G:
            d=np.load(f); d=d[(d['cf']&0x80000)==0]; v=d['v'].astype('f8'); n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]); v=v[np.abs(n[:,2])>.5*np.linalg.norm(n,axis=1)+1e-9]
            o=np.array([t[0]*200-800.,t[1]*200+9350.]); lo=np.clip(np.floor((v[:,:,:2].min(1)-o)/C),0,99).astype(int); hi=np.clip(np.floor((v[:,:,:2].max(1)-o)/C),0,99).astype(int); w=hi-lo+1; N=w.prod(1); i=np.repeat(np.arange(len(v)),N); j=np.arange(len(i))-np.repeat(np.cumsum(N)-N,N)
            c=(lo[i,0]+j%w[i,0])*100+lo[i,1]+j//w[i,0]; r=np.argsort(c,kind='stable'); _G.clear(); _G[f]=(v,i[r],np.searchsorted(c[r],np.arange(10001)),o)
        v,ix,at,o=_G[f]
        for a in k:
            g=np.clip(np.floor((p[a,:2]-o)/C),0,99).astype(int); c=g[0]*100+g[1]; e=v[ix[at[c]:at[c+1]]]
            if not len(e): continue
            u=e[:,1]-e[:,0]; w=e[:,2]-e[:,0]; r=p[a,:2]-e[:,0,:2]; D=u[:,0]*w[:,1]-u[:,1]*w[:,0]; s=(r[:,0]*w[:,1]-r[:,1]*w[:,0])/D; h=(u[:,0]*r[:,1]-u[:,1]*r[:,0])/D; z=e[:,0,2]+s*u[:,2]+h*w[:,2]
            z=z[(s>-.001)&(h>-.001)&(s+h<1.002)&(z<p[a,2]+.5)&(z>p[a,2]+min(low[a],0)-.6)]
            if len(z): q[a,2]=z.max()-.03; hit[a]=1
    far=~hit&(low<-.6); q[far,2]+=low[far]+.15; STAT.append((len(p),int(hit.sum()),int(far.sum()),float(np.abs(q[:,2]-p[:,2]).max()),int((p[:,2]-q[:,2]>.4).sum()))); return q
_G={}; STAT=[]
def swaps(only=None):
    """every plant of GTA V -> (GTA VI name, position, 3 x 3 with scale)"""
    v={l.split()[0]:[float(x) for x in l.split()[2:8]] for f in ('plants','rocks') for l in open(R+f'out/{f}_v.txt')}; g=collections.defaultdict(list); left=collections.Counter()
    for l in [*open(R+'extract/plants/props.txt'),*open(R+'extract/rocks/props.txt')]:
        p=l.split()
        if p[10+1]!='int': g[p[0]].append([float(x) for x in p[1:10]])
    out=[]; low=[]; rng=np.random.default_rng(7)
    for m,rows in sorted(g.items()):
        r=rule(m)
        if not r or not r[1]: left[m]+=len(rows); continue
        kind,cand=r; a=np.unique(np.array(rows).round(3),axis=0); M=quat(a[:,3:7]); p=a[:,:3].copy(); b=v[m]; up=M[:,:,2]; ax=M[:,:,0]; yaw=np.arctan2(ax[:,1],ax[:,0]); W=max(b[3]-b[0],b[4]-b[1])
        if kind=='rock':   # middle on middle, turned like GTA V's; along the axes at most 1.5 times wider or flatter
            D=np.array(b[3:])-b[:3]; fit=lambda c,t:((np.array(SIZE[c][3:])-SIZE[c][:3])[[1,0,2]] if t else np.array(SIZE[c][3:])-SIZE[c][:3]); o=sorted(((np.abs(np.log(D/fit(c,t))).sum(),c,t) for c in cand for t in (0,1)))[:3]
            ch=np.array([zlib.crc32(q.round(1).tobytes()) for q in p])%3
            for i,(_,c,t) in enumerate(o):
                k=ch==i
                if not k.any(): continue
                S=np.array(SIZE[c]); f=D/fit(c,t); g0=np.prod(f)**(1/3); f=np.clip(f,g0/1.25,g0*1.25).mean(); f=float(f); Rt=M[k]@np.array([[0.,-1,0],[1,0,0],[0,0,1]]) if t else M[k]; sc=a[k,7]*f
                mid=np.einsum('nij,j->ni',M[k],(np.array(b[:3])+b[3:])/2)*a[k,7:8]-np.einsum('nij,j->ni',Rt,(S[:3]+S[3:])/2)*sc[:,None]; q=p[k]+mid; out.append((c,np.array([area.place(*x) for x in q]),Rt*sc[:,None,None]))
            continue
        if 'u' in kind: up=up*[.15,.15,1.]; 
        else: up=np.where(up[:,2:]<.5,[[0,0,1.]],up)
        up=up/np.linalg.norm(up,axis=1,keepdims=True)
        n=len(a); reps=1
        if kind in('line','group'):   # one long or wide GTA V plant: several of GTA VI's over its length
            L=W; reps=max(1,round(L/(2.4 if kind=='line' else 3.2))); off=np.zeros((n,reps,3)); step=(np.arange(reps)+.5)/reps-.5; along=0 if b[3]-b[0]>=b[4]-b[1] else 1
            if kind=='line': off[:,:,along]=step*(L-1)+ (b[along]+b[along+3])/2
            else: t=rng.random((n,reps))*6.283; d=np.sqrt(rng.random((n,reps)))*L*.4; off[:,:,0]=np.cos(t)*d; off[:,:,1]=np.sin(t)*d
            off*=a[:,None,7:8]; p=(p[:,None]+np.einsum('nij,nkj->nki',M,off)).reshape(-1,3); up=np.repeat(up,reps,0); yaw=np.repeat(yaw,reps)+rng.random(n*reps)*(6.283 if kind=='group' else .5); a=np.repeat(a,reps,0)
        ch=np.array([zlib.crc32(q.round(1).tobytes()) for q in p])%len(cand)
        for i,c in enumerate(cand):
            k=ch==i
            if not k.any(): continue
            s=SIZE[c]; f=(b[5]/s[5]) if 'h' in kind else 1. if kind in('line','group') else W/max(s[3]-s[0],s[4]-s[1])
            f=float(np.clip(f,.55,1.7)); sc=np.clip(a[k,7]*f*(.9+.2*rng.random(k.sum())),.4,2.2); q=p[k]; h=np.array([area.place(*x) for x in q]); w=np.ones(len(h),bool) if only is None else np.array([tuple(x) in only for x in np.floor((h[:,:2]-[-800,9350])/200).astype(int).tolist()],bool)
            if not w.any(): continue
            low.append((len(out),w,b[2]*a[k,7][w])); out.append((c,h,rot(yaw[k],up[k])*sc[:,None,None]))
    if low:   # all at once: each piece of the collision is read one time
        q=ground(np.concatenate([out[n][1][w] for n,w,_ in low]),np.concatenate([l for *_,l in low])); at=0
        for n,w,_ in low: m=int(w.sum()); out[n][1][w]=q[at:at+m]; at+=m
    return out,left
def lists(only=None,extra=()):
    S,left=swaps(only); g=collections.defaultdict(list)
    for c,p,m in list(S)+list(extra):
        t=np.floor((p[:,:2]-[-800,9350])/200).astype(int)
        for u in np.unique(t,axis=0):
            if only is None or tuple(u.tolist()) in only: k=(t==u).all(1); g[c,(*u.tolist(),)].append(np.concatenate([m[k],p[k][:,:,None]],2))
    near,far=[],[]
    for (c,t),q in sorted(g.items(),key=lambda x:(x[0][1],x[0][0])):
        q=np.concatenate(q); d,e=dist(c); up=-1
        if c+'_imposter' in ALL and e: up=len(far); far.append(dict(name=c+'_imposter',size=c,d=e,M=q,t=t,up=-1))
        near.append(dict(name=c,size=c,d=d,M=q,t=t,up=up))
    return near,far,left
def record(L,i,ptr_inst,ptr_bits,kind):
    """one list, 368 bytes; pointers (block number, byte offset)"""
    M=L['M'].astype('f8'); b=SIZE[L['size']]; P=M[:,:,3]; cor=np.array([[b[x],b[1+y],b[2+z]] for x in(0,3) for y in(0,3) for z in(0,3)]); W=np.einsum('nij,kj->nki',M[:,:,:3],cor)+P[:,None]
    lo,hi=W.min(1),W.max(1); A,B=lo.min(0),hi.max(0); mid=(P.min(0)+P.max(0))/2; ext=B-A; s=np.sqrt((M[:,:,:3]**2).sum(1))[:,0]; n=len(M)
    cell=max(ext[0],ext[1])/32; nx,ny=(max(1,min(32,math.ceil(e/cell-1e-6))) for e in ext[:2]); G=np.zeros((32,32),'u1')
    for (x0,y0),(x1,y1) in zip(np.clip(np.floor((lo[:,:2]-A[:2])/cell),0,31).astype(int),np.clip(np.floor((hi[:,:2]-A[:2])/cell),0,31).astype(int)): G[y0:y1+1,x0:x1+1]=1
    r=bytearray(368); pk=lambda o,f,*v: struct.pack_into('<'+f,r,o,*v); w=(n+31)//32
    pk(8,'Q',mm3_64('vc2vi_veg_%s_%d_%d_%d'%(L['name'],*L['t'],i))); pk(0x20,'Q',mm3_64(L['name'])); pk(0x38,'3f',*mid); pk(0x44,'I',joaat(L['name'])); pk(0x48,'I',0x4000 if kind=='far' else 0)
    pk(0x5C,'hh',L['up'],-1); pk(0x60,'f',L['d']+np.linalg.norm(ext)/2); pk(0x68,'I',1 if kind=='far' else 0); r[0x7C:0x80]=bytes((0,0,1,255)) if kind=='far' else bytes((0,0,0,0)) if L['up']>=0 else bytes((0,0,5,255))
    pk(0x90,'QHH',ptr_inst[1]<<20|ptr_inst[0],n,n); pk(0xA0,'8f',*A,P[:,0].min(),*B,P[:,0].max()); r[0xC0:0x140]=np.packbits(G,axis=1,bitorder='little').tobytes(); pk(0x140,'f',cell); r[0x144:0x148]=bytes((nx,ny,32,0))
    pk(0x148,'QHH',ptr_bits[1]<<20|ptr_bits[0],w,n); pk(0x160,'3f',s.min(),s.max(),L['d']); r[0x16C]=kind!='far'
    I=np.zeros((n,16),'<f4'); I[:,:12]=M.reshape(n,12); I[:,12]=I[:,14]=1/s; I=bytearray(I.tobytes())
    for j in range(n): struct.pack_into('<I',I,j*64+0x34,0xFF165B44); struct.pack_into('<I',I,j*64+0x3C,0x1B150000)
    full=(1<<n)-1; return bytes(r),bytes(I),full.to_bytes(w*4,'little')
if __name__=='__main__':
    near,far,left=lists(); n=sum(len(l['M']) for l in near); print('lists near',len(near),'far',len(far),'plants',n,'MB',n*64/1e6,'left as they are',sum(left.values()),left.most_common(30)); c=collections.Counter()
    for l in near: c[l['name']]+=len(l['M'])
    print(c.most_common(60)); print('largest list',max(len(l['M']) for l in near))
