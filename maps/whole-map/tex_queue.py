"""tex_queue.py [seconds]: how many textures of the running game wait for data (level wanted > level there), ours and the game's own, and how long each waits"""
import sys,time,struct,collections;sys.path.insert(0,'D:/GTAV/tools');import tex_slots as s
T=float(sys.argv[1]) if len(sys.argv)>1 else 5;t0=time.time();W={};D=[]
while time.time()-t0<T:
    raw=s.G.rd(s.A,16*s.n);now=time.time();q=collections.Counter()
    for k in s.R:
        p,u,a,c,d,e,f=struct.unpack_from('<QHH4B',raw,16*k);m=s.R[k][2] in s.N
        if u and c>d: q[m,'read' if a else 'wait',c,d]+=1;W.setdefault(k,now)
        elif k in W: D.append((m,now-W.pop(k)))
    time.sleep(.05)
for m in(True,False):
    d=sorted(x for y,x in D if y==m);print('ours ' if m else 'stock','now',{k[1:]:v for k,v in sorted(q.items()) if k[0]==m},'served',len(d),'half waited %.2f s, longest %.2f'%(d[len(d)//2],d[-1]) if d else '','still waiting since the start',sum(1 for k,t in W.items() if (s.R[k][2] in s.N)==m and t-t0<.5))
