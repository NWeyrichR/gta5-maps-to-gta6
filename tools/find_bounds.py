"""Find static bounds composites (.zbn) in an archive: find_bounds.py archive outdir start stop limit"""
import math, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, 'D:/VC2VI/tools')
from carve_meta import zhead, read_resource
def is_bound(b):
    if len(b) < 0xB0 or b[16] not in (5, 6) or b[17] != 1: return False
    r = struct.unpack_from('<f', b, 20)[0]; mx = struct.unpack_from('<3f', b, 32); mn = struct.unpack_from('<3f', b, 48)
    return all(map(math.isfinite, (r, *mx, *mn))) and 0 < r < 1e5 and all(a >= c for a, c in zip(mx, mn))
if __name__ == '__main__':
    arc, out, start, stop, limit = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3], 0), int(sys.argv[4], 0), int(sys.argv[5])
    out.mkdir(parents=True, exist_ok=True); size = Path(arc).stat().st_size; found = seen = 0; W = 1 << 25
    with open(arc, 'rb') as f, open(arc, 'rb') as g:
        for base in range(start, min(stop, size), W):
            f.seek(base); win = f.read(W + 0x3000)
            for p in range(0, W, 4096):
                if win[p:p + 16] != bytes(16) or not zhead(win[p + 16:p + 18]): continue
                seen += 1
                try: first = zlib.decompressobj().decompress(win[p + 16:p + 16 + 0x2000], 0x1000)
                except zlib.error: continue
                if not is_bound(first): continue
                data, streams = read_resource(g, base + p, size)
                (out / f'{base + p:012x}.res').write_bytes(data); found += 1
                n = struct.unpack_from('<H', first, 152)[0]
                print(f'{base + p:012x} kind {first[16]} n {n} size {len(data)} max', [round(x, 1) for x in struct.unpack_from('<3f', first, 32)], flush=True)
                if found >= limit: print('seen', seen); sys.exit()
    print('seen', seen, 'found', found)
