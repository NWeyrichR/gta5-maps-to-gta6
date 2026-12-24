"""pool_state.py [seconds]: the running game's four pools with our textures: how many are asked for (users > 0) and in what state, ours and stock; with seconds: again after that time, and what changed"""
import sys,struct,collections,time;sys.path.insert(0,'D:/GTAV/tools');import gmem
G=gmem.Game();B=G.base;NEW=None
def shot():
    n=G.u('I',B+0x929CF18)[0];T=G.u(f'{n}Q',B+0x929CF20);R={}
    for i,t in enumerate(T):
        if not t: continue
        c=(G.u('I',t+0x20) or (0,))[0]
        if not c or c>40000: continue
        d=G.rd(G.u('Q',t)[0],8*c)
        if d: R[i]=struct.unpack(f'<{c}Q',d)
    return R
OURS={}
for k in range(4):
    b=open(f'D:/GTAV/out/pool/{k}.idx','rb').read();n=struct.unpack_from('<I',b,4)[0];o=8+n+32;cnt=struct.unpack_from('<4I',b,o)[1];OURS[cnt]=k
def show(R):
    al=[0,0];pg=collections.Counter()
    for i,v in sorted(R.items()):
        for o in v:
            pass
        if len(v) in OURS:
            k=OURS[len(v)];st=len(v)-NEWN[k];h=[collections.Counter(),collections.Counter()]
            for j,o in enumerate(v):
                if o>>48: h[j>=st][o>>40&255]+=1
            print('pool',i,len(v),'stock in use',dict(h[0]),' ours in use',dict(h[1]))
# number of ours per pool: from the list of names
NEWN={0:140,1:4242,2:4393,3:4104}
if __name__=='__main__':
    a=shot();print(len(a),'pools, textures with users in all',sum(1 for v in a.values() for o in v if o>>48),'loaded (page != 0)',sum(1 for v in a.values() for o in v if o&0xffffffff not in(0,0xffffffff)));show(a)
    tot=collections.Counter(o>>40&255 for v in a.values() for o in v if o>>48);print('states of all with users',dict(tot))
    ex=[(i,j,hex(o)) for i,v in a.items() if len(v) in OURS for j,o in enumerate(v) if o>>48 and j>len(v)-3000][:14];print(ex)
