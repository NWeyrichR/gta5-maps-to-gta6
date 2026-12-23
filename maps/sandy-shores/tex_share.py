"""tex_share.py x y [far]: megabytes of textures and vertices of a tile, by kind (one copy of a texture per file, as the builder writes them)"""
import sys,os,collections
from pathlib import Path
sys.path.insert(0,'D:/SANDY/tools')
import ny_build as nb, atlas
x,y=int(sys.argv[1]),int(sys.argv[2]);far='far' in sys.argv;exp=Path('D:/SANDY/extract/'+('far' if far else 'all'))
m,_=nb.read_tile(f'D:/SANDY/out/far/vc2vi_sarl_{x}_m{-y}.txt' if far else f'D:/SANDY/extract/hd?/tiles/{x}_{y}.txt',x*200,y*200,200.0,101.0)
m=nb.fade_levels(nb.terrain_layers(m,exp));L=lambda n,l:nb.load_texture(exp/'tex',n,l)
m={(k[0],k[1] if '~' not in k[0] else '-',k[2]):v for k,v in m.items()}
m=atlas.pack(m,L);C=collections.Counter();N=collections.Counter();o=sorted(m);lim=nb.MAX_TEX
for i in range(0,len(o),nb.CHUNK_MATS):
    seen=set()
    for k in o[i:i+nb.CHUNK_MATS]:
        for w,n in (('colour',k[0]),('normal',k[1])):
            if n in seen or n in('-',): continue
            seen.add(n);t=atlas.VIRT.get(n) or L(n,lim)
            if t: c='sheet' if n in atlas.VIRT else w+(' step' if '~' in n else '')+f' {max(t[0],t[1])}';C[c]+=len(t[4]);N[c]+=1
for c,b in C.most_common(): print(f'{c:20}{N[c]:5}{b/1e6:8.1f} MB')
print('vertices',sum(len(v[0]) for v in m.values()),'triangles',sum(len(v[1]) for v in m.values()),'refined',sum(len(nb.refine(*v)[0]) for v in m.values()),'textures',round(sum(C.values())/1e6,1),'MB')
