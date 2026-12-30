"""pop.py: who walks where. San Andreas' own tables (zones of info.zon, kinds and gangs of zones from main.scm, popcycle.dat, pedgrp.dat) in GTA VI's own files:
 sa_pedsets      our sets of people (sa_<group>_<city>, sa_gang<n>)
 sa_profiles          who each person is to the game
 sa_wishes       one wish list for each kind of zone, city and gang: which sets by day and by night, how many walk and how many use scenes
 shape files           one spawner area for each zone (it names a wish list) and the boxes of our scenario regions
 regions               the scenes themselves: benches (SA's own seat marks), smokers, talkers, leaners... beside SA's own footpaths. Nobody holds a phone
VI's own entries stay but for the police (ours wear the uniform). The game reads these three before it mounts DLC packs: the plugin opens the pack early and leads the rows of the level's lists into it. -> D:/SADLC/work/life/pop/new/"""
import sys,os,re,json,struct,collections,subprocess,random,math,pickle,glob
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
from kit import *
from v2vi import regions,spawner,points
from v2vi.names import key64,joaat
from sa import G
MOVE=(1800.,5600.,.3);L=W+'life/';N=L+'pop/new/'
TYPES='BUSINESS DESERT ENTERTAINMENT COUNTRYSIDE RESIDENTIAL_RICH RESIDENTIAL_AVERAGE RESIDENTIAL_POOR GANGLAND BEACH SHOPPING PARK INDUSTRY ENTERTAINMENT_BUSY SHOPPING_BUSY SHOPPING_POSH RESIDENTIAL_RICH_SECLUDED AIRPORT GOLF_CLUB OUT_OF_TOWN_FACTORY AIRPORT_RUNWAY ARMY'.split()
ARMY=20                                                                                       # a kind of our own beside San Andreas' 20
GROUPS='WORKERS BUSINESS CLUBBERS FARMERS BEACHFOLK PARKFOLK CASUAL_RICH CASUAL_AVERAGE CASUAL_POOR PROSTITUTES CRIMINALS GOLFERS SERVANTS AIRCREW ENTERTAINERS OUT_OF_TOWN_FACTORY_WORKERS DESERT_FOLK AIRCREW_RUNWAY'.split()
GANGS='BALLAS1 BALLAS2 BALLAS3|FAM1 FAM2 FAM3|LSV1 LSV2 LSV3|SFR1 SFR2 SFR3|DNB1 DNB2 DNB3|VMAFF1 VMAFF2 VMAFF3 VMAFF4|TRIADA TRIADB|VLA1 VLA2 VLA3'.lower().split('|')
GANGSTERS={m for q in GANGS for m in q.split()}
# weapons of the gangs as near to San Andreas' as VI has them: 9 mm pistol, Micro Uzi, AK-47 (study: run/kits.py reads all 569 kits out of the running game)
KITS=dict(pistol='84A7A19D',uzi='2B94F5A2',ak='4C1E1D84',mixed='037DF2F4');STREET='pistol uzi mixed'.split();HARD='ak pistol uzi'.split()
CITIES='la','sf','lv'
import loadouts
NOT=set('wfysex wfycrk vwfyst1 vhfyst3 swfopro vbfyst2 vbfypro vhfypro vwfypro sbfypro shfypro bfypro hfypro wfypro sfypro bfybe hfybe wfybe wbdyg1 wbdyg2 vhmyelv vbmyelv vimyelv'.split())   # hardly dressed ones, and guards that stand
# San Andreas' own street lists leave these out though they are plain people of the street: they make the people more varied. Nobody who belongs to a shop, a mission or a stage: barbers, Cluckin' Bell staff,
# scientists, agents, guards, waitresses, dealers of casinos, dancers and the like stay off the street (the user's order). {(group, cities or all): names}
MORE={('CLUBBERS','012'):'bmyboun bmypimp bmocd',('CASUAL_POOR','012'):'bmydrug hmydrug hmycm wmybmx bmycg',('CASUAL_POOR','1'):'bikera bikerb bikdrug',('CASUAL_AVERAGE','012'):'male01 wmybmx bmocd hmycm',
 ('CASUAL_AVERAGE','1'):'sbmocd',('WORKERS','012'):'bmycon',('PARKFOLK','012'):'wmybmx',('CRIMINALS','012'):'bmydrug hmydrug bikdrug',('DESERT_FOLK','012'):'bikera bikerb',('FARMERS','012'):'bikera'}
