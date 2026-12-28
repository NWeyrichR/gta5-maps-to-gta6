"""swatch.py: two test tiles in the sea south of San Andreas: all colours of the pause map's palette (n02e03) and the vertex colour (n02e04)"""
import sys,struct;from whole import *
from v2vi import maptile,vi_body
tpl=vi_body.read(W+'vi/map-tile-template.bin')
def tile(name,x,y,col,tint=None):
    M=maptile.Mesh();w=[]
    for j in range(16):
        for i in range(16):
            c=col(i,j)
            if c is None: continue
            u,v=x*1024+i*64+4,y*1024+j*64+4;n=len(M.points);M.add([(u,v,6.+.01*len(w)),(u+56,v,6.+.01*len(w)),(u+56,v+56,6.+.01*len(w)),(u,v+56,6.+.01*len(w))],c,[(0,0,1)]*4);w+=[tint(i,j) if tint else b'\xff'*4]*(len(M.points)-n)
    m=M.clean();s=[bytearray(q) for q in maptile.build(tpl,[('terrain',*m)])]
    if tint:
        f=maptile.Frame(bytes(s[0]));o=f.vertex_at;p=o+(struct.unpack_from('<I',s[1],o+4)[0]>>8)*2;assert s[1][p:p+4]==b'\xff'*4;s[1][p:p+4*len(w)]=b''.join(w)
    n='minimap_%s_3d01_terrain_std'%name;open(OUT+n+'.stored.rsc','wb').write(vi_body.stored([bytes(q) for q in s]));return n
N=[tile('n02e03',2,1,lambda i,j:bytes((i*10,j*5,0,i*10))),tile('n02e04',3,1,lambda i,j:bytes.fromhex(('3c05003c','28050028','1e05001e','00050000')[j//4]),lambda i,j:bytes(((255,0,0,255),(255,128,0,255),(0,255,0,255),(0,0,255,255),(128,128,128,255),(0,0,0,255),(255,255,255,0),(255,255,255,128))[i//2]))]
q=json.load(open(B+'pausemap.json'));json.dump(sorted(set(q)|set(N)),open(B+'pausemap.json','w'));print(N)
