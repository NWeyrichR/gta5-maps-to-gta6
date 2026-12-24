"""make_props.py: GTA VI's own fences, bins, barriers and litter in place of GTA V's: ordinary entities of the map file (CEntityDef), as in the stock maps:
flags 0x180090, scale 1, no parent, level 5. GALLERY=1: every model of out/gallery.txt in rows on the airfield, to look at them and to walk into them."""
import sys,os,collections
sys.path[:0]=['D:/SANDY/tools','D:/VC2VI/tools','D:/VC2VI/pylib']
import numpy as np
from make_test_zmap import joaat
from mm3 import mm3_64
import make_veg,area
R='D:/SANDY/'
def ent(i,name,p,q,lod=-1.):   # q: turn from the model to the world; the file holds the opposite one
    x,y,z,w=(float(v) for v in q); return dict(name=f'prop_{i}',p=tuple(float(v) for v in p),lod=lod,put=((0x10,'f',-x),(0x14,'f',-y),(0x18,'f',-z),(0x1C,'f',w),(0x20,'Q',mm3_64(name)),(0x44,'I',joaat(name)),(0x48,'I',0x180090),(0x5C,'h',-1),(0x5E,'h',-1),(0x64,'f',0.),(0x68,'I',0),(0x7E,'B',5),(0x7F,'B',255)),model=name)
def gallery():
    """rows of six across the runway, 9 m between the rows; out/gallery_at.txt: model, x, y, z"""
    names=open(R+'out/gallery.txt').read().split(); a=np.array([4120.,3415.]); b=np.array([3480.,3228.]); d=(b-a)/np.linalg.norm(b-a); n=np.array([-d[1],d[0]]); yaw=np.arctan2(n[1],n[0]); P=[]
    for i,m in enumerate(names): r,c=divmod(i,4); P.append(a+d*(30+12*r)+n*(c-1.5)*6.5)
    P=np.array(P); z=make_veg.ground(np.concatenate([P,np.full((len(P),1),11.)],1),np.full(len(P),-6.)); print('gallery',len(P),make_veg.STAT[-1:])
    with open(R+'out/gallery_at.txt','w') as o:
        for m,p in zip(names,z): o.write(m+' %.3f %.3f %.3f\n'%tuple(p))
    return [ent(i,m,p+[0,0,.03],(0,0,np.sin(yaw/2),np.cos(yaw/2)),150.) for i,(m,p) in enumerate(zip(names,z))]
# GTA V -> GTA VI. Fences: the wire ones are the same models made anew: same lengths, same origin, same letters.
SAME={}
def same(v,vi,letters):
    for l in letters.split(): a,_,b=l.partition('>'); SAME['prop_'+v+a]='prop_am_'+vi+(b or a)
same('fnclink_01','fence_chainlink_07','a b c d e f h>g'); same('fnclink_02','fence_chainlink_08','a b c d e f g h m>i n>j o>k p>l'); same('fnclink_03','fence_chainlink_01','a b c d e>b f g>b h>c')
same('fnclink_05','fence_chainlink_03','a c>c d>d'); same('fnclink_06','fence_chainlink_09','a>a_nc b>b_nc c>c_nc d>d_nc'); same('fnclink_07','fence_chainlink_10','a b c d'); same('fnclink_08','fence_chainlink_10','b>c c>d')
same('fnc_omesh_0','fence_metal_mesh_01','1a>a 2a>b 3a>c'); same('fnccorgm_02','fence_metal_corg_01','e>a')
V={l.split()[0]:[float(x) for x in l.split()[2:8]] for l in open(R+'out/pieces_v.txt')}
SIZE={}
for l in open(R+'out/barrier_vi.txt'):
    q=l.split(); b=[float(x) for x in q[2:8]]
    if q[0] not in SIZE and all(b[k]<b[k+3] for k in range(3)): SIZE[q[0]]=b
# Other models of about the same size: set on the foot and the middle of GTA V's piece, a quarter turn if one of them is long the other way.
FIT={}
def fit(t):
    for l in t.split(): a,_,b=l.partition('>'); FIT['prop_'+a]='prop_am_'+b
