"""lod_stat.py: name, box and triangle count of every object of the LOD export -> out/lod_objects.txt (GTA VI coordinates)"""
import collections
o=[]
for i in range(4):
    cur=None;at=0
    for l in open(f'D:/SANDY/extract/lod{i}/mesh.txt'):
        k=l[0]
        if k=='e': q=l.split();cur=[i,q[1],q[-1],[1e9]*3,[-1e9]*3,0,set()];o.append(cur)
        elif k=='v':
            p=l.split(None,4)
            for a,s in ((0,-800),(1,9350),(2,-28)):
                v=float(p[a+1])+s
                if v<cur[3][a]:cur[3][a]=v
                if v>cur[4][a]:cur[4][a]=v
        elif k=='f':cur[5]+=1
        elif k=='g':cur[6].add(l.split()[2])
with open('D:/SANDY/out/lod_objects.txt','w') as f:
    for i,n,m,a,b,t,x in o: f.write(f"{n} {m} {' '.join('%.1f'%v for v in a+b)} {t} {','.join(sorted(x))}\n")
print(len(o))