read=lambda f: open(G+'data/'+f,encoding='latin1').read().replace('\r','')
def have():
    return {q[0] for q in json.load(open(W+'ped/all.json')) if os.path.exists(W+'ped/%s_0.rsc'%q[0])}
def groups():
    """{(group, city): [models]}"""
    o=collections.defaultdict(list);H=have()
    for l in read('pedgrp.dat').split('\n'):
        m=re.search(r'POPCYCLE_GROUP_([A-Z_]+)\s*(?:\((SF|VEGAS)\))?',l)
        if m and l.split('#')[0].strip():
            o[m[1],{None:0,'SF':1,'VEGAS':2}[m[2]]]=sorted({x.strip().lower() for x in l.split('#')[0].split(',')}&H-NOT)
    seen=collections.Counter()
    for l in read('pedgrp.dat').split('\n'):                          # some groups have three lines without a city
        m=re.search(r'POPCYCLE_GROUP_([A-Z_]+)\s*$',l.strip())
        if m and l.split('#')[0].strip():
            k=seen[m[1]];seen[m[1]]+=1
            if k: o[m[1],k]=sorted({x.strip().lower() for x in l.split('#')[0].split(',')}&H-NOT)
    o={(g,c):list(o.get((g,c)) or o.get((g,0)) or []) for g in GROUPS for c in range(3)}
    for (g,c),l in MORE.items():
        for k in map(int,c): o[g,k]=sorted({*o[g,k],*(m for m in l.split() if m in H)})
    return o
def cycle():
    """[type][hour/2] -> dict(peds, cars, gang, cops, other, shares) of a weekday"""
    rows=[[int(float(v)) for v in l.split('//')[0].split()] for l in read('popcycle.dat').split('\n') if re.match(r'\s*\d',l)];assert len(rows)==24*20,len(rows)
    return [[dict(peds=r[0],cars=r[1],dealers=r[2],gang=r[3],cops=r[4],other=r[5],shares=(r[6:]+[0]*18)[:18]) for r in rows[24*t:24*t+12]] for t in range(20)]
def zones():
    """[(name, low, high, type, gang or None, city)]"""
    b=open(G+'data/script/main.scm','rb').read();S=collections.defaultdict(dict)
    def num(o): return (struct.unpack_from('<b',b,o+1)[0],o+2) if b[o]==4 else (struct.unpack_from('<h',b,o+1)[0],o+3) if b[o]==5 else (struct.unpack_from('<i',b,o+1)[0],o+5) if b[o]==1 else (None,o+1)
    for op,k in((0x0767,1),(0x076C,2)):
        for m in re.finditer(re.escape(struct.pack('<H',op))+rb'\x09([A-Z0-9_]{2,8})\x00*',b):
            n=m[1].decode();o=m.start()+11;a=[]
            for _ in range(k): v,o=num(o);a.append(v)
            if None in a: continue
            if op==0x767: S[n].setdefault('type',a[0])                # the first one: how a new game begins
            else: S[n].setdefault('gang',{}).setdefault(a[0],a[1])
    for m in re.finditer(re.escape(struct.pack('<H',0x874))+rb'\x09([A-Z0-9_]{2,8})\x00*',b):                      # who lives there: 1 black, 2 white, 4 oriental, 8 hispanic; 26 zones have it, the others take everybody
        v,_=num(m.start()+11)
        if v: S[m[1].decode()].setdefault('race',v)
    WORLDS=[(k,float(q[2]),float(q[3]),float(q[5]),float(q[6])) for l in read('map.zon').split('\n') if len(q:=l.split(','))>8 for k in(2 if q[0]=='Vegas' else 1 if q[0][:2]=='SF' else 0,)]
    out=[]
    for l in read('info.zon').split('\n'):
        q=[x.strip().upper() for x in l.split(',')]                        # info.zon says CHC1a, the script CHC1A: the game does not care
        if len(q)<10: continue
        lo,hi=[float(v) for v in q[2:5]],[float(v) for v in q[5:8]];x,y=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2;s=S.get(q[0],{})
        c=next((k for k,a,b_,d,e in WORLDS if a<x<d and b_<y<e),0);g=max(s.get('gang',{0:0}).items(),key=lambda v:v[1])
        out.append((q[0],lo,hi,s.get('type'),g[0] if g[1]>=10 and g[0]<8 else None,c,s.get('race',15)))
    # boxes the script gives no kind: whole cities (LA, SF, VE) and open country round the real ones. Those over a city are dropped, or their list would lie over every district in it
    city=lambda z: z[0] in('LA','SF','VE') or z[0].startswith(('SF0','LA0'))
    known=[z for z in out if z[3] is not None];mid=lambda z: [(a+b)/2 for a,b in zip(z[1][:2],z[2][:2])]
    town=lambda z: any(a<mid(z)[0]<d and b_<mid(z)[1]<e for _,a,b_,d,e in WORLDS)
    out=[z if z[3] is not None or city(z) or not town(z) else (*z[:3],*(q:=min(known,key=lambda k: math.dist(mid(k),mid(z))))[3:5],z[5],q[6]) for z in out]      # a scrap of town without a kind is like the district beside it
    print('zones without a kind:',[z[0] for z in out if z[3] is None]);out=[z[:3]+(3 if z[3] is None else z[3],)+z[4:] for z in out if not(z[3] is None and city(z))]
    import bases                                                                              # nobody but soldiers in the two bases
    return bases.without(out)+[('ARMY%d'%i,[*b[:2],-90.],[*b[2:],200.],ARMY,None,0,15) for i,b in enumerate(bases.BOXES)]
