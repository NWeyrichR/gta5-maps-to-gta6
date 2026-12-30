"""life.py: the pack sa_life: walkable ground (walk.py) with its list, roads (roadnet.py). VI's own ones are left out by the plugin (vdlc_level.txt)"""
import sys,os,re,json,struct,shutil
from walk import *
from v2vi import pack,vi_body
from v2vi.names import key64,joaat
NAME='sa_life';META='levels/americas/props/%s_metadata'%NAME;L=W+'life/'
NAV,DATA=0x4F,0x0B;TYPES='0x%08X'%joaat(json.load(open(W+'whole/world.json'))['types'][0]) if os.path.exists(W+'whole/world.json') else ''      # a map's record names files of model types; a map of points needs none, so one that is loaded anyway
ITEM='''    <Item>
      <filename>%s</filename>
      <fileType>%s</fileType>
      <flags>Persistent</flags>
      <contents />
    </Item>
'''
def list_only(b,squares):
    """VI's list of walkable ground with nothing but ours in it"""
    at,places,head=wk._table(b);o=bytearray(b);o[at:at+16*places]=bytes(16*places);struct.pack_into('<I',o,head+4,0);struct.pack_into('>I',o,len(o)-8,wk.check_word(o));return wk.list_with(bytes(o),squares)
def rows():
    os.makedirs(L+'body',exist_ok=True);r=[]
    def put(n,k,b): f=L+'body/'+re.sub(r'\W','_',n)+'.rsc';open(f,'wb').write(wk.stored(b) if k==NAV else b if b[:4]==b'PSIN' else vi_body.stored([b]));  r.append((n,k,f))
    sq=pickle.load(open(L+'nav.pickle','rb'))
    for x,y in sq:                                                      # only what is newer than its packed body is made again
        n=wk.name(x,y);f=L+'body/'+re.sub(r'\W','_',n)+'.rsc';s=OUT+'%d_%d'%(x,y)
        if os.path.exists(f) and os.path.getmtime(f)>os.path.getmtime(s): r.append((n,NAV,f))
        else: put(n,NAV,open(s,'rb').read())
    l=list_only(open(piece('walkable-list.bin'),'rb').read(),sq);assert all(wk.find(l,key64(wk.name(*k)))==k[1]*wk.ACROSS+k[0] for k in sq);put('navmeshes_manifest0',DATA,l)
    if 'noroads' not in sys.argv:
        for n,f in json.load(open(L+'roads/roads.json')): r.append((n,DATA,f))                                   # roadnet.py: the regions and the overview graph
    if 'notrains' not in sys.argv: r.append(('psp_sa_trains',DATA,L+'trains/psp_sa_trains'))                       # trains.py: the trains' timetable
    if 'nopavements' not in sys.argv:
        for n,f in json.load(open(L+'pop/new/pavements.json')): r.append((n,DATA,f))
    if 'noscenes' not in sys.argv:
        for n,f in json.load(open(L+'pop/new/scenes.json')): r.append((n,DATA,f))
    if 'noparked' not in sys.argv:
        for n,f in json.load(open(L+'pop/new/parked.json'))+json.load(open(L+'pop/new/cams.json')): r.append((n,pack.TYPES if n.endswith('.ityp') else pack.MAP,f))
    return r
def archive(name,r):
    """an archive of rows [(name, class, file)] -> (job, its path)"""
    R=[dict(key='0x%016x'%key64(n),name=n,type='0x%02X'%k,types=('0x%08X'%joaat('sa_props.ityp') if n.startswith('sa_cams') else TYPES) if k==pack.MAP else '',body='b%d'%i) for i,(n,k,_) in enumerate(r)];R.sort(key=lambda a:a['key']);assert len({a['key'] for a in R})==len(R)
    j=Kit(name,{'seed':W+'vi/record-schema.bin',**{'b%d'%i:f for i,(_,_,f) in enumerate(r)}});x=pack.Archive(j,j.input('seed'));plain={'b%d'%i for i,(_,_,f) in enumerate(r) if open(f,'rb').read(4)==b'PSIN'};q=[a for a in R if a['body'] not in plain];q and x.add(q)
    for k in pack.SEED_FIRST: x.do('remove','--entry',k)
    x.do('drop-column','--entry',pack.SEED_COLUMN[0],'--column',pack.SEED_COLUMN[1])
    for a in R:
        if a['body'] in plain: x.do('add','--name',a['name'],'--with',j.input(a['body']),'--class',a['type'])
    for k in pack.SEED_LAST: x.do('remove','--entry',k)
    m=[a for a in R if int(a['type'],16)==pack.MAP]
    if m: x.records(m)                                                  # a map is found by its record: where it lies, how far it is loaded
    x.do('defrag')
    with open(x.now,'r+b') as f: f.seek(16);f.write(bytes(8))
    return j,x
