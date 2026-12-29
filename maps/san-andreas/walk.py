"""walk.py [processes]: the ground of San Andreas on which people can walk -> VI's navmesh files (squares of 128 m), D:/SADLC/work/life/nav/
SA has no such ground of its own (its people follow lines), and without it nobody in GTA VI takes a step. So it is made from the collision: a sample every half metre; a sample is good where
it isn't steep and nothing solid is between 0.35 and 1.9 m above it; four good samples make a cell of 1 m; cells of one plane become squares of 2 and 4 m. Several floors lie over each other
(bridges, stairs, roofs). The format is v2vi's (walkable.py, MIT)."""
import sys,os,math,pickle,collections,time
sys.path[:0]=['D:/SADLC/tools','D:/VC2VI/pylib']
from kit import *
import numpy as np
from v2vi import walkable as wk,vi_fetch
# VI loads a body in pieces that end at whole 64 KB, each to a place of its own: nothing may lie across such an end (v2vi's build() doesn't look at that; seen in the game: it stops while placing the search tree)
import inspect
_src=inspect.getsource(wk.build);_old="        out += bytes(-len(out) % 16)\n        where[key] = len(out)\n";assert _src.count(_old)==1
exec(compile(_src.replace(_old,"        out += bytes(-len(out) % 16)\n        if len(out) // PIECE != (len(out) + len(data) - 1) // PIECE:\n            out += bytes(-len(out) % PIECE)\n        where[key] = len(out)\n"),'walkable.build','exec'),wk.__dict__)
OUT=W+'life/nav/';M=4;STEEP=.67;LOW,HIGH=.35,1.9;STEP=.45                    # M: metres around a square that are read too, so that both sides of a border come out the same
def pieces():
    rows=[r for r in tables.read_file(T+'walk/vi-pieces.tsv') if not os.path.exists(piece(r['id']+'.bin'))]
    if rows:
        j=Kit('fetch-walk',{a:GAME+a for a in {r['archive'] for r in rows}},rows);vi_fetch.fetch(j)
        for f in os.listdir(j.folder+'/out'): shutil.copyfile(j.folder+'/out/'+f,piece(f))
def samples(tri,x0,y0,n):
    """columns every half metre: (column number, height, good to stand on?) of all that is solid"""
    t=tri.astype(float);e1=t[:,1]-t[:,0];e2=t[:,2]-t[:,0];N=np.cross(e1,e2);L=np.linalg.norm(N,axis=1);k=L>1e-6;t,e1,e2,N,L=t[k],e1[k],e2[k],N[k],L[k];nz=np.abs(N[:,2])/L;C,Z,F=[],[],[]
    for q in np.where(nz>.05)[0]:
        p=t[q];lo=np.maximum(np.ceil((p[:,:2].min(0)-[x0,y0])*2-.5),0).astype(int);hi=np.minimum(np.floor((p[:,:2].max(0)-[x0,y0])*2-.5),n-1).astype(int)
        if (lo>hi).any(): continue
        X=(np.arange(lo[0],hi[0]+1)+.5)/2+x0-p[0,0];Y=((np.arange(lo[1],hi[1]+1)+.5)/2+y0-p[0,1])[:,None];a,b=e1[q],e2[q];d=a[0]*b[1]-a[1]*b[0];u=(X*b[1]-Y*b[0])/d;v=(a[0]*Y-a[1]*X)/d;m=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1+1e-6)
        if m.any(): j,i=np.where(m);C.append((i+lo[0])*n+j+lo[1]);Z.append(p[0,2]+(u*a[2]+v*b[2])[m]);F.append(np.full(len(i),nz[q]>STEEP))
    for q in np.where(nz<=STEEP)[0]:                                                   # walls: points all over them
        a,b=e1[q],e2[q];na=int(min(np.linalg.norm(a)/.35,400))+1;nb=int(min(np.linalg.norm(b)/.35,400))+1;u,v=np.meshgrid(np.linspace(0,1,na+1),np.linspace(0,1,nb+1));k=u+v<=1+1e-9;p=t[q,0]+u[k][:,None]*a+v[k][:,None]*b
        i=np.floor((p[:,:2]-[x0,y0])*2).astype(int);k=((i>=0)&(i<n)).all(1)
        if k.any(): i=i[k];C.append(i[:,0]*n+i[:,1]);Z.append(p[k,2]);F.append(np.zeros(len(i),bool))
    if not C: return None
    return np.concatenate(C),np.concatenate(Z),np.concatenate(F)
