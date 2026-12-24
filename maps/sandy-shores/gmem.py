"""Read-only view of the running game's memory. (single-player, our own process)"""
import ctypes as C, struct, sys, subprocess
from ctypes import wintypes as W
sys.path.insert(0, 'D:/SANDY/tools')
from mm3 import mm3_64
k = C.WinDLL('kernel32', use_last_error=True); ps = C.WinDLL('psapi')
k.OpenProcess.restype = W.HANDLE; k.ReadProcessMemory.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)]
ps.EnumProcessModulesEx.argtypes = [W.HANDLE, C.c_void_p, W.DWORD, C.c_void_p, W.DWORD]; ps.GetModuleFileNameExW.argtypes = [W.HANDLE, C.c_void_p, C.c_wchar_p, W.DWORD]
class Game:
    def __init__(s):
        pid = int(subprocess.run(['tasklist', '/FI', 'IMAGENAME eq vodka.exe', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout.split('","')[1])
        s.h = k.OpenProcess(0x410, False, pid); m = (C.c_void_p * 2048)(); n = W.DWORD(); ps.EnumProcessModulesEx(s.h, m, C.sizeof(m), C.byref(n), 3); b = C.create_unicode_buffer(600); best = 0
        class MI(C.Structure): _fields_ = [('b', C.c_void_p), ('n', W.DWORD), ('e', C.c_void_p)]
        ps.GetModuleInformation.argtypes = [W.HANDLE, C.c_void_p, C.c_void_p, W.DWORD]
        for i in range(n.value // 8):
            ps.GetModuleFileNameExW(s.h, m[i], b, 600)
            if 'larp-image' in b.value:
                q = MI(); ps.GetModuleInformation(s.h, m[i], C.byref(q), C.sizeof(q))
                if q.n > best: best, s.base = q.n, m[i]
        s.end = s.base + best
    def rd(s, a, n):
        b = C.create_string_buffer(n); g = C.c_size_t()
        return b.raw if a and k.ReadProcessMemory(s.h, a, b, n, C.byref(g)) else None
    def u(s, f, a):
        r = s.rd(a, struct.calcsize('<' + f)); return struct.unpack('<' + f, r) if r else None
    def q(s, a): r = s.u('Q', a); return r[0] if r else 0
    def d(s, a): r = s.u('I', a); return r[0] if r else 0
    def index(s, key):
        t = s.base + 0x76D5CD0; n = s.d(t + 4); b = t + 8 + 0x58 * (key % max(n, 1)); c = min(s.d(b + 4), 4096); ks = s.rd(s.q(b + 8), 8 * c) if c else None
        if not ks: return None
        ks = struct.unpack(f'<{c}Q', ks); return s.d(s.q(b + 0x18) + 4 * ks.index(key)) if key in ks else None
    def info(s, name):
        i = s.index(mm3_64(name) if isinstance(name, str) else name)
        if i is None: return 0
        t = s.base + 0x76D5C98; return s.q(s.q(t) + s.d(t + 8) * (i & 0x3FFFFF))
    def dump(s, a, n, note=True):
        r = s.rd(a, n)
        if not r: print('  unreadable', hex(a)); return
        for o in range(0, n, 32):
            q = struct.unpack_from('<4Q', r, o); print(f'  +{o:03x}', r[o:o + 32].hex(' ', 4), ' '.join(f'img+{x - s.base:x}' for x in q if s.base <= x < s.end))
