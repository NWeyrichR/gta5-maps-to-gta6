"""find_order.py: the true order of the 4x4 blocks inside a tile, found from GTA VI's own textures. For every tile mode and block size all interleavings of the x and y bits are tried;
the right one gives the smoothest picture (difference of the first block colour between neighbours). Prints the present order of ttpf.py beside the best one."""
import sys,itertools,collections,struct,random
sys.path[:0]=['D:/SANDY/tools']   # vi_tex with its key list
import vi_tex as V,numpy as np
from vi_tex import ttpf
want=[(e,m) for e in(8,16) for m in(0,4,6,2)] if len(sys.argv)<2 else [tuple(map(int,a.split(','))) for a in sys.argv[1:]]
REL='data/ttdb/props/ttdb_props_%d_3.ttpf'; pool=ttpf.read_pool_directory(V.G+REL%1); random.seed(4)
def raw(rec,f,L):
    base=f['base'];buf=bytearray(L.size)
    with open(pool['path'],'rb') as h:
        for c in pool['chunks']:
            if c['va']<base+L.size and c['va']+c['size']>base:
                h.seek(c['off']);r=h.read(c['end']-c['off']);r=r[:len(r)-c['pad']] if c['codec'] else r;d=r if c['codec']==0 else V.unpack(r,c)
                a=max(base,c['va']);e=min(base+L.size,c['va']+c['size']);buf[a-base:e-base]=d[a-c['va']:e-c['va']]
    return np.frombuffer(bytes(buf),'u1')
def colour(b,L,el):   # first colour of every block of the largest level, in memory order
    l=L.levels[0];q=b[l.offset:l.offset+l.region].reshape(-1,el)[:,(8 if el==16 else 0):][:,:2].copy().view('<u2')[:,0].astype(int);return np.stack([(q>>11)*8,(q>>5&63)*4,(q&31)*8],1).astype('f4')
def index(pat,L):
    l=L.levels[0];X,Y=np.arange(l.across),np.arange(l.down);xp=np.array([ttpf._part(pat,int(x),True) for x in X]);yp=np.array([ttpf._part(pat,int(y),False) for y in Y])
    return ((yp[:,None]|xp[None])+((Y//L.tile_down)[:,None]*(l.stored_across//L.tile_across)+(X//L.tile_across)[None])*L.tile)//L.element
rough=lambda c,i:float(np.abs(np.diff(c[i],axis=0)).mean()+np.abs(np.diff(c[i],axis=1)).mean())
for el,mode in want:
    tile=65536 if mode==0 else 4096;P=(ttpf.PATTERNS_64K if mode==0 else ttpf.PATTERNS_4K)[el.bit_length()-1];z=el.bit_length()-1;T=[]
    R=[r for r in pool['records']];random.shuffle(R)
    for r in R:
        f=ttpf.descriptor_fields(r)
        if f['mode']!=mode or f['format'] not in((71,72) if el==8 else (77,78)) or min(f['width'],f['height'])<(1024 if mode==0 else 256 if mode!=2 else 64): continue
        L=ttpf.Layout(f['width'],f['height'],f['mips'],f['format'],tile)
        if L.levels[0].tail: continue
        c=colour(raw(r,f,L),L,el)
        if c.std()<12: continue
        T.append((L,c))
        if len(T)==4: break
    if not T: print(el,mode,'no texture'); continue
    n=len(P)-z;nx=sum(p>0 for p in P);C=[]
    low=min(n,8); top=[k for k in range(low,n) if P[z+k]>0]   # the high bits stay as they are: only the first 8 can be told apart quickly
    for xs in itertools.combinations(range(low),nx-len(top)):
        xs=(*xs,*top)
        it=[1,-1];q=[0]*z
        for k in range(n): j=0 if k in xs else 1;q.append(it[j]);it[j]+=1 if j==0 else -1
        C.append(q)
    s=lambda q:sum(rough(c,index(q,L)) for L,c in T)/len(T)
    A=sorted((s(q),q) for q in C);print(f'{el:2} bytes mode {mode}: now {P} {s(P):.2f} | best {A[0][1]} {A[0][0]:.2f} | next {A[1][0]:.2f} | {[(L.levels[0].across*4,L.levels[0].down*4) for L,c in T]}',flush=True)
