"""airport.py [models|map]: San Andreas' airport interior (interior 14), without collision, alone in the sea so far north that neither it nor the map sees the other.
The map is drawn up to FAR = 6000 m; the interior's nearest piece is farther than that from the map's edge at y 8600. Results: files in whole/out and whole/airport.json, which step pack adds"""
import sys
from whole import *
import whole
MOVE=np.array([3660.,15475.,-994.])                     # SA place -> ours: hall at about 1800 15500, floor of the baggage hall at 60
KEEP=lambda p: p[1]&0xFF==14 and p[4]>900 and math.hypot(p[2]+1840,p[3]-25)<120
class Both:
    """gta3.img and gta_int.img as one; clump() gives plain coloured materials a small texture of that colour"""
    def __init__(s): s.a=[Img(G+'models/gta3.img'),Img(G+'models/gta_int.img')];s.d={n:i for i in(1,0) for n in s.a[i].d}
    def get(s,n):
        n=n.lower()
        if n.startswith('air_shell'): return b'SHELL'+n[9:10].encode()
        n=n[4:] if n.startswith('air_') else n;return s.a[s.d[n]].get(n)
OWN={'changeme':'air_changeme','cj_dyn_prop':'air_cj_dyn_prop'}      # texture files the map uses too: the interior gets a copy of its own
FLAT='plain_%02x%02x%02x'
_clump,_txd=whole.clump,whole.txd
def plain(b):
    """like clump(): glass (a material without texture that is half clear) is left out, other materials without texture get their colour"""
    if b[:5]==b'SHELL': return shell(int(b[5:6]))
    r=_clump(b)
    for _,_,q in r:
        see=np.array([not(not a['tex'] and a['col'][3]<200) for a in q['mats']]+[True]);w=see[q['tm']];q['tri'],q['tm']=q['tri'][w],q['tm'][w]
        for a in q['mats']:
            if not a['tex']: a['tex']=FLAT%tuple(a['col'][:3])
    return [x for x in r if len(x[2]['tri'])]
# The halls have only insides: the sun goes through their walls from behind. A closed box stands around each, with faces to both sides. The big hall stays open to the front, where its windows are.
BOX={0:((1762.0,1834.0),(15514.9,15548.8),(59.4,65.7),()),1:((1801.4,1858.3),(15479.8,15515.2),(65.6,81.0),('front','below'))}
def shell(k):
    X,Y,Z,open_=BOX[k];c=np.array([sum(X)/2,sum(Y)/2,sum(Z)/2]);v=np.array([[X[i&1],Y[i>>1&1],Z[i>>2&1]] for i in range(8)])-c
    F=dict(below=(0,1,3,2),above=(4,5,7,6),front=(0,1,5,4),back=(2,3,7,6),left=(0,2,6,4),right=(1,3,7,5));P=[];T=[]
    for n,q in F.items():
        if n in open_: continue
        for a in((q[0],q[1],q[2]),(q[0],q[2],q[3])):
            for t in(a,a[::-1]): T.append([len(P),len(P)+1,len(P)+2]);P+=[v[i] for i in t]
    P=np.array(P,np.float32);return [('shell',np.eye(4),dict(pos=P,tri=np.array(T),tm=np.zeros(len(T),int),uv=[P[:,:2]*.1],col=None,nrm=None,night=None,fx=[],mats=[dict(tex='plain_969696',col=(150,150,150,255))]))]
def pieces():
    d=data();return d,[p for p in d['P'] if KEEP(p) and p[0] in d['D']]
def step_models():
    d,N=pieces();g=Both();whole._g=g;whole.clump=plain;box,_=made();gr=collections.defaultdict(set)
    for a,b in OWN.items(): g.d[b+'.txd']=g.d[a+'.txd']
    for p in N: m,x=d['D'][p[0]][:2];gr[OWN.get(x,x)].add(m)
    gr['air_shells']={'air_shell0','air_shell1'}
    for x,ms in sorted(gr.items()):
        ms=sorted(m for m in ms if m not in box)
        if not ms: say(x,'is there already');continue
        if os.path.exists(B+'done/'+x+'.json'): say(x,'has other models in the map, missing here:',ms);continue
        flat={a['tex']:a['col'] for m in ms for _,_,q in plain(g.get(m+'.dff')) for a in q['mats'] if a['tex'].startswith('plain_')}
        whole.txd=lambda b,f=flat: {**_txd(b),**{n:n for n in f}}
        px=mesh.pixels;mesh.pixels=lambda t: np.tile(np.array([*(int(t[6+2*k:8+2*k],16) for k in range(3)),255],np.uint8),(16,16,1)) if isinstance(t,str) else px(t)
        r=group((x,ms,{**d['par'],'air_changeme':'cj_airprt'}));mesh.pixels=px;say(r)
