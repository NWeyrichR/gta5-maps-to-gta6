"""stars.py: the six wanted stars of San Andreas in VI's own dispatch data (docs/STARS.md). VI has a phase for each level, with a list of what is sent; and a sixth level that its phases never use.
1 ordinary police, 2 more of them, 3 a helicopter, 4 SWAT in the police's armoured lorry, 5 FBI in black Ranchers, 6 the army: Patriots, Rhino tanks, APCs. -> pop/new/sa_dispatch, and the lists of vehicles it needs in sa_vehcustom"""
from cars import *
import xml.etree.ElementTree as ET,copy
DISPATCH,WANTED='hash_586c77e333575b43','hash_1d90e9b13e9dac63'
LEVEL={1:'hash_FDD3F37C',2:'hash_8E8194D9',3:'hash_A0CAB96B',4:'hash_B30C5DEE',5:'hash_9CCF3178',6:'WANTED_LEVEL6'}
PHASE={1:'hash_8DBDF10B',2:'hash_63297E07',3:'hash_5A1FAA4C',4:'hash_93FE274D',5:'hash_E43A24D1',6:h('sa_army_phase')}
MONTAGNE,RIOT=0xab8a9425d879b1c4,'hash_F435F016'                      # Vapid Montagne;the list with the Brute Police Riot in the police's paint (hash_A1954F67 is the same lorry, plain green)
ARMY_CAR='hash_7102F264'                                             # the '92 Patriot as VI's own army base has it
# what VI already has: definitions (who, in what, how many people). Ours: the FBI's
# A request and what it sends have separate names, sometimes the same one. A request with a name that is no definition sends nobody, and the game says nothing: check() looks at every one
COPS,VALKYRIE_,COP_CAR,SWAT,HELI,VALKYRIE,PATRIOT,TANK,APC='hash_86914ADB','hash_9E79E29A','hash_5CBF9CB7','hash_17036C35','hash_8C6B3854','hash_8B01F7AF','hash_165FFD79','hash_F93C008C','hash_092D75EE'
FBI,BIKE='sa_fbi','sa_bike'                                              # ours: the motorcycle officer has VI's police Sovereign (its request 4A1B6605) and San Andreas' own rider, the same one in every city
#    name of the request: (made after, definition, at the same time, seconds before the first (from, to), seconds until the next (from, to))
ASK={'sa_far1':(COPS,COP_CAR,1,(1,2),(12,16)),'sa_far2':(COPS,COP_CAR,2,(1,2),(10,14)),'sa_cops1':(COPS,COP_CAR,2,(1,2),(8,12)),'sa_cops2':(COPS,COP_CAR,4,(1,2),(6,10)),'sa_cops3':(COPS,COP_CAR,5,(1,2),(5,9)),'sa_cops4':(COPS,COP_CAR,3,(1,2),(6,10)),
     'sa_bike1':(COPS,BIKE,1,(1,3),(14,20)),'sa_bike2':(COPS,BIKE,2,(1,3),(10,16)),
     'sa_heli':(HELI,HELI,1,(4,8),(60,80)),'sa_heli2':(HELI,HELI,2,(4,8),(50,70)),'sa_swat':(SWAT,SWAT,3,(2,5),(10,16)),'sa_swat5':(SWAT,SWAT,1,(4,8),(20,30)),
     'sa_fbi':('hash_1127FC43',FBI,6,(2,5),(6,10)),'sa_patriot':(PATRIOT,PATRIOT,5,(2,4),(6,10)),'sa_tank':(PATRIOT,TANK,2,(1,2),(15,20)),'sa_valkyrie':(VALKYRIE_,VALKYRIE,1,(10,15),(60,80))}
