import sys
from PIL import Image
f=sys.argv[2:];c=2 if len(f)<5 else 3;S=Image.new('RGB',(960*c if c==2 else 660*c,(540 if c==2 else 371)*-(-len(f)//c)));w,h=(960,540) if c==2 else (660,371)
for i,n in enumerate(f):S.paste(Image.open(n).convert('RGB').resize((w,h)),(i%c*w,i//c*h))
S.save(sys.argv[1],quality=88)