fit('fnccorgm_02a>fence_metal_corg_01d fnccorgm_02b>fence_metal_corg_01d fnccorgm_02c>fence_metal_corg_01d fnccorgm_06a>fence_metal_corg_01e fnccorgm_06b>fence_metal_corg_01e fncsec_02a>fence_rail_10a fence_log_01>fence_wood_log_03a fncwood_14c>fence_wood_14c')
fit('bin_01a>bin_01a bin_02a>bin_04a bin_03a>bin_06a bin_04a>bin_04a bin_06a>bin_06a bin_07a>bin_42a bin_07b>bin_01a bin_07c>bin_06a bin_07d>bin_42a bin_08a>bin_08a bin_beach_01a>bin_01a bin_beach_01d>bin_01a')
fit('dumpster_01a>dumpster_07a dumpster_02a>dumpster_07a dumpster_02b>dumpster_07a dumpster_3a>dumpster_01c barrier_wat_04a>barrier_impact_05a barrier_wat_04c>barrier_impact_06a barrier_work06a>barrier_noentry_01a')
fit('rub_litter_01>rub_litter_01a rub_litter_03>rub_litter_02b rub_litter_07>rub_litter_04a bollard_01a>bollard_01a bollard_02a>bollard_02a bollard_02b>bollard_02a bollard_02c>bollard_02b')
def shift(a,b):   # -> where the new model's origin stands in the old one's space, and its turn (radians about z)
    u,w=np.array(V[a]),np.array(SIZE[b]); du,dw=u[3:]-u[:3],w[3:]-w[:3]; q=(du[0]>1.25*du[1])!=(dw[0]>1.25*dw[1]) and max(du[:2])>1.25*min(du[:2]) and max(dw[:2])>1.25*min(dw[:2])
    c=(w[:3]+w[3:])/2; c=np.array([-c[1],c[0]]) if q else c[:2]; m=(u[:3]+u[3:])/2; return np.array([m[0]-c[0],m[1]-c[1],u[2]-w[2]]),(np.pi/2 if q else 0.)
def turn(q,v): x,y,z,w=q; u=np.array([x,y,z]); t=2*np.cross(u,v); return v+w*t+np.cross(u,t)
def mul(a,b): x,y,z,w=a; X,Y,Z,W=b; return [w*X+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X,w*Z+x*Y-y*X+z*W,w*W-x*X-y*Y-z*Z]
def has(name): return name in V and (name in SAME and SAME[name] in SIZE or name in FIT and FIT[name] in SIZE)
def check():   # every pair: difference of the boxes along the fence and in height
    for a,b in sorted(SAME.items()):
        if a in V and b in SIZE: u,w=V[a],SIZE[b]; print(a,b,'ends %.2f %.2f  foot %.2f top %.2f'%(w[0]-u[0],w[3]-u[3],w[2]-u[2],w[5]-u[5]),'' if abs(w[0]-u[0])<.15 and abs(w[3]-u[3])<.15 else '<<<')
        else: print(a,b,'not known',a in V,b in SIZE)
def swaps(only=None):
    """-> rows (number, GTA VI model, place, turn)"""
    out=[]
    for l in open(R+'extract/props/props.txt'):
        p=l.split()
        if not has(p[0]) or p[11]=='int': continue
        c=SAME.get(p[0]) or FIT[p[0]]; q=[float(v) for v in p[4:8]]; o=np.zeros(3)
        if p[0] in FIT: o,r=shift(p[0],c); o=turn(q,o); q=mul(q,[0,0,np.sin(r/2),np.cos(r/2)])
        x=np.array(area.place(*(float(v) for v in p[1:4]))); t=tuple(np.floor((x[:2]-[-800,9350])/200).astype(int).tolist())
        if only is None or t in only: out.append((c,x+o,q))
    return out
def gone(name): return has(name)
def needs(ents):   # what the map file has to name before the game makes these entities
    n={e['model'] for e in ents if 'model' in e}
    if not n: return []
    import map_needs; q,none=map_needs.load(n); print('models',len(n),'type files named',len(q),'unknown',none); return q
def load(only=None): return (gallery() if os.environ.get('GALLERY')=='1' else [])+([ent(i+1000,*r) for i,r in enumerate(swaps(only))] if os.environ.get('PROPS','0')=='1' else [])
if __name__=='__main__': check(); r=swaps(); print(len(r),collections.Counter(x[0] for x in r).most_common(12))
