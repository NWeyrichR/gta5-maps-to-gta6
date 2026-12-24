"""make_roads.py: GTA V's road nodes (out/nodes_all.txt, written by cwx nodes) -> out/roads.bin, GTA VI's own road regions, for the plugin vc2vi_map (ROADS).
The game's drivers, police, ambulances and the GPS read these. Layout of the memory: docs/ROADS.md.
file: u32 regions; for each: u32 region, u32 nodes, u32 links, nodes (0x34 bytes each, by y), links (0x20 bytes each)"""
import collections,math,struct,sys
sys.path.insert(0,'D:/GTAV/tools');import area
CORE=area.tiles();inside=lambda p:area.tile(p[0],p[1]) in CORE
N,F,A,W={},{},collections.defaultdict(set),{}
for l in open('D:/GTAV/out/nodes_all.txt'):
    q=l.split()
    if q[0]=='n':
        p=area.place(*map(float,q[3:6]));f=list(map(int,q[6:11]))
        if inside(p) and p[2]>.6 and f[1]>>3 in (0,15,16,17,20): N[q[1],q[2]]=p;F[q[1],q[2]]=f   # boats lie on the lake, at 0
    elif q[1:3]!=q[3:5]: a,b=(q[1],q[2]),(q[3],q[4]);A[a].add(b);W[a,b]=(int(q[7])>>5&7,int(q[7])>>2&7,int(q[6])>>4&7,int(q[6])>>7,int(q[6])&2,int(q[5]))
A={k:{m for m in A[k] if m in N} for k in N}
for k in list(A):
    for m in list(A[k]): A[m].add(k)
for (a,b),(to,fro,mid,neg,nar,fl) in list(W.items()): W.setdefault((b,a),(fro,to,mid,neg,nar,fl))
# only roads that hang together: a lost piece of three nodes helps nobody
seen={};
for k in N:
    if k in seen: continue
    S=[k];seen[k]=k;c=0
    while S:
        x=S.pop();c+=1
        for m in A[x]:
            if m not in seen: seen[m]=k;S.append(m)
size=collections.Counter(seen.values());N={k:p for k,p in N.items() if size[seen[k]]>=8};A={k:A[k]&N.keys() for k in N}
reg=lambda p:(math.floor(p[1]/512)+40)*60+math.floor(p[0]/512)+30
R=collections.defaultdict(list)
for k,p in N.items(): R[reg(p)].append(k)
ID={}
for r,v in R.items():
    v.sort(key=lambda k:N[k][1])
    for i,k in enumerate(v): ID[k]=(r,i)
addr=lambda k:struct.pack('<HH',*ID[k])
joint={k for k in N if len(A[k])!=2}
def kind(k):
    f=F[k];hwy=f[2]&64;dirt=f[0]&8;off=f[2]&128;d=f[4]&15
    # class, metres a second, density
    # the game's usual search for a road (police, spawning, GET_CLOSEST_VEHICLE_NODE) takes classes 0..4 only: 5 and more are alleys, yards, tracks
    if hwy: return 1,26.82,max(d,9)
    if dirt: return 8,8.94,min(d,2)
    return (3,17.88,max(d,4)) if not off else (7,4.47,0)
def to_joint(k,m):
    """along the road from k by way of m to the next junction or end: (it, metres)"""
    d=math.dist(N[k],N[m]);a,b=k,m
    while b not in joint and b!=k: c=next(x for x in A[b] if x!=a);d+=math.dist(N[b],N[c]);a,b=b,c
    return b,d
out=[struct.pack('<I',len(R))];nl=0;road={}
def road_code(a,b):
    """one number for a whole road between two junctions, the same both ways"""
    k=min(ID[a],ID[b]);return (k[0]*31+k[1]*7+0x4000)&0x7FFF
for r in sorted(R):
    nb,lb=bytearray(),bytearray()
    for k in R[r]:
        c,v,d=kind(k);ms=sorted(A[k],key=lambda m:ID[m]);j=k in joint
        fl=(0x100 if j else 0)|(0x10 if len(ms)>2 else 0)|(0x4000000 if F[k][0]&32 else 0)|(0x1000 if c>=5 else 0)
        ends=[(k,0),(k,0)] if j else [to_joint(k,m) for m in ms]
        if j and ms: ends[1]=to_joint(k,ms[0])
        nb+=struct.pack('<3fII',*N[k],fl,0)+addr(k)+addr(ends[0][0])+addr(ends[1][0])+struct.pack('<IeHHBBBBHI',0,v,len(lb)//32,min(65535,round(ends[0][1])),1,c,len(ms),d,0x200,0)
        for m in ms:
            to,fro,mid,neg,nar,lf=W.get((k,m),(1,1,0,0,0,0))
            if not to and not fro: to=fro=1
            c2,_,d2=kind(m);w=4.0 if nar else 5.5 if c in(0,1) else 5.0;one=mid==7 and neg   # 15: one track for both ways
            g=(0x400 if to and fro else 0)|(0x20 if 8 in (c,c2) else 0)|(0x40 if not d or not d2 else 0)|(lf&1 if not(to and fro) else 0)
            lb+=addr(k)+addr(m)+struct.pack('<3fIBBBBHH',w,0.0 if one or not(to and fro) else float(mid),0.0,g,0,0,to,fro,max(1,round(math.dist(N[k],N[m]))),road_code(k,m));nl+=1
    assert len(nb)==0x34*len(R[r]) and len(lb)%32==0;out+=[struct.pack('<3I',r,len(R[r]),len(lb)//32),nb,lb]
# the squares round the map without a road of ours: empty, so that Leonida's cars do not drive over the beach and the sea. Not further east: the save starts on the island there, on roads that are in use
empty=[q for q in ((y//512+40)*60+x//512+30 for y in range(-11264,9216,512) for x in range(-14336,5120,512)) if q not in R and 0<=q<4800]
out[0]=struct.pack('<I',len(R)+len(empty));out+=[struct.pack('<3I',q,0,0) for q in empty];print('empty squares',len(empty))
open('D:/GTAV/out/roads.bin','wb').write(b''.join(out));print(len(R),'regions',len(N),'nodes',nl,'links; junctions and ends',len(joint),'; biggest region',max(map(len,R.values())))
print(collections.Counter(kind(k)[0] for k in N))
