"""bounds_reach.py [k]: how far the running game loads static collision: metres and factor (written anew by the game) for each of the three kinds; k = new metres for kind 0 (test only, the plugin does it for good)."""
import sys,struct,ctypes as C
sys.path.insert(0,'D:/VC2VI/tools')
from gmem import Game
g=Game();B=g.base+0xAAD3DA0+0xB0
k=C.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=C.c_void_p;k.OpenProcess.argtypes=[C.c_ulong,C.c_int,C.c_ulong];k.GetProcessId.argtypes=[C.c_void_p];k.WriteProcessMemory.argtypes=[C.c_void_p,C.c_void_p,C.c_char_p,C.c_size_t,C.c_void_p]
h=k.OpenProcess(0x38,0,k.GetProcessId(g.h));show=lambda:print('metres',struct.unpack('<3f',g.rd(B+0x11c,12)),'factors',struct.unpack('<3f',g.rd(B+0x138,12)))
show()
if len(sys.argv)>1: assert k.WriteProcessMemory(h,B+0x11c,struct.pack('<f',float(sys.argv[1])),4,None);show()
