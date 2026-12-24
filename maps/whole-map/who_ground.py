"""who_ground.py x,y [x,y ...]: which collision files of GTA V have a triangle over a point (GTA V coordinates), and whether v_bound.py takes them"""
import sys,re,collections
sys.path[:0]=['D:/GTAV/tools','D:/VC2VI/pylib','D:/VC2VI/tools']
import numpy as np
T=np.dtype([('v','<f4',(3,3)),('file','<u4'),('cf','<u4'),('mf','<u2'),('mat','u1'),('kind','u1')]);P=[tuple(map(float,a.split(','))) for a in sys.argv[1:]]
f='D:/GTAV/extract/bounds/north.bin';N=[l.split()[0] for l in open(f+'.txt')];first={l.split('_')[0].split('.')[0] for l in open('D:/GTAV/extract/props/maps.txt')}
d=np.memmap(f,dtype=T,mode='r');H=[collections.Counter() for _ in P]
for i in range(0,len(d),3000000):
    c=np.array(d[i:i+3000000]);v=c['v'][:,:,:2];lo=v.min(1);hi=v.max(1)
    for h,(x,y) in zip(H,P):
        for n in c['file'][(lo[:,0]<=x)&(hi[:,0]>=x)&(lo[:,1]<=y)&(hi[:,1]>=y)]: h[N[n]]+=1
print('first parts',sorted(first))
for p,h in zip(P,H):
    print(p)
    for n,k in h.most_common(9): print('   ',n,k,'taken' if not n.startswith('ma@') and re.sub(r'^hi@','',n).split('_')[0].split('.')[0] in first else 'LEFT OUT')
