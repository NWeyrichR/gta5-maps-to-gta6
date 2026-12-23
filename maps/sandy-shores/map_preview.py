"""map_preview.py out.png: the pause map from above, drawn from maptile's own triangles"""
import sys,struct,zlib,math
sys.argv=[sys.argv[0]]+sys.argv[1:];sys.path.insert(0,'D:/SANDY/tools');import maptile as M
W,Hh=1000,680;x0,y0,s=1950,3300,3.2;img=[[(40,90,150)]*W for _ in range(Hh)]
lod,log=M.load_lod();H=M.heights([t for t in lod['ground'] if (M.normal(t) or (0,0,0))[2]>.35])
for j in range(Hh):
    for i in range(W):
        z=H.get((round((x0+i*s)/32),round((y0+(Hh-1-j)*s)/32)))
        if z is None: img[j][i]=(90,30,90)
        elif z>.3: g=min(255,90+int(z));img[j][i]=(g,g,int(g*.8))
def fill(t,c):
    P=[((p[0]-x0)/s,Hh-1-(p[1]-y0)/s) for p in t];d=(P[1][0]-P[0][0])*(P[2][1]-P[0][1])-(P[2][0]-P[0][0])*(P[1][1]-P[0][1])
    if abs(d)<1e-6:return
    for j in range(max(0,math.floor(min(p[1] for p in P))),min(Hh,math.ceil(max(p[1] for p in P))+1)):
        for i in range(max(0,math.floor(min(p[0] for p in P))),min(W,math.ceil(max(p[0] for p in P))+1)):
            u=((i-P[0][0])*(P[2][1]-P[0][1])-(P[2][0]-P[0][0])*(j-P[0][1]))/d;v=((P[1][0]-P[0][0])*(j-P[0][1])-(i-P[0][0])*(P[1][1]-P[0][1]))/d
            if u>=-.05 and v>=-.05 and u+v<=1.05:img[j][i]=c
for k,c in (('road',(255,230,120)),('track',(200,120,60)),('build',(200,60,60))):
    for t in lod[k]: fill(t,c)
raw=b''.join(b'\0'+bytes(v for p in r for v in p) for r in img);ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
open(sys.argv[1],'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',W,Hh,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw))+ch(b'IEND',b''))
print({k:len(v) for k,v in lod.items()},{k:len(v) for k,v in log.items()});print(sorted(set(log['build']))[:60])
