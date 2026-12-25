"""chain_packages2.py: names of the archives that hold stock chains: the archive numbers follow the order in which packages are opened, so the shift that puts a metadata package on every number is the right one"""
import sys,struct,collections,re,os
sys.path[:0]=['D:/GTAV/tools','D:/VC2VI/pylib','D:/VC2VI/tools']
from gmem import Game
g=Game();S=g.base+0xA024230;src=open('D:/North-Yankton-GTA6/plugin/vc2vi_map/src/lib.rs',encoding='utf8').read();H=g.q(g.base+int(re.search(r'const HANDLES: usize = (0x[0-9A-Fa-f_]+)',src)[1].replace('_',''),16))
n=struct.unpack('<I',g.rd(S+0x9C,4))[0];R=g.rd(g.q(S+0x38),n*0x30);K=[struct.unpack_from('<Q',R,i*0x30+0x18)[0] for i in range(n)];first=struct.unpack('<I',g.rd(S+8,4))[0];h=struct.unpack(f'<{n}I',g.rd(H+4*first,4*n))
P=[l.strip()[2:] for l in open('C:/Users/nic/Desktop/vodka v0.4.13/plugins/vc2vi_packages.txt',encoding='utf8',errors='replace') if l[0]=='+'];print('asked',len(P),P[-1][-60:])
tot=collections.Counter(x>>16 for x in h);big=[a for a in tot if a and tot[a]>20]
best=None
for nm,Q in (('all',P),('rpf',[p for p in P if p.endswith('.rpf')]),('no bvh',[p for p in P if p.endswith('.rpf') and not p.startswith('bvhpack')]),('platform',[p for p in P if p.startswith('platform') and p.endswith('.rpf')])):
    for d in range(-600,1200):
        c=sum(0<=a-d<len(Q) and 'metadata' in Q[a-d] for a in big)
        if not best or c>best[0]: best=(c,nm,d,Q)
c,nm,d,Q=best;print('fits',c,'of',len(big),nm,d)
off={int(l.split()[2*0+0+0],16):int(l.split()[1],16) for l in open('D:/GTAV/out/chains_ok.txt')};A=collections.defaultdict(list)
for k,x in zip(K,h):
    if k in off: A[x>>16].append((off[k],'%016x'%k))
for a,v in sorted(A.items(),key=lambda x:-len(x[1])): print(a,len(v),tot[a],Q[a-d] if 0<=a-d<len(Q) else '-',hex(min(v)[0]),hex(max(v)[0]))
