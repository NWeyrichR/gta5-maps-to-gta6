"""doors.py : the doorways of San Andreas that stand open because the rooms behind them are really there (interiors.py). From work/interiors/doors.json: the door pieces of the street that go, and the
outside's collision that lies where a room is. That part ("patch") becomes a collision of its own, which the plugin (doors.rs) takes away while the room is in use"""
import json,math,os
import numpy as np
F='D:/SADLC/work/interiors/doors.json'
FAUX={'carls_faux'}                                         # SA's painted rooms behind an open door
D=json.load(open(F)) if os.path.exists(F) else []
GONE={(m,round(x,1),round(y,1)) for q in D for m,x,y,z in q['gone']}
CUBE=np.array([[0,2,1],[1,2,3],[4,5,6],[5,7,6],[0,1,4],[1,5,4],[2,6,3],[3,6,7],[0,4,2],[2,4,6],[1,3,5],[3,7,5]])[:,::-1]
def frame(q): a=math.radians(q['deg']);return np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]]),np.array(q['sa'])     # world - sill -> to the right, out, up
def box(q):
    if q.get('up'): return np.array([-q['half']-.05,-1.3,.06]),np.array([q['half']+.05,.15,q['high']+.1])      # the room itself stands aloft (aloft.py): only the doorway is open here
    return np.array([q['lo'][0]-.1,q['lo'][1]-.1,.06]),np.array([q['hi'][0]+.1,-.03,q['hi'][2]+.2])
def key(s): return 'sa_d_'+'_'.join(map(str,sorted(s)))                                     # a patch is named after all doors whose rooms it lies in: it goes while the player is in any of them
R_=[max(math.hypot(q[e][0],q[f][1]) for e in('lo','hi') for f in('lo','hi')) for q in D]
def closed(model,p): return model in FAUX or (model,round(p[2],1),round(p[3],1)) in GONE
def split(T,lo,hi):
    """triangles -> (what lies outside of the box, what lies in it)"""
    o=[];todo=[list(t) for t in T]
    for k in range(3):
        for side,s in((lo[k],1.),(hi[k],-1.)):
            rest=[]
            for P in todo:
                d=[(v[k]-side)*s for v in P];a,b=[],[]
                for i,v in enumerate(P):
                    j=(i+1)%len(P);(b if d[i]>=0 else a).append(v)
                    if d[i]*d[j]<0: c=v+(P[j]-v)*(d[i]/(d[i]-d[j]));a.append(c);b.append(c)
                if len(a)>2: o.append(a)
                if len(b)>2: rest.append(b)
            todo=rest
    f=lambda L: [np.array([P[0],P[i],P[i+1]]) for P in L for i in range(1,len(P)-1)]
    return f(o),f(todo)
def parted(c,p,turn):
    """the collision of a piece (sa.cols) at its place -> [(doors whose rooms it lies in, or None, collision, turn, place in SA's world)]"""
    M=turn(p[5:9]);at=np.array(p[2:5]);o=[(frozenset(),c)];r=max([float(np.abs(np.asarray(c[5])).max())*1.75 if len(c[5]) else 0.]+[float(np.abs(np.array(b[:2])).max())*1.75 for b in c[4]]+[float(np.abs(np.array(s[0])).max())+s[1] for s in c[3]])
    for i,q in enumerate(D):
        if math.dist(at[:2],q['sa'][:2])>r+R_[i]: continue
        Q,z=frame(q);lo,hi=box(q);f=lambda v: (np.asarray(v,float).reshape(-1,3)@M.T+at-z)@Q.T;back=lambda v: (np.asarray(v).reshape(-1,3)@Q+z-at)@M;new=[]
        for have,c_ in o:
            T=f(c_[5])[np.asarray(c_[6]).reshape(-1,3)] if len(c_[6]) else np.zeros((0,3,3));keep=[];B=[];S=[];sin=[]
            for b in c_[4]:
                v=f([[b[a>>k&1][k] for k in range(3)] for a in range(8)])
                if ((v.min(0)<hi)&(v.max(0)>lo)).all(): B.append(v[CUBE])
                else: keep.append(b)
            for s in c_[3]: v=f([s[0]])[0];(sin if ((v>lo)&(v<hi)).all() else S).append(s)
            near=((T.min(1)<hi)&(T.max(1)>lo)).all(1) if len(T) else np.zeros(0,bool)
            if not near.any() and not B and not sin: new.append((have,c_));continue
            a,b=split(np.concatenate([T[near]]+B),lo,hi)
            if not b and not sin: new.append((have,c_));continue
            mk=lambda L,bx,sp: [*c_[:3],sp,bx,back(np.array(L)) if len(L) else np.zeros((0,3)),np.arange(3*len(L)).reshape(-1,3),*c_[7:]]
            if not q.get('up'): new.append((have|{i},mk(b,[],sin)))
            w=mk(list(T[~near])+a,keep,S)
            if len(w[6]) or keep or S: new.append((have,w))
        o=new
    return [(h or None,c_,p[5:9],at) for h,c_ in o if not any(D[i].get('up') for i in h)]
def sills():
    """for the doorways whose room stands aloft: a floor behind the sill, and further in a wall for people, bullets and the camera; the player is gone before he reaches it. -> [(collision, turn, place)]"""
    o=[]
    for q in D:
        if not q.get('up'): continue
        a=math.radians(q['deg'])/2;w=q['half']+.1
        for mark,box in(('SEE',((-w,-1.3,-.2),(w,.05,-.01),0)),('WALL',((-w,-1.2,0.),(w,-.95,q['high']+.1),0))): o.append((['','',mark,[],[box],np.zeros((0,3)),np.zeros((0,3),int),np.zeros(0,int)],(0.,0.,-math.sin(a),math.cos(a)),np.array(q["sa"],float)))
    return o
def write(path,key64,made):
    """vdlc_doors.txt of the plugin; the last number is how high above the room stands, 0: at its door"""
    with open(path,'w',newline='\n') as f:
        f.write('# made by doors.py: sill x y z, direction, half width, height, room lowest x y z, highest x y z, patches, height\n')
        for i,q in enumerate(D): f.write('%.3f %.3f %.3f %.3f %.3f %.3f %s %s %s %.1f\n'%(*q['at'],q['deg'],q['half'],q['high'],' '.join('%.2f'%v for v in q['lo']),' '.join('%.2f'%v for v in q['hi']),','.join('%016x'%key64(n) for n in sorted(made) if n[:5]=='sa_d_' and str(i) in n[5:].split('_')) or '0',q.get('up') or 0))
