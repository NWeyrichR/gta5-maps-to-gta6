"""roadnet.py: San Andreas' car paths -> VI's road regions (nodes<number>) AND VI's overview graph, without which the game loads no road region at all:
  coarsegraphnodes            every node with the junction bit (0x100, cleared here), all regions in one list sorted by y; 60 bytes: the node with its number in this list, its place in its region, its first link; two blank rows at the end
  coarsegraphlinks            20 bytes: to (0, number), metres, lanes there and back, rank of the target from north to south, mask of the turns allowed (all), flags, road code; 8 blank rows at the end
  coarsegraphroadsegmentdata  24 bytes, the place in it is the road code: (2 x link + 1, node) of the first and of the last link, metres, mean lanes, speed, density
Rules counted in VI's 63,806 overview nodes: a road runs from one real junction (or end) to the next, has a code for each direction (one-way roads one for both links) and always passes at
least one node with two links that bears the junction bit; a junction's second end is the junction its first link leads to. Layout of the regions: v2vi's roads.py (MIT)."""
import sys,os,struct,math,collections,json
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
from kit import *
import sa_roads
from v2vi import roads,metafile
CLASS={'highway':(1,29.0,14),'street':(3,16.0,11),'track':(4,6.703125,6)};MOST=100;OUT='D:/SADLC/work/life/roads/';VI='D:/SADLC/work/life/coarse/hash_'
FILES=(('coarsegraphnodes','b5ba1e807ba60bba',60),('coarsegraphlinks','c27789d948118d8f',20),('coarsegraphroadsegmentdata','17676d8d47281cdf',24))
class Node:
    __slots__=('at','density','id','ways','klass','speed','joint','end','big','rail','mark')
    def __init__(n): n.rail=n.mark=0
LEVEL=(1.,.65,.35,.15)                                                                                           # San Andreas' four levels of traffic of a node, full to low
def busy():
    """(x, y) -> share of the traffic: how many cars San Andreas lets into a district of that kind by day (popcycle.dat: 18 in business streets, 9 in gangland, 4 at the golf club), 15 = all"""
    import pop
    C=pop.cycle();K=[(z[1],z[2],z[3]) for z in pop.zones()];K.sort(key=lambda z:(z[1][0]-z[0][0])*(z[1][1]-z[0][1]))      # the smallest box counts
    def f(x,y):
        t=next((t for a,b,t in K if a[0]<=x<=b[0] and a[1]<=y<=b[1]),3)
        return .3 if t>=len(C) else min(1.,sum(C[t][h]['cars'] for h in range(4,10))/6/15)
    return f
def no_lawns(N):
    """takes the links of lawns.json (over grass between two roads) out, with what is left of a way that led only there; one stays if without it somebody could not get in or out (lanes counted)"""
    f='D:/SADLC/work/life/lawns.json'
    if not os.path.exists(f): return
    lanes=lambda a,b: N[a].ways[b][0]                                                                                # there
    def cut(a,b): return N[a].ways.pop(b),N[b].ways.pop(a)
    def way(a,b,most=900.):
        """can one drive from a to b?"""
        seen={a};q=collections.deque([(a,0.)])
        while q:
            k,d=q.popleft()
            if k==b: return True
            for m in N[k].ways:
                if m not in seen and lanes(k,m) and d<most: seen.add(m);q.append((m,d+math.dist(N[k].at,N[m].at)))
        return False
    out=kept=0
    J=json.load(open(f));L=lambda k: [tuple(map(tuple,e)) for e in J[k]]
    for a,b in L('golf'):                                                                                            # nothing but its own carts drove there
        if a in N and b in N and b in N[a].ways: cut(a,b)
    for k in [k for k in N if not N[k].ways]: del N[k]
    for a,b in L('strips'):
        if a not in N or b not in N or b not in N[a].ways: continue
        chain=[(a,b)]                                                                                                # as far as the way has no side street
        for p,k in((b,a),(a,b)):
            while len(N[k].ways)==2:
                m=next(x for x in N[k].ways if x!=p);e=(k,m)
                if e in chain or (m,k) in chain or math.dist(N[a].at,N[m].at)>60: break
                chain.append(e);p,k=k,m
        ends=[k for k in {k for e in chain for k in e} if len(N[k].ways)!=2]
        if len(ends)!=2: kept+=1;continue
        u,v=ends;was=[(x,y,*cut(x,y)) for x,y in chain];both=N[u].ways and N[v].ways and way(u,v) and way(v,u)
        if both:
            out+=1
            for k in {k for e in chain for k in e}:
                if not N[k].ways: del N[k]
        else:
            kept+=1
            for x,y,p,q in was: N[x].ways[y]=p;N[y].ways[x]=q
    print('ways over lawns taken out',out,'kept',kept)
