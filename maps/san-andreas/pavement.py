"""pavement.py: San Andreas' footpaths -> VI's pavement regions (pavement_nodes<number>), along which the game lets people walk of its own accord.
A region is a square of the roads' grid. CPavementRegion: points (own number, the links that touch it, place, heading in degrees of its way, flags), sorted by y;
links (from, to, width left and right, flags 0x20 pavement / 0x10 crossing, density of people). A link lies in the region of the point it starts from"""
import sys,os,struct,math,collections,json,glob,pickle
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
import numpy as np,paths
from v2vi import regions,roads
import scenery
OFF=(1800,5600,.3);STEP=8.;NODE,LINK,REF,ROOT=0x45210129,0x06191E31,0x04DA4A78,0x79986C4A
OUT='D:/SADLC/work/life/pave/new/';TEMPLATE='D:/SADLC/work/life/pave/x/hash_00044a954086fdcf'
def network():
    """({key: place}, [(key, key, spawn chance, crossing)]) with a point at least every STEP metres"""
    cars,people,_=paths.load();add=lambda p: tuple(a+b for a,b in zip(p,OFF));P={k:add(q['at']) for k,q in people.items()}
    cell=collections.defaultdict(list)
    for k,q in cars.items():
        if q['flags']>>7&1: continue                                     # water
        for l in q['links']:
            if l in cars and k<l:
                a,b=add(q['at']),add(cars[l]['at']);n=int(math.dist(a,b)//4)+1
                for i in range(n+1): p=[u+(v-u)*i/n for u,v in zip(a,b)];cell[int(p[0]//8),int(p[1]//8)].append(p)
    import roadnet;lanes=roadnet.carriageway(OFF);road=lambda p: lanes(p[0],p[1],p[2],0.)
    E=[];fixed=0
    for k,q in people.items():
        for l in q['links']:
            if l not in people or not k<l and k in people[l]['links']: continue
            a,b=P[k],P[l];d=math.dist(a,b)
            if d<.3: continue
            n=max(1,math.ceil(d/STEP));c=min(q['flags']>>16&15,people[l]['flags']>>16&15);last=k
            for i in range(1,n+1):
                m=l if i==n else ('m',k,l,i)
                if i<n: P[m]=tuple(u+(v-u)*i/n for u,v in zip(a,b))
                E.append((last,m,c,road([(u+v)/2 for u,v in zip(P[last],P[m])])));last=m
    used={k for e in E for k in e[:2]}
    for k in sorted(used,key=lambda k:((P[k][0]+scenery.wk.FAR)//scenery.wk.SIDE,(P[k][1]+scenery.wk.FAR)//scenery.wk.SIDE)):                                                       # the height of the ground people really walk on
        h=scenery.floor(*P[k],2.5)
        if h is not None: P[k]=(*P[k][:2],h);fixed+=1
    print(len(used),'points,',fixed,'on our walkable ground;',len(E),'links,',sum(e[3] for e in E),'crossings');return {k:P[k] for k in used},E
def main():
    P,E=network();os.makedirs(OUT,exist_ok=True);pickle.dump([(P[a],P[b],x) for a,b,c,x in E],open('D:/SADLC/work/life/pave/links.pickle','wb'))
    for f in glob.glob(OUT+'pavement_nodes*'): os.remove(f)
    R=collections.defaultdict(list)
    for k,p in P.items(): R[roads.region_of(p)].append(k)
    num={}
    for r,ks in R.items():
        ks.sort(key=lambda k:(P[k][1],P[k][0]));assert len(ks)<65535
        for i,k in enumerate(ks): num[k]=(r,i)
    L=collections.defaultdict(list);touch=collections.defaultdict(list);toward={}
    for a,b,c,x in sorted(E,key=lambda e:(num[e[0]],num[e[1]])):
        r=num[a][0];i=len(L[r]);L[r].append(struct.pack('<4H4B3I',*num[a],*num[b],*((5,5,0,0) if x else (4,4,0,0)),0x10 if x else 0x20,0,0 if x else max(1,round(c*5/15))))
        for k,o in((a,b),(b,a)): touch[k].append((r,i));toward.setdefault(k,o)
    names=[];raw=open(TEMPLATE,'rb').read()
    for r,ks in sorted(R.items()):
        d=regions.parse(raw);refs=b'';nodes=b''
        order={h:i for i,(h,_) in enumerate(d.blocks)}
        for k in ks:
            p,q=P[k],P[toward[k]];t=touch[k];h=round(math.degrees(math.atan2(-(q[0]-p[0]),q[1]-p[1]))%360)
            nodes+=struct.pack('<HHIQHHI8x4f4I',*num[k],0,(len(refs)<<20)|(order[REF]+1),len(t),len(t),0,*p,p[0],h,0,0,0);refs+=b''.join(struct.pack('<HH',*v) for v in t)
        links=b''.join(L[r]);old=dict((h,bytes(b)) for h,b in d.blocks)[ROOT];root=bytearray(old);struct.pack_into('<HH',root,8,len(ks),len(ks));struct.pack_into('<HH',root,24,len(L[r]),len(L[r]))
        if not links: links=b''; struct.pack_into('<Q',root,16,0)
        new={NODE:nodes,LINK:links,REF:refs,ROOT:bytes(root)}
        for i,(h,b) in enumerate(d.blocks): d.blocks[i]=[h,bytearray(new[h])] if isinstance(d.blocks[i],list) else (h,new[h])
        if not links: links=None
        n='pavement_nodes%d'%r;body=regions.build(d);open(OUT+n,'wb').write(body);names.append((n,OUT+n))
        e={h:bytes(b) for h,b in regions.parse(body).blocks};assert e[NODE]==nodes and e[REF]==refs and e.get(LINK,b'')==(links or b'')
    json.dump(names,open('D:/SADLC/work/life/pop/new/pavements.json','w'));print(len(names),'regions; most points in one',max(map(len,R.values())),'; without links',sum(not L[r] for r in R),'; most links at a point',max(map(len,touch.values())))
if __name__=='__main__': main()
