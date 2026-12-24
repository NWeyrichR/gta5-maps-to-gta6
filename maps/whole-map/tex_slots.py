"""tex_slots.py [name ...]: the running game's slots of textures (image+0x9C3E108, 16 bytes: resource, u16 users (materials count 0x20, 0x37790 counts 0x400), u16, 4 bytes): the most used ones, and the given textures with their state"""
import sys,struct,collections;sys.path.insert(0,'D:/GTAV/tools');import tex_state as t
G,B=t.G,t.B;A=G.u('Q',B+0x9C3E108)[0];N={int(q[2],16):q[0] for q in t.D.values()};R={}
for i,(p,c,K) in t.P.items():
    l=G.u('Q',p)[0];L=struct.unpack(f'<{c}Q',G.rd(l,8*c))
    for j,v in enumerate(L):
        if v>>48: R[v>>48]=(i,j,K[j],v)
n=max(R)+1;raw=G.rd(A,16*n);S={s:struct.unpack_from('<QHH4B',raw,16*s) for s in R}
def show(s):
    i,j,k,v=R[s];q=S[s];r=G.u('8Q',q[0]) if q[0] else None;d=(G.u('Q',r[5]+0x18) or (0,))[0] if r and r[5] else 0
    return '%-34s slot %4x pool %d ours %d users %5d (%04x) +A %4x state %s rec %016x res %x descriptor %x'%(N.get(k,'%016x'%k)[:34],s,i,k in N,q[1]>>5,q[1],q[2],q[3:],v,q[0],d)
if __name__=='__main__':
    print('slots',len(R),'highest',hex(n-1),'of ours',sum(R[s][2] in N for s in R),'without resource',sum(S[s][0]==0 for s in R),'states +C',collections.Counter(q[3] for q in S.values()).most_common(8))
    if len(sys.argv)<2:
        for s in sorted(R,key=lambda s:-S[s][1])[:25]: print(show(s))
        print('users 0 and ours:',sum(S[s][1]==0 and R[s][2] in N for s in R))
    for a in sys.argv[1:]:
        q=t.D.get(a);k=int(q[2],16) if q else None;s=[s for s in R if R[s][2]==k];print(show(s[0]) if s else a+' has no slot')
