"""The master skeleton of a man of GTA VI: name, parent and place at rest of every bone -> work/ped/skel.json"""
import struct,json,sys
import numpy as np
from pedread import blocks,model,H
def rot(q):
    x,y,z,w=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def skeleton(at,root):
    v=b''.join(blocks(at,1));u=lambda f,o:struct.unpack_from('<'+f,v,o)[0];p=lambda o:u('Q',o)-0x50000000
    if root+0x20>len(v): v=b''.join(blocks(at,6))
    s=p(root+0x18);n=u('H',s+0x6c);rec,par=p(s+0x28),p(s+0x40);out=[];M=[]
    for i in range(n):
        o=rec+0x50*i;f=struct.unpack_from('<12f',v,o);h=struct.unpack_from('<8I',v,o+48);pa=struct.unpack_from('<h',v,par+2*i)[0]
        m=np.eye(4);m[:3,:3]=rot(f[:4])*np.array(f[8:11]);m[:3,3]=f[4:7];hh=struct.unpack_from('<I',v,o+0x1c)[0]
        if pa>=0: m=M[pa]@m
        M.append(m);nm=None
        for k in (48,):
            q=u('Q',o+k)-0x50000000
            if 0<q<len(v)-4:
                e=v.find(b'\0',q);t=v[q:e]
                if 2<len(t)<60 and t.isascii(): nm=t.decode()
        out.append(dict(i=i,name=nm,parent=pa,hash=['%08x'%hh],at=[round(float(x),4) for x in m[:3,3]],m=m.tolist()))
    return out
if __name__=='__main__':
    S=skeleton(1162719232+16,155632);json.dump(S,open('D:/SADLC/work/ped/skel.json','w'))
    print(len(S),'bones; first record',S[1]['hash']);_,pal,_,_=model(3124064272,2256);used={'%08x'%x for x in pal};by={h:b for b in S for h in b['hash'][:2]}
    print('used by the old-style man and found',sum(1 for x in used if x in by),'of',len(used))
    for b in S:
        if any(h in used for h in b['hash'][:2]): print(b['i'],b['name'],b['parent'],b['at'],end=' | ')
