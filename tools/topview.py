"""topview.py out.png tx ty [px]: quick picture from above of a tile's ground after the blend (no game needed)"""
import sys,math;sys.path[:0]=['D:/VC2VI/tools']
from pathlib import Path
from PIL import Image,ImageDraw
import ny_build as nb,texpng
out,tx,ty=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]);N=900;E=Path('D:/VC2VI/extract/ny2/all')
m,_=nb.read_tile(E/f'tiles/{tx}_{ty}.txt',tx*200.,ty*200.,200.,101.)
m=nb.river_ice(nb.fade_levels(nb.terrain_layers(m,E)));C={}
def col(n):
    if n not in C:
        try:im,_q=texpng.load(str(E/'tex'),n);C[n]=im.convert('RGB').resize((1,1),Image.BOX).getpixel((0,0))
        except Exception:C[n]=(255,0,255)
    return C[n]
I=Image.new('RGB',(N,N),(40,80,160));T=[]
for (d,_n,c),(v,t) in m.items():
    b,_,st=d.partition('~')
    if c and not st:continue
    if any(k in b for k in('tree','bush','branch','hedge','leaf','eng_')):continue
    a=(nb.ICE_CLEAR if st.startswith('ice') and 'frozen' in b else .8 if st.startswith('ice') else int(st)/5) if st else 1
    for q in t:T.append((sum(v[i][2] for i in q)/3+(.01 if st else 0),[(((v[i][0]+100)/200*N),((100-v[i][1])/200*N)) for i in q],col(b),a))
T.sort(key=lambda q:q[0])
for z,p,c,a in T:
    D=ImageDraw.Draw(I,'RGBA');D.polygon(p,fill=(*c,int(a*255)))
I.save(out)
