"""cars.py: the cars of San Andreas' streets, from GTA VI's own of the period. The game itself knows each model's year (VEHICLE::_GET_VEHICLE_YEAR_FROM_MODEL; work/life/vehicle_years.json): a civil
car made after 1995 never appears. -> pop/new/sa_vehsets, sa_vehscen: VI's lists of vehicles with those models exchanged, and lists of ours for parked cars (sa_parked, sa_parked_poor, sa_parked_rich, sa_parked_bike)
places(): where San Andreas parks cars: its map's car generators and those its script makes, with more beside them in car parks; police, fire engines and ambulances at their stations"""
from pop import *
YEAR=1995                                                                                                            # the user's limit since 2026-12-28 (San Andreas plays in 1992)
A={int(k):(c,y,n) for k,(c,y,n) in json.load(open(L+'vehicle_years.json')).items()}
ROAD=lambda c: bool(c) and (c.startswith('cars_') or c in('vans','motorbikes','trucks','bus'))
OLD={k:c for k,(c,y,n) in A.items() if ROAD(c) and y and 1945<y<=YEAR}
def like(c):
    """period models for one of this trade; trades without any (buses) keep their own oldest"""
    m=sorted(k for k,q in OLD.items() if q==c)
    if m: return m
    if c in('bus','trucks','motorbikes','vans'): return [min((k for k,q in A.items() if q[0]==c and q[1]),key=lambda k:A[k][1])]
    pool={'cars_suv':('cars_off-road','cars_pickup'),'cars_luxury':('cars_sedan','cars_coupe'),'cars_convertible':('cars_classic','cars_coupe'),'cars_electric':('cars_compact','cars_coupe')}.get(c,('cars_sport','cars_sport-classic','cars_coupe'))
    return sorted(k for k,q in OLD.items() if q in pool)
ITEM='''        <Item>
          <Name value="%d"/>
          <hash_40B6E5B9/>
          <hash_18514390 value="%s"/>
          <hash_6A8114D8>0x0</hash_6A8114D8>
          <hash_2AC86024/>
          <hash_4317C891/>
          <ProfileId/>
          <ProfileTags/>
          <Balances/>
        </Item>
'''
CUSTOM='hash_54c819100a6480bb'                                                                                    # vehiclemodelsets_custom: the lists that the police's dispatch asks for (data/dispatch: unit -> vehicle group -> list)
SETS=r'    <Item type="CAmbientVehicleModelSet">\n.*?\n    </Item>\n';ENTRY=r'        <Item>\n          <Name value="(\d+)"/>.*?\n        </Item>\n'
STANIER=0xbf0a70c52349c98f;BUILD='6173E1B9';PICKUP=0x9f29df31fb88898f                                                                          # Vapid Stanier G2 with VI's own police paint and lights: the closest to San Andreas' patrol car
def POLICE():
    x=open(L+'xml/%s.xml'%CUSTOM,encoding='utf-8').read();return next(m[0] for m in re.finditer(ENTRY,x,re.S) if int(m[1])==STANIER and 'hash_'+BUILD in m[0])
def dispatch():
    """every ordinary patrol car that is sent becomes the same one; vans, water, air and army stay"""
    x=open(L+'xml/%s.xml'%CUSTOM,encoding='utf-8').read();d=open(L+'xml/hash_586c77e333575b43.xml',encoding='utf-8').read();U=set(re.findall(r'<hash_EE482379>(\S+?)<',d));car=POLICE();n=[]
    def one(m):
        name=re.search('<Name>(.*?)</Name>',m[0])[1];k=[A.get(int(q[1]),(None,))[0] for q in re.finditer(ENTRY,m[0],re.S)]
        if name not in U or not k or not all(c in('cars_sedan','cars_muscle','cars_suv','cars_pickup') for c in k): return m[0]
        if not re.search(r'<hash_F9639B06>',m[0]): return m[0]                                                       # without a build of its own: no police car
        n.append(name);i=[q for q in re.finditer(ENTRY,m[0],re.S)];return m[0][:i[0].start()]+car+m[0][i[-1].end():]
    # most lists have no build of their own for the police: a tag, POLICE, gives paint and lights. Modern road cars among them become the same patrol car, pickups VI's own police pickup of 1995
    pick=next(m[0] for m in re.finditer(ENTRY,x,re.S) if int(m[1])==PICKUP and '<Item>POLICE</Item>' in m[0]);t=collections.Counter()
    def tagged(m):
        c,y,_=A.get(int(m[1]),(None,None,None))
        if not (c or '').startswith('cars_') or not y or y<=YEAR or '<Item>POLICE</Item>' not in m[0]: return m[0]
        t[c]+=1;w=re.search(r'\n          <hash_18514390 value="[^"]+"/>',m[0]);new=pick if c=='cars_pickup' else car;return re.sub(r'\n          <hash_18514390 value="[^"]+"/>',lambda _:w[0],new,count=1) if w else new
    def detectives(m): return re.sub(ENTRY,lambda e:'',m[0],flags=re.S).replace('<hash_B6B16457>\n','<hash_B6B16457>\n'+car,1) if '<Name>hash_190EC688</Name>' in m[0] else m[0]
    x=re.sub(ENTRY,tagged,x,flags=re.S);x=re.sub(SETS,detectives,x,flags=re.S);print('tagged',dict(t))
    x=re.sub(SETS,one,x,flags=re.S);open(N+'sa_vehcustom.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',N+'sa_vehcustom.xml',N+'sa_vehcustom','--like',L+'pop/'+CUSTOM);print('patrol cars in',len(n),'lists',n)
