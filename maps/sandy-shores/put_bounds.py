"""put_bounds.py [write]: our static collision files (out/vb/*.box) in the running game's list "Static Bounds": slot, state; with `write` their box and reach are filled in, as the game does for its own.
Our own process, offline."""
import sys,struct,math,glob,os,ctypes as C
MARGIN=450.0  # metres around the box within which the game loads it: a car without ground is frozen, and patrol cars start some 400 m away
sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
from mm3 import mm3_64
g=Game();S=g.base+0xAAD3DA0;n=g.d(S+0x9c);first=g.d(S+8);nm=g.d(S+0x88);raw=g.rd(g.q(S+0x80),16*nm);names={}
for i in range(nm):
    k,s,_=struct.unpack_from('<QII',raw,16*i)
    if k and s<n: names[k]=s
print('slots',n,'names',len(names),'first index',first)
k32=C.WinDLL('kernel32',use_last_error=True);k32.OpenProcess.restype=C.c_void_p;k32.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k32.GetProcessId.argtypes=[C.c_void_p];k32.WriteProcessMemory.argtypes=[C.c_void_p,C.c_void_p,C.c_char_p,C.c_size_t,C.c_void_p]
h=k32.OpenProcess(0x38,0,k32.GetProcessId(g.h))
def wr(a,b): assert k32.WriteProcessMemory(h,a,b,len(b),None),(hex(a),C.get_last_error())
got=0
for f in sorted(glob.glob('D:/SANDY/out/vb/*.box')):
    a,b=os.path.basename(f)[:-4].split('_');name=f'vc2vi_vb_{a}_m{b[1:]}';s=names.get(mm3_64(name))
    if s is None: continue
    q=list(map(float,open(f).read().split()));c=[(q[i]+q[i+3])/2 for i in range(3)];hf=[math.ceil((q[i+3]-q[i])/2)+1 for i in range(3)];got+=1
    P=g.q(g.q(S+0x38)+8*s);now=[g.u('f',g.q(S+o)+4*s)[0] for o in (0x100,0x110,0x120,0x130)];U=g.d(g.q(S+0xE0)+4*s);print(name,'slot',s,'loaded',P>0,'centre',[round(x,1) for x in now],'half',(U&0x7ff,U>>11&0x7ff,U>>22),'state',hex(g.d(g.q(g.base+0xABCC598)+4*(first+s))))
    if 'write' in sys.argv:
        for o,v in zip((0x100,0x110,0x120,0x130),(*c,(math.hypot(hf[0],hf[1])+MARGIN)**2)): wr(g.q(S+o)+4*s,struct.pack('<f',v))
        wr(g.q(S+0xC8)+2*s,struct.pack('<H',0))
        wr(g.q(S+0xE0)+4*s,struct.pack('<I',hf[0]|hf[1]<<11|hf[2]<<22))
print(got,'of ours in the list')
