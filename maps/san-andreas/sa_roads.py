"""sa_roads.py: San Andreas' car paths (NODES0.DAT .. NODES63.DAT). Reads only.
load() -> {(area, node): dict(at, width, boat, highway, traffic 0 full .. 3 low, spawn 0..15, emergency, parking, ways={other: (lanes there, lanes back)})}
A link's lanes stand in its navigation node: bits 8-10 lanes toward the node it is attached to, bits 11-13 the other way (checked by check())."""
import struct,math,sys
sys.path[:0]=['D:/SADLC/tools']
from sa import *
def load(first=8):
    g=Img(G+'models/gta3.img');N={};L=[];V={}
    for a in range(64):
        d=g.get('nodes%d.dat'%a);n,cars,ped,nav,links=struct.unpack_from('<5I',d);o=20
        for i in range(n):
            x,y,z,_,first_link,ar,no,w,_,fl=struct.unpack_from('<4h3HBBI',d,o+28*i+8)
            assert (ar,no)==(a,i),(a,i,ar,no)
            if i<cars: N[a,i]=dict(at=(x/8,y/8,z/8),width=w,first=first_link,n=fl&15,boat=bool(fl>>7&1),highway=bool(fl>>13&1),traffic=fl>>4&3,emergency=bool(fl>>8&1),spawn=fl>>16&15,parking=bool(fl>>21&1),ways={})
        o+=28*n
        for i in range(nav):
            x,y,ar,no,dx,dy,fl=struct.unpack_from('<2h2H2bI',d,o+14*i);V[a,i]=((ar,no),fl>>first&7,fl>>(first+3)&7,(dx,dy),(x/8,y/8))
        o+=14*nav;to=[struct.unpack_from('<2H',d,o+4*i) for i in range(links)];o+=4*links+768
        nl=struct.unpack_from('<%dH'%links,d,o) if o+2*links<=len(d) else None
        L.append((a,to,nl))
    lost=0
    for a,to,nl in L:
        for (ar,i),v in N.items():
            if ar!=a: continue
            for k in range(v['first'],v['first']+v['n']):
                b=to[k];x=nl[k];q=V.get((x>>10,x&1023))
                if b not in N or q is None: lost+=1;continue
                t,l,r,_,_=q
                v['ways'][b]=(l,r) if t==b else (r,l) if t==(a,i) else (1,1)
                if t not in(b,(a,i)): lost+=1
    return N,V,lost
def check(N):
    """right-hand traffic: the opposite carriageway of a one-way road lies on the left. -> (left, right)"""
    one=[(a,b) for a in N for b,(t,k) in N[a]['ways'].items() if t and not k and not N[a]['boat']];C={};out=[0,0]
    m=lambda a,b: [(N[a]['at'][k]+N[b]['at'][k])/2 for k in(0,1)];u=lambda a,b: [(N[b]['at'][k]-N[a]['at'][k])/max(math.dist(N[a]['at'][:2],N[b]['at'][:2]),.01) for k in(0,1)]
    for e in one: p=m(*e);C.setdefault((int(p[0]//40),int(p[1]//40)),[]).append((p,u(*e)))
    for c,v in C.items():
        near=[x for i in(-1,0,1) for j in(-1,0,1) for x in C.get((c[0]+i,c[1]+j),())]
        for p,d in v:
            q=[(math.dist(p,r),r) for r,e in near if d[0]*e[0]+d[1]*e[1]<-.95 and 6<math.dist(p,r)<40]
            if q: r=min(q)[1];s=d[0]*(r[1]-p[1])-d[1]*(r[0]-p[0]);out[s<0]+=1
    return out,len(one)
if __name__=='__main__':
    import collections
    N,V,lost=load();print(len(N),'car nodes, links lost',lost,'one way roads: other side on the left / right',check(N))
    c=lambda k: collections.Counter(v[k] for v in N.values()).most_common(8)
    for k in('boat','highway','traffic','spawn','emergency','parking','n','width'): print(k,c(k))
    print('lanes',collections.Counter(w for v in N.values() for w in v['ways'].values()).most_common(12))
    print('not both ways',sum(a not in N[b]['ways'] for a in N for b in N[a]['ways']))
