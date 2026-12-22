"""texpng.py out.png texdir name[:a] ...: sheet of exported textures (BC1/BC3) at 256 px; ":a" shows the alpha"""
import sys,struct
from PIL import Image,ImageDraw
def load(R,n):
    q={l.split()[0].lower():l.split() for l in open(R+'/textures.txt')}[n.lower()];w,h,lv,f=map(int,q[1:5]);d=open(f'{R}/{q[0]}.bin','rb').read();b=8 if f in(71,80) else 16
    while max(w,h)>512:d=d[(w//4)*(h//4)*b:];w//=2;h//=2
    dds=struct.pack('<4s7I44x',b'DDS ',124,0x1007,h,w,0,0,1)+struct.pack('<2I4s5I',32,4,{71:b'DXT1',77:b'DXT5',83:b'ATI2'}.get(f,b'DXT5'),0,0,0,0,0)+struct.pack('<5I',0x1000,0,0,0,0)+d[:(w//4)*(h//4)*b]
    import io;return Image.open(io.BytesIO(dds)).convert('RGBA'),q
if __name__=='__main__':
    N=sys.argv[3:];S=Image.new('RGB',(260*min(6,len(N)),280*-(-len(N)//6)));D=ImageDraw.Draw(S)
    for i,n in enumerate(N):
        a=n.endswith(':a');im,q=load(sys.argv[2],n[:-2] if a else n);im=im.getchannel('A').convert('RGB') if a else im.convert('RGB')
        x,y=260*(i%6),280*(i//6);S.paste(im.resize((256,256)),(x,y));D.text((x,y+260),n[-40:],fill='white')
    S.save(sys.argv[1])
