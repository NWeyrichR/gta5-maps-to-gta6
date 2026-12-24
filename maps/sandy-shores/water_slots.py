"""water_slots.py [fix]: our water pieces moved to numbers the game has room for (0..7231). A piece beyond them has no visibility bit: the game reads
past the end of its list and the water blinks. The room comes from the open sea at the western edge of the world (memory of the running game only)."""
import sys,struct,ctypes as C
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from gmem import Game
g=Game();b=g.base;q=lambda a:struct.unpack('<Q',g.rd(a,8))[0];t=q(b+0x92DB3B0);m=t+0x138;L=q(t);T=g.rd(m,60*68*12);room=0x1c40
o=q(t+0xc158);side=struct.unpack('<%dh'%room,g.rd(q(o+0x10),2*room));cell=lambda c:struct.unpack_from('<2f2h',T,12*c)
mine=[c for c in range(4080) if cell(c)[2]>0 and cell(c)[3]>=room-16];need=sum(cell(c)[2] for c in mine);print('cells with pieces past the end',len(mine),'pieces',need)
take=[];end=0
for c in range(4080):
    if end>=need: break
    lo,hi,k,f=cell(c)
    if k<=0: continue
    assert f==end,(c,f,end);z={struct.unpack_from('<f',g.rd(L+0x2c*(f+i),0x2c),0x18)[0] for i in range(k)};take.append((c,k,z));end=f+k
print('room from cells',take[0][0],'to',take[-1][0],'x',{(c//68)*512-19456 for c,_,_ in take},'pieces per cell',{k for _,k,_ in take},'heights',{round(x,2) for _,_,z in take for x in z},'side values',set(side[:end]),'given',end)
if sys.argv[1:]==['fix']:
    k32=C.WinDLL('kernel32',use_last_error=True);k32.OpenProcess.restype=C.c_void_p;k32.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k32.GetProcessId.argtypes=[C.c_void_p];k32.WriteProcessMemory.argtypes=[C.c_void_p,C.c_void_p,C.c_char_p,C.c_size_t,C.c_void_p]
    h=k32.OpenProcess(0x38,0,k32.GetProcessId(g.h))
    def wr(a,d): assert k32.WriteProcessMemory(h,a,d,len(d),None),C.get_last_error()
    for c,_,_ in take: wr(m+12*c,struct.pack('<2f2h',9999.0,0.0,0,cell(c)[3]))
    at=0
    for c in mine:
        lo,hi,k,f=cell(c);wr(L+0x2c*at,g.rd(L+0x2c*f,0x2c*k));wr(m+12*c+8,struct.pack('<2h',k,at));at+=k
    print('moved',at)
