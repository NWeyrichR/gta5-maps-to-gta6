"""Reads a one-piece person of GTA VI (packs.rpf): points, triangles, the bones the model uses and each point's bones and weights.
python pedread.py <offset of the body, 16 past the member's start> [name]"""
import os
import sys,struct,zlib
import numpy as np
P=os.environ.get('GTAVI','C:/GTAVI/')+'packs.rpf'
def blocks(at,n=8):
    f=open(P,'rb');out=[]
    for _ in range(n):
        f.seek(at);d=zlib.decompressobj();b=bytearray()
        try:
            while not d.eof:
                c=f.read(65536)
                if not c: break
                b+=d.decompress(c)
        except zlib.error: break
        out.append(bytes(b));at=(f.tell()-len(d.unused_data)+15)&~15
        f.seek(at)
        if f.read(1)!=b'\x78': break
    return out
def H(s):
    h=0
    for b in s.lower().encode('latin1'): h=(h+b)&0xffffffff;h=(h+(h<<10))&0xffffffff;h^=h>>6
    h=(h+(h<<3))&0xffffffff;h^=h>>11;return (h+(h<<15))&0xffffffff
def model(at,root):
    B=blocks(at);v=B[0];u=lambda f,o:struct.unpack_from('<'+f,v,o)[0];p=lambda o:u('Q',o)-0x50000000
    lod=p(root+0x50);mod=p(p(lod));n=u('H',mod+0x14);pal=struct.unpack_from('<%dI'%n,v,p(mod+0x28))
    return B,pal,mod,lod
if __name__=='__main__':
    at=int(sys.argv[1]);root=int(sys.argv[2]);B,pal,mod,lod=model(at,root)
    print('blocks',[len(b) for b in B],'model at',hex(mod),'bones used',len(pal));print(' '.join('%08x'%x for x in pal))
    print('model',B[0][mod:mod+0x60].hex(' ',8))
    names=['SKEL_ROOT','SKEL_Pelvis','SKEL_Spine0','SKEL_Spine1','SKEL_Spine2','SKEL_Spine3','SKEL_Neck0','SKEL_Neck1','SKEL_Head','SKEL_L_Clavicle','SKEL_L_UpperArm','SKEL_L_Forearm','SKEL_L_Hand','SKEL_L_Thigh','SKEL_L_Calf','SKEL_L_Foot','SKEL_L_Toe0','SKEL_R_Thigh','SKEL_R_Hand']
    d={H(n):n for n in names};print([d.get(x) for x in pal])
