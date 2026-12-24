"""water_heights.py [fix]: a water cell is 12 bytes from table + 0x138: lowest and highest water in it (f32, 9999 and 0 when empty), count, first piece (i16).
Compares the heights with the pieces; fix: writes the true ones of the cells that differ (memory of the running game only)."""
import sys,struct,collections,ctypes as C
sys.path[:0]=['D:/VC2VI/tools','D:/VC2VI/pylib'];from gmem import Game
g=Game();b=g.base;q=lambda a:struct.unpack('<Q',g.rd(a,8))[0];m=q(b+0x92DB3B0)+0x138;L=q(m-0x138);T=g.rd(m,60*68*12);same=0;bad=[]
if sys.argv[1:]==['fix']:
    k32=C.WinDLL('kernel32',use_last_error=True);k32.OpenProcess.restype=C.c_void_p;k32.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k32.GetProcessId.argtypes=[C.c_void_p];k32.WriteProcessMemory.argtypes=[C.c_void_p,C.c_void_p,C.c_char_p,C.c_size_t,C.c_void_p]
    h=k32.OpenProcess(0x38,0,k32.GetProcessId(g.h))
for c in range(60*68):
    lo,hi,k,f=struct.unpack_from('<2f2h',T,12*c);z=[struct.unpack('<f',g.rd(L+0x2C*(f+i)+0x18,4))[0] for i in range(k)] if k>0 else []
    a,e=(min(z),max(z)) if z else (9999.0,0.0)
    if abs(a-lo)<.02 and abs(e-hi)<.02: same+=1
    else:
        bad.append((c,(c//68)*512-19456,(c%68)*512-17408,k,round(lo,2),round(hi,2),round(a,2),round(e,2)))
        if sys.argv[1:]==['fix']: assert k32.WriteProcessMemory(h,m+12*c,struct.pack('<2f',a,e),8,None)
print('cells that agree',same,'differ',len(bad),'(cell x y pieces | lowest highest | true lowest highest)');[print(*x) for x in bad[:50]]
