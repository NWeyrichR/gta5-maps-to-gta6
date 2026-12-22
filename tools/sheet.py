import sys
from PIL import Image
o,*f=sys.argv[1:]; s=Image.new('RGB',(1920,1080))
for i,x in enumerate(f[:4]): s.paste(Image.open(x).resize((960,540)),((i%2)*960,(i//2)*540))
s.save(o,quality=88)
