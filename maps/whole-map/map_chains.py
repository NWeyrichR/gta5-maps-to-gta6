"""map_chains.py: chains near -> far -> coarse of stock maps that only load on request and hold next to nothing -> out/chains.txt, best first"""
import glob,collections
R={};S={}
for f in glob.glob('D:/GTAV/out/mapscan/fam*.txt'):
    for l in open(f): o,k,p,fl,n=l.split(); R[k]=(o,p,int(fl,16),int(n))
for q in range(4):
    for l in open(f'D:/GTAV/out/mapscan/{q}.txt'): t=l.split(); S[t[2]]=(int(t[5],16),int(t[7]),[float(x) for x in t[8:20]])
kids=collections.defaultdict(list)
for k,v in R.items(): kids[v[1]].append(k)
C=[]
for k,(o,p,fl,n) in R.items():
    if p in R and R[p][1] in R and R[R[p][1]][1]=='0'*16 and k not in kids:
        g=R[p][1]; C.append((n+R[p][3]+R[g][3],k,p,g,[R[x][2] for x in (k,p,g)],[R[x][3] for x in (k,p,g)],len(kids[p]),len(kids[g])))
C.sort(); print('chains',len(C),collections.Counter(tuple(c[4]) for c in C).most_common(6)); used=set(); out=[]
for c in C:
    if c[4]==[1,3,3] and c[6]==c[7]==1 and not used&set(c[1:4]): used|=set(c[1:4]); out.append(c)
print('whole on request, one child each',len(out),collections.Counter(tuple(c[5]) for c in out).most_common(8))
with open('D:/GTAV/out/chains.txt','w') as w:
    for c in out: w.write(' '.join(f'{x} {R[x][0]} {R[x][3]} {S[x][0]:x}' for x in c[1:4])+' box '+' '.join('%.0f'%v for v in S[c[1]][2][6:])+'\n')