# ---------------------------------------------------------------- the two lists
SET='''    <Item type="hash_84BD36A0">
      <Name>%s</Name>
      <hash_B6B16457>
%s      </hash_B6B16457>
%s    </Item>
'''
def run(*a):
    r=subprocess.run([EXE,*a],capture_output=True,text=True)
    if r.returncode: raise SystemExit(r.stderr[-900:])
def h(n): return n if n.startswith('hash_') else 'hash_%08X'%joaat(n)
def setname(g,c,r=15): return 'sa_%s_%s'%(g.lower(),CITIES[c])+('' if r==15 else '_r%d'%r)
def race(m):
    """the game reads it from the name: B, W, O or H, after an S (San Fierro) or V (Las Venturas); anybody else goes everywhere"""
    m=m[1:] if m[0] in 'sv' and m[1] in 'bwoh' and len(m)>5 else m;return {'b':1,'w':2,'o':4,'h':8}.get(m[0],15)
def sets():
    """{name: models}"""
    o={setname(g,c,r):q for (g,c),m in groups().items() for r in {z[6] for z in zones()} if (q:=[x for x in m if race(x)&r])};H=have()
    for i,x in enumerate(GANGS): o['sa_gang%d'%i]=[m for m in x.split() if m in H]
    o['sa_anybody']=sorted({m for k,v in o.items() if 'casual' in k and '_r' not in k.replace('_rich','') for m in v})
    o.update(sa_cop_la=['lapd1'],sa_cop_sf=['sfpd1'],sa_cop_lv=['lvpd1'],sa_sheriff=['csher','dsher'],sa_bikecop=['lapdm1'],sa_swat=['swat'],sa_fbi=['fbi'],sa_army=['army'],sa_medic=['laemt1','sfemt1','lvemt1'],sa_fire=['lafd1','sffd1','lvfd1'])
    # people who talk together must not be the same person twice: each set is also dealt out into up to five parts without a model in common, and each member of a group is drawn from another part
    for k,v in list(o.items()):
        v=sorted(set(v));n=min(5,len(v))
        if n>1 and k[:7] not in('sa_cop_','sa_shei'): o.update({'%s_part%d'%(k,i):v[i::n] for i in range(n)})
    for k,v in o.items(): assert v and set(v)<=H,(k,set(v)-H)
    return o
# places of VI's own that get our people: dispatch.py's map, by the 32-bit name
POLICE={'sa_cop_la':'B2D56042 37A7B461 BC419789 5F4DB26F 16324BF2 5315195C 5B3F5BEC 83415404 F1D149F7 E89D06E5 0BBFC7BC 7ADD31A6 399A3C20 B485EFD2 FC4E8835','sa_army':'CCE2BF16 804E2887 A20EDA77 E0DF7D2B 3067FDD3 ACC02BA2 C87E15EE',
 'sa_swat':'DEDEB95C 6AE78F32 31135C5F 68FC01B3 5960E2E9 9B9785A4','sa_fbi':'F7E907FD 2DC23B0D 0285D6AB','sa_fire':'A9630638','sa_medic':'78E35805'}
