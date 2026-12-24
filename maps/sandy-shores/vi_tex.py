"""vi_tex.py key[,key...]: one stock GTA VI texture out of the texture pools (hex key = mm3_64 of its name) -> out/vitex/<key>.png.
load(key, top=0) -> (width, height, format, linear blocks of mip `top`)"""
import sys,os,struct,pickle,zlib
sys.path[:0]=['D:/VC2VI/pylib','D:/VC2VI/ref/vise_src/VISE/scripts/stream-texture','D:/SANDY/tools']
import numpy as np,ttpf
G='C:/Users/nic/Documents/GTAVI/'; K=pickle.load(open('D:/SANDY/out/texkeys.pkl','rb')); _P={}
def load(key,top=0):
    path=G+K[key][0]; pool=_P.setdefault(path,None) or _P.update({path:ttpf.read_pool_directory(path)}) or _P[path]
    rec=pool['records'][pool['index_of'][key]]; f=ttpf.descriptor_fields(rec); L=ttpf.Layout(f['width'],f['height'],f['mips'],f['format'],ttpf.tile_for_mode(f['mode'])); base=f['base']; buf=bytearray(L.size)
    with open(path,'rb') as h:
        for c in pool['chunks']:
            if c['va']<base+L.size and c['va']+c['size']>base:
                h.seek(c['off']); raw=h.read(c['end']-c['off']); raw=raw[:len(raw)-c['pad']] if c['codec'] else raw
                d=raw if c['codec']==0 else unpack(raw,c)
                a=max(base,c['va']); e=min(base+L.size,c['va']+c['size']); buf[a-base:e-base]=d[a-c['va']:e-c['va']]
    l=L.levels[top]; pat=(ttpf.PATTERNS_4K if L.tile==4096 else ttpf.PATTERNS_64K)[L.element.bit_length()-1]
    X=np.arange(l.across); Y=np.arange(l.down); xp=np.array([ttpf._part(pat,int(x)+l.tile_x,True) for x in X]); yp=np.array([ttpf._part(pat,int(y)+l.tile_y,False) for y in Y])
    at=(yp[:,None]|xp[None])+(0 if l.tail else l.offset+((Y//L.tile_down)[:,None]*(l.stored_across//L.tile_across)+(X//L.tile_across)[None])*L.tile)
    b=np.frombuffer(bytes(buf),'u1'); out=b[at[:,:,None]+np.arange(L.element)].tobytes()
    return max(1,f['width']>>top),max(1,f['height']>>top),f['format'],out
def unpack(raw,c):
    for w in(-15,15,31):
        try: return zlib.decompressobj(w).decompress(raw)
        except zlib.error: pass
    raise SystemExit('codec')
def image(key,top=0):
    from PIL import Image; import io
    w,h,f,d=load(key,top); return Image.open(io.BytesIO(struct.pack('<4s7I44x',b'DDS ',124,0x1007,h,w,0,0,1)+struct.pack('<2I4s5I',32,4,b'DX10',0,0,0,0,0)+struct.pack('<5I',0x1000,0,0,0,0)+struct.pack('<5I',{72:71,75:74,78:77}.get(f,f),3,0,1,0)+d)).convert('RGBA')
if __name__=='__main__':
    os.makedirs('D:/SANDY/out/vitex',exist_ok=True)
    for k in sys.argv[1].split(','): im=image(int(k,16)); im.save(f'D:/SANDY/out/vitex/{k}.png'); print(k,K[int(k,16)],im.size,np.asarray(im).mean((0,1)).round(1))