def main(more=()):
    r=rows();nav=[q for q in r if q[0].startswith('navmesh')];o='D:/SADLC/out/navmeshes0.rpf'                 # the level itself opens this one in place of VI's (vdlc_level.txt)
    if 'nonav' not in sys.argv: j,x=archive(NAME+'-nav',nav);shutil.move(x.now,o);print(len(nav),'files of walkable ground',os.path.getsize(o)>>20,'MB');shutil.rmtree(j.folder,ignore_errors=True)
    own=[q for q in r if re.fullmatch(r'nodes\d+|coarsegraph\w+|trainstationdata|traintrack|junctions|pavement_nodes\d+|psp_.*',q[0])]                                   # so with the roads and the pavements: the game looks for them only in the level's own archives
    from concurrent.futures import ThreadPoolExecutor
    def paths(f,p):                                                                                                        # each archive has its own job folder, so they are made side by side
        q=[a for a in own if re.fullmatch(p,a[0])]
        if q and 'nopaths' not in sys.argv: j,x=archive(NAME+'-'+f,q);shutil.move(x.now,'D:/SADLC/out/%s.rpf'%f);print(len(q),'files of',f,flush=True);shutil.rmtree(j.folder,ignore_errors=True)
    if 'roadsonly' in sys.argv: return paths('road_nodes',r'nodes\d+|coarsegraph\w+|trainstationdata|traintrack|junctions')
    if 'trainsonly' in sys.argv: return paths('pedschedules','psp_.*')
    pool=ThreadPoolExecutor(3);jobs=[pool.submit(paths,f,p) for f,p in(('road_nodes',r'nodes\d+|coarsegraph\w+|trainstationdata|traintrack|junctions'),('pavement_nodes',r'pavement_nodes\d+'),('pedschedules','psp_.*'))]
    R=[q for q in r if q not in nav and q not in own];j,x=archive(NAME+'-pack',R)
    top=j.tmp('top/x')[:-2];os.replace(x.now,j.tmp('top/'+META));read=lambda f: open(T+'pack/'+f,encoding='utf-8').read().replace('mapport_cayo',NAME)
    def put(n,s): open(j.tmp('top/'+n),'w',encoding='utf-8',newline='\n').write(s)
    put('content.xml',read('content.xml'));put('setup2.xml',read('setup2.xml'))
    put('changesets/ccs_%s.meta'%NAME,re.sub(r'(<fileList>\n).*?(  </fileList>)',lambda m: m[1]+ITEM%('$(target)/'+META+'.rpf','RPF_FILE')+(ITEM%('$(target)/'+META+'/sa_americas/layermanifest','GAME_SHAPE_LAYER_FILE') if 'noscenes' not in sys.argv else '')+''.join(ITEM%('$(target)/'+n,t) for n,t,_ in more if t)+m[2],read('changeset.meta'),flags=re.S))
    x=pack.Archive(j,j.input('seed'));x.now=top;x.do('build','--key-from',j.input('seed'))
    for n,_,f in more: x.do('add','--name',n,'--with',f,'--class','0xFF' if n.endswith('.meta') else pack.DATA_FILE)                     # text is a plain file to the game, not a resource
    x.do('defrag');o='D:/SADLC/out/%s.rpf'%NAME;shutil.move(x.now,o);print(len(R),'files, pack',os.path.getsize(o)>>20,'MB');shutil.rmtree(j.folder,ignore_errors=True)
    for q in jobs: q.result()
POP=((('data/test_metapeds','','D:/SADLC/work/ped/peds-vi.pso'),) if 'pedtest' in sys.argv else ())+(('data/sa_pedsets','',L+'pop/new/sa_pedsets'),('data/sa_profiles','',L+'pop/new/sa_profiles'),('data/sa_wishes','',L+'pop/new/sa_wishes'),('data/sa_vehsets','',L+'pop/new/sa_vehsets'),('data/sa_vehscen','',L+'pop/new/sa_vehscen'),('data/sa_vehcustom','',L+'pop/new/sa_vehcustom'),('data/sa_dispatch','',L+'pop/new/sa_dispatch'),('data/sa_wanted','',L+'pop/new/sa_wanted'),('data/sa_perschars','',L+'trains/sa_perschars'),('data/sa_transport','',L+'trains/sa_transport'),('data/sa_metapeds','',L+'pop/new/sa_metapeds'),('data/sa_personality','',L+'pop/new/sa_personality'),('data/sa_loadouts.meta','',L+'pop/new/sa_loadouts.meta'),('data/sa_pedschedules.meta','',L+'trains/sa_pedschedules.meta'))
if __name__=='__main__': main([q for q in POP if 'nopop' not in sys.argv])
