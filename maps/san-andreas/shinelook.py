import sys
from PIL import Image
N=sys.argv[1:];o=Image.new('RGB',(1280,128*((len(N)+4)//5)))
for i,n in enumerate(N): o.paste(Image.open('D:/SADLC/work/ped/shine/%s.png'%n),(i%5*256,i//5*128))
o.save('out/parts.png')
