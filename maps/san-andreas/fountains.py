"""fountains.py: VI's own water where San Andreas' fountains and its geyser throw theirs (SA: a cloud of drops named in the model, 2dfx of kind 1: water_fountain, water_fnt_tme) -> whole/fountains.json for whole.py.
The three things are at hand all over the map (their types belong to archives the game always holds), so only placements are needed. Places read out of SA's files by run/particles list."""
import sys,json
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
JET=('prop_am_garden_jet_fountain_01a',(-.383,-.37,-.267),(.381,.417,.107),170.)
RIPPLE=('prefab_am_anim_water_fountain_ripples_01',(-.805,-.823,-.012),(.796,.802,.003),60.)
SPRAY=('vfx_water_fountain_geyser',(-.7,-.7,-.663),(.7,.7,.663),60.)
FLAGS=0x180090
def places():
    """[(effect, model, x, y, z)] out of SA's models"""
    import struct,collections,numpy as np,whole
    d=whole.data();D,P=d['D'],d['P'];c=collections.defaultdict(list);[c[p[0]].append(p) for p in P];g=whole.Img(whole.G+'models/gta3.img');o=[]
    for i,v in D.items():
        if not c[i] or v[0]+'.dff' not in g.d: continue
        b=g.get(v[0]+'.dff');k=b.find(struct.pack('<I',0x253F2F8))
        if k<0: continue
        at=k+12;n,=struct.unpack_from('<I',b,at);at+=4
        for _ in range(n if n<200 else 0):
            if at+20>len(b): break
            x,y,z,ty,sz=struct.unpack_from('<3fII',b,at);nm=b[at+20:at+20+sz].split(b'\0')[0]
            if ty==1 and nm in(b'water_fountain',b'water_fnt_tme'):
                for p in c[i]: o.append((nm.decode(),v[0],*[float(t) for t in np.array([x,y,z])@whole.turn(p[5:9]).T+np.array(p[2:5])+whole.OFF]))
            at+=20+sz
    return o
def main():
    import whole
    from whole import Kit,W,maps,key64,joaat,B,OUT
    I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};M={};L=places()
    groups={}
    for q in L: groups.setdefault((q[0],q[1],round(q[2]/60),round(q[3]/60)),[]).append(q)
    for i,(k,Q) in enumerate(groups.items()):
        e=[]
        for nm,m,x,y,z in Q:
            for t,lo,hi,far in ((JET,) if nm=='water_fountain' else (SPRAY,)):
                e.append(dict(archetype_word='0x%016X'%key64(t),archetype_name32='0x%08X'%joaat(t),position=[x,y,z],rotation=[0.,0.,0.,1.],scaleXY=1.,scaleZ=1.,lodDist=far,lodLevel='ORPHANHD',flags=FLAGS,tintValue=0,archetype_lodDist=far,bbMin=lo,bbMax=hi))
        n='sa_fountain_%d'%i;j=Kit('m_'+n,I);base=dict(name=n,flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=e));c=[(u+v)/2 for u,v in zip(*outer)];s=220.
        maps._build(j,'out',dict(base,entities=e,entitiesExtents=inner,streamingExtents=[[u-s for u in c],[u+s for u in c]]));open(OUT+n+'.stored.rsc','wb').write(open(j.folder+'/out/%s.stored.rsc'%n,'rb').read());M[n]=len(e);print(n,[(q[1],*[round(t,1) for t in q[2:]]) for q in Q])
    json.dump(dict(models=[],types=[],maps=M,dicts=[]),open(B+'fountains.json','w'))
if __name__=='__main__': sys.argv=['x'];main()