def floors(s,n,most=8):
    """[n][n][floor] heights one can stand on, nan where there are fewer"""
    c,z,f=s;o=np.lexsort((z,c));c,z,f=c[o],z[o],f[o];good=f.copy();N=len(c)
    for d in range(1,60):
        a=np.arange(N-d);same=c[a+d]==c[a]
        if not same.any(): break
        h=z[a+d]-z[a];good[a[same&(((h>LOW)&(h<HIGH))|((h<=LOW)&f[a+d]))]]=False       # head room; and of two floors this close the upper one counts
    c,z=c[good],z[good];H=np.full((n*n,most),np.nan)
    if len(c): first=np.r_[True,c[1:]!=c[:-1]];start=np.maximum.accumulate(np.where(first,np.arange(len(c)),0));r=np.arange(len(c))-start;k=r<most;H[c[k],r[k]]=z[k]
    return H.reshape(n,n,most)
def cells(H):
    """cells of 1 m: (i, j, heights at its four corners [00,10,11,01])"""
    A=H[0::2,0::2];o=[]
    B=[]
    for P in(H[1::2,0::2],H[1::2,1::2],H[0::2,1::2]):
        d=np.abs(P[:,:,None,:]-A[:,:,:,None]);d=np.where(np.isnan(d),9.,d);k=d.argmin(3);B.append(np.where(d.min(3)<STEP,np.take_along_axis(P,k,2),np.nan))
    a,b,c,d=A,*B;ok=~np.isnan(a+b+c+d)&(np.abs(b-c)<STEP)&(np.abs(d-c)<STEP);i,j,l=np.where(ok);a,b,c,d=(v[i,j,l] for v in(a,b,c,d));m=(a+b+c+d)/4;gx=((b-a)+(c-d))/2;gy=((d-a)+(c-b))/2
    return i,j,np.stack([m-gx-gy,m+gx-gy,m+gx+gy,m-gx+gy],1)