SENT={1:['sa_cops1','sa_far1','sa_bike1'],2:['sa_cops2','sa_far2','sa_bike2'],3:['sa_cops3','sa_far2','sa_bike2','sa_heli'],4:['sa_cops4','sa_bike1','sa_swat','sa_far2','sa_heli2'],5:['sa_fbi','sa_swat5','sa_far2','sa_heli2'],6:['sa_tank','sa_patriot','sa_far2','sa_valkyrie']}
#    how far from the player they set out, in metres: (on foot from, to), (by car from, to, and out of sight from, to). VI's (100-200, 250-450 or 150-250) takes 15 to 25 s in a street, and off the roads there is none in the ring: nobody
NEAR={'sa_near':((60,200),(110,260,60,140)),'sa_away':((100,300),(300,1200,150,1200))}
WHERE={'sa_bike1':'sa_near','sa_bike2':'sa_near','sa_cops1':'sa_near','sa_cops2':'sa_near','sa_cops3':'sa_near','sa_cops4':'sa_near','sa_swat':'sa_near','sa_swat5':'sa_near','sa_fbi':'sa_near','sa_patriot':'sa_near','sa_tank':'sa_near','sa_valkyrie':'sa_near','sa_far1':'sa_away','sa_far2':'sa_away'}
LAND={'POLICE','hash_26A2AC0A','Military','hash_392B0C34','hash_867B156D','hash_55B44D50'}      # who drives or flies to the player in VI's lists: these make room for San Andreas'. Road blocks, boats and officers on foot stay
v=lambda e: (e.get('value') or (e.text or '').strip()) if e is not None else ''
def table(d,t): T=list(d.find(t));return {k.text:w for k,w in zip(T[::2],T[1::2])}
def put(d,t,k,w): e=d.find(t);x=ET.SubElement(e,'Key');x.text=k;w.tag='Value';e.append(w)
def sets(e,**f):
    for k,x in f.items():
        q=e.find(k);assert q is not None,k
        if 'value' in q.attrib: q.set('value',x)
        else: q.text=x
