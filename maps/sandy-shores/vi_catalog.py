"""vi_catalog.py part/parts: one pass over the metadata of levels.rpf ->
 out/cat/types_<part>.bin   0xB8 bytes per type (archetype 82D6FC83)   + 8 bytes: offset of the file
 out/cat/uses_<part>.txt    joaat, key, times placed, smallest/largest scale, distance, flags, one position
 out/cat/inst/<offset>.sys  maps that hold instance lists (props BA049770, grass 7C475B5D), at most 60 per part; all are listed in inst_<part>.txt"""
import sys,os,zlib,struct,collections
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from carve_meta import inflate_at
import numpy as np
k,K=map(int,sys.argv[1].split('/'));A=os.path.expanduser('~/Documents/GTAVI/levels.rpf');T=os.path.getsize(A);O='D:/SANDY/out/cat/';os.makedirs(O+'inst',exist_ok=True);W=1<<26;Z=bytes(16)
import ctypes;w32=ctypes.WinDLL('kernel32');w32.GetCurrentProcess.restype=ctypes.c_void_p;w32.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong];w32.SetPriorityClass(w32.GetCurrentProcess(),0x4000)
U={};kept=seen=bad=0;LIST={0xBA049770,0x7C475B5D,0xF14A15BE}
with open(A,'rb') as f,open(A,'rb') as g,open(O+f'types_{k}.bin','wb') as ty,open(O+f'inst_{k}.txt','w') as il:
    for w in range(k,T//W+1,K):
        f.seek(w*W);b=f.read(W+4128)
        for p in range(0,min(W,len(b)-32),4096):
            if b[p+16]!=0x78 or b[p:p+16]!=Z: continue
            try: h=zlib.decompressobj().decompress(b[p+16:p+4112],64)
            except zlib.error: continue
            if h[0x10:0x15]!=b'0DRPz': continue
            try:
                s,_=inflate_at(g,w*W+p+16);s=bytes(s);seen+=1;bo=struct.unpack_from('<Q',s,0x38)[0]&0xfffffff;nb=struct.unpack_from('<H',s,0x4C)[0];inst=collections.Counter()
                for i in range(nb):
                    t,z,q=struct.unpack_from('<IIQ',s,bo+16*i)
                    if t in LIST: inst[t]+=z
                    if q>>28!=5: continue
                    q&=0xfffffff
                    if t==0x82D6FC83:
                        for j in range(q,q+z-0xB7,0xB8): ty.write(s[j:j+0xB8]+struct.pack('<Q',w*W+p))
                    elif t==0xCE501483:
                        for j in range(q,q+z-0x8F,0x90):
                            key,=struct.unpack_from('<Q',s,j+0x20);x=struct.unpack_from('<3f',s,j+0x38);jo,fl=struct.unpack_from('<II',s,j+0x44);sc,sz=struct.unpack_from('<2f',s,j+0x54);lod,=struct.unpack_from('<f',s,j+0x60);u=U.get(jo)
                            if u is None: U[jo]=[key,1,sc,sc,lod,fl,x]
                            else: u[1]+=1;u[2]=min(u[2],sc);u[3]=max(u[3],sc)
                if any(t!=0xF14A15BE for t in inst):
                    il.write(f'{w*W+p:012x} {len(s)} '+' '.join(f'{t:08X}:{n}' for t,n in inst.items())+'\n');il.flush()
                    if kept<60: open(f'{O}inst/{w*W+p:012x}.sys','wb').write(s);kept+=1
            except Exception as e: bad+=1
with open(O+f'uses_{k}.txt','w') as o:
    for jo,u in U.items(): o.write(f'{jo:08x} {u[0]:016x} {u[1]} {u[2]:.3f} {u[3]:.3f} {u[4]:.1f} {u[5]:x} {u[6][0]:.2f} {u[6][1]:.2f} {u[6][2]:.2f}\n')
print('resources',seen,'bad',bad,'models placed',len(U),'maps with lists kept',kept)
