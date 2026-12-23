"""river_maps.py regex: stock map files whose package matches: slot, name key, box, height, reach (read-only, game running; needs vc2vi_debug.txt)"""
import sys,struct,re,collections;sys.path.insert(0,'D:/SANDY/tools')
from gmem import Game
g=Game();S=g.base+0xA024230;n=g.d(S+0x9C);first=g.d(S+8)
L=[l[2:].strip() for l in open('D:/SANDY/out/packages_now.txt') if l[0]=='+' and l.strip().lower().endswith('.rpf')]
H=struct.unpack(f'<{n}I',g.rd(g.q(g.base+0xABCC598)+4*first,4*n));C=S+0xC8
box=g.rd(g.q(C+0x40),12*n);cx,cy,cz=[struct.unpack(f'<{n}f',g.rd(g.q(C+0x50+16*k),4*n)) for k in range(3)];re2=struct.unpack(f'<{n}f',g.rd(g.q(C+0x80),4*n))
E=g.rd(g.q(S+0x38),0x30*n);print(n,'maps',len(L),'packages')
cnt=collections.Counter(h>>16 for h in H)
W=re.compile(sys.argv[1],re.I)
for sh in (82,81,83,80,84):   # the number of packages mounted before the list starts
    hit=[(i,L[i].split('/')[-1],cnt.get(i+sh,0)) for i in range(len(L)) if W.search(L[i])]
    print('shift',sh,[(a[1],a[2]) for a in hit if a[2]][:16])
sh=int(sys.argv[2]) if len(sys.argv)>2 else 82
for i in range(n):
    p=(H[i]>>16)-sh
    if 0<=p<len(L) and W.search(L[p]):
        b=struct.unpack_from('<6h',box,12*i);k=struct.unpack_from('<Q',E,0x30*i+0x18)[0]
        print(i,f'{k:016x}',L[p].split('/')[-1],'centre %.0f %.0f %.0f'%(cx[i],cy[i],cz[i]),'half',b[1],b[3],b[5],'reach %.0f'%(max(re2[i],0)**.5))
