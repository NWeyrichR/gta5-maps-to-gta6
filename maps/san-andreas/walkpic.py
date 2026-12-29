"""walkpic.py x y half to.png: walkable ground from above, coloured by height; roads darker"""
import sys,math;sys.argv+=[];from walk import *
from PIL import Image,ImageDraw
x,y,h=map(float,sys.argv[1:4]);S=1600;im=Image.new('RGB',(S,S),(20,20,30));d=ImageDraw.Draw(im);q=S/(2*h);n=0
for X in range(int((x-h+wk.FAR)//wk.SIDE),int((x+h+wk.FAR)//wk.SIDE)+1):
    for Y in range(int((y-h+wk.FAR)//wk.SIDE),int((y+h+wk.FAR)//wk.SIDE)+1):
        f=OUT+'%d_%d'%(X,Y)
        if not os.path.exists(f): continue
        f=wk.File(open(f,'rb').read())
        for i in sorted(range(f.proper),key=lambda i:f.at(i)[0][2]):
            p=f.at(i);z=sum(c[2] for c in p)/len(p);w=struct.unpack_from('<I',f.records[i],0x18)[0];c=int(120+80*math.sin(z/3));n+=1
            d.polygon([((a[0]-x+h)*q,(y+h-a[1])*q) for a in p],fill=(90,90,130) if w&wk.ROAD else (60,c,90),outline=(0,0,0))
im.save(sys.argv[4]);print(n)
