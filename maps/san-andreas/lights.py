"""lights.py: San Andreas' traffic lights. A navigation node of a road tells whether the way it belongs to has a light and which: bits 16-17 of its flags 0 none, 1 north-south, 2 west-east; bit 14: the light stands for the traffic towards the node it is attached to,
else for the other way. load() -> {(from, junction): kind}: who comes from `from` meets a light of that kind at the junction"""
from sa_roads import *
def load_lights():
    g=Img(G+'models/gta3.img');nav={};N,_,_=load();L={};R=[]
    for a in range(64):
        d=g.get('nodes%d.dat'%a);n,cars,ped,nv,links=struct.unpack_from('<5I',d);o=20+28*n
        for i in range(nv):
            x,y,ar,no,dx,dy,fl=struct.unpack_from('<2h2H2bI',d,o+14*i);nav[a,i]=((ar,no),fl,(x/8,y/8))
        R.append((a,d,o+14*nv,links))
    for a,d,o,links in R:
        to=[struct.unpack_from('<2H',d,o+4*i) for i in range(links)];o+=4*links+768;nl=struct.unpack_from('<%dH'%links,d,o)
        for (ar,i),v in N.items():
            if ar!=a: continue
            for k in range(v['first'],v['first']+v['n']):
                b=to[k];q=nav[nl[k]>>10,nl[k]&1023];w=q[1]>>16&3
                if w and b in N: L[frozenset(((a,i),b))]=(q[0],q[1]>>14&1,w,q[2])
    return N,L
if __name__=='__main__':
    import collections
    N,L=load_lights();print(len(L),'ways with a light',collections.Counter((v[1],v[2]) for v in L.values()))
    way=lambda k:len(N[k]['ways']);h=collections.Counter();o={}
    for e,(to,bit,w,at) in L.items():
        a,b=tuple(e);other=b if to==a else a;h[bit,min(way(to),5),min(way(other),5)]+=1
    print('bit, ways at the attached node, at the other',h.most_common(20))
    d=[round(math.dist(N[a]['at'],N[b]['at'])) for a,b in map(tuple,L)];d.sort();print('metres between the two nodes',d[len(d)//10],d[len(d)//2],d[len(d)*9//10])
    J=collections.Counter()
    for e,(to,bit,w,at) in L.items():
        for k in e:
            if way(k)>2: J[k]+=1
    print(len(J),'junctions with lit ways',collections.Counter(J.values()))
    # is the kind the heading? angle of the way against the kind
    A=collections.Counter()
    for e,(to,bit,w,at) in L.items():
        a,b=map(lambda k:N[k]['at'],e);A[w,abs(a[0]-b[0])>abs(a[1]-b[1])]+=1
    print('kind, runs west-east',A)
