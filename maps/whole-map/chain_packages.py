"""chain_packages.py: archive number of every usable chain in the running game, and the package names in the order they were asked for (vc2vi_debug.txt on) -> prints them by archive"""
import sys,struct,collections
sys.path[:0]=['D:/GTAV/tools','D:/VC2VI/pylib','D:/VC2VI/tools']
from gmem import Game
import re
g=Game();S=g.base+0xA024230;src=open('D:/North-Yankton-GTA6/plugin/vc2vi_map/src/lib.rs',encoding='utf8').read();H=g.q(g.base+int(re.search(r'const HANDLES: usize = (0x[0-9A-Fa-f_]+)',src)[1].replace('_',''),16))
n=struct.unpack('<I',g.rd(S+0x9C,4))[0];R=g.rd(g.q(S+0x38),n*0x30);K={struct.unpack_from('<Q',R,i*0x30+0x18)[0]:i for i in range(n)};first=struct.unpack('<I',g.rd(S+8,4))[0];h=struct.unpack(f'<{n}I',g.rd(H+4*first,4*n))
P=[l.rstrip('\n') for l in open('C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_packages.txt',encoding='utf8',errors='replace')];kept=[l for l in P if l[0]=='+'];print('maps',n,'packages',len(P),'kept',len(kept));A=collections.defaultdict(list)
for l in open('D:/GTAV/out/chains_ok.txt'):
    w=l.split();s=K.get(int(w[0],16))
    if s is not None: A[h[s]>>16].append(w[0])
total=collections.Counter(x>>16 for x in h);import os
for a,k in sorted(A.items(),key=lambda x:-len(x[1])): print(a,'chains',len(k),'named',sum(os.path.exists('D:/GTAV/out/names/'+x) for x in k),'maps in it',total[a],[kept[a-d][2:][-60:] if 0<=a-d<len(kept) else '-' for d in (82,)],k[0])
