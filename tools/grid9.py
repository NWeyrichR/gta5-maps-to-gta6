import sys
from PIL import Image
o,*f=sys.argv[1:]; s=Image.new('RGB',(1920,1080))
for i,x in enumerate(f[:9]): s.paste(Image.open(x).resize((640,360)),((i%3)*640,(i//3)*360))
s.save(o,quality=90)
