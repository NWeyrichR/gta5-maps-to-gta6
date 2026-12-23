"""law_track.py id seconds: the way of every officer, one line each: place every 3 s (law_set.luau keeps the set filled)."""
import sys,struct,time,math,collections
sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();c=int(sys.argv[1]);end=time.time()+float(sys.argv[2]);W=collections.OrderedDict();t0=time.time()
def at(e):
    m=g.q(e+0x38);r=g.rd(m+0x90,12) if m else None
    return struct.unpack('<3f',r) if r else None
while time.time()<end:
    P=g.q(g.base+0x98f84a0);o=g.q(g.q(P)+(c>>8)*g.d(P+8)+0x18);n=g.d(o+0x2c) or 0;a=g.q(o+0x20)
    for i in range(min(n,64)):
        e=g.q(a+16*i);p=at(e) if e else None
        if p: W.setdefault(e,[]).append((time.time()-t0,*p))
    time.sleep(3)
for e,w in W.items():
    m=sum(math.dist(p[1:3],q[1:3]) for p,q in zip(w,w[1:]));print(hex(e)[-6:],'from %ds to %ds, %d m:'%(w[0][0],w[-1][0],m),' '.join('%.0f,%.0f'%p[1:3] for p in w[::max(1,len(w)//9)]))
