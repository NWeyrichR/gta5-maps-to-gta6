"""find_floaters.py [cx cy r]: loose pieces (connected triangles) of any object far above the ground round a VI point."""
import collections,re,sys
X,Y,RR=map(float,sys.argv[1:4]) if len(sys.argv)>3 else (4530,4250,170)
vx,vy=X-4500+5300,Y-4250-5100; G={}; B=[]; ent=g=''; vs=[]; fs=[]
gnd=re.compile(r'ground|field|gnd|road|terrain|track|river')
def flush():
    global vs,fs
    if vs and fs and any(abs(v[0]-vx)<RR and abs(v[1]-vy)<RR for v in vs[::7]+vs[:1]):
        if gnd.search(ent) and not ent.startswith('prop') and 'cable' not in g:
            for v in vs:
                k=(int(v[0]//10),int(v[1]//10)); G[k]=max(G.get(k,-1e9),v[2])
        if 'cable' not in g:
            p=list(range(len(vs))); key={}
            for i,v in enumerate(vs): p[i]=key.setdefault((round(v[0],2),round(v[1],2),round(v[2],2)),i)
            def f(i):
                while p[i]!=i: p[i]=p[p[i]]; i=p[i]
                return i
            for a,b,c in fs: a,b,c=f(a),f(b),f(c); p[b]=a; p[f(c)]=f(a)
            C={}
            for t in fs:
                r=f(t[0]); q=C.setdefault(r,[1e9,1e9,1e9,-1e9,-1e9,-1e9,0]); q[6]+=1
                for i in t:
                    for k in range(3): q[k]=min(q[k],vs[i][k]); q[3+k]=max(q[3+k],vs[i][k])
            B.extend((ent,g,q) for q in C.values())
    vs,fs=[],[]
for l in open('D:/VC2VI/extract/ny2/hd/mesh.txt'):
    c=l[0]
    if c=='v': vs.append(tuple(map(float,l.split()[1:4])))
    elif c=='f': fs.append(tuple(map(int,l.split()[1:])))
    else:
        flush()
        if c=='e': ent=l.split()[1]
        else: g=' '.join(l.split()[1:3])
flush(); R=collections.defaultdict(list)
for e,g,q in B:
    x,y=(q[0]+q[3])/2,(q[1]+q[4])/2; h=G.get((int(x//10),int(y//10)))
    if h is not None and abs(x-vx)<RR and abs(y-vy)<RR and q[2]-h>9: R[e,g].append((round(q[2]-h),round(4500+x-5300),round(4250+y+5100),round(q[2]-28),q[6]))
for k,v in sorted(R.items(),key=lambda x:-max(x[1])[0])[:24]: print(max(v),len(v),k)