SPLITS,MEETS=4,2
def meets(n):
    """what kind of junction, as VI marks them (counted in its 14,000): one way in and several out 4, several in and one out 2, two in and two out without a side street none; only the others are crossings (0x10), where cars slow down and give way.
    With 0x10 on all of them everybody braked at the exits and entries of motorways"""
    if len(n.ways)<3: return 0
    out=sum(w[0]>0 for w in n.ways.values());into=sum(w[1]>0 for w in n.ways.values())
    return SPLITS if into==1 and out>1 else MEETS if out==1 and into>1 else roads.MANY
def network(off):
    S,_,_=sa_roads.load();N={};B=busy()
    for k,v in S.items():
        if v['boat']: continue
        n=N[k]=Node();n.at=tuple(float(a+b) for a,b in zip(v['at'],off));kind='highway' if v['highway'] else 'track' if v['traffic']==3 or v['spawn']<4 else 'street'
        n.klass,n.speed,d=CLASS[kind];n.density=max(1,round(d*LEVEL[v['traffic']]*B(*v['at'][:2])));n.id=None;n.ways={b:w for b,w in v['ways'].items() if not S[b]['boat'] and b!=k}
    no_lawns(N)
    if 'norails' not in sys.argv: crossings(N,off)
    N=roads.network([(N,[])]);real=lambda k: len(N[k].ways)!=2
    for k in [k for k in N if not real(k) and not real(roads._along(N,k,next(iter(N[k].ways)))[0])]: del N[k]        # closed rings that touch nothing
    new=0
    for a in list(N):
        for b in list(N[a].ways):
            if a<b and real(a) and real(b):                                                                       # two junctions side by side: a node in the middle, as in VI
                k=(9000+new//1000,new%1000);new+=1;p,q=N[a],N[b];n=N[k]=Node();n.at=tuple((x+y)/2 for x,y in zip(p.at,q.at));s=max(p,q,key=lambda c:c.klass);n.klass,n.speed,n.density,n.id=s.klass,s.speed,min(p.density,q.density),None
                n.ways={a:q.ways[a],b:p.ways[b]};w=p.ways.pop(b);v=q.ways.pop(a);p.ways[k]=w;q.ways[k]=v
    for k,n in N.items(): n.joint=real(k);n.end=len(n.ways)==1
    W=list(roads.ways(N).values())
    for w in W:
        for k in(w[1],w[-2]): N[k].joint=True
        if N[w[0]].end or N[w[-1]].end:
            for k in w[1:-1]: N[k].end=True
    return N,W,new
TRAIN_AHEAD,ROAD_AHEAD,CLEAR=4,0x400,8.                                                                             # second word of a node: "a train may come here" on the road, "a road crosses here" on the rails. All of VI's 736 crossings have exactly one end of the road's link marked (0.0% of the other nodes), 85% a node of the rails
def crossings(N,off):
    """where a road crosses the railway at the same height: a node of the road at the rails with VI's mark, so that drivers look out for trains"""
    import trains
    L=[p for p,_ in trains.line(off)];n=len(L);G=collections.defaultdict(list);new=0;K=set()
    for i in range(n):
        p,q=L[i],L[(i+1)%n]
        for c in {(int(t[0]//50),int(t[1]//50)) for t in(p,q)}: G[c].append((i,p,q))
    for a in list(N):
        for b in list(N[a].ways):
            if b not in N or a>b or b not in N[a].ways or N[a].rail: continue
            p,q=N[a].at,N[b].at;best=None
            for c in {(x,y) for x in range(int(min(p[0],q[0])//50)-1,int(max(p[0],q[0])//50)+2) for y in range(int(min(p[1],q[1])//50)-1,int(max(p[1],q[1])//50)+2)}:
                for i,r,t in G[c]:
                    dx,dy,ex,ey=q[0]-p[0],q[1]-p[1],t[0]-r[0],t[1]-r[1];d=dx*ey-dy*ex
                    if abs(d)<1e-6: continue
                    f=((r[0]-p[0])*ey-(r[1]-p[1])*ex)/d;g=((r[0]-p[0])*dy-(r[1]-p[1])*dx)/d
                    if 0<=f<=1 and 0<=g<=1 and abs(p[2]+f*(q[2]-p[2])-r[2]-g*(t[2]-r[2]))<2: best=(f,i if g<.5 else (i+1)%n)
            if best is None: continue
            f,i=best;K.add(i);at=tuple(x+f*(y-x) for x,y in zip(p,q));e=min((a,b),key=lambda k:math.dist(N[k].at[:2],at[:2]))
            if math.dist(N[e].at[:2],at[:2])>CLEAR and a in N[b].ways:
                e=(9700+new//1000,new%1000);new+=1;x,y=N[a],N[b];m=N[e]=Node();m.at=at;s=max(x,y,key=lambda c:c.klass);m.klass,m.speed,m.density,m.id=s.klass,s.speed,min(x.density,y.density),None
                m.ways={a:y.ways[a],b:x.ways[b]};w=x.ways.pop(b);v=y.ways.pop(a);x.ways[e]=w;y.ways[e]=v;SPLIT[e]=(a,b)
            N[e].mark=TRAIN_AHEAD
    CROSS.clear();CROSS.update(K);print('level crossings',sum(n.mark>0 for n in N.values()),'nodes of the road, of them new',new,'; of the rails',len(K))
CROSS=set();SPLIT={}
def rails(N,W,off):
    """San Andreas' railway (trains.py) into the same graph: a ring, cut into roads at its stops, as VI has a road between any two places a train can be sent to"""
    import trains
    L=trains.line(off);V=trains.speeds(L);n=len(L);K=[(9500+i//1000,i%1000) for i in range(n)]
    for i,(at,stop) in enumerate(L):
        q=N[K[i]]=Node();q.at=tuple(map(float,at));q.klass,q.speed,q.density,q.id=trains.CLASS,V[i],0,None;q.rail=trains.RAIL|(trains.STOP if stop else 0);q.ways={K[(i+1)%n]:(1,0),K[i-1]:(0,1)};q.joint=stop;q.end=False;q.mark=ROAD_AHEAD if i in CROSS else 0
    for i in range(n):                                                                                                # a joint where the rails enter another region (VI: 530 of 572 borders): the way of a train is made from joint to joint, and one that has to cross a region that is not loaded ends at its border
        if roads.region_of(L[i][0])!=roads.region_of(L[i-1][0]): N[K[i]].joint=True
    J=[i for i,(_,s) in enumerate(L) if s]
    for a,b in zip(J,J[1:]+[J[0]+n]):
        w=[K[i%n] for i in range(a,b+1)];W.append(w)
        for k in(w[1],w[-2]): N[k].joint=True
def walk(N,a,b):
    """from a by way of b to the next node with the junction bit: (its key, metres, last key before it)"""
    d=metres(N,a,b)
    while not N[b].joint: a,b=b,next(m for m in N[b].ways if m!=a);d+=metres(N,a,b)
    return b,d
def metres(N,a,b): return max(1,min(255,round(math.dist(N[a].at,N[b].at))))
PARK=2.3                                                                                                          # room a parked car needs beside the lanes
def widths(N):
    """{(node, next): (metres a lane, metres from the middle to the kerb where cars may park on that side, else None)}: measured on the map, the same lane for both directions"""
    f=OUT+'widths.pickle';import pickle,curb
    if os.path.exists(f) and os.path.getmtime(f)>os.path.getmtime(curb.__file__):
        o=pickle.load(open(f,'rb'))
        for e,(a,b) in SPLIT.items():                                                                             # a road cut in two at the rails keeps its width
            if (a,b) in o:
                for k in((a,e),(e,b)): o.setdefault(k,o[a,b])
                for k in((b,e),(e,a)): o.setdefault(k,o[b,a])
        return o
    g=curb.ground();K={};o={}
    for a in N:
        for b in N[a].ways:
            p,q=N[a].at,N[b].at;d=math.dist(p[:2],q[:2])
            if d<.5: K[a,b]=None;continue
            u=((q[0]-p[0])/d,(q[1]-p[1])/d);r=[g.kerb(p[0]+u[0]*d*t,p[1]+u[1]*d*t,p[2]+(q[2]-p[2])*t+.3,u[1],-u[0]) for t in(.3,.5,.7)];r=[x[0] for x in r if x];K[a,b]=min(r) if len(r)>1 else None
    for (a,b),k in K.items():
        if a>b: continue
        l=K[b,a];to,back=roads._lanes(N[a].ways[b]);street=N[a].klass==3 and N[b].klass==3;w=[]
        if to and back:
            side=[(k,to),(l,back)];park=[street and x is not None and 3.2*n+PARK<=x<=13 for x,n in side];w=[(x-(PARK if q else 0))/n for (x,n),q in zip(side,park) if x is not None]
        else:
            n=to or back;whole=k+l if k is not None and l is not None else None;park=[street and whole is not None and 3.2*n+PARK*(1+i)<=whole<=26 for i in(0,1)];w=[(whole-PARK*sum(park))/n] if whole else []
        lane=max(3.,min(5.,min(w))) if w else roads.WIDTH;o[a,b]=(lane,k if park[0] else None);o[b,a]=(lane,l if park[1] else None)
    pickle.dump(o,open(f,'wb'));return o
def carriageway(off=(1800.,5600.,.3)):
    """a test: does (x, y, z) lie on the lanes of a road? By the measured width; margin: metres that are left at its edge"""
    N,_,_=network(off);W=widths(N);C={}
    for a in N:
        for b in N[a].ways:
            if (b in N and a in N[b].ways and a>b) or (a,b) not in W: continue
            p,q=N[a].at,N[b].at;to,back=roads._lanes(N[a].ways[b]);w,k=W[a,b];l=W.get((b,a),(w,None))[1];one=not(to and back);n=max(to,back);right=k if k else w*n/2 if one else w*max(1,to);left=l if l else w*n/2 if one else w*max(1,back)
            m=int(math.dist(p[:2],q[:2])//12)+1
            for c in {(int((p[0]+(q[0]-p[0])*i/m)//24),int((p[1]+(q[1]-p[1])*i/m)//24)) for i in range(m+1)}: C.setdefault(c,[]).append((p,q,left,right))
    def on(x,y,z,margin=.3):
        for i in(-1,0,1):
            for j in(-1,0,1):
                for p,q,left,right in C.get((int(x//24)+i,int(y//24)+j),()):
                    d=math.dist(p[:2],q[:2])
                    if d<.1: continue
                    u=((q[0]-p[0])/d,(q[1]-p[1])/d);s=(x-p[0])*u[0]+(y-p[1])*u[1]
                    if -2<=s<=d+2 and abs(p[2]+(q[2]-p[2])*max(0,min(1,s/d))-z)<3 and -left+margin<(x-p[0])*u[1]-(y-p[1])*u[0]<right-margin: return True
        return False
    return on
def build(off=(1800.,5600.,.3)):
    N,W,new=network(off);LANE=widths(N)
    if 'norails' not in sys.argv: rails(N,W,off);LANE.update({(a,b):(1.5,None) for a in N if N[a].rail for b in N[a].ways})
    reg=roads._number(N);order=lambda k: sorted(N[k].ways,key=lambda m:N[m].id)
    big=sorted((k for k in N if N[k].joint),key=lambda k:(N[k].at[1],N[k].id));C={};rows=[]
    for i,k in enumerate(big): N[k].big=i
    lanes=lambda a,b: roads._lanes(N[a].ways[b])[0]
    for w in W:
        both=[]
        for v in(w,w[::-1]):
            E=list(zip(v,v[1:]))
            if not any(lanes(a,b) for a,b in E): both.append(None);continue
            J=[i for i,k in enumerate(v) if N[k].joint];l=[metres(N,a,b) for a,b in E];s=sum(l);q=[N[v[i]] for i in J];f=lambda i: (2*order(v[i]).index(v[i+1])+1,N[v[i]].big)
            both.append(len(rows));rows.append(struct.pack('<4H4f',*f(J[0]),*f(J[-2]),s,sum(x*lanes(a,b) for x,(a,b) in zip(l,E))/s,sum(n.speed for n in q)/len(q),sum(n.density for n in q)/len(q)))
        c,r=both;c,r=(r if c is None else c),(c if r is None else r)
        for a,b in zip(w,w[1:]): C[a,b]=c;C[b,a]=r
    assert len(rows)<65535 and len(big)<65000,(len(rows),len(big));made={}
    for r,keys in reg.items():
        nb,lb,sb=bytearray(),bytearray(),[]
        for k in keys:
            n=N[k];o=order(k);e=[walk(N,k,m) for m in o];ends=((k,0),e[0]) if n.joint else e
            nb+=struct.pack('<3fII',*n.at,(roads.JUNCTION if n.joint else 0)|meets(n)|n.rail,n.mark)+b''.join(struct.pack('<HH',*N[x].id) for x in(k,ends[0][0],ends[1][0]))
            nb+=struct.pack('<IeHH6BI',0,n.speed,len(lb)//32,min(65535,ends[0][1]),1,n.klass,len(o),n.density,255 if n.end else 0,8 if n.rail else 2,0)
            for m in o:
                to,back=roads._lanes(n.ways[m]);ids=(*n.id,*N[m].id)
                lb+=struct.pack('<4H3fI6BH',*ids,LANE[k,m][0],0.,0.,roads.BOTH_WAYS if to and back else 64 if n.rail else 0,0,0,back,to,metres(N,k,m),0,C[k,m])
                if to and not n.rail and not n.mark and not N[m].mark and math.dist(n.at,N[m].at)>.01 and N[m].id[0]==r:                                         # never into another region: that one may not be loaded yet, and the game falls (none of VI's 60,994 does)
                    roads.WIDTH=LANE[k,m][0]                                                                       # it puts the car half a lane to the right
                    x=roads.spawn(n.at,N[m].at,ids,n.density,n.klass,to,not back,C[k,m])
                    if roads.region_of(struct.unpack_from('<3f',x,8))==r: sb.append(x)
        made[r]=nb,bytes(lb),sb
    cell=collections.defaultdict(list)                                                                            # the game keeps at most 155 places for cars to appear in a square of 128 m (one more and it falls); VI has up to 103
    for r in made:
        for x in made[r][2]: cell[struct.unpack_from('<I',x,40)[0]].append(x)
    keep=set()
    for q in cell.values(): keep.update(sorted(q,key=lambda x:-struct.unpack_from('<f',x,36)[0])[:MOST])
    print('places for cars',sum(map(len,cell.values())),'most in a square',max(map(len,cell.values())),'squares over the limit',sum(len(q)>MOST for q in cell.values()),'kept',len(keep))
    made={r:(a,b,b''.join(x for x in c if x in keep)) for r,(a,b,c) in made.items()}
    import junctions;global LIT                                                                                   # the junctions with a record of their own (lanes, lights) go without the bit that says "none here"
    LIT=[] if 'nolights' in sys.argv else junctions.records(N,junctions.lit())
    for k in N:
        if N[k].joint and meets(N[k])&roads.MANY: r,i=N[k].id;struct.pack_into('<I',made[r][0],52*i+12,struct.unpack_from('<I',made[r][0],52*i+12)[0]|0x80000000)
    for k,_ in LIT: r,i=N[k].id;x,at=made[r][0],52*i+12;struct.pack_into('<I',x,at,struct.unpack_from('<I',x,at)[0]&~0x80000000|roads.JUNCTION|roads.MANY)
    made={r:(bytes(a),b,c) for r,(a,b,c) in made.items()}
    cn,cl=bytearray(),bytearray()
    for k in big:
        n=N[k];r,i=n.id;x=bytearray(made[r][0][52*i:52*i+52]);struct.pack_into('<I',x,12,struct.unpack_from('<I',x,12)[0]&~roads.JUNCTION);struct.pack_into('<HH',x,20,0,n.big);cn+=x+struct.pack('<HHI',r,i,len(cl)//20)
        o=order(k);T=[walk(N,k,m) for m in o];rank=sorted(range(len(o)),key=lambda q:-N[T[q][0]].big);first=struct.unpack_from('<H',x,0x26)[0]
        for q,m in enumerate(o):
            f=made[r][1][32*(first+q):][:32]                                                                       # the lanes stand here the other way round than in v2vi's note: there first, as the game reads them
            cl+=struct.pack('<HHHBBHHII',0,N[T[q][0]].big,min(65535,T[q][1]),f[0x1A],f[0x1B],rank.index(q),0xFFFF,struct.unpack_from('<I',f,20)[0],C[k,m])
    return N,W,new,reg,made,bytes(cn),bytes(cl),b''.join(rows)
def overview(name,h,size,data):
    """the file from VI's own one: only the description of the classes and, for nodes and links, its blank rows at the end are taken"""
    m=metafile.parse(open(VI+h,'rb').read());i=max(range(len(m.blocks)),key=lambda i:len(m.blocks[i][1]));old=m.blocks[i][1];n=len(data)//size
    if name=='coarsegraphnodes':
        for q in(0,1): x=bytearray(old[-120+60*q:][:60]);assert x[:4]==struct.pack('<f',math.nan) or math.isnan(struct.unpack_from('<f',x)[0]);struct.pack_into('<HH',x,20,0,n+q);struct.pack_into('<I',x,56,LINKS+2*q);data+=x
    if name=='coarsegraphlinks': data+=old[-160:]
    m.blocks[i]=(m.blocks[i][0],data);r=bytearray(m.blocks[m.root-1][1]);struct.pack_into('<II',r,0,len(data)//size,len(data)//size);m.blocks[m.root-1]=(m.blocks[m.root-1][0],bytes(r));return metafile.build(m)
def order_of(N,a,b): return sorted(N[a].ways,key=lambda m:N[m].id).index(b)
if __name__=='__main__':
    N,W,new,reg,made,cn,cl,seg=build();LINKS=len(cl)//20;tpl=vi_body.read(piece('road-region-template.bin'));files={r:roads.body(tpl,*x) for r,x in made.items()}
    bad=[b for b in roads.problems(files,len(seg)//24,True) if 'not the same both ways' not in b];ids={N[k].big for k in N if N[k].joint}
    for i in range(0,len(cl),20):
        if struct.unpack_from('<H',cl,i+2)[0] not in ids or struct.unpack_from('<I',cl,i+16)[0]>=len(seg)//24: bad.append('overview link %d'%(i//20))
    kinds=collections.Counter((min(3,len(N[w[0]].ways)),len(w)-1) for w in W);print(len(files),'regions,',len(N),'nodes (%d put between two junctions),'%new,len(ids),'in the overview,',LINKS,'links,',len(W),'roads,',len(seg)//24,'codes; faults',len(bad),bad[:4])
    if bad: raise SystemExit(1)
    L=[]
    for r,b in files.items(): L.append(('nodes%d'%r,b))
    for (n,h,s),d in zip(FILES,(cn,cl,seg)): L.append((n,overview(n,h,s,d)))
    if LIT:
        import junctions;L.append(('junctions',junctions.body(open('D:/SADLC/work/life/coarse/junctions','rb').read(),N,LIT)));print(len(LIT),'junctions with lights,',sum(len(e) for _,e in LIT),'lanes into them')
    for n,b in L: open(OUT+n+'.rsc','wb').write(vi_body.stored([b]) if b[:4]!=b'PSIN' else b)
    if any(k[0]>=9500 and N[k].rail for k in N if isinstance(k[0],int)):                                               # the two files beside the regions that tell the game its stations; without them it falls when a train stops at one
        import trains;ring=sorted(k for k in N if N[k].rail)
        for n,b in trains.stations([(N[k].id,N[k].at,N[k].joint and bool(N[k].rail&trains.STOP)) for k in ring],lambda i,j: order_of(N,ring[i],ring[j])): open(OUT+n+'.rsc','wb').write(vi_body.stored([b]) if b[:4]!=b'PSIN' else b);L.append((n,b))
    json.dump([(n,OUT+n+'.rsc') for n,_ in L],open(OUT+'roads.json','w'))
