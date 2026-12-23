"""tri_where.py x y size meshfile: triangles after each builder step (run with the far build's environment)"""
import sys,os
from pathlib import Path
sys.path.insert(0,'D:/SANDY/tools')
import ny_build as nb, atlas
x,y,size=int(sys.argv[1]),int(sys.argv[2]),float(sys.argv[3]);exp=Path('D:/SANDY/extract/far');n=lambda m:(len(m),sum(len(v[1]) for v in m.values()))
m,_=nb.read_tile(sys.argv[4],x*size,y*size,size,101.0);print('read',n(m));m=nb.terrain_layers(m,exp);print('terrain',n(m));m=nb.fade_levels(m);print('fade',n(m))
r=lambda m:sum(len(nb.refine(*v)[1]) for v in m.values());print('refined without atlas',r(m))
m2=atlas.pack(m,lambda k,l:nb.load_texture(exp/'tex',k,l));print('atlas',n(m2),'refined',r(m2))
