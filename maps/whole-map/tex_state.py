"""tex_state.py name ...: what the running game holds about our textures of these GTA V names: record in the pool's list, record of the index and the raw arrays"""
import sys,struct;sys.path.insert(0,'D:/GTAV/tools');import gmem
G=gmem.Game();B=G.base;P={}
n=G.u('I',B+0x929CF18)[0]
for i,t in enumerate(G.u(f'{n}Q',B+0x929CF20)):
    if t:
        c=(G.u('I',t+0x20) or (0,))[0]
        if 0<c<40000: P[i]=(t,c,struct.unpack(f'<{c}Q',G.rd(G.u('Q',t+0x10)[0],8*c)))
D={l.split()[0]:l.split() for l in open('D:/GTAV/out/pool/names.txt')}
if __name__=='__main__':
    t=P[39][0];print('pool struct',[hex(x) for x in G.u('12Q',t)])
    for a in sys.argv[1:]:
        q=D.get(a)
        if not q: print(a,'not in the pool list');continue
        k=int(q[2],16)
        for i,(t,c,K) in P.items():
            if k in K: j=K.index(k);break
        else: print(a,'key not in the game');continue
        l=G.u('4Q',t);print('%-24s pool %d nr %5d %s record %016x idx %s'%(a,i,j,q[4:],G.u('Q',l[0]+8*j)[0],' '.join('%08x'%x for x in (G.u('4I',l[1]+16*j) or (0,)))))
