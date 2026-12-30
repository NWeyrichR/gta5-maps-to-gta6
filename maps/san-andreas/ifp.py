"""ifp.py: San Andreas' animations of map objects. anims(bytes) -> {name: {part: (kind, [(seconds, quaternion x y z w, move or None)])}}"""
import struct
def anims(b):
    o=32;n,=struct.unpack_from('<I',b,o);o+=4;R={}
    for _ in range(n):
        nm=b[o:o+24].split(b'\0')[0].decode('latin1').lower();k,_s,_u=struct.unpack_from('<3I',b,o+24);o+=36;L=R[nm]={}
        for _ in range(k):
            t=b[o:o+24].split(b'\0')[0].decode('latin1').strip().lower();ty,fr,_b=struct.unpack_from('<IIi',b,o+24);o+=36;K=[]
            for _ in range(fr):
                if ty==3: v=struct.unpack_from('<5h',b,o);o+=10;K.append((v[4]/60,tuple(x/4096 for x in v[:4]),None))
                elif ty==4: v=struct.unpack_from('<8h',b,o);o+=16;K.append((v[4]/60,tuple(x/4096 for x in v[:4]),tuple(x/1024 for x in v[5:8])))
                else: raise ValueError(ty)
            L[t]=(ty,K)
    return R
