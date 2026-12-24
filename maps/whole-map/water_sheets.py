"""water_sheets.py: the sheets of out/water_models.npz (triangles that touch): size, box and height"""
import sys,collections;sys.path.insert(0,'D:/VC2VI/pylib');import numpy as np
def sheets():
    q=np.load('D:/GTAV/out/water_models.npz');S=[str(n) for n in q['names']];v=q['v'];s=q['s'];par={}
    def f(a):
        while par.setdefault(a,a)!=a: par[a]=par[par[a]];a=par[a]
        return a
    key=lambda p:(round(p[0]*20),round(p[1]*20),round(p[2]*20))
    for t in v:
        k=[key(p) for p in t]
        for b in k[1:]: par[f(k[0])]=f(b)
    G=collections.defaultdict(list)
    for i,t in enumerate(v): G[f(key(t[0]))].append(i)
    for g in G.values():
        w=v[g];ar=abs((w[:,1,0]-w[:,0,0])*(w[:,2,1]-w[:,0,1])-(w[:,1,1]-w[:,0,1])*(w[:,2,0]-w[:,0,0])).sum()/2;yield ar,S[s[g[0]]],w
if __name__=='__main__':
    R=sorted(sheets(),key=lambda r:-r[0]);print(len(R),'sheets',collections.Counter(r[1] for r in R))
    for a,n,w in R[:34]: lo=w.reshape(-1,3).min(0);hi=w.reshape(-1,3).max(0);print('%.0f m2 %s %d tris  x %.1f y %.1f z %.2f .. %.1f %.1f %.2f'%(a,n,len(w),*lo,*hi))
