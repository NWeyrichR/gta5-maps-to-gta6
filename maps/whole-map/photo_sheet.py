"""photo_sheet.py <repo> <out.png>: every .jpg ever committed, on one sheet, to look through before a repo is made public"""
import subprocess,io,sys
from PIL import Image
r=sys.argv[1];o=subprocess.run(['git','-C',r,'rev-list','--objects','--all'],capture_output=True,text=True).stdout.split('\n')
b=[l.split(' ',1) for l in o if l.lower().endswith('.jpg')];print(len(b),'pictures in the history')
W=Image.new('RGB',(2000,(len(b)+4)//5*230))
for i,(h,n) in enumerate(b):
    im=Image.open(io.BytesIO(subprocess.run(['git','-C',r,'cat-file','blob',h],capture_output=True).stdout)).convert('RGB');im.thumbnail((398,228));W.paste(im,(i%5*400,i//5*230))
W.save(sys.argv[2])