def write_sets(S):
    x=open(L+'xml/hash_0fe1031a00a066f3.xml',encoding='utf-8').read();a=x.index('  <hash_07A0526C>');blocks=re.findall(r'    <Item type="hash_84BD36A0">\n.*?\n    </Item>\n',x[a:],re.S);assert len(blocks)==5392
    one=re.search(r'        <Item>\n          <Name value="0"/>.*?\n        </Item>\n',blocks[-1],re.S) or re.search(r'        <Item>\n          <Name value="0"/>.*?\n        </Item>\n',x,re.S);one=one[0]
    one=re.sub(r'<Balances>.*?</Balances>','<Balances/>',one,flags=re.S);tail=re.search(r'      <hash_5611F065.*(?=    </Item>\n$)',blocks[0],re.S)[0]
    body=lambda m: re.sub(r'<ProfileId>.*?</ProfileId>','<ProfileId>%s</ProfileId>'%h('sa_p_'+m),one)
    make=lambda n,v: SET%(n,''.join((body(m) if m not in PUMP or 'pumptest' not in sys.argv else '')+(body(m+'_pump') if m in PUMP else body(m)+body(m+'_bare') if m in GANGSTERS else '') for m in v),tail);new=''.join(make(h(n),v) for n,v in S.items())
    for n,l in POLICE.items():
        for k in l.split():
            k='hash_'+k;m=re.search(r'    <Item type="hash_84BD36A0">\n      <Name>%s</Name>\n.*?\n    </Item>\n'%k,x,re.S);assert m,k;x=x[:m.start()]+make(k,S[n])+x[m.end():]
    x=x.replace('  </hash_07A0526C>',new+'  </hash_07A0526C>');open(N+'sets.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',N+'sets.xml',N+'sa_pedsets','--like',L+'pop/hash_0fe1031a00a066f3')
SERVICE={'lapd1':'0E02C10F','sfpd1':'0E02C10F','lvpd1':'0E02C10F','lapdm1':'0E02C10F','csher':'C056579F','dsher':'C056579F','army':'B8B6EA1A','swat':'6FDFECE9','fbi':'8B605D18','lafd1':'568CD50B','sffd1':'568CD50B','lvfd1':'568CD50B','laemt1':'BBDFB2B6','sfemt1':'BBDFB2B6','lvemt1':'BBDFB2B6'}
PISTOL,MP5='37AE0E4A','4D969388'                                  # Klose K17; Vom Feuer VF5
PUMP=dict(lapd1='57E18848',sfpd1='2EB5FE5B',lvpd1='4B9A5032',csher='71FCC3E8',dsher='71FCC3E8')      # the Fortune & Son Moreland 850, VI's classic pump shotgun, in its builds: one of two officers has it, the other a pistol
# nothing newer than San Andreas (the user's order): no automatic or tactical shotguns, no rifles for policemen on the beat
NEW=('Super400','DSG','VF-G1','KVGA','GLR40','PD-90','TMR','AZ1200','Comshot','Verro','VF5C','MCD','Heathen','FRA','FF-50','Boomer');RIFLE='Duke 556'
def kits(): return {l[:8]:l[9:] for l in open('D:/VDLC/run/kits_named.txt',encoding='utf-8') if re.match('[0-9A-F]{8} ',l)}
def period(v,t,i,K):
    """a profile of VI's without weapons of a later time: t = the trade, i = a number of its own"""
    m=re.search(r'<LoadOut>hash_(\w+)</',v)
    if not m or t in('sa_fbi','sa_army') or not any(n in K.get(m[1],'') for n in NEW+(RIFLE,)): return v
    k=MP5 if t=='sa_swat' else (PUMP['lapd1'],PISTOL)[i%2] if t else (KITS['ak'],KITS['uzi'],KITS['mixed'])[i%3];return v.replace(m[0],'<LoadOut>hash_%s</'%k)
