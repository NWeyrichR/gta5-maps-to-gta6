"""map_scan.py part parts out: every CMapData in levels.rpf (read only): offset, name hash, 64-bit name, flags, content flags, entities, boxes, blocks.
A resource starts on a 4 KB page with 16 zero bytes and a zlib stream; "0DRP z" follows at 0x10 of the inflated page."""
import sys, struct, zlib
F = 'C:/Users/nic/Documents/GTAVI/levels.rpf'; W = 64 << 20
import os
part, parts = int(sys.argv[1]), int(sys.argv[2]); N = os.path.getsize(F); lo = N * part // parts // W * W; hi = N if part == parts - 1 else N * (part + 1) // parts // W * W
f = open(F, 'rb', buffering=0); g = open(F, 'rb'); out = open(sys.argv[3], 'w'); n = c = 0
sys.path.insert(0, 'D:/VC2VI/tools')
from carve_meta import inflate_at
def inflate(off): return inflate_at(g, off)[0]
for base in range(lo, hi, W):
    f.seek(base); b = f.read(W); Z = bytes(16); H = b[16::4096]
    z = [k for k, v in enumerate(H) if v & 15 == 8 and b[k << 12] == 0 and b[k << 12:(k << 12) + 16] == Z]
    for p in z:
        o = int(p) * 4096
        if b[o + 16] & 15 != 8 or (b[o + 16] << 8 | b[o + 17]) % 31: continue
        try: h = zlib.decompressobj().decompress(b[o + 16:o + 4096], 0x60)
        except zlib.error: continue
        if h[0x10:0x15] != b'0DRP\x7a': continue
        c += 1
        try:
            s = inflate(base + o + 16); np_, = struct.unpack_from('<H', s, 0x4c); at = struct.unpack_from('<Q', s, 0x38)[0] & 0xfffffff
            B = [struct.unpack_from('<IIQ', s, at + 16 * i) for i in range(np_)]; r = next((x for x in B if x[0] == 0xD3593FA6), None)
            if not r: continue
            q = r[2] & 0xfffffff; R = s[q:q + r[1]]; e = struct.unpack_from('<QH', R, 0xD0)
            box = struct.unpack_from('<3f', R, 0x90) + struct.unpack_from('<3f', R, 0xA0) + struct.unpack_from('<3f', R, 0xB0) + struct.unpack_from('<3f', R, 0xC0)
            out.write(f"{base + o:011x} {struct.unpack_from('<I', R, 8)[0]:08x} {struct.unpack_from('<Q', R, 16)[0]:016x} {struct.unpack_from('<I', R, 0x50)[0]:08x} {struct.unpack_from('<I', R, 0x80)[0]:x} {struct.unpack_from('<I', R, 0x84)[0]:x} {e[1]} {len(s)} " + ' '.join('%.0f' % v for v in box) + ' ' + ','.join('%x:%d' % x[:2] for x in B) + '\n'); n += 1
        except Exception as x: print('bad', hex(base + o), type(x).__name__, x)
print('part', part, 'meta', c, 'maps', n)
