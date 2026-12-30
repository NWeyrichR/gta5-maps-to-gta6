"""scenery.py: scenes for people beside San Andreas' footpaths and on its benches, as GTA VI's scenario regions, with the spawner area of each zone (pop.py first)
-> D:/SADLC/work/life/pop/new/reg/*, list new/scenes.json [(name in the pack, file)]"""
from pop import *
import scenes as vis,paths,numpy as np,functools
from walk import wk,OUT
SIDE=512.;BIG=1024.
n_,flags_,_=vis.load();FLAG={k:v.most_common(1)[0][0] for k,v in flags_.items()}
A32=lambda v: struct.unpack('<I',struct.pack('<f',v))[0]
@functools.lru_cache(maxsize=60)
def ground(i,j):
    """(polygons in cells of 4 m, wall edges in cells of 4 m) of one square of our walkable ground"""
    f=OUT+'%d_%d'%(i,j)
    if not os.path.exists(f): return None
    q=wk.File(open(f,'rb').read());c=collections.defaultdict(list);w=collections.defaultdict(list)
    for k in range(q.proper):
        a=q.at(k);xs=[p[0] for p in a];ys=[p[1] for p in a]
        for u in range(int(min(xs)//4),int(max(xs)//4)+1):
            for v in range(int(min(ys)//4),int(max(ys)//4)+1): c[u,v].append(a)
        for e,(p,r) in enumerate(zip(a,a[1:]+a[:1])):
            if q.ways(k)[e][3]&wk.COVER_EDGE and math.dist(p,r)>.9: w[int((p[0]+r[0])/2//4),int((p[1]+r[1])/2//4)].append((p,r))
    return c,w
sq=lambda x,y: ground(int((x+wk.FAR)//wk.SIDE),int((y+wk.FAR)//wk.SIDE))
def floor(x,y,z,reach=1.6):
    """height of our ground here, near z; None where nobody can stand"""
    g=sq(x,y);best=None
    for a in (g[0].get((int(x//4),int(y//4)),()) if g else ()):
        if all((q[0]-p[0])*(y-p[1])-(q[1]-p[1])*(x-p[0])>=-1e-3 for p,q in zip(a,a[1:]+a[:1])):
            p,q,r=(np.array(v) for v in a[:3]);n=np.cross(q-p,r-p)
            if abs(n[2])<1e-6: continue
            h=p[2]-((x-p[0])*n[0]+(y-p[1])*n[1])/n[2]
            if abs(h-z)<reach and(best is None or abs(h-z)<abs(best-z)): best=h
    return best
def solids():
    """upright triangles of the collision, by cells of 8 m"""
    f=L+'walls.pickle'
    if os.path.exists(f): return pickle.load(open(f,'rb'))
    t=np.concatenate([q[3] for q in pickle.load(open(W+'whole/colsoup.pickle','rb'))]).astype(float);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(n,axis=1);k=(l>1e-3)&(np.abs(n[:,2])<.12*l);t,n=t[k],(n[k].T/l[k]).T
    c=collections.defaultdict(list);lo=np.floor(t[:,:,:2].min(1)/8).astype(int);hi=np.floor(t[:,:,:2].max(1)/8).astype(int)
    for i in range(len(t)):
        for u in range(lo[i,0],hi[i,0]+1):
            for v in range(lo[i,1],hi[i,1]+1): c[u,v].append(i)
    r=t,n,{k:np.array(v,np.int32) for k,v in c.items()};pickle.dump(r,open(f,'wb'));return r
TRI=NOR=CELL=None
def hit(o,d,ids,far):
    """(distance, triangle) of the first one a level ray meets"""
    t=TRI[ids];e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];p=np.cross(d,e2);q=(e1*p).sum(1);ok=np.abs(q)>1e-9;q=np.where(ok,q,1);s=o-t[:,0];u=(s*p).sum(1)/q;r=np.cross(s,e1);v=(r@d)/q;w=(e2*r).sum(1)/q;ok&=(u>=0)&(v>=0)&(u+v<=1)&(w>.02)&(w<far)
    if not ok.any(): return None
    i=np.where(ok,w,9e9).argmin();return w[i],ids[i]
def wall(x,y,z,far=6.):
    """(place in front of the nearest upright wall that is solid from the hip to the shoulders and wide enough, heading away from it)"""
    global TRI,NOR,CELL
    if TRI is None: TRI,NOR,CELL=solids()
    c=[CELL[k] for u in range(int((x-far)//8),int((x+far)//8)+1) for v in range(int((y-far)//8),int((y+far)//8)+1) if (k:=(u,v)) in CELL]
    if not c: return None
    ids=np.unique(np.concatenate(c));best=None
    for i in range(24):
        d=np.array([math.cos(i*math.pi/12),math.sin(i*math.pi/12),0.]);a=hit(np.array([x,y,z+1.2]),d,ids,far)
        if a and(best is None or a[0]<best[0]): best=(*a,d)
    if not best: return None
    n=NOR[best[1]].copy();n[2]=0;n/=np.linalg.norm(n);n=-n if n@best[2]>0 else n;m=np.array([x,y,0])+best[2]*best[0];side=np.array([-n[1],n[0],0]);at=m+n*.8
    for dz in(.5,1.4):
        for k in(-.45,0,.45):
            a=hit(np.array([at[0]+side[0]*k,at[1]+side[1]*k,z+dz]),-n,ids,1.2)
            if not a or abs(a[0]-.8)>.12: return None
    p=m+n*.32;h=floor(at[0],at[1],z);return None if h is None or abs(h-z)>.8 else ((p[0],p[1],h),head(n[0],n[1]))
head=lambda dx,dy: math.degrees(math.atan2(-dx,dy))
# nobody sits on the ground or the kerb beside the paths (the user's wish of 2026-12-28): only on benches
CITY={'talk':26,'stand_smoke':14,'lean_wall_back':16,'stand_drink':7,'stand_wait':8,'stand_armscrossed':9,'stand_clean_window':2,'stand_stretch':2,'stand_mop_floor':1}
GREEN={'talk':24,'stand_smoke':10,'stand_drink':8,'stand_stretch':14,'stand_leafblower':6,'stand_binoculars':6,'stand_armscrossed':6,'lean_wall_back':6}
POOR={'talk':28,'stand_smoke':18,'lean_wall_back':18,'stand_drink':12,'stand_drink_drunk':4,'stand_armscrossed':10}
FIELD={'talk':20,'stand_smoke':20,'stand_rake':8,'stand_inspect':12,'stand_armscrossed':14,'stand_drink':8,'lean_wall_back':10}
KIND=lambda t: GREEN if t in(8,10,15,17) else POOR if t in(6,7,11,18) else FIELD if t in(1,3) else CITY
WALLS={'lean_wall_back','stand_clean_window'}
for k in {k for d in(CITY,GREEN,POOR,FIELD) for k in d}-{'talk'}: assert joaat(k) in n_,k
def benches():
    import whole
    d=whole.data();D,P=d['D'],d['P'];M=pickle.load(open(L+'attract.pickle','rb'));o=[]
    for p in P:
        if p[1]&0xFF or p[0] not in D: continue
        for k,at,dr,_ in M.get(D[p[0]][0],()):
            if k!=1: continue
            R=whole.turn(p[5:9]);w=R@np.array(at)+np.array(p[2:5])+MOVE;f=R@np.array(dr[6:9]) if False else R@np.array(dr[0:3]);o.append((tuple(w),f,D[p[0]][0]))
    return o
def main():
    Z,O=pickle.load(open(N+'zones.pickle','rb'));S=sets();C=cycle();R=random.Random(1992);out=[];miss=collections.Counter()
    Z=[(n,[a+b for a,b in zip(lo,MOVE)],[a+b for a,b in zip(hi,MOVE)],t,g,c,r) for n,lo,hi,t,g,c,r in Z]
    if 'vizone' in sys.argv: Z.append(('VITEST',[1700.,950.,-20.],[2200.,1400.,150.],0,None,0,15))        # study: one of our zones over Vice City
    byarea=sorted(Z,key=lambda z:(z[2][0]-z[1][0])*(z[2][1]-z[1][1]))
    def zone(x,y): return next((z for z in byarea if z[1][0]<=x<=z[2][0] and z[1][1]<=y<=z[2][1]),None)
    def who(z):
        t,g,c,ra=z[3:];w=collections.Counter()
        if t==ARMY: return 'sa_army'
        for q in C[t][3:10]:
            for i,s in enumerate(q['shares']):
                if s and setname(GROUPS[i],c,ra) in S: w[setname(GROUPS[i],c,ra)]+=s
        if g is not None and sum(w.values()): w['sa_gang%d'%g]=sum(w.values())*(.6 if t==7 else .3)
        if not w: w['sa_anybody']=1
        return R.choices(list(w),list(w.values()))[0]
    import roadnet;lanes=roadnet.carriageway(MOVE)
    def put(kind,set_,at,h):
        if lanes(*at): miss['on the road']+=1                       # San Andreas' footpaths cross its streets
        else: out.append((kind,set_,*at,h))
    for at,f,m in benches():
        z=zone(at[0],at[1]);h=floor(at[0],at[1],at[2]-.4,2.)
        if h is None:                                                 # the bench itself is no ground: the ground beside it
            h=next((v for v in(floor(at[0]+a,at[1]+b,at[2]-.4,1.2) for a,b in((.8,0),(-.8,0),(0,.8),(0,-.8),(1.3,0),(0,1.3),(-1.3,0),(0,-1.3))) if v is not None),None)
        if z is None or h is None: miss['bench']+=1;continue
        put(R.choice(('sit_bench','sit_bench','sit_bench_bored','sit_bench_drink','sit_bench_smoke')),who(z),(at[0],at[1],h+.5),head(f[0],f[1]))                        # the point of a bench is the seat: 0.50 m over the ground in VI (on the ground they sit on the ground)
    crowd=collections.Counter();b0=len(out);_,people,_=paths.load();left=0.
    for k,q in people.items():
        for l in q['links']:
            if l not in people or l<k or q['flags']&1<<7: continue
            a,b=(np.array(v)+MOVE for v in(q['at'],people[l]['at']));d=math.dist(a[:2],b[:2]);s=left
            while s<d:
                x,y,zz=a+(b-a)*(s/d);z=zone(x,y);s+=R.uniform(16,40)*(1. if z and z[3] not in(1,3) else 2.5)
                if z is None: continue
                dx,dy=(b-a)[:2]/d;side=R.choice((-1,1))*(max(q['width'],1.)+R.uniform(.2,1.4));x,y=x-dy*side,y+dx*side;K=KIND(z[3]);t=R.choices(list(K),list(K.values()))[0]
                if t in WALLS:
                    w=wall(x,y,zz)
                    if w: put(t,who(z),w[0],w[1] if t!='stand_clean_window' else w[1]+180);continue
                    miss['wall']+=1;t='stand_smoke'
                g=floor(x,y,zz)
                if g is None: miss['ground']+=1;continue
                if t=='talk':
                    set_=next((q for q in(who(z) for _ in range(6)) if q+'_part1' in S),'sa_anybody');parts=[q for q in('%s_part%d'%(set_,i) for i in range(5)) if q in S];m=min(R.choice((2,2,2,3,3,3,4,4,5)),max(len(parts),1));crowd[m]+=1;r=.55+.12*m;w0=R.uniform(0,6.28);c=[(x+r*math.cos(w0+6.283*i/m),y+r*math.sin(w0+6.283*i/m)) for i in range(m)];hs=[floor(*p,g,.4) for p in c]
                    if None in hs or m<2: miss['room to talk']+=1;put('stand_wait',set_,(x,y,g),head(dy*side,-dx*side));continue
                    for part,p,v in zip(R.sample(parts,m),c,hs): put(R.choice(('stand_generic','stand_generic','stand_smoke','stand_drink','stand_armscrossed')),part,(*p,v),head(x-p[0],y-p[1]))
                else: put(t,set_:=who(z),(x,y,g),head(dy*side,-dx*side)+R.uniform(-25,25))
            left=s-d
    import bases;out+=bases.guards(floor,lanes,head);bases.camera_maps()
    print('groups talking, by size',dict(crowd));print('benches',b0,'beside paths',len(out)-b0,'left out',dict(miss));print(collections.Counter(p[0] for p in out).most_common())
    import cars
    import patrol
    patrol.points(zone);cars.parked_maps(cars.places(zone,floor),FLAG[joaat('world_vehicle_empty')])
    cell=collections.defaultdict(list)
    for p in out: cell[int(p[2]//SIDE),int(p[3]//SIDE)].append(p)
    os.makedirs(N+'reg',exist_ok=True);T_=open(piece('region-with-hours.bin'),'rb').read();vs,va,vl,vm=(open(piece(f),'rb').read() for f in('vi-shape.bin','vi-area.bin','vi-layer.bin','vi-layer-list.bin'));rows=[];big=collections.defaultdict(list)
    OWN='sa_americas'
    def save(n,b): f=N+'reg/'+n.replace('/','_')+'.bin';open(f,'wb').write(b if b[:4]==b'PSIN' else vi_body.stored([b]));rows.append((n,f))
    k=0
    for (i,j),ps in sorted(cell.items()):
        n='spr_sa_%d_%d'%(i+10,j+10);rec=[]
        for p in ps: rec.append(points.record(dict(name='%s_%d'%(n,k),type='0x%08X'%joaat(p[0]),set='0x%08X'%joaat(p[1]),flags=FLAG[joaat(p[0])],x=p[2],y=p[3],z=p[4],heading=p[5]),(0,0,0)));k+=1
        b=regions.region(n,rec,T_);assert len(regions.read(b)[1])==len(ps);save(n,b);big[int(i*SIDE//BIG),int(j*SIDE//BIG)].append((n,*regions.box([p[2:5] for p in ps])))
    keys=list(big);near=collections.defaultdict(list)
    for z in Z:                                                       # each zone's area goes into the shape file nearest to its middle
        m=(z[1][0]+z[2][0])/2,(z[1][1]+z[2][1])/2;near[min(keys,key=lambda q: math.dist(m,((q[0]+.5)*BIG,(q[1]+.5)*BIG)))].append(z)
    files=[];spots_=[]
    def bare(d):
        """the shape file without its regions, ready to take areas: GTA VI keeps the two apart, in layers of two kinds"""
        keep=[[k,b''] for k in(regions.BOX,regions.NODE,regions.REFERENCES)];root=next(x for k,x in d.blocks if k==regions.SHAPES)
        d.blocks=keep+[[regions.SHAPES,root[:0x10]+struct.pack('<IIQ',0,0,2)+root[0x20:]]];d.root=4;return d
    for q in sorted(big):
        n='sa_%d_%d'%(q[0]+5,q[1]+5);b=regions.shapes(vs,OWN,n,big[q]);assert len(regions.shape_boxes(b))==len(big[q]);save(OWN+'/scenario_regions/'+n,b);files.append((n,list(big[q])))
        if not near[q]: continue
        n='areas_%d_%d'%(q[0]+5,q[1]+5);d=bare(regions.parse(b));boxes=[]
        for z in near[q]:
            lo,hi=z[1],z[2];mid=[(a+b)/2 for a,b in zip(lo,hi)];half=[(b-a)/2 for a,b in zip(lo,hi)];mid[2]=(-30+max(hi[2],230))/2;half[2]=max(hi[2],230)-mid[2];a='sa_area_%s_%d'%(z[0].lower(),Z.index(z))
            spawner.put(d,va,a,joaat(OWN+'/'+a),mid,half,[spawner.Entry(spawner.KINDS['humans'],next((int(v[7:],16) for v in sys.argv if v.startswith('vilist=')),None) or joaat(O[z[3:]]))]);boxes.append((a,mid,half))
        b=regions.build(d);assert len(spawner.read(b))==len(near[q]) and not regions.shape_boxes(b);save(OWN+'/default/'+n,b);spots_.append((n,boxes))
    def traffic(lo,hi):
        """the area in which vehicles come by themselves. GTA VI has one for its whole world (default/trains, a box that ends at x = 3644: east of it no car came), ours is the same with a box of our own and more cars"""
        d=regions.parse(open(piece('vi-traffic.bin'),'rb').read());B_={k:i for i,(k,_) in enumerate(d.blocks)};r=bytearray(d.blocks[d.root-1][1]);_,n,ref=struct.unpack_from('<IIQ',r,0x10);b=B_[regions.NODE];x=d.blocks[b][1]
        k=next(i for i in range(n) if struct.unpack_from('<I',x,i*0xE0+0x10)[0]==0x90219C98);node=bytearray(x[k*0xE0:][:0xE0]);struct.pack_into('<II',node,0x10,joaat(OWN+'/traffic'),regions._id(OWN,'traffic'));shape,=struct.unpack_from('<Q',node,0x18);kinds=struct.unpack_from('<I',node,0x24)[0]
        where,=struct.unpack_from('<Q',node,0x28);refs=[struct.unpack_from('<Q',d.blocks[(where&0xFFFFF)-1][1],(where>>20)+8*i)[0] for i in range(kinds)]
        q=(shape&0xFFFFF)-1;f=bytearray(d.blocks[q][1]);mid=[(u+v)/2 for u,v in zip(lo,hi)];half=[(v-u)/2 for u,v in zip(lo,hi)];struct.pack_into('<8f',f,(shape>>20)+0x10,*mid,mid[0],*half,half[0]);d.blocks[q][1]=bytes(f)
        for w in refs:
            c=(w&0xFFFFF)-1
            if d.blocks[c][0]==0x1B317E14: e=bytearray(d.blocks[c][1]);assert abs(struct.unpack_from('<f',e,(w>>20)+8)[0]-.75)<1e-6;struct.pack_into('<f',e,(w>>20)+8,1.);d.blocks[c][1]=bytes(e)
        d.blocks[b][1]=bytes(node);struct.pack_into('<IIQ',r,0x10,1,1,ref&0xFFFFF);d.blocks[d.root-1][1]=bytes(r);return regions.build(d)
    save(OWN+'/default/traffic',traffic((-1500.,2300.,-200.),(5500.,8900.,1500.)))
    import law
    lb,lo_=law.law(OWN);save(OWN+'/default/law',lb);spots_.append(('law',lo_))                              # whose land it is: without this nobody is ever wanted
    lb,lo_=bases.areas(OWN);save(OWN+'/default/bases',lb);spots_.append(('bases',lo_))
    def named(name,f,*a):
        old=regions.LAYER_NAME;regions.LAYER_NAME=name
        try: return f(*a)
        finally: regions.LAYER_NAME=old
    ld=regions.parse(named('default',regions.layer,vl,OWN,spots_+[('traffic',[('traffic',(0.,0.,0.),(1.,1.,1.))])]));q=bytearray(ld.blocks[0][1]);q[-0x38:]=bytes(0x38);ld.blocks[0][1]=bytes(q)      # the last one is always loaded: no kind, no box, no range
    save(OWN+'/default',regions.build(ld))
    l1,l2=(regions.parse(named(n,regions.layer_list,vm,OWN)) for n in('scenario_regions','default'))
    r2=struct.pack('<4I',0,0x2E7B396A,0xFFFFFFFF,1)+l2.blocks[0][1][0x10:]      # the kind of layer whose spawner areas the game uses (VI's own "default")
    l1.blocks[0][1]=l1.blocks[0][1]+r2;l1.blocks[1][1]=l1.blocks[1][1][:0x10]+struct.pack('<HH',2,2)+l1.blocks[1][1][0x14:];both=regions.build(l1)
    save(OWN+'/scenario_regions',regions.layer(vl,OWN,files));save(OWN+'/layermanifest',both);json.dump(rows,open(N+'scenes.json','w'));print(len(rows),'files;',len(files),'shape files;',sum(map(len,near.values())),'areas')
if __name__=='__main__': main()