def world(p,g,cache={}):
    if p[0] not in cache: cache[p[0]]=[((np.c_[q['pos'],np.ones(len(q['pos']))]@F)[:,:3],q['tri']) for _,F,q in plain(g.get(data()['D'][p[0]][0]+'.dff'))]
    return np.concatenate([(v@turn(p[5:9]).T+np.array(p[2:5]))[t] for v,t in cache[p[0]]])
def ceiling_lamps(d,N,g,step=6.):
    """places under a ceiling, over a floor: [(x,y,z of the lamp in SA's world, height over the floor)]"""
    T=np.concatenate([world(p,g) for p in N if d['D'][p[0]][0] in('airport_int2','airport_front','cj_bag_reclaim')]);o=[]
    I=[world(p,g).reshape(-1,3) for p in N if d['D'][p[0]][0] in('airport_int2','cj_bag_reclaim')]
    n=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=T[:,0,:2];e1=T[:,1,:2]-A;e2=T[:,2,:2]-A;D=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];ok=np.abs(D)>1e-4
    for v in I:
        lo,hi=v.min(0),v.max(0);nx,ny=(max(1,int((hi[k]-lo[k])//step)) for k in(0,1))
        for i in range(nx):
            for j in range(ny):
                q=np.array([lo[0]+(i+.5)*(hi[0]-lo[0])/nx,lo[1]+(j+.5)*(hi[1]-lo[1])/ny]);r=q-A
                with np.errstate(all='ignore'): a=(r[:,0]*e2[:,1]-r[:,1]*e2[:,0])/D;b=(e1[:,0]*r[:,1]-e1[:,1]*r[:,0])/D
                a,b=np.nan_to_num(a,nan=-1.,posinf=-1.,neginf=-1.),np.nan_to_num(b,nan=-1.,posinf=-1.,neginf=-1.);w=ok&(a>=0)&(b>=0)&(a+b<=1);z=T[w,0,2]+a[w]*(T[w,1,2]-T[w,0,2])+b[w]*(T[w,2,2]-T[w,0,2]);up=n[w,2]>0
                for f in sorted(set(z[up].round(1))):
                    if not lo[2]-.5<=f<=hi[2]: continue
                    c=z[z>f+.3]
                    if not len(c): c=np.array([f+9.])           # the big hall has no ceiling of its own over most of its floor
                    if 2.4<c.min()-f<24 and not any(abs(f-h)<2 and (x,y)==tuple(q) for x,y,h in[(x,y,h) for x,y,_,h in o]): o.append((*q,min(c.min()-.35,f+5.5),f))
    return o
def bulb(p,high): return dict(posn=p,colour=(255,244,226),intensity=14000. if high<5 else 60000.,falloff=max(22.,high*7.),falloffExponent=8.,flags=0,cullingPlane=(0.,0.,-1.,.15),timeFlags=DAY,volIntensity=0.,volSizeScale=1.,volOuterIntensity=0.,
    coronaSize=0.,volOuterExponent=1.,shadowNearClip=.1,coronaIntensity=0.,coronaZBias=.1,direction=(0.,0.,-1.),tangent=(1.,0.,0.),coneInnerAngle=10.,coneOuterAngle=80.,extents=(1.,0.,0.),shadowFadeDistance=0,
    volOuterColour=(255,255,255),flashiness=0,lightFadeDistance=0,specularFadeDistance=0,volumetricFadeDistance=0,lightType=1,groupId=0,lightHash=0)
def step_map():
    d,N=pieces();g=Both();D=d['D'];box,dicts=made();miss={D[p[0]][0] for p in N}-set(box);N=[p for p in N if D[p[0]][0] in box];say('pieces',len(N),'without a model',sorted(miss))
    I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};LT='types-am_beach.bin';I[LT]=W+'vi/'+LT;classes=lights.classes_of(Kit('lt_a',I),[LT])
    # every lamp hangs on the piece it is nearest to of the two halls; the light record holds places in the piece's own space
    host=[k for k,p in enumerate(N) if D[p[0]][0] in('airport_int2','cj_bag_reclaim')];L=collections.defaultdict(list);bx={k:world(N[k],g).reshape(-1,3) for k in host}
    for x,y,z,f in ceiling_lamps(d,N,g):
        q=np.array([x,y,z]);k=min(host,key=lambda k: np.linalg.norm(np.maximum(np.maximum(bx[k].min(0)-q,q-bx[k].max(0)),0)));L[k].append(bulb(tuple(((q-np.array(N[k][2:5]))@turn(N[k][5:9])).tolist()),z-f))
    ms=sorted({D[p[0]][0] for p in N}-set(json.load(open(B+'world.json'))['models']));old={D[p[0]][0] for p in N}-set(ms);say('also in the map',sorted(old))
    ms+=['air_shell0','air_shell1'];j=Kit('types_a',I);df=[]
    for m in ms:
        i=next((p[0] for p in N if D[p[0]][0]==m),None);lo,hi=box[m];n_='sa_'+m;x='air_shells' if i is None else OWN.get(D[i][1],D[i][1]);x='cj_airprt' if x=='air_changeme' else x
        df.append(dict(name=n_,texture_dictionary='0x%016X'%key64(dic(x) if x in dicts else NEUTRAL),lodDist=400.,hdTextureDist=60.,flags=maps.TYPE_FLAGS|0x10000,specialAttribute=0,bbMin=lo,bbMax=hi,bsCentre=[(u+v)/2 for u,v in zip(lo,hi)],
            bsRadius=math.dist(lo,hi)/2,physicsDictionary='0x%08X'%joaat(n_),assetType=maps.DRAWABLE))
    b=open(maps._types(j,'sa_types_airport.ityp',df),'rb').read();b,_=lights.carriers(b,{joaat('sa_'+D[N[k][0]][0]) for k in L},classes);open(OUT+'sa_types_airport.ityp.stored.rsc','wb').write(b)
    e=[]
    for p in N:
        m=D[p[0]][0];lo,hi=box[m];n_='sa_'+m;e.append(dict(archetype_word='0x%016X'%key64(n_),archetype_name32='0x%08X'%joaat(n_),position=(np.array(p[2:5])+MOVE).tolist(),rotation=list(p[5:9]),scaleXY=1.,scaleZ=1.,lodDist=400.,lodLevel='ORPHANHD',flags=0,tintValue=0,archetype_lodDist=400.,bbMin=lo,bbMax=hi))
    for k,(X,Y,Z,_) in BOX.items():
        m='air_shell%d'%k;lo,hi=box[m];n_='sa_'+m;e.append(dict(archetype_word='0x%016X'%key64(n_),archetype_name32='0x%08X'%joaat(n_),position=[sum(X)/2,sum(Y)/2,sum(Z)/2],rotation=[0.,0.,0.,1.],scaleXY=1.,scaleZ=1.,lodDist=400.,lodLevel='ORPHANHD',flags=0,tintValue=0,archetype_lodDist=400.,bbMin=lo,bbMax=hi))
    j=Kit('m_airport',I);base=dict(name='sa_airport',flags=0,contentFlags=maps.NEAR_MAP);inner,outer=maps._build(j,'alone',dict(base,entities=e));c=[(u+v)/2 for u,v in zip(*outer)];h=max((v-u)/2 for u,v in zip(*outer))+500
    maps._build(j,'out',dict(base,entities=e,entitiesExtents=inner,streamingExtents=[[u-h for u in c],[u+h for u in c]]));b=open(j.folder+'/out/sa_airport.stored.rsc','rb').read()
    b=lights.hang(b,[[k,int(e[k]['archetype_name32'],16),e[k]['position'],0,(0.,0.,0.),v] for k,v in sorted(L.items())],1.,classes);open(OUT+'sa_airport.stored.rsc','wb').write(b)
    json.dump(dict(models=ms,types=['sa_types_airport.ityp'],maps={'sa_airport':len(e)},dicts=sorted(x for x in dicts if x in('cj_airprt','cj_airprt2','cj_airprt3','airp_prop','air_shells',*OWN.values()))),open(B+'airport.json','w'));say('lamps',{D[N[k][0]][0]:len(v) for k,v in L.items()},'nearest to the map: y',round(inner[0][1]))
if __name__=='__main__' and sys.argv[1]=='map': step_map()
if __name__=='__main__' and sys.argv[1]=='models': step_models()
if __name__=='__main__' and sys.argv[1]=='look':
    d,N=pieces();g=Both();o=ceiling_lamps(d,N,g);print(len(o),'lamps; floors',collections.Counter(round(x[3]) for x in o),'height',collections.Counter(round(x[2]-x[3]) for x in o))
    for m in('airport_int2','airport_front','cj_bag_reclaim'):
        v=np.concatenate([world(p,g) for p in N if d['D'][p[0]][0]==m]).reshape(-1,3);print(m,(v.min(0)+MOVE).round(1),(v.max(0)+MOVE).round(1))