ARMED={**dict.fromkeys(PUMP,PISTOL),'lapdm1':PISTOL,'swat':MP5,'fbi':'4D969388','army':'F337D878'}                       # San Andreas' FBI carries the MP5 (VI: Vom Feuer VF5), its army the M4 (VI: Duke 556, with a pistol)
armed=lambda v,m: re.sub(r'<LoadOut>.*?</LoadOut>','<LoadOut>hash_%s</LoadOut>'%ARMED[m],v) if m in ARMED else v
def write_profiles(S):
    """a profile for every person of ours (who they are to the game: weapons, side, role), copied from one of VI's of the same trade: police from police, everybody else from a plain resident"""
    x=open(L+'xml/poppedprofiles.xml',encoding='utf-8').read();P=dict(re.findall(r'    <Key>(\S+?)</Key>\n    <Value>\n(.*?)\n    </Value>\n',x,re.S));kind={q[0]:q[2] for q in json.load(open(W+'ped/all.json'))}
    tag=lambda v,t: '<%s/>'%t in v
    def plain(sex): return next(v for v in P.values() if '<PedRole>Resident<' in v and '<Item>%s</Item>'%sex in v and '<Item>General</Item>' in v and tag(v,'LoadOut') and tag(v,'FactionId') and tag(v,'Health') and tag(v,'PersonalityOverride') and 'CanSpawnInVehicle value="true"' in v)
    man,woman=plain('Male'),plain('hash_6D155A1B');arms=collections.Counter(re.search(r'<LoadOut>(\S+)</',v)[1] for v in P.values() if '<LoadOut>' in v and '<FactionId>' in v and 'POLICE' not in v);print('weapons of VI gangs',arms.most_common(5));new=''
    empty=lambda v,t: re.sub(r'<%s>.*?</%s>'%(t,t),'<%s/>'%t,v,flags=re.S)
    for m in sorted({m for v in S.values() for m in v}):
        if m in SERVICE: v=armed(P['hash_'+SERVICE[m]],m)
        else:
            v=empty(woman if kind.get(m) in('CIVFEMALE','PROSTITUTE') else man,'ContentProfiles')
            g=next((i for i,q in enumerate(GANGS) if m in q.split()),None)
            if g is not None: v=v.replace('<LoadOut/>','<LoadOut>hash_%s</LoadOut>'%'%08X'%joaat(loadouts.name(('BLACK','BLACK','LATIN','LATIN','TRIAD','MOB','TRIAD','LATIN')[g]))).replace('<PedRole>Resident<','<PedRole>GangMember<')
        v=re.sub(r'(<hash_0AEB2D86 value=")\d+',lambda q: q[1]+str(key64('sa_'+m)),v);new+='    <Key>%s</Key>\n    <Value>\n%s\n    </Value>\n'%(h('sa_p_'+m),v)
        if m in GANGSTERS: new+='    <Key>%s</Key>\n    <Value>\n%s\n    </Value>\n'%(h('sa_p_%s_bare'%m),re.sub(r'<LoadOut>.*?</LoadOut>','<LoadOut>hash_%08X</LoadOut>'%joaat('LOADOUT_DEFAULT'),v))      # one of three has nothing but the hands: VI's kit without anything; left empty, the gang's own would be used
        if m in PUMP: new+='    <Key>%s</Key>\n    <Value>\n%s\n    </Value>\n'%(h('sa_p_%s_pump'%m),re.sub(r'<LoadOut>.*?</LoadOut>','<LoadOut>hash_%s</LoadOut>'%PUMP[m],v))
    x=everybody(x.replace('  </hash_A8407C78>',new+'  </hash_A8407C78>'),S);open(N+'profiles.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',N+'profiles.xml',N+'sa_profiles','--like',L+'pop/poppedprofiles')
