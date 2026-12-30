"""windsocks.py: VI's own windsock (prop_am_windsock_01a, its sock is cloth and follows the wind) at San Andreas' airfields -> whole/windsocks.json, which step pack of whole.py adds.
The definition is the record of a types file of the game, taken as it is (RECORD: work/vi/windsock.record, without +90, a pointer to extensions elsewhere in that file; written by `windsocks.py record <types file out of levels.rpf>`)."""
import sys,json,math,struct
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib','D:/VDLC/ext/v2vi']
NAME,KEY='prop_am_windsock_01a',0xC19C951C4335B40E
RECORD='D:/SADLC/work/vi/windsock.record'
LO,HI,SEEN=(-.2,-.27,0.),(2.1,.27,4.),450.
AT=[(3415,3060,None),(3750,3060,None),(345,5600,None),(235,5480,None),(3210,7150,None),(3210,6920,None),(2121.7,8063.5,22.3)]      # beside the runways, on grass or earth; the last on the pole in the scrapyard of planes (San Andreas' stiff sock there is left out, whole.py)
def record(f):
    from v2vi import vi_body,metafile
    for x in metafile.parse(vi_body.read(f)).blocks:
        if x[0]==0x82D6FC83:
            i=x[1].find(struct.pack('<Q',KEY));o=i//0xB8*0xB8;open(RECORD,'wb').write(x[1][o:o+0xB8]);print('at',o,i-o);return
def ground(L):
    """the height of San Andreas' collision under these places"""
    import whole,numpy as np
    d=whole.data();D,P=d['D'],d['P'];g=whole.Img(whole.G+'models/gta3.img');C={c[0]:c for f in g.d if f.endswith('.col') for c in whole.cols(g.get(f))};o=[-1e9]*len(L)
    for k in d['near']:
        p=P[k];c=C.get(D[p[0]][0])
        if c is None or not len(c[6]): continue
        w=[(i,x-whole.OFF[0],y-whole.OFF[1]) for i,(x,y) in enumerate(L) if math.hypot(x-whole.OFF[0]-p[2],y-whole.OFF[1]-p[3])<250]
        if not w: continue
        v=np.asarray(c[5],float)@whole.turn(p[5:9]).T+np.array(p[2:5]);t=v[np.asarray(c[6]).reshape(-1,3)]
        for i,x,y in w:
            a,b,e=t[:,0],t[:,1],t[:,2];f=lambda p,q:(q[:,0]-p[:,0])*(y-p[:,1])-(q[:,1]-p[:,1])*(x-p[:,0]);s=np.stack([f(b,e),f(e,a),f(a,b)],1);h=((s>=0).all(1)|(s<=0).all(1))&(np.abs(s.sum(1))>1e-6)
            if h.any(): o[i]=max(o[i],((s[h]*t[h][:,:,2]).sum(1)/s[h].sum(1)).max()+whole.OFF[2])
    return o
def main():
    from whole import Kit,W,maps,key64,joaat,NEUTRAL,B,OUT,vi_body
    from v2vi import metafile
    assert key64(NAME)==KEY
    r=open(RECORD,'rb').read();I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};T='sa_types_windsocks.ityp'
    df=[dict(name=NAME,texture_dictionary='0x%016X'%key64(NEUTRAL),lodDist=SEEN,hdTextureDist=60.,flags=maps.TYPE_FLAGS,specialAttribute=0,bbMin=LO,bbMax=HI,bsCentre=[.95,0.,2.],bsRadius=2.3228,physicsDictionary='0x%08X'%joaat(NAME),assetType=maps.DRAWABLE)]
    m=metafile.parse(b''.join(vi_body.unstored(open(maps._types(Kit('types_windsocks',I),T,df),'rb').read())));n=0
    for b in m.blocks:
        if b[0]==0x82D6FC83: assert len(b[1])==0xB8,len(b[1]);b[1]=r[:0x90]+bytes(16)+r[0xA0:];n+=1
    assert n==1;open(OUT+T+'.stored.rsc','wb').write(vi_body.stored([metafile.build(m)]))
    z=ground([a[:2] for a in AT]);M={}
    for i,(x,y,h) in enumerate(AT):
        h=z[i] if h is None else h;print(x,y,'ground',round(z[i],2),'windsock at',round(h,2));assert z[i]>0
        e=[dict(archetype_word='0x%016X'%KEY,archetype_name32='0x%08X'%joaat(NAME),position=[x,y,h],rotation=[0.,0.,0.,1.],scaleXY=1.,scaleZ=1.,lodDist=SEEN,lodLevel='ORPHANHD',flags=0x180090,tintValue=0,archetype_lodDist=SEEN,bbMin=LO,bbMax=HI)]
        n='sa_windsock_%d'%i;j=Kit('m_'+n,I);base=dict(name=n,flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=e));c=[(u+v)/2 for u,v in zip(*outer)];s=SEEN+50
        maps._build(j,'out',dict(base,entities=e,entitiesExtents=inner,streamingExtents=[[u-s for u in c],[u+s for u in c]]));open(OUT+n+'.stored.rsc','wb').write(open(j.folder+'/out/%s.stored.rsc'%n,'rb').read());M[n]=1
    json.dump(dict(models=[],types=[T],maps=M,dicts=[]),open(B+'windsocks.json','w'));print(len(M),'windsocks')
if __name__=='__main__':
    a=sys.argv[1:];sys.argv=['x']
    record(a[1]) if a[:1]==['record'] else main()
