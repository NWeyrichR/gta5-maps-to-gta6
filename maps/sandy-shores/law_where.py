"""law_where.py id [s]: every officer of an item set (LAW::_GET_LAW_PEDS_IN_SPHERE), place, height, metres moved in s seconds, and the car they share a place with."""
import sys,struct,collections,time,math
sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();c=int(sys.argv[1]);W=float(sys.argv[2]) if len(sys.argv)>2 else 3.0
P=g.q(g.base+0x98f84a0);o=g.q(g.q(P)+(c>>8)*g.d(P+8)+0x18);n=g.d(o+0x2c);a=g.q(o+0x20)
def at(e):
    m=g.q(e+0x38);r=g.rd(m+0x90,12) if m else None
    return struct.unpack('<3f',r) if r else None
E=[e for e in (g.q(a+16*i) for i in range(n)) if e];A={e:at(e) for e in E};V=collections.Counter();car={}
for e in E:
    if not A[e]: continue
    b=g.rd(e,0x3000) or b''
    for q in range(0x40,len(b)-7,8):
        p=struct.unpack_from('<Q',b,q)[0]
        if 0x10000<p<1<<47 and p not in E:
            v=g.q(p)
            if v and g.base<v<g.base+0xD000000:
                t=at(p)
                if t and math.dist(t,A[e])<4 and t!=A[e]: V[q,v-g.base]+=1;car.setdefault(e,{})[q]=(p,v-g.base,t)
time.sleep(W)
for e in sorted(E,key=lambda e:A[e] or (0,)):
    t=at(e)
    if t and A[e]: print(hex(e),'%.1f %.1f %.1f moved %.1f'%(*t,math.dist(t,A[e])),{hex(q):(hex(p),hex(v)) for q,(p,v,_) in list(car.get(e,{}).items())[:4]})
print([(hex(q),hex(v),n) for (q,v),n in V.most_common(10)])