LAWFUL={'639CCD75':'sa_cop_la','E70641EC':'sa_cop_sf','64FE886E':'sa_cop_lv','3C87DD45':'sa_sheriff','F0E46AEE':'sa_fbi','11CA4541':'sa_cop_la','3F0DC507':'sa_cop_la','3D9D98A5':'sa_cop_la','1CA696ED':'sa_cop_la'}      # VI's forces, by faction; the first four are those law.py puts over Los Santos, San Fierro, Las Venturas and the country
TACTICAL='<Item>hash_BB895DB5</Item>'
def everybody(x,S):
    """VI's own profiles wear our people too. Hundreds of lists (drivers of a kind of car, crews, scenes) name them, so the profile is the one door all come through. Trade, weapons, faction and role stay; animals and Jason are left alone"""
    ps=open(L+'xml/hash_0fe1031a00a066f3.xml',encoding='utf-8').read();trade={}
    lists={re.search(r'<Name>(.*?)</Name>',b)[1]:re.findall(r'<ProfileId>(.*?)</ProfileId>',b) for b in re.findall(r'    <Item type="hash_84BD36A0">\n.*?\n    </Item>\n',ps,re.S)}
    for k in('sa_fire','sa_medic','sa_swat','sa_fbi','sa_army','sa_cop_la'):
        for l in POLICE[k].split():
            for q in lists['hash_'+l]: trade.setdefault(q,k)
    kind={q[0]:q[2] for q in json.load(open(W+'ped/all.json'))};lady=lambda m: kind.get(m)=='CIVFEMALE'
    beach=sorted({m for k,v in S.items() if 'beachfolk' in k for m in v});pool={(b,f):[m for m in v if lady(m)==f] for b,v in((0,S['sa_anybody']),(1,beach)) for f in(False,True)};assert all(pool.values()),{k:len(v) for k,v in pool.items()}
    n=collections.Counter();ours={h('sa_p_'+m+e) for v in S.values() for m in v for e in('','_pump')};K=kits();assert len(K)>500
    def one(q):
        k,v=q[1],q[2];male='<Item>Male</Item>' in v;female='<Item>hash_6D155A1B</Item>' in v
        if k in ours or k in('Jason','Lucia') or not(male or female): n['left']+=1;return q[0]
        f=re.search(r'<FactionId>hash_(\w+)<',v);t=trade.get(k) or LAWFUL.get(f and f[1]) or ('sa_cop_la' if f and '<Item>POLICE</Item>' in v else 'sa_medic' if '<PedRole>Nurse<' in v else None);i=joaat(k)
        if t and(t.startswith('sa_cop') or t=='sa_sheriff') and TACTICAL in v: t='sa_swat'                                       # VI's armoured police, whatever force they belong to
        if t: m=S[t][i%len(S[t])];v=v.replace('<Item>hash_6D155A1B</Item>','' if male else '<Item>Male</Item>')      # San Andreas has no women in uniform
        else: c=pool[int('<Item>Beach</Item>' in v),not male];m=c[i%len(c)]
        n[t or('woman' if not male else 'man')]+=1
        if t in('sa_fbi','sa_army'): v=armed(v,m)
        o_=v;v=period(v,t,i,K);n['weapons of a later time']+=o_!=v
        for a in('OutfitTags','hash_78355E6E'): v=re.sub(r'<%s>.*?</%s>'%(a,a),'<%s/>'%a,v,flags=re.S)                   # outfits of VI's body
        return '    <Key>%s</Key>\n    <Value>\n%s\n    </Value>\n'%(k,re.sub(r'(<hash_0AEB2D86 value=")\d+',lambda z: z[1]+str(key64('sa_'+m)),v))
    x=re.sub(r'    <Key>(\S+?)</Key>\n    <Value>\n(.*?)\n    </Value>\n',one,x,flags=re.S);print("VI's profiles",dict(n));return x