def level_is(cond,n): c=copy.deepcopy(cond);sets(c,hash_8613B62E=LEVEL[n],hash_8D3293C9=LEVEL[n]);return c
def make():
    d=ET.parse(L+'xml/%s.xml'%DISPATCH).getroot();RQ,DE,UN,PH=(table(d,t) for t in('hash_4F5744F0','hash_CEFB038C','hash_68DDC7D7','hash_BF6EFE3C'));n=collections.Counter()
    # the police's armoured lorry instead of the money transporter
    for w in UN.values():
        for e in w.iter('hash_EE482379'):
            if e.text=='hash_A03F1531': e.text=RIOT;n['riot']+=1
            if e.text in('hash_7DA0F469','hash_25EB04CA'): e.text=ARMY_CAR;n['patriot']+=1       # these two are the agency's black ones
    u=copy.deepcopy(UN['hash_26A2AC0A']);[e.__setattr__('text',h('sa_veh_fbi')) for e in u.iter('hash_EE482379')];put(d,'hash_68DDC7D7',h('sa_unit_fbi'),u)
    f=copy.deepcopy(DE['hash_1127FC43']);sets(f,PedModelSet='hash_F7E907FD',hash_41A5D6AF=h('sa_unit_fbi'));put(d,'hash_CEFB038C',h(FBI),f)
    f=copy.deepcopy(DE['hash_E3BFE275']);sets(f,PedModelSet=h('sa_bikecop'));put(d,'hash_CEFB038C',h(BIKE),f)
    # San Andreas' helicopter carries police, VI's an agency's people
    for k in('hash_500AE545','hash_8C6B3854'): sets(DE[k],PedModelSet='hash_B2D56042')
    like=table(d,'hash_8E5650A8')['hash_E051FAB8']
    for k,(foot,car) in NEAR.items():
        w=copy.deepcopy(like)
        for g,q in zip(w,(foot,car)):
            for e,x in zip(g,q): e.set('value','%.1f'%x)
        put(d,'hash_8E5650A8',h(k),w)
    for k,(like_,de,many,a,b) in ASK.items():
        r=copy.deepcopy(RQ[like_]);sets(r,Definition=h(de) if de in(FBI,BIKE) else de,hash_6CD4F76E='%.1f'%a[0],hash_26646196='%.1f'%a[1],hash_12534C4B='%.1f'%b[0],hash_00109E9A='%.1f'%b[1],MinRequests=str(many),MaxVehicles='-1' if many>1 or 'heli' not in k else '1');WHERE.get(k) and sets(r,DistanceDefinition=h(WHERE[k]));put(d,'hash_4F5744F0',h(k),r)
    ref=copy.deepcopy(next(x for x in d.iter('Item') if v(x.find('ReferencedRequest'))))
    def item(k): x=copy.deepcopy(ref);x.find('ReferencedRequest').text=h(k);return x
    def drives(x):
        k=v(x.find('ReferencedRequest')) or v(x.find('Definition'));q=RQ.get(k,x);w=DE.get(v(q.find('Definition')))
        if w is None: return False
        w_=UN.get(v(w.find('hash_41A5D6AF')));N_=[A.get(m,('?',))[0] for i in ([] if w_ is None else w_.iter('hash_EE482379')) for m in MODELS.get(i.text,())]
        return v(w.find('hash_EA371369')) in LAND and bool(N_) and not any(m in('boats_speed','boats_swamp','boats_small','coastguard','quads') for m in N_)
    def fill(p,l):
        q=p.find('DispatchRequests')
        for x in list(q):
            if drives(x): q.remove(x);n['taken out']+=1
        for i,k in enumerate(SENT[l]): q.insert(i,item(k))
    by={b:a for a,b in PHASE.items()}
    def onward(p):
        """a way to the sixth level, first of all that ask for a level"""
        T=p.find('hash_CD0A968F')
        for i,x in enumerate(T):
            if v(x.find('Name'))==PHASE[5] and x.find('hash_86C3D806') is not None and x.find('hash_86C3D806').get('type')=='hash_8CA0F496':
                y=copy.deepcopy(x);y.find('Name').text=PHASE[6];sets(y.find('hash_86C3D806'),hash_8613B62E=LEVEL[6],hash_8D3293C9=LEVEL[6]);T.insert(i,y);n['ways to 6']+=1;return
    def army(p5):
        p=copy.deepcopy(p5);p.find('Name').text=PHASE[6];q=p.find('DispatchRequests')
        for x in list(q): q.remove(x)
        for k in SENT[6]: q.append(item(k))
        x=copy.deepcopy(ref);x.find('ReferencedRequest').text=APC;q.append(x)
        for c in p.find('hash_DBFD965C').iter():                       # it ends when the level is no longer 6
            if c.find('hash_8613B62E') is not None and v(c.find('hash_8613B62E'))==LEVEL[5]: sets(c,hash_8613B62E=LEVEL[6],hash_8D3293C9=LEVEL[6])
        return p
    for k,p in PH.items():
        if v(p.find('Name')) in by: fill(p,by[v(p.find('Name'))]);n['phases']+=1
        onward(p)
    # VI lets 8 to 30 seconds go by before anybody sets out, and the first to come are one car; San Andreas' police is there at once
    for p in [*PH.values(),*(q for r in d.find('DispatchResponses') for q in r.find('hash_8D85F281'))]:
        if v(p.find('Name'))=='hash_DA8F5F53':
            for e in p.find('hash_DBFD965C').iter('hash_8613B62E'):
                if e.get('value') and float(e.get('value'))>500: e.set('value','500');n['waits cut']+=1
        # while the police do not see the player: the search. VI sends its agency there and cars that are near by already
        if v(p.find('Name'))=='hash_467D57D0': [p.find('DispatchRequests').insert(i,item(k)) for i,k in enumerate(('sa_cops1','sa_bike1','sa_far1'))];n['searches']+=1
        if v(p.find('Name'))=='hash_59FAB206': p.find('DispatchRequests').insert(0,item('sa_cops1'));p.find('DispatchRequests').insert(1,item('sa_far1'));n['first ones']+=1
    P6=army(PH['hash_4E2E9ECD']);put(d,'hash_BF6EFE3C',PHASE[6],P6)
    for r in d.find('DispatchResponses'):
        S=r.find('hash_8D85F281');names=[v((PH.get(v(p.find('ReferencedPhase')),p)).find('Name')) for p in S]
        for p in S:
            if not v(p.find('ReferencedPhase')):
                if v(p.find('Name')) in by: fill(p,by[v(p.find('Name'))]);n['phases of one response']+=1
                onward(p)
        if PHASE[5] in names:
            at=next(p for p in S if v(p.find('ReferencedPhase')));q=copy.deepcopy(at);q.find('ReferencedPhase').text=PHASE[6];D=q.find('DispatchRequests');[D.remove(x) for x in list(D)];S.insert(names.index(PHASE[5])+1,q);n['responses']+=1
        T=r.find('hash_9147229B')                                       # how long they look for the player
        for i,x in enumerate(T if T is not None else ()):
            c=x.find('hash_86C3D806')
            if c is not None and c.find('hash_8613B62E') is not None and v(c.find('hash_8613B62E'))==LEVEL[5]: y=copy.deepcopy(x);sets(y.find('hash_86C3D806'),hash_8613B62E=LEVEL[6],hash_8D3293C9=LEVEL[6]);T.insert(i,y);break
    cities(d)
    check(d)
    ET.ElementTree(d).write(N+'sa_dispatch.xml',encoding='UTF-8',xml_declaration=True,short_empty_elements=True);run('meta','from-xml',N+'sa_dispatch.xml',N+'sa_dispatch','--like',L+'pop/'+DISPATCH);print(dict(n),os.path.getsize(N+'sa_dispatch'),'was',os.path.getsize(L+'pop/'+DISPATCH))
