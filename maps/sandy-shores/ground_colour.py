"""ground_colour.py a b ...: mean colour of the ground every 12.5 m of a tile, from the mixed far picture (bake.py) -> out/maptile_col/a_b.txt: x y r g b (world, 0..1). For the pause map."""
import os,sys;os.environ.update(DISTANT='1',MAX_TEX='128');A=sys.argv[1:];sys.argv=['x']
sys.path.insert(0,'D:/SANDY/tools');sys.path.insert(0,'D:/VC2VI/pylib')
from pathlib import Path
import ny_build as N,bake,numpy as np
e=Path('D:/SANDY/extract/far')
for a,b in zip(map(int,A[::2]),map(int,A[1::2])):
    f=Path(f'D:/SANDY/out/far/vc2vi_sarl_{a}_m{-b}.txt');o=Path(f'D:/SANDY/out/maptile_col/{a}_{b}.txt')
    if o.exists() or not f.exists(): continue
    m,_=N.read_tile(f,a*200,b*200,200,101);V={};r=bake.bake(m,lambda n,l:N.load_texture(e/'tex',n,l),'zbake',V)
    if not r: o.write_text('');continue
    w,h,l,fm,d=V['zbake'];im=bake.decode(d,w,h,fm);v=np.array([q[:8] for q in r[1]]);i,j=v[:,6].argmin(),v[:,6].argmax();k=(v[j,0]-v[i,0])/(v[j,6]-v[i,6]);x0,y0=v[i,0]-v[i,6]*k,v[i,1]-v[i,7]*k
    L=[]
    for p in range(16):
        for q in range(16):
            x,y=-93.75+12.5*p,-93.75+12.5*q;s=[int(max(0,min(w-1,(t-c)/k*w))) for t,c in ((x-6,x0),(x+6,x0),(y-6,y0),(y+6,y0))];c=im[s[2]:s[3]+1,s[0]:s[1]+1].reshape(-1,3).mean(0)
            L.append('%.1f %.1f %.3f %.3f %.3f'%(a*200+100-800+x,b*200+100+9350+y,*c))
    o.write_text('\n'.join(L)+'\n')