# names of numbers in VI's shapespawnerinfo: how many places to walk from an area asks for (48, 4) and how many scenes it fills (7, 4, 3, 2)
WALK=((3,'B93B7261'),(0,'C26ED323'));SCENE=((14,'19FBACA9'),(9,'055F1BB8'),(5,'CDB8399C'),(0,'50C01D8D'))
# the rule for pavements: one row for each part of the day, with how full they are (VI's own lists have 0.3 to 1). A71583E5, the one below, is for open ground: beaches, parks
PAVED='        <Item type="hash_E96ECC4B">\n          <hash_90525DEF>\n%s          </hash_90525DEF>\n        </Item>\n'
SCENES='        <Item type="hash_FCD1CFA7">\n          <hash_23451D7C>\n%s          </hash_23451D7C>\n        </Item>\n'       # a rule with nothing in it bars the whole list: 'walkonly' (study) leaves it out
level=lambda t,n: next('hash_'+k for m,k in t if n>=m)
DAYS=('hash_E9B17BF2','06:00','21:00',range(3,10)),('hash_7E03B9B8','21:00','06:00',(10,11,0,1,2))
def write_wishes(Z,S,C):
    """one list for each (type, gang, city) -> {that: name}"""
    x=open(L+'ai/desiredpedinfohumans.xml',encoding='utf-8').read();o={};new=''
    for t,g,c,ra in sorted({z[3:] for z in Z},key=str):
        n='sa_zone_%d_%s_%s'%(t,'x' if g is None else g,CITIES[c])+('' if ra==15 else '_r%d'%ra);o[t,g,c,ra]=n;P=Q='';W0=W1=W2=''
        for name,a,b,hours in DAYS:
            r=[C[0 if t==ARMY else t][k] for k in hours];w=collections.Counter()
            for q in r:
                for i,s in enumerate(q['shares']):
                    k=setname(GROUPS[i],c,ra)
                    if s and k in S: w[k]+=s*q['peds']
            tot=sum(w.values())
            if t==ARMY: w=collections.Counter(sa_army=1);tot=1
            if not tot: w['sa_anybody']=tot=1
            w={k:max(1,round(100*v/tot)) for k,v in w.items()}
            if g is not None: w['sa_gang%d'%g]=60 if t==7 else 30
            if 'vitest' in sys.argv: w={'hash_%s'%k:20 for k in '282B8498 DDD044EB 89A57255 626ED3D6 9EE60DC3'.split()}      # study: VI's own people in our places
            peds=sum(q['peds'] for q in r)/len(r);P+='        <Item>\n          <Name>%s</Name>\n          <hash_90BDCFAD>%s</hash_90BDCFAD>\n          <hash_7E9EB8BD>%s</hash_7E9EB8BD>\n          <hash_86C3D806/>\n        </Item>\n'%(name,a,b)
            Q+='        <Item>\n          <hash_A622ED80>%s</hash_A622ED80>\n          <hash_A9671987>\n%s          </hash_A9671987>\n        </Item>\n'%(name,''.join('            <Item>\n              <ModelSet>%s</ModelSet>\n              <hash_F869A112 value="%d"/>\n              <hash_AB088ADE/>\n            </Item>\n'%(h(k),v) for k,v in w.items()))
            W0+='            <Item>\n              <hash_A622ED80>%s</hash_A622ED80>\n              <hash_9EE97465 value="-1"/>\n              <hash_A1F516CC value="-1"/>\n              <hash_1AF79F49 value="%.2f"/>\n            </Item>\n'%(name,min(1.,max(.3,peds/15)))
            W1+='            <Item>\n              <hash_A622ED80>%s</hash_A622ED80>\n              <DesiredDensity>%s</DesiredDensity>\n              <hash_514F6364>\n                <hash_5010DE20/>\n              </hash_514F6364>\n            </Item>\n'%(name,level(SCENE,peds))
            W2+='            <Item>\n              <hash_A622ED80>%s</hash_A622ED80>\n              <DesiredDensity>%s</DesiredDensity>\n              <hash_73AF1A2B/>\n            </Item>\n'%(name,level(WALK,peds))
        new+='''    <Key>%s</Key>
    <Value>
      <hash_8274E153>
%s      </hash_8274E153>
      <hash_CD00637C>
%s      </hash_CD00637C>
      <hash_1C754E0B/>
      <hash_56984081>
%s%s        <Item type="hash_A71583E5">
          <hash_46876D45 value="true"/>
          <hash_F252AB46 value="false"/>
          <hash_CD07F016 value="false"/>
          <hash_B440BD97>
%s          </hash_B440BD97>
        </Item>
      </hash_56984081>
      <hash_1199E54A value="false"/>
      <hash_792400A7 value="false"/>
    </Value>
'''%(h(n),P,Q,PAVED%W0,'' if 'walkonly' in sys.argv else SCENES%W1,W2)
    x=x[:x.index('  <hash_56264860>')]+'  <hash_56264860>\n'+new+x[x.rindex('  </hash_56264860>'):] if 'only' in sys.argv else x.replace('  </hash_56264860>',new+'  </hash_56264860>');open(N+'wishes.xml','w',encoding='utf-8',newline='\n').write(x);run('meta','from-xml',N+'wishes.xml',N+'sa_wishes','--like',L+'ai/hash_1e624285a12f3372');return o
if __name__=='__main__':
    os.makedirs(N,exist_ok=True);S=sets();Z=zones();C=cycle();print(len(S),'sets',len(Z),'zones',collections.Counter(TYPES[z[3]] for z in Z).most_common(),collections.Counter(z[4] for z in Z))
    write_sets(S);write_profiles(S);O=write_wishes(Z,S,C);print(len(O),'lists');pickle.dump((Z,O),open(N+'zones.pickle','wb'))
    for f in('sa_pedsets','sa_profiles','sa_wishes'): print(f,os.path.getsize(N+f))
