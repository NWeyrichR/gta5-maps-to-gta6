"""check_end.py folders...: built files with a pointer to or past the end of their own pages, texture names left out (their hashes look like pointers): only pairs that lie exactly at the end, or header pointers (first 0x100 bytes)."""
import os, sys, struct, zlib
sys.path.insert(0, 'D:/VC2VI/pylib')
import numpy as np
from concurrent.futures import ThreadPoolExecutor
def one(f):
    with open(f, 'rb') as h:
        d = h.read(16); v, g = struct.unpack_from('<2I', d, 8); v &= 0x7ffffff0; g &= 0x7ffffff0; o = zlib.decompressobj(-15); b = b''
        while len(b) < v and not o.eof:
            c = h.read(65536)
            if not c: break
            b += o.decompress(c, v - len(b))
    q = np.frombuffer(b[:len(b) & ~7], '<u8'); end = np.flatnonzero((q == 0x50000000 + v) | (g > 0) & (q == 0x60000000 + g)); t = q[:32]; far = np.flatnonzero((t >= 0x50000000 + v) & (t < 0x60000000) | (t >= 0x60000000 + g) & (t < 0x70000000) )
    return os.path.basename(f), v, g, [hex(i * 8) for i in sorted(set(end) | set(far))]
if __name__ == '__main__':
    F = [os.path.join(a, x) for a in sys.argv[1:] for x in sorted(os.listdir(a)) if x.endswith('.zdr')]
    R = list(ThreadPoolExecutor(4).map(one, F)); B = [r for r in R if r[3]]
    for n, v, g, e in B[:12]: print(n, hex(v), hex(g), e[:6])
    print(len(F), 'files,', len(B), 'point at or past their end;', *[f'CRASH FILE {r[0]} {hex(r[1])} {hex(r[2])}' for r in R if r[1] == 0xec60])
    empty = [a for a in sys.argv[1:] if not any(x.endswith('.zdr') for x in os.listdir(a))]   # a build that made nothing is not a good build
    if empty: print('NOTHING IN', *empty)
    sys.exit(bool(B or empty))