def write():
    print('period models',len(OLD),collections.Counter(OLD.values()).most_common());n=collections.Counter();R=random.Random(1992)
    def swap(m):
        k=int(m[1]);c,y,_=A.get(k,(None,None,None))
        if not ROAD(c): n['kept']+=1;return m[0]
        w=re.search(r'<hash_18514390 value="([^"]+)"',m[0]);n['exchanged']+=1;return ITEM%(k if k in OLD else R.choice(like(c)),w[1] if w else '1.0')
    park=lambda *c: [k for k,q in OLD.items() if q in c and k not in LONG]
    one=lambda *q: [int(k,16) for k in q]
    LONG={0x071f190f26c024cc,0x21d5061307a28edc}                                                                     # motor homes: longer than a bay, one stood with its nose on a wall
    OWN={'sa_parked':park('cars_sedan','cars_coupe','cars_compact','cars_classic','cars_muscle','cars_pickup','vans'),'sa_parked_poor':park('cars_muscle','cars_custom','cars_pickup','cars_sedan','cars_classic','vans'),
         'sa_parked_rich':park('cars_sport','cars_sport-classic','cars_sedan','cars_coupe','cars_classic','cars_convertible'),'sa_parked_bike':park('motorbikes'),'sa_parked_truck':park('trucks'),
         # services: the oldest VI has of each (its only ambulance is of 2002, its only fire engine of 2007)
         'sa_parked_police':[],'sa_parked_fire':one('9f174535f0776a5b'),'sa_parked_ambulance':one('4987c27afc041e6d'),'sa_parked_army':one('4f973e5e23201eb3'),'sa_parked_bus':one('49bcb0cd2d5cee43'),
         # what stands in the bases and on the airfields: VI's Rhino; its P-996 LAZER for the Hydra, Valkyrie for the Hunter, Cargobob for the Leviathan
         'sa_parked_tank':one('833f7939ecb6a4e3'),'sa_parked_jet':one('6c0088be0b1440a1'),'sa_parked_gunship':one('8be72b3190f3264e'),'sa_parked_cargobob':one('27169b29eb40b641'),'sa_parked_polmav':one('58fc7079f9a30aba'),
         'sa_parked_heli':one('964e35f77d2e6f77'),'sa_parked_shamal':one('a12d0adfb58e0bc1'),'sa_parked_plane':one('67a1cbfe0addfd54','a44599a225b944ee')}
    def plain(m):
        """lists of road cars name no driver, passengers or trailer of their own: the people of the place drive"""
        if not any(ROAD(A.get(int(k),(None,))[0]) for k in re.findall(r'^          <Name value="(\d+)"',m[0],re.M)): return m[0]
        n['lists cleared']+=1;return re.sub(r'\n      <(DriverGroup|ShotgunGroup|PassengerGroup|TrailerModelSet|PassengerData)>[^<]*</\1>',r'\n      <\1/>',m[0])
    for src,out in(('hash_353fcb29cf699413','sa_vehsets'),('hash_c76f024e19456701','sa_vehscen')):
        x=open(L+'xml/%s.xml'%src,encoding='utf-8').read();x=re.sub(r'        <Item>\n          <Name value="(\d+)"/>.*?\n        </Item>\n',swap,x,flags=re.S)
        x=re.sub(r'    <Item type="CAmbientVehicleModelSet">\n.*?\n    </Item>\n',plain,x,flags=re.S)
        if out=='sa_vehsets':                                                                                       # police on patrol comes out of the traffic itself, wherever the game puts it; plugin/src/patrol.rs gives it its crew and thins it by district
            y=open(L+'xml/%s.xml'%CUSTOM,encoding='utf-8').read();bike=re.search(ENTRY,re.search(r'    <Item type="CAmbientVehicleModelSet">\n      <Name>hash_5F50A0C9</Name>.*?\n    </Item>\n',y,re.S)[0],re.S)[0]
            weigh=lambda e,v: re.sub(r'<hash_18514390 value="[^"]+"/>','<hash_18514390 value="%.2f"/>'%v,e,count=1)
            def beat(m):
                k=[A.get(int(q),('?',))[0] or '?' for q in re.findall(r'^          <Name value="(\d+)"',m[0],re.M)]
                if len(k)<5 or sum(c in('cars_sedan','cars_coupe','cars_muscle','cars_suv','cars_pickup','cars_classic','cars_compact') for c in k)<.8*len(k): return m[0]
                n['lists with police']+=1;return m[0].replace('      </hash_B6B16457>',weigh(POLICE(),.16*len(k))+weigh(bike,.08*len(k))+'      </hash_B6B16457>',1)
            x=re.sub(SETS,beat,x,flags=re.S)
        if out=='sa_vehscen':
            one=re.search(r'    <Item type="CAmbientVehicleModelSet">\n.*?\n    </Item>\n',x,re.S)[0];tail=one[one.index('      </hash_B6B16457>'):]
            for a,m in OWN.items(): print(a,len(m))
            new=''.join('    <Item type="CAmbientVehicleModelSet">\n      <Name>%s</Name>\n      <hash_B6B16457>\n%s%s'%(h(a),''.join(ITEM%(k,'1.0') for k in m) or POLICE(),tail) for a,m in OWN.items());x=x.replace('  </hash_07A0526C>',new+'  </hash_07A0526C>',1)
        open(N+out+'.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',N+out+'.xml',N+out,'--like',L+'pop/'+src);print(out,os.path.getsize(N+out),'was',os.path.getsize(L+'pop/'+src))
    print(n)
