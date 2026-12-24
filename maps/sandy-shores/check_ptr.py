"""check_ptr.py folders|files... [--find offset value]: pointers of built files that lead outside their own pages (the game stops at 0x4DA6315 on them). Reads only the first part of each file."""
import os, sys, struct, zlib
sys.path.insert(0, 'D:/VC2VI/pylib')
import numpy as np
from concurrent.futures import ThreadPoolExecutor
A = sys.argv[1:]; find = None
if '--find' in A: i = A.index('--find'); find = int(A[i + 1], 16), int(A[i + 2], 16); A = A[:i]
F = [f for a in A for f in ([os.path.join(a, x) for x in sorted(os.listdir(a)) if x.endswith(('.zdr', '.zdd', '.zft', '.zbn'))] if os.path.isdir(a) else [a])]
def one(f):
    with open(f, 'rb') as h:
        d = h.read(16); v, g = struct.unpack_from('<2I', d, 8); v &= 0x7ffffff0; g &= 0x7ffffff0; o = zlib.decompressobj(-15); b = b''
        while len(b) < v and not o.eof:
            c = h.read(65536)
            if not c: break
            b += o.decompress(c, v - len(b))
    if len(b) < v: return f, v, g, 'short %d' % len(b), 0
    q = np.frombuffer(b[:v & ~7], '<u8'); lo = q & 0xffffffff; hi = q >> 32; p = hi == 0
    bad = np.flatnonzero(p & (lo % 8 == 0) & (((lo >= 0x50000000) & (lo < 0x58000000) & (lo - 0x50000000 >= v)) | ((lo >= 0x60000000) & (lo < 0x68000000) & (lo - 0x60000000 >= g))))
    hit = find and find[0] + 8 <= v and q[find[0] // 8] == find[1]
    return f, v, g, [(hex(i * 8), hex(int(q[i]))) for i in bad[:3]] if len(bad) else None, hit
R = list(ThreadPoolExecutor(4).map(one, F)); n = 0
for f, v, g, e, h in R:
    if e or h: n += 1; print(os.path.basename(f), hex(v), hex(g), e, 'MATCH' if h else '') if n <= 40 else None
print(len(F), 'files', sum(bool(r[3]) for r in R), 'with pointers outside; largest virtual', hex(max(r[1] for r in R)))
