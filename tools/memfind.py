"""memfind.py: search the running game's memory (read only). Values: "text", u:text (utf-16), h:hex32, q:hex64, j:name (joaat32), m:name (mm3_64)"""
import os, sys, ctypes as C, struct, time
from ctypes import wintypes as W
sys.path[:0] = ['D:/VC2VI/tools']
import gmem
class MBI(C.Structure): _fields_ = [('base', C.c_uint64), ('ab', C.c_uint64), ('ap', W.DWORD), ('pad', W.DWORD), ('size', C.c_uint64), ('state', W.DWORD), ('prot', W.DWORD), ('type', W.DWORD), ('p2', W.DWORD)]
gmem.k.VirtualQueryEx.argtypes = [W.HANDLE, C.c_uint64, C.c_void_p, C.c_size_t]; gmem.k.VirtualQueryEx.restype = C.c_size_t
def joaat(s):
    h = 0
    for c in s.lower().encode(): h = (h + c) & 0xFFFFFFFF; h = (h + (h << 10)) & 0xFFFFFFFF; h ^= h >> 6
    h = (h + (h << 3)) & 0xFFFFFFFF; h ^= h >> 11; return (h + (h << 15)) & 0xFFFFFFFF
LOW, TOP = int(os.environ.get('LOW', '0x10000'), 16), int(os.environ.get('TOP', '0x7FFFFFFF0000'), 16)
def regions(g, kinds=(0x20000,)):
    a, m = LOW, MBI()
    while a < TOP and gmem.k.VirtualQueryEx(g.h, a, C.byref(m), C.sizeof(m)):
        if m.state == 0x1000 and m.prot & 0xEE and not m.prot & 0x700 and m.type in kinds: yield m.base, m.size  # readable, no guard, cached
        a = m.base + m.size
def _work(a):
    jobs, pats, step = a; g = gmem.Game(); r = []; buf = C.create_string_buffer(step + 64); got = C.c_size_t(); view = memoryview(buf)
    for b, n in jobs:
        if not gmem.k.ReadProcessMemory(g.h, b, buf, n, C.byref(got)): continue
        d = bytes(view[:n])
        for p in pats:
            i = d.find(p)
            while i >= 0:
                if i < step: r.append((p, b + i))
                i = d.find(p, i + 1)
    return r
def find(g, pats, most=200, step=1 << 23, kinds=(0x20000,), workers=8, seconds=55):
    """kinds: 0x20000 private memory, 0x40000 mapped, 0x1000000 program image"""
    from multiprocessing import Pool
    J = [(b + o, min(step + 64, n - o)) for b, n in regions(g, kinds) for o in range(0, n, step)]; out = {p: [] for p in pats}; end = time.time() + seconds; seen = 0
    with Pool(workers) as pool:
        it = pool.imap_unordered(_work, [(J[i:i + 16], pats, step) for i in range(0, len(J), 16)])
        try:
            while True:
                for p, a in it.next(timeout=max(.1, end - time.time())):
                    if len(out[p]) < most: out[p].append(a)
                seen += 16
        except StopIteration: pass
        except Exception as e: print('STOPPED EARLY:', type(e).__name__, seen, 'of', len(J), 'blocks')
        pool.terminate()
    return out, sum(n for _, n in J)
def parse(v):
    if v[:2] == 'u:': return v[2:].encode('utf-16le')
    if v[:2] == 'h:': return struct.pack('<I', int(v[2:], 16))
    if v[:2] == 'q:': return struct.pack('<Q', int(v[2:], 16))
    if v[:2] == 'j:': return struct.pack('<I', joaat(v[2:]))
    if v[:2] == 'm:': return struct.pack('<Q', gmem.mm3_64(v[2:]))
    return v.encode()
if __name__ == '__main__':
    g = gmem.Game(); t = time.time(); P = {parse(v): v for v in sys.argv[1:]}; r, n = find(g, list(P))
    print('%.1f GB in %.0f s' % (n / 2**30, time.time() - t))
    for p, v in P.items(): print(v, len(r[p]), [hex(a) for a in r[p][:12]])
