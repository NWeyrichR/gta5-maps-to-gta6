"""uvkinds.py [file...]: which vertex streams the room models have: kind of each, and the range of the texture coordinates"""
import sys,struct,collections,glob,os
A=sys.argv[1:];sys.argv=['x']
from portal import geometries
from v2vi import vi_body
CH=[0,24,4,28,29,8,16,17,20,21,12,9,25,26,30,31,32,33,10,11]
if __name__=='__main__':
    fs=A or sorted(glob.glob('D:/SADLC/work/interiors/out/sa_r*_*.stored.rsc'))[::6];K=collections.Counter();ex={}
    for f in fs:
        U=vi_body.unstored(open(f,'rb').read());h=U[0];G_=U[1];p=lambda a: struct.unpack_from('<Q',h,a)[0]&0xFFFFFFF
        for g in geometries(f):
            b=p(g+8);q_=struct.unpack_from('<Q',h,b+0x18)[0];v,d=q_&0xFFFFFFF,p(b+0x40);V=G_ if q_>>28==6 else h;W=struct.unpack_from('<20I',V,v);n=struct.unpack_from('<Q',h,d+0x138)[0]>>10
            for k,w in enumerate(W):
                if w: q=(k,'%x'%(w&255),h[d+0xD0+CH[k]]);K[q]+=1;ex.setdefault(q,(os.path.basename(f),hex(g),n,V[v+2*(w>>8):v+2*(w>>8)+32].hex(' ',4)))
    for q in sorted(K): print('stream %d kind %s size %d: %d meshes'%(*q,K[q]),ex[q])