FORCE={'sf':('F315B2B1','sa_cop_sf'),'lv':('3411E881','sa_cop_lv'),'county':('29069B11','sa_sheriff')}
def cities(d):
    """VI's rules for its smaller towns first ask only patrols that are near by already; those of its big city (5B6323DB, over Los Santos) send a car at once. All four forces get the big city's rules, each with its own uniform:
    whatever leads to a crew of policemen is copied under a name of its own"""
    import pop
    COPS={'hash_'+k for k in pop.POLICE['sa_cop_la'].split()};TAB=('hash_BF6EFE3C','hash_4F5744F0','hash_CEFB038C');T={t:table(d,t) for t in TAB};home={k:t for t in TAB for k in T[t]};R={v(r.find('Name')):r for r in d.find('DispatchResponses')};n=collections.Counter()
    for c,(k,crew) in FORCE.items():
        done={}
        def copy_of(key):
            """a request and a definition may have the same name: both are copied then"""
            if key in done: return done[key]
            done[key]=key;W=[(t,copy.deepcopy(T[t][key])) for t in TAB if key in T[t]];hit=[change(w,key) for _,w in W]
            if any(hit):
                done[key]=h('sa_%s_%s'%(c,key[5:]));n[c]+=1
                for t,w in W:
                    for e in w.iter():
                        if e.tag!='Name' and (e.text or '').strip()==key: e.text=done[key]
                    put(d,t,done[key],w)
            return done[key]
        def change(w,own=None):
            hit=False
            for e in w.iter():
                t=(e.text or '').strip()
                if e.tag=='PedModelSet' and t in COPS: e.text=h(crew);hit=True
                elif t in home and t!=own and e.tag!='Name':
                    q=copy_of(t)
                    if q!=t: e.text=q;hit=True
            return hit
        old=R['hash_'+k];w=copy.deepcopy(R['hash_5B6323DB']);w.find('Name').text='hash_'+k;change(w);old.clear();old.tag=w.tag;old.attrib.update(w.attrib);old.text=w.text
        for e in list(w): old.append(e)
    print('own rules of the forces',dict(n))
def check(d):
    P,Q,D,U=(table(d,t) for t in('hash_BF6EFE3C','hash_4F5744F0','hash_CEFB038C','hash_68DDC7D7'));bad=set()
    for k,q in Q.items():
        if v(q.find('Definition')) and v(q.find('Definition')) not in D: bad.add(('request',k,v(q.find('Definition'))))
    for e in d.iter('ReferencedRequest'):
        if v(e) and v(e) not in Q: bad.add(('no request',v(e)))
    for e in d.iter('ReferencedPhase'):
        if v(e) and v(e) not in P: bad.add(('no phase',v(e)))
    for k,w in D.items():
        u=v(w.find('hash_41A5D6AF'))
        if u and u not in U: bad.add(('unit',k,u))
    assert not bad,sorted(bad)[:20]
    print('every request has something to send',len(Q))
def sixth():
    """VI's own ceiling is 17010 points, one short of its sixth star"""
    x=open(L+'xml/%s.xml'%WANTED,encoding='utf-8').read();a='<hash_54237D48 value="17011"/>';assert x.count(a)==1
    open(N+'sa_wanted.xml','w',encoding='utf-8',newline='\n').write(x.replace(a,a.replace('17011','16000')));run('meta','from-xml',N+'sa_wanted.xml',N+'sa_wanted','--like',L+'pop/'+WANTED);print('sixth star',os.path.getsize(N+'sa_wanted'),'was',os.path.getsize(L+'pop/'+WANTED))
def fbi_car():
    """the FBI's car as one more list in sa_vehcustom (cars.dispatch() writes that file first): VI's own federal agency's black SUV, a Vapid Montagne with the agency's build, untouched. The user's wish, although it is newer than 1995"""
    b=next(q for q in re.findall(SETS,open(L+'xml/%s.xml'%CUSTOM,encoding='utf-8').read(),re.S) if '<Name>hash_26A2AC0A<' in q).replace('hash_26A2AC0A',h('sa_veh_fbi'))
    x=open(N+'sa_vehcustom.xml',encoding='utf-8').read();i=x.rindex('    </Item>\n',0,x.index('  </',x.rindex('<Item type="CAmbientVehicleModelSet">')))+len('    </Item>\n');x=x[:i]+b+x[i:]
    open(N+'sa_vehcustom.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',N+'sa_vehcustom.xml',N+'sa_vehcustom','--like',L+'pop/'+CUSTOM);print('FBI list in')
MODELS={}
if __name__=='__main__':
    for m in re.findall(SETS,open(L+'xml/%s.xml'%CUSTOM,encoding='utf-8').read(),re.S): MODELS[re.search('<Name>(.*?)</Name>',m)[1]]=[int(k) for k in re.findall(r'^          <Name value="(\d+)"',m,re.M)]
    dispatch();fbi_car();make();sixth()
