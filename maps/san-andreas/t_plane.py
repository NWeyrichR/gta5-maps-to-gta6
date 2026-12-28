from t_ray import *
x,y,z=map(float,open(M+'vdlc_at.txt').read().split()[:3])
ci,cj=int((x-OFF[0]+3200)//256),int((y-OFF[1]+3200)//256);print('cell',ci,cj,'x',ci*256-3200+1800,'y',cj*256-3200+5600)
N,T,K=soup(x,y,90);print('z of the originals near',T[...,2].min(),T[...,2].max())
pts=[(X,Y) for X in range(int(x)-150,int(x)+151,30) for Y in range(int(y)-150,int(y)+151,30)]
b=order(['ray %d %d 160 %d %d -20'%(X,Y,X,Y) for X,Y in pts],30,lambda b:b.count(' hit ')>=len(pts))
Z={(float(m[0]),float(m[1])):(round(float(m[2]),1) if m[2]!='0' else None, m[3]) for m in re.findall(r'^ray (\S+) (\S+) 160 \S+ \S+ -20 \| \d+ hit \d+ at \(\S+, \S+, (\S+)\) normal \((.*)\)',b,re.M)}
ys=sorted({p[1] for p in pts},reverse=True)
for Y in ys: print('%6d'%Y,' '.join('%6s'%Z.get((X,Y),('-',))[0] for X in sorted({p[0] for p in pts})))
print(collections.Counter(v[0] for v in Z.values()).most_common(6))
d=data();D,P=d['D'],d['P'];g=Img(G+'models/gta3.img');C={}
for f in g.d:
    if f.endswith('.col'):
        for c in cols(g.get(f)): C[c[0]]=c
S=[]
for k in d['near']:
    p=P[k]
    if int((p[2]+3200)//256)==ci and int((p[3]+3200)//256)==cj and (c:=C.get(D[p[0]][0])):
        for ce,r,_ in c[3]: S.append((round(r,2),D[p[0]][0],np.round(turn(p[5:9])@np.array(ce)+np.array(p[2:5])+OFF,1).tolist()))
S.sort(reverse=True);print('spheres in the cell',len(S),S[:8])