CORNER=((0,0),(1,0),(1,1),(0,1))
def square(a):
    """one file. a: (x, y of the square, its triangles, lanes near it)"""
    x,y,tri,lanes,ways=a;x0,y0=x*wk.SIDE-wk.FAR-M,y*wk.SIDE-wk.FAR-M;n=(wk.SIDE+2*M)*2;s=samples(tri,x0,y0,n)
    if s is None: return (x,y),None
    I,J,Z=cells(floors(s,n))
    if not len(I): return (x,y),None
    # one point for all cells that meet in a corner at about the same height
    at=collections.defaultdict(list)
    for k,(i,j,z) in enumerate(zip(I.tolist(),J.tolist(),Z.tolist())):
        for q,(dx,dy) in enumerate(CORNER): at[i+dx,j+dy].append((z[q],k,q))
    V=[];C=[[0]*4 for _ in I]
    for (i,j),l in at.items():
        l.sort();part=[l[0]]
        for e in l[1:]+[None]:
            if e is None or e[0]-part[-1][0]>STEP or e[0]-part[0][0]>2*STEP:
                h=sum(p[0] for p in part)/len(part)
                for _,k,q in part: C[k][q]=len(V)
                V.append((float(x0+i),float(y0+j),round(h,3)))
                part=[]
            part.append(e)
    edge={}
    for k,c in enumerate(C):
        for q in range(4): edge.setdefault((c[q],c[(q+1)&3]),[]).append(k)
    near={(int(p[0]-x0)+d,int(p[1]-y0)+e):p[2] for p in ways for d in range(-3,4) for e in range(-3,4)}
    I,J=I.tolist(),J.tolist();own=lambda k: M<=I[k]<M+wk.SIDE and M<=J[k]<M+wk.SIDE
    def across(a,b): t=edge.get((b,a),());return t[0] if len(t)==1 and len(edge[a,b])==1 else None
    # squares of 4 and 2 m where the ground is even: walk over the cells from the lower left one
    size=[1]*len(C);head=list(range(len(C)))
    def block(k,w,h):
        """the w x h cells to the right of and behind cell k, or None where one is missing or the ground isn't even"""
        row=[k];g=[]
        for _ in range(w-1):
            c=C[row[-1]];t=across(c[1],c[2])
            if t is None: return None
            row.append(t)
        for r in range(h):
            g.append(row)
            if r<h-1:
                row=[across(C[t][2],C[t][3]) for t in row]
                if None in row or any(across(C[p][1],C[p][2])!=q for p,q in zip(row,row[1:])): return None
        p00,p10,p11,p01=(V[C[g[a][b]][q]][2] for a,b,q in((0,0,0),(0,w-1,1),(h-1,w-1,2),(h-1,0,3)))
        for r in range(h):
            for c in range(w):
                for q,(dx,dy) in enumerate(CORNER):
                    u,v=(c+dx)/w,(r+dy)/h
                    if abs(V[C[g[r][c]][q]][2]-((1-u)*(1-v)*p00+u*(1-v)*p10+u*v*p11+(1-u)*v*p01))>.16: return None
        return g
    # what isn't joined to the rest: a roof, the inside of something. It goes, unless one of SA's own ways for people or cars passes there
    group=[-1]*len(C);left=set()
    for k in range(len(C)):
        if group[k]>=0: continue
        group[k]=k;todo=[k];mine=[k]
        while todo:
            c=C[todo.pop()]
            for q in range(4):
                t=across(c[q],c[(q+1)&3])
                if t is not None and group[t]<0: group[t]=k;todo.append(t);mine.append(t)
        n_=wk.SIDE+2*M-1;rim=any(I[t] in(0,n_) or J[t] in(0,n_) for t in mine)
        if len(mine)<12 or not rim and len(mine)<3000 and not any((I[t],J[t]) in near and abs(V[C[t][0]][2]-near[I[t],J[t]])<2 for t in mine): left.update(mine)
    made={}
    for w,h in((4,4),(4,3),(3,4),(4,2),(2,4),(3,3),(3,2),(2,3),(4,1),(1,4),(2,2),(3,1),(1,3),(2,1),(1,2)):
        for k in range(len(C)):
            if size[k]==1 and I[k]%4+w<=4 and J[k]%4+h<=4 and k not in left:
                g=block(k,w,h)
                if g and all(size[t]==1 for r in g for t in r):
                    made[k]=g
                    for r in g:
                        for t in r: size[t]=2;head[t]=k
    def ring(k):
        """the corners of a piece and, along its sides, those its neighbours need: [(point, is there somebody on the other side of the edge that begins here?)]"""
        g=made.get(k,[[k]]);out=[]
        for s in([(t,0) for t in g[0]],[(r[-1],1) for r in g],[(t,2) for t in reversed(g[-1])],[(r[0],3) for r in reversed(g)]):
            last=None
            for t,q in s:
                a,b=C[t][q],C[t][(q+1)&3];o=across(a,b);h=None if o is None else head[o] if own(o)==own(t) else ('border',o)
                if last is None or h!=last[0]: out.append((a,o is not None))
                last=(h,)
        return out
    def split(k):
        g=made.pop(k);w,h=len(g[0]),len(g)
        for q in(([r[:w//2] for r in g],[r[w//2:] for r in g]) if w>=h else (g[:h//2],g[h//2:])):
            for r in q:
                for t in r: head[t]=q[0][0];size[t]=2 if len(q)*len(r)>1 else 1
            if len(q)*len(q[0])>1: made[q[0][0]]=q
    todo=True
    while todo:                                                                        # a polygon may have ten corners
        todo=False
        for k in list(made):
            if k in made and len(ring(k))>wk.MOST: split(k);todo=True
    roads=wk.Roads(lanes);polys=[];closed=[]
    for k in range(len(C)):
        if head[k]!=k or k in left: continue
        r=ring(k);p=[V[v] for v,_ in r];o=[b for _,b in r];closed+=[(p[i],p[(i+1)%len(p)]) for i in range(len(p)) if not o[i]]
        if own(k): c=wk.middle(p);polys.append((wk.Poly(p,o,[0]*len(p),False,False),wk.ROAD if roads.on(c) else 0,wk.HARD))
    if not polys: return (x,y),None
    s=wk.Square(x,y,polys);b=s.body(vi_body.read(piece('walkable-template.bin')),wk.Near(closed));f=wk.File(b);bad=wk.problems(f);open(OUT+'%d_%d'%(x,y),'wb').write(b)
    return (x,y),(len(polys),len(b),bad[:2],dict(s.lost))
def work(n=6,only=None):
    from multiprocessing import Pool
    import sa_roads
    os.makedirs(OUT,exist_ok=True);pieces();t0=time.time();soup=pickle.load(open(W+'whole/colsoup.pickle','rb'));T=np.concatenate([q[3] for q in soup]);print(len(T),'triangles',flush=True)
    lo,hi=T.min(1),T.max(1);sq=lambda v: np.floor((v+wk.FAR)/wk.SIDE).astype(int);a,b=sq(lo[:,:2]-M),sq(hi[:,:2]+M);by=collections.defaultdict(list)
    for k in range(len(T)):
        for x in range(a[k,0],b[k,0]+1):
            for y in range(a[k,1],b[k,1]+1): by[x,y].append(k)
    N,_,_=sa_roads.load();off=np.array([1800,5600,.3]);R=collections.defaultdict(list)
    for p,v in N.items():
        if v['boat']: continue
        for q,w in v['ways'].items():
            if p<q and q in N:
                A,B=(tuple(np.array(N[k]['at'])+off) for k in(p,q));r=(A,B,max(1,sum(w))*2.)
                for k in {(int((c[0]+wk.FAR+d)//wk.SIDE),int((c[1]+wk.FAR+e)//wk.SIDE)) for c in(A,B) for d in(-20,20) for e in(-20,20)}: R[k].append(r)
    import paths
    P=collections.defaultdict(list);cars,people,_=paths.load()
    for l in(cars,people):
        for v in l.values():
            if not v['flags']>>7&1: p=np.array(v['at'])+off;[P[int((p[0]+wk.FAR+d)//wk.SIDE),int((p[1]+wk.FAR+e)//wk.SIDE)].append(tuple(p.tolist())) for d,e in {(0,0),(-7,0),(7,0),(0,-7),(0,7)} if True]
    todo=[k for k in sorted(by) if only is None or k in only];total=collections.Counter();bad=[];done=[]
    with Pool(n) as p:
        for i,(k,r) in enumerate(p.imap_unordered(square,((x,y,T[by[x,y]],R.get((x,y),[]),P.get((x,y),[])) for x,y in todo),4)):
            if r: done.append(k);total['polygons']+=r[0];total['bytes']+=r[1];bad+=r[2];total.update(r[3])
            if i%200==0: print(i,'of',len(todo),round(time.time()-t0),'s',flush=True)
    print(len(done),'files',dict(total),'faults',len(bad),bad[:3]);pickle.dump(sorted(done),open(W+'life/nav.pickle','wb'));return done
if __name__=='__main__':
    if len(sys.argv)>3: x,y,r=int(sys.argv[1]),int(sys.argv[2]),int(sys.argv[3]);X,Y=int((x+wk.FAR)//wk.SIDE),int((y+wk.FAR)//wk.SIDE);work(6,{(X+i,Y+j) for i in range(-r,r+1) for j in range(-r,r+1)})
    else: work(int(sys.argv[1]) if len(sys.argv)>1 else 6)
