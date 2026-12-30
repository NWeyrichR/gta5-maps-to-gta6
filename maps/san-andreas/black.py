"""black.py : San Andreas put a small dark room of its own behind every open doorway of its buildings, so nobody sees the void behind it. Where the real room stands now it hides that room.
Rays through the doorway find its faces, what is joined to them belongs to it too; jambs stay. -> work/interiors/black.json {model: [middle of a triangle in the model's space, cm]}, used by whole.group"""
from entrances import *
def run():
    DO=json.load(open(IN+'doors.json'));d_=airport.data();A=Near([d_['P'][k] for k in d_['near']],d_['D'],Both());left=[];out=collections.defaultdict(set);n=0;none=[]
    for i,q in enumerate(DO):
        a=math.radians(q['deg']);R=np.array([[math.cos(a),math.sin(a),0],[-math.sin(a),math.cos(a),0],[0,0,1]]);o=np.array(q['sa']);gone={(m,round(x,1),round(y,1)) for m,x,y,z in q['gone']};T=[];W=[]
        for k,t in A.around(o,9.):
            p=A.P[k];m=A.D[p[0]][0]
            if (m,round(p[2],1),round(p[3],1)) in gone or m.startswith('gen_door'): continue
            T.append((t-o)@R.T);W+=[k]*len(t)
        T=np.concatenate(T);W=np.array(W);inner=(T[:,:,1]<.15).all(1)&(T[:,:,1].min(1)<-.6)&(T[:,:,1].min(1)>-9)&(np.abs(T[:,:,0])<5).all(1)&(T[:,:,2].max(1)<4.8)&(T[:,:,2].min(1)>-.8);h=q['half']
        def rays(T,ok):
         o=set()
         for x0 in(-1.5,-.6,0.,.6,1.5):
          for z0 in(.5,1.6):
           for x in np.linspace(-h+.1,h-.1,6):
            for z in(.15,.8,1.5,2.2):
             s=np.array([x0,1.2,z0]);v=np.array([x,0.,z])-s;t=hit(T,s,v/np.linalg.norm(v));k=int(np.argmin(t))
             if np.isfinite(t[k]) and ok[k]: o.add(k)
         return o
        seed=rays(T,inner)
        at=collections.defaultdict(list);J=np.flatnonzero(inner)
        for k in J:
            for v in T[k]: at[(int(W[k]),*np.round(v/.02).astype(int).tolist())].append(int(k))
        seen=set(seed);todo=list(seed)
        while todo:
            k=todo.pop()
            for v in T[k]:
                for u in at[(int(W[k]),*np.round(v/.02).astype(int).tolist())]:
                    if u not in seen: seen.add(u);todo.append(u)
        if not seen: none.append(q['room']);continue
        rest=np.ones(len(T),bool);rest[list(seen)]=False;again=rays(T[rest],inner[rest]);again and left.append((i,q['room'],len(again),T[rest][list(again)].reshape(-1,3).min(0).round(1).tolist(),T[rest][list(again)].reshape(-1,3).max(0).round(1).tolist()))
        far=np.flatnonzero(rest);seen|={int(far[k]) for k in again if np.abs(T[far[k]][:,0]).max()<3.4 and T[far[k]][:,2].min()>-.1 and np.ptp(T[far[k]][:,1])<.3}      # a second dark wall behind the first
        n+=len(seen);V=T[list(seen)]
        for k in seen:
            p=A.P[W[k]];v=((T[k]@R+o)-np.array(p[2:5]))@turn(p[5:9]);out[A.D[p[0]][0]].add(tuple(np.round(v.mean(0)*100).astype(int).tolist()))
        print(i,q['room'],len(seen),sorted({A.D[A.P[W[k]][0]][0] for k in seen}),V.min((0,1)).round(1).tolist(),V.max((0,1)).round(1).tolist())
    json.dump({m:sorted(v) for m,v in out.items()},open(IN+'black.json','w'));print('behind it still:',*left,sep='\n  ');print(n,'triangles in',len(out),'models; doors without one:',none)
if __name__=='__main__': run()