ROLE={'police':('copcarla','copcarsf','copcarvg','copcarru','enforcer','fbiranch','fbitruck','copbike'),'fire':('firetruk','firela'),'ambulance':('ambulan',),'army':('barracks','patriot','flatbed'),'tank':('rhino',),'bus':('bus','coach'),
      'truck':('petro','linerun','rdtrain','packer','cement','mule','benson','yankee','boxville','dft30','dumper','utility','securica')}
AIR={'hydra':'jet','hunter':'gunship','cargobob':'cargobob','leviathn':'cargobob','polmav':'polmav','maverick':'heli','sparrow':'heli','raindanc':'heli','shamal':'shamal','dodo':'plane','beagle':'plane','rustler':'plane','cropdust':'plane','stunt':'plane'}
STATIONS=[(x,y,40) for x,y in((-217,979),(-1395,2640),(-2161,-2385),(627,-571))]+[(1565,-1685,75),(-1615,680,75),(2275,2450,80)]    # police: Fort Carson, El Quebrados, Angel Pine, Dillimore, Los Santos, San Fierro, Las Venturas
FIRE=[(1752,-1455,60),(-2057,60,50),(1750,2050,70)];HOSPITAL=[(1178,-1330,50),(2034,-1420,50),(-2640,600,40),(1607,1835,45)]
def places(zone,floor):
    """[(set, x, y, z, heading)] in our world: San Andreas' own places for parked cars (the map's and those its script makes), each with VI's car of the same trade; car parks get more of the same beside them"""
    from sa import Img;import paths
    g=Img(G+'models/gta3.img');C=[]
    for n in g.d:
        if n.endswith('.ipl'):
            b=g.get(n);q=struct.unpack_from('<19I',b);C+=[struct.unpack_from('<4fi',b,q[15]+48*i) for i in range(q[5])]
    n0=len(C);b=open(G+'data/script/main.scm','rb').read()
    for m in re.finditer(rb'\x4b\x01'+rb'\x06(....)'*4,b,re.S):                                                 # 014B: a car generator of the script: place, heading in degrees, model
        x,y,z,a=(struct.unpack('<f',v)[0] for v in m.groups());o=m.end();k=struct.unpack_from('<b',b,o+1)[0] if b[o]==4 else struct.unpack_from('<h',b,o+1)[0] if b[o]==5 else None
        if k is not None and abs(x)<3000 and abs(y)<3000 and -10<z<500: C.append((x,y,z,math.radians(a),k))
    kind={}
    for l in read('vehicles.ide').split('\n'):
        q=[v.strip() for v in l.split(',')]
        if len(q)>8 and q[0].isdigit(): kind[int(q[0])]=(q[1].split()[0],q[3])
    cars,_,_=paths.load();lane=collections.defaultdict(list)
    for v in cars.values():
        p=[c+o for c,o in zip(v['at'],MOVE)]
        for m in v['links']:
            if m in cars:
                q=[c+o for c,o in zip(cars[m]['at'],MOVE)];n=max(1,int(math.dist(p,q)//2))
                for i in range(n+1): t=[c+(e-c)*i/n for c,e in zip(p,q)];lane[int(t[0]//10),int(t[1]//10)].append(t)
    road=lambda x,y,z,d: any(math.dist((x,y),t[:2])<d and abs(z-t[2])<3 for i in(-1,0,1) for j in(-1,0,1) for t in lane.get((int(x//10)+i,int(y//10)+j),()))
    out=[];miss=collections.Counter();count=collections.Counter();cell=collections.defaultdict(list);R=random.Random(7);inside=lambda x,y,A: any(math.dist((x,y),a[:2])<a[2] for a in A)
    def free(x,y,z,d): return all(math.dist((x,y,z),p)>=d for i in(-1,0,1) for j in(-1,0,1) for p in cell[int(x//8)+i,int(y//8)+j])
    def put(s,x,y,z,a): out.append((s,x,y,z,a));cell[int(x//8),int(y//8)].append((x,y,z));count[s]+=1
    def group(x,y):
        z=zone(x,y);t=z[3] if z else 3;return 'sa_parked_poor' if t in(6,7,11,18,1) else 'sa_parked_rich' if t in(4,14,15,17) else 'sa_parked'
    seeds=[];lot=set();import pickle
    BY=pickle.load(open(L+'bays.pickle','rb'));bc=collections.defaultdict(list)                                       # bays.py: the painted bays
    for b in BY: bc[int(b[0]//8),int(b[1]//8)].append(b)
    def sit(b,h):
        """in the middle of a bay, straight with its lines, nose to the side that is nearer to heading h"""
        d=b[3] if abs((h-b[3]+180)%360-180)<=90 else b[3]+180;return b[0]+R.uniform(-.08,.08),b[1]+R.uniform(-.08,.08),b[2],math.radians(d+R.gauss(0,.7))
    def bay(x,y,z,h):
        q=[(math.dist((x,y),b[:2]),b) for i in(-1,0,1) for j in(-1,0,1) for b in bc.get((int(x//8)+i,int(y//8)+j),()) if abs(b[2]-z)<1.5];q=min(q,key=lambda v:v[0],default=None);return sit(q[1],h) if q and q[0]<4.5 else None
    for x,y,z,a,k in C:
        n,t=kind.get(k,('','car'));role=next((r for r,m in ROLE.items() if n in m),None)
        role=AIR.get(n,role)
        if t not in('car','bike','mtruck') and role not in AIR.values(): miss['boats, aircraft, trailers']+=1;continue
        if role is None and k<0: role='police' if inside(x,y,STATIONS) else 'fire' if inside(x,y,FIRE) else None
        x,y,z=x+MOVE[0],y+MOVE[1],z+MOVE[2];q=floor(x,y,z,3.)
        if q is None: q=z;miss['height of San Andreas kept']+=1
        if not free(x,y,q,2.): miss['twice']+=1;continue
        s='sa_parked_'+role if role else 'sa_parked_bike' if t=='bike' else group(x,y);b=bay(x,y,q,math.degrees(a)) if t!='bike' else None
        if b: x,y,q,a=b
        if b and not free(x,y,q,2.): miss['twice']+=1;continue
        lot|={len(seeds)} if b else set();put(s,x,y,q,math.degrees(a));seeds.append((s,x,y,q,a,role,t))
    n1=len(out)
    for b in BY:                                                                                                       # the other bays of all car parks, a little under half of them
        if R.random()>.45 or not free(*b[:3],2.3): continue
        c=[v for v in seeds if v[5] and math.dist(b[:3],v[1:4])<22 and v[5] in('police','ambulance','army')];s_=c[0][0] if c else group(b[0],b[1])
        if s_ in('sa_parked_ambulance','sa_parked_army'): s_=group(b[0],b[1])
        g_=floor(b[0],b[1],b[2],1.)
        if g_ is None: miss['bay without ground']+=1;continue
        x,y,z,h=sit((b[0],b[1],g_,b[3]),R.choice((0,180)));put(s_,x,y,z,math.degrees(h))
    n_bays=len(out)-n1
    import bases
    in_base=lambda x,y: any(q[0]<=x-MOVE[0]<=q[2] and q[1]<=y-MOVE[1]<=q[3] for v in bases.BASES.values() for q in v[0])     # San Andreas has a single Rhino under the bridge at Grove Street: rows of tanks only in the bases
    for k_,(s,x,y,z,a,role,t) in enumerate(seeds):                                                                            # more beside it, as far as the ground is free and level and no lane is near
        if role!='jet' and t!='car' or role in('army','bus','truck') or k_ in lot or not role or role=='tank' and not in_base(x,y): continue                                   # elsewhere they came to stand on pavements and lanes
        w,most=(4.,2) if role in('fire','ambulance') else (5.,2) if role=='tank' else (14.,1) if role=='jet' else (3.1,4);f=(-math.sin(a),math.cos(a));r=(f[1],-f[0])
        for side in(-1,1):
            h=z
            for i in range(1,most+1):
                u,v=x+r[0]*w*i*side,y+r[1]*w*i*side;l=3.8 if role in('fire','tank','jet') else 2.4;q=[floor(u+f[0]*c+r[0]*e,v+f[1]*c+r[1]*e,h,.5) for c in(-l,0,l) for e in(-.95,.95)]+[floor(u-r[0]*side*w/2,v-r[1]*side*w/2,h,.5)]
                if None in q or max(q)-min(q)>.1 or road(u,v,h,5.): break
                h=sum(q)/len(q)
                if not free(u,v,h,w-.3): break
                if role or R.random()<.75: put(s,u,v,h,math.degrees(a)+R.uniform(-2,2))
    print('parked cars: from the map',n0,'script',len(C)-n0,'-> placed',n1,'; in painted bays',n_bays,'; beside them',len(out)-n1-n_bays,dict(count),'; notes',dict(miss));return out
def parked_maps(rows,flags,side=1000.):
    """parked cars stand in map data, as VI's own maps sea_cargo_02 and tr_cal_06 hold them: small maps with nothing but their points. In a region file nobody made them (seen: 0 of 73)"""
    import json,os,shutil,struct,sys
    from kit import Kit,piece,W
    from v2vi import points,maps,vi_body
    I={t:W+'vi/%s.bin'%t for t in maps.TYPE_TEMPLATES};vis=vi_body.read(piece('map-with-points.bin'));C=collections.defaultdict(list);out=[];os.makedirs(N+'parked',exist_ok=True)
    for k,(s_,x,y,z,h,*kind) in enumerate(rows):
        if 'parktest' in sys.argv and k%2: s_='impaler5'
        C[int(x//side),int(y//side)].append(points.record(dict(name='sa_car_%d'%k,type=kind[0] if kind else 'world_vehicle_empty',set=s_,flags=flags,x=x,y=y,z=z,heading=h),(0,0,0)))
    for (i,j),r in sorted(C.items()):
        n='sa_cars_%d_%d'%(i+10,j+10);job=Kit('m_'+n,I);b=points.fill(points.empty_map(job,n,[struct.unpack_from('<3f',q,0x30) for q in r]),vis,r);f=N+'parked/%s.bin'%n;open(f,'wb').write(vi_body.stored([b]));shutil.rmtree(job.folder,ignore_errors=True);out.append((n,f))
    json.dump(out,open(N+'parked.json','w'));print(len(out),'maps of parked cars,',len(rows),'points')
if __name__=='__main__': write();dispatch()
