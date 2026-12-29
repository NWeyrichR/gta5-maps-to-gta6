"""paths.py: San Andreas' own paths (NODES0..63.DAT in gta3.img): where cars drive, boats sail and people walk.
load() -> cars, people: {(area, number): dict(at, links, width, flags)}, links: {node: {node: (lanes there, lanes back)}} for cars. Places are SA's own, without our offset"""
import struct,collections
from sa import *
def load():
    g=Img(G+'models/gta3.img');cars,people,navi,raw={},{},{},{}
    for a in range(64):
        b=g.get('nodes%d.dat'%a);n,nv,np_,nn,nl=struct.unpack_from('<5I',b);assert n==nv+np_;o=20;N=[]
        for i in range(n):
            x,y,z,cost,link,area,node,width,flood,fl=struct.unpack_from('<8x3h h H H H B B I',b,o+28*i);assert (area,node)==(a,i),(a,i,area,node)
            N.append(dict(at=(x/8,y/8,z/8),width=width/16,flood=flood,flags=fl,n=fl&15,link=link))
        o+=28*n
        for i in range(nn):
            x,y,ta,tn,dx,dy,f=struct.unpack_from('<2h2H2bI',b,o+14*i);navi[a,i]=dict(at=(x/8,y/8),to=(ta,tn),dir=(dx/100,dy/100),width=(f&255)/16,left=f>>8&7,right=f>>11&7,light=f>>16&3)
        o+=14*nn;L=[struct.unpack_from('<HH',b,o+4*i) for i in range(nl)];o+=4*nl;o+=768;V=[struct.unpack_from('<H',b,o+2*i)[0] for i in range(nl)];o+=2*nl;Len=b[o:o+nl]
        for i,q in enumerate(N): q['links']=L[q['link']:q['link']+q['n']];q['navi']=[(v>>10,v&1023) for v in V[q['link']:q['link']+q['n']]] if i<nv else [];(cars if i<nv else people)[a,i]=q
    return cars,people,navi
if __name__=='__main__':
    c,p,n=load();print('cars',len(c),'people',len(p),'navi',len(n))
    print('links to nowhere',sum(l not in c for q in c.values() for l in q['links']),sum(l not in p for q in p.values() for l in q['links']),'one way links',sum(k not in p[l]['links'] for k,q in p.items() for l in q['links'] if l in p))
    for k in range(4,32): m=sum(q['flags']>>k&1 for q in c.values());m2=sum(q['flags']>>k&1 for q in p.values());print(k,m,m2,end=' | ')
    print();print('spawn chance',collections.Counter(q['flags']>>16&15 for q in c.values()),collections.Counter(q['flags']>>16&15 for q in p.values()))
    print('navi lanes',collections.Counter((q['left'],q['right']) for q in n.values()).most_common(12));bad=0
    for k,q in c.items():
        for l,v in zip(q['links'],q['navi']):
            if v not in n: bad+=1
    print('missing navi',bad)
    x=[q['at'] for q in c.values()];print([ (min(v[i] for v in x),max(v[i] for v in x)) for i in range(3)])
