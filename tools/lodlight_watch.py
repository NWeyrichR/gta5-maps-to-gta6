"""Follows our DIST and LOD pages from the start of the game (read-only): prints each change of the table entry, of the page and of the slot state.
Usage: lodlight_watch.py seconds"""
import struct, sys, time, zlib, hashlib
sys.path.insert(0, 'D:/VC2VI/tools')
from gmem import Game
end = time.time() + float(sys.argv[1]); g = None
while time.time() < end and g is None:
    try: g = Game(); g.d(g.base + 0x8982234) + 0
    except Exception: g = None; time.sleep(1)
if g is None: sys.exit('no game')
b = g.base; names = [l.rstrip('\n').split(' ', 1)[1] for l in open('D:/VC2VI/out/lights/names.txt')]
F = [zlib.decompress(open('D:/VC2VI/out/lights/' + n + '.zmap', 'rb').read()[16:], -15) for n in names]
m = b + 0xA024230; S = (53228, 53816); t0 = time.time(); last = {}; known = {}
def note(k, v):
    if last.get(k) != v: print(f'{time.time() - t0:7.2f} {k}: {v}', flush=True); last[k] = v
def good(p, o):  # first offset where plain data (never a pointer) of the page no longer matches the file
    d = g.rd(p, len(o)); a = 0x4c0
    if not d: return 'unreadable'
    for k in range(a, struct.unpack_from('<Q', o, 8)[0] - 0x50000000 - 0x500, 16):
        if d[k:k + 16] != o[k:k + 16] and struct.unpack_from('<Q', o, k)[0] >> 28 != 5 and struct.unpack_from('<Q', o, k)[0] & 0xfffff > 32: return hex(k)
    return 'whole'
while time.time() < end:
    try:
        bi = g.d(m + 8)
        for tag, tab, cnt, size, at, off, o in (('DIST', 0x8982238, 0x8982234, 0x40, 0x20, 0x2f0, F[0]), ('LOD', 0x8982228, 0x8982224, 0x50, 0x20, 0x250, F[1])):
            T, n = g.q(b + tab), g.d(b + cnt); e = g.rd(T, size * min(n, 600)) or b''; hit = []
            for i in range(len(e) // size):
                x = struct.unpack_from('<2f', e, i * size)
                if abs(x[0] + 8824) < 2 and abs(x[1] + 8354) < 2: hit.append(struct.unpack_from('<Q', e, i * size + at)[0] - off)
            note(tag + ' entries', [hex(p) for p in hit])
            for p in hit: known[p] = (tag, o)
        for p, (tag, o) in known.items(): note(f'{tag} page {p:x}', good(p, o))
        for i, tag in zip(S, ('DIST', 'LOD')):
            H = g.q(b + 0xabcc598); note(tag + ' handle', hex(g.d(H + 4 * (bi + i)))); A = g.q(b + 0xabcc5a0); B = g.rd(A + 4 * (bi + i), 4) if A else None; note(tag + ' a0', B.hex() if B else None)
    except Exception as x:
        note('read', type(x).__name__)
        try: g.d(b + 0x8982234) + 0
        except Exception: print('game gone'); break
    time.sleep(.02)
