"""mem.py: reads the memory of the running test game (study only). M().q(addr) ...; g = the game's program"""
import ctypes,struct,subprocess,re
from ctypes import wintypes as w
k=ctypes.WinDLL('kernel32',use_last_error=True);k.OpenProcess.restype=w.HANDLE;k.ReadProcessMemory.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
class M:
    def __init__(s):
        o=subprocess.run(['tasklist','/fo','csv','/nh'],capture_output=True,text=True).stdout
        pid=[int(l.split('","')[1]) for l in o.splitlines() if 'suspect-native' in l.lower()];s.h=k.OpenProcess(0x410,False,pid[-1]);s.pid=pid[-1]
        t=open('D:/VDLC/mods/vdlc.log',encoding='latin1').read();s.g=0
        f=re.findall(r'^\s+([0-9a-f]{12}) 4d 5a',t,re.M);s.g=int(f[-1],16) if f else 0       # after the order `read g+0`
    def r(s,a,n):
        b=ctypes.create_string_buffer(n);d=ctypes.c_size_t();k.ReadProcessMemory(s.h,a,b,n,ctypes.byref(d));return b.raw[:d.value]
    def q(s,a): b=s.r(a,8);return struct.unpack('<Q',b)[0] if len(b)==8 else 0
    def d(s,a): b=s.r(a,4);return struct.unpack('<I',b)[0] if len(b)==4 else 0
class MBI(ctypes.Structure): _fields_=[('a',ctypes.c_uint64),('ab',ctypes.c_uint64),('ap',w.DWORD),('p',w.WORD),('s',ctypes.c_uint64),('st',w.DWORD),('pr',w.DWORD),('t',w.DWORD)]
def regions(m,least=0):
    k.VirtualQueryEx.argtypes=[w.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];a=0;i=MBI()
    while a<0x7fffffff0000 and k.VirtualQueryEx(m.h,a,ctypes.byref(i),ctypes.sizeof(i)):
        if i.st==0x1000 and i.pr&0xEE and not i.pr&0x100 and i.s>=least: yield i.a,i.s
        a=i.a+i.s
def scan(m,pats,limit=9e9):
    """{pattern: [addresses]}"""
    o={p:[] for p in pats};n=0
    for a,s in regions(m):
        for c in range(0,s,1<<24):
            b=m.r(a+c,min((1<<24)+16,s-c));n+=len(b)
            for p in pats:
                i=b.find(p)
                while i>=0 and len(o[p])<40: o[p].append(a+c+i);i=b.find(p,i+1)
        if n>limit: break
    return o,n
