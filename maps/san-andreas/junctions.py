"""junctions.py: GTA VI's file of junctions (road_nodes.rpf, `junctions`) for San Andreas' roads: which lane leads where, who has green when. Without a record a crossing has neither lights nor lanes, and must carry the bit 0x80000000 (all of VI's do).
Learnt from VI's 1546 records: an entrance is the node before the junction, lane 0 the leftmost; the bit k of its mask is green in phase k; the most usual cycle has a last phase without any green, for the people on foot. Where San Andreas has a light its
own data say so (lights.py), and which of its two phases, north-south or west-east."""
import sys,math,struct,collections
from v2vi import metafile
from lights import *
from v2vi.roads import _lanes
FAR=struct.unpack('<f',struct.pack('<I',0x7F7FFFFF))[0]
GREEN,WALK=(12.,12.),9.                                                                              # seconds; VI: mostly 10 to 16
def lit():
    """{junction: {node before it: 1 north-south or 2 west-east}} from San Andreas"""
    N,L=load_lights();o=collections.defaultdict(dict)
    for e,(to,bit,w,at) in L.items():
        for k in e:
            other,=e-{k}
            if len(N[k]['ways'])>2 and len(N[other]['ways'])<=2 or (len(N[k]['ways'])>2 and k==to and bit): o[k][other]=w
    return {k:v for k,v in o.items() if len(v)>1}
def turn(a,k,b):
    u=(k[0]-a[0],k[1]-a[1]);v=(b[0]-k[0],b[1]-k[1]);d=(math.degrees(math.atan2(v[1],v[0])-math.atan2(u[1],u[0]))+180)%360-180
    return 'back' if abs(d)>150 else 'left' if d>40 else 'right' if d<-40 else 'on'
def records(N,LIT):
    """[(node, [(node before, lane, mask, [(node after, lane, turn, metres)])])]; N: roadnet's nodes with their numbers"""
    out=[]
    for k,was in LIT.items():
        if k not in N or len(N[k].ways)<3: continue
        n=N[k];ent=[]
        for a in sorted(n.ways,key=lambda m:N[m].id):
            into=_lanes(n.ways[a])[1]                                                                       # lanes from a to here
            if not into: continue
            p=N[a].at;w=was.get(a) or next((was[x] for x in N[a].ways if x in was and x!=k),None) or (2 if abs(p[0]-n.at[0])>abs(p[1]-n.at[1]) else 1)
            E=[(b,turn(p,n.at,N[b].at),_lanes(n.ways[b])[0]) for b in n.ways if b!=a and _lanes(n.ways[b])[0]]
            if not E: continue
            E=[q for q in E if q[1]!='back'] or E;have={t for _,t,_ in E}
            for lane in range(into):
                may={'on','back'}|({'left'} if lane==0 or 'on' not in have and 'right' not in have else set())|({'right'} if lane==into-1 or 'on' not in have and 'left' not in have else set());q=[e for e in E if e[1] in may] or E
                ent.append((a,lane,w,[(b,0 if t=='left' else out_-1 if t=='right' else min(lane,out_-1),t,math.dist(p,n.at)+math.dist(n.at,N[b].at)) for b,t,out_ in sorted(q,key=lambda e:N[e[0]].id)]))
        if len({e[0] for e in ent})<2: continue
        out.append((k,ent))
    return sorted(out,key=lambda r:N[r[0]].id)
ROOT,NODE,ENTRY,WAY,PHASE=0x73B24A10,0xEBA8AEBB,0xABC0CC55,0xBADD6DEF,0xAEF55528;MOST=(1<<20)//0xB0                                                   # a block of VI's holds at most 1 MB
def body(template,N,R):
    """the file. From VI's own only the description of the classes; no place, junction or number"""
    m=metafile.parse(template);assert [m.class_of(c).size for c in(ROOT,NODE,ENTRY,WAY,PHASE)]==[0x10,0x58,0x50,0xB0,0x18]
    nodes,ents,ways,ph=bytearray(),bytearray(),[bytearray()],bytearray();ref=lambda b,at,n: struct.pack('<QHHI',at<<20|b,n,n,0) if n else bytes(16);W0=5
    for k,ent in R:
        e0,p0=len(ents),len(ph)
        for t in(*GREEN,WALK): ph+=struct.pack('<fI',t,0)+bytes(16)                                      # no lamps of VI's in it
        for a,lane,w,to in ent:
            if len(ways[-1])//0xB0+len(to)>MOST: ways.append(bytearray())
            x=bytearray(0x50);x[8:24]=ref(W0+len(ways)-1,len(ways[-1]),len(to));struct.pack_into('<HH',x,0x18,*N[a].id);struct.pack_into('<HB',x,0x44,w,lane);ents+=x
            for b,l,t,d in to:
                y=bytearray(0xB0);c=0. if t in('on','back') else .38;struct.pack_into('<HH5f',y,0x78,*N[b].id,FAR,FAR,c,c,d*(1. if t in('on','back') else .68 if t=='right' else .9));struct.pack_into('<4B',y,0xA8,l,t=='right',0,1);ways[-1]+=y
        n=bytearray(0x58);struct.pack_into('<HH',n,0,*N[k].id);n[8:24]=ref(1,e0,len(ent));n[0x28:0x38]=ref(2,p0,3);struct.pack_into('<i',n,0x38,2);nodes+=n
    m.blocks=[[ENTRY,bytes(ents)],[PHASE,bytes(ph)],[ROOT,ref(4,0,len(R))],[NODE,bytes(nodes)]]+[[WAY,bytes(w)] for w in ways];m.root,m.tail,m.guids=3,bytes(8),b'';b=metafile.build(m)
    q=metafile.parse(b);assert [x[1] for x in q.blocks]==[x[1] for x in m.blocks];return b
