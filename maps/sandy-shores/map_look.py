"""map_look.py out.png: a quick picture of the pause map's ground (heights, colours, shoreline, roads), without the game. How the game paints the four colours is a guess here."""
import sys,pickle;sys.path.insert(0,'D:/SANDY/tools');sys.path.insert(0,'D:/VC2VI/pylib')
import maptile as M
from PIL import Image,ImageDraw
C={M.GROUND:(150,148,142),M.SAND:(200,184,140),M.GREEN:(126,152,100),M.FOREST:(80,112,72)};S=5
lod,log,H,W,cells,_,_=M.ground();X=[i for i,_ in H];Y=[j for _,j in H];x0,y0,x1,y1=min(X)*M.GRID,min(Y)*M.GRID,max(X)*M.GRID,max(Y)*M.GRID
im=Image.new('RGB',((x1-x0)//S+2,(y1-y0)//S+2),(52,96,140));d=ImageDraw.Draw(im);q=lambda p:((p[0]-x0)/S,(y1-p[1])/S)
for x in range(x0//1024*1024,x1+1,1024):
    for y in range(y0//1024*1024,y1+1,1024):
        for t in M.ground_tris(W,x,y,cells):
            if len(t)<3: continue
            n=[sum(v[k] for v in t[2])/3 for k in range(3)];l=max(.35,min(1.25,.35+.9*(-.5*n[0]+.5*n[1]+.7*n[2])));d.polygon([q(p) for p in t[0]],fill=tuple(min(255,int(c*l)) for c in C[t[1]]))
for k,c in (('track',(170,150,110)),('road',(245,232,200))):
    for t in lod[k]: d.polygon([q(p) for p in t],fill=c)
im.save(sys.argv[1]);print(im.size)
