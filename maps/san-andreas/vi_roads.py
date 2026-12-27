"""vi_roads.py: San Andreas' car paths -> VI's road regions (nodes<number>), with VI's own spawn links, so the game makes the traffic itself.
Layout and rules: v2vi's roads.py (MIT). Ours: classes and speeds by SA's highway mark, density by SA's traffic level, lane counts of SA's navigation nodes."""
import sys,os,struct,math,shutil,collections,json
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
from kit import *
import numpy as np,sa_roads
from v2vi import roads,vi_fetch
CLASS={'highway':(1,29.0,12),'street':(3,16.0,9),'track':(4,6.703125,3)}
class Node:
    __slots__=('at','density','id','ways','klass','speed')
def fetch_life():
    rows=[r for r in tables.read_file(T+'life/vi-pieces.tsv') if r['id'] in('road-region-template','road-table') and not os.path.exists(piece(r['id']+'.bin'))]
    if rows:
        j=Kit('fetch-life',{a:GAME+a for a in {r['archive'] for r in rows}},rows);vi_fetch.fetch(j)
        for f in os.listdir(j.folder+'/out'): shutil.copyfile(j.folder+'/out/'+f,piece(f))
def main(off,out):
    fetch_life();S,_,_=sa_roads.load();N={}
    for k,v in S.items():
        if v['boat']: continue
        n=N[k]=Node();n.at=tuple(float(a+b) for a,b in zip(v['at'],off));kind='highway' if v['highway'] else 'track' if v['traffic']==3 or v['spawn']<4 else 'street'
        n.klass,n.speed,d=CLASS[kind];n.density=max(1,d-2*v['traffic']);n.id=None;n.ways={b:w for b,w in v['ways'].items() if not S[b]['boat'] and b!=k}
    N=roads.network([(N,[])]);ring=[k for k in N if not roads._joint(N[k]) and not roads._joint(N[roads._along(N,k,next(iter(N[k].ways)))[0]])]
    for k in ring: del N[k]
    print('closed rings without a junction left out:',len(ring),'nodes',[N0 for N0 in ring[:3]]);ways=roads.ways(N);t=np.array(roads.vi_roads(vi_body.read(piece('road-table.bin'))));free=np.ones(len(t),bool);codes={}
    for name,w in sorted(ways.items(),key=lambda a:-len(a[1])):
        d=sum(math.dist(N[a].at,N[b].at) for a,b in zip(w,w[1:]));l=max(1,max(max(N[a].ways[b]) for a,b in zip(w,w[1:])))
        c=np.abs(np.log((t[:,0]+5)/(d+5)))+.5*np.abs(t[:,1]-l)+.03*np.abs(t[:,2]-N[w[0]].speed)-.02*t[:,3]+np.where(free,0,1e6);i=int(c.argmin());free[i]=False;codes[name]=i
    reg=roads._number(N);C=roads._codes(N,codes);made={}
    for r,keys in reg.items():
        nb,lb,sb=bytearray(),bytearray(),bytearray()
        for k in keys:
            n=N[k];to_all=sorted(n.ways,key=lambda m:N[m].id);j=roads._joint(n);ends=[(k,0.)]*2 if j else [roads._along(N,k,m)[:2] for m in to_all]
            nb+=struct.pack('<3fII',*n.at,(roads.JUNCTION if j else 0)|(roads.MANY if len(to_all)>2 else 0),0)+b''.join(struct.pack('<HH',*N[x].id) for x in(k,ends[0][0],ends[1][0]))
            nb+=struct.pack('<IeHH6BI',0,n.speed,len(lb)//32,min(65535,round(ends[0][1])),1,n.klass,len(to_all),n.density,0,2,0)
            for m in to_all:
                o=N[m];to,back=roads._lanes(n.ways[m]);ids=(*n.id,*o.id);d=math.dist(n.at,o.at);code=C[k,m]
                lb+=struct.pack('<4H3fI6BH',*ids,roads.WIDTH,0.,0.,roads.BOTH_WAYS if to and back else 0,0,0,back,to,max(1,min(255,round(d))),0,code)
                if to and d>.01: sb+=roads.spawn(n.at,o.at,ids,n.density,n.klass,to,not back,code)
        made[r]=bytes(nb),bytes(lb),bytes(sb)
    tpl=vi_body.read(piece('road-region-template.bin'));files={r:roads.body(tpl,*x) for r,x in made.items()};bad=roads.problems(files,len(t),True)
    print(len(files),'regions',len(N),'nodes',len(ways),'roads; faults',len(bad),bad[:3],'classes',collections.Counter(n.klass for n in N.values()))
    if bad: raise SystemExit(1)
    for r,b in files.items(): open(out+'nodes%d.stored.rsc'%r,'wb').write(vi_body.stored([b]))
    return ['nodes%d'%r for r in files]
if __name__=='__main__':
    os.makedirs('D:/SADLC/work/whole/out',exist_ok=True);json.dump(main((1800.,5600.,.3),'D:/SADLC/work/whole/out/'),open('D:/SADLC/work/whole/roads.json','w'))
