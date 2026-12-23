"""dump_roads.py: every road region the running game has loaded -> out/roads6/<index>.bin (the head) and .<offset>.bin (its arrays), for study"""
import sys,struct,os;sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();m=g.q(g.base+0xA9E88C0);O='D:/SANDY/out/roads6';os.makedirs(O,exist_ok=True)
for i,a in enumerate(struct.unpack('<4800Q',g.rd(m+0xC30,4800*8))):
    if not a: continue
    r=g.rd(a,0x100);open(f'{O}/{i}.bin','wb').write(struct.pack('<Q',a)+r);C=[]
    for o in range(0,0x100,16):
        p,n,c=struct.unpack_from('<QHH',r,o)
        if 0x100000<p<1<<47 and 0<n<=c<20000:
            d=g.rd(p,min(n*64,1<<20));C.append((hex(o),n,hex(p-a)))
            if d: open(f'{O}/{i}.{o:x}.bin','wb').write(struct.pack('<QI',p,n)+d)
    print(i,(i%60-30,i//60-40),C)
