"""plates.py: San Andreas' plates of Las Venturas and San Fierro (models/generic/vehicle.txd, 64 x 32), drawn anew at the size of GTA VI's own on its blank San Andreas plate
-> work/plates/plate_lv.png, plate_sf.png. Needs work/plates/x (the plates of ttdb_vehicles_loose_1_1.ttpf by index)."""
import glob,json,sys,numpy as np
sys.path.insert(0,'D:/VDLC/ext/v2vi')
from v2vi.names import key64
from PIL import Image,ImageDraw,ImageFont,ImageFilter
W='D:/SADLC/work/plates/'
def blank():
    """the white plate without its lettering: what is red, and the shadow round it, gives way to the metal lower down"""
    a=np.array(Image.open(glob.glob(W+'x/1_1_4512/*.png')[0]).convert('RGB')).astype(int);red=(a[...,0]>a[...,1]+40)&(a[...,0]>a[...,2]+40);red[:,410:]=False;red[:,:100]=False
    m=np.array(Image.fromarray((red*255).astype('u1')).filter(ImageFilter.MaxFilter(15)))>0
    for x0,x1 in((88,122),(394,422)): m[14:50,x0:x1]&=red[14:50,x0:x1]            # the screws stay
    b=np.roll(a,-95,0);a[m]=b[m];return Image.fromarray(a.astype('u1'))
def plate(words,to,size=44):
    p=blank();S=4;t=Image.new('L',(512*S,256*S));d=ImageDraw.Draw(t);f=ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf',size*S);w=d.textlength(words,font=f);k=Image.new('L',(int(w)+8,size*S*2));ImageDraw.Draw(k).text((4,0),words,fill=255,font=f)
    box=k.getbbox();k=k.crop(box).resize((268*S,36*S),Image.LANCZOS);t.paste(k,(122*S,24*S));t=t.resize((512,256),Image.LANCZOS)
    dark=Image.new('L',(512,256));dark.paste(t.crop((0,0,510,254)),(2,2));q=np.array(p).astype(float);e=np.array(dark.filter(ImageFilter.GaussianBlur(1.2)))[...,None]/255*.45;q=q*(1-e)
    m=np.array(t)[...,None]/255.;q=q*(1-m)+np.array((112,28,34.))*m;Image.fromarray(q.clip(0,255).astype('u1')).save(W+to)
if __name__=='__main__':
    plate('LAS VENTURAS','use_lv.png');plate('SAN FIERRO','use_sf.png');json.dump([(key64('sa_plate_'+n),W+'use_%s.png'%n) for n in('lv','sf')],open(W+'plates.json','w'))
