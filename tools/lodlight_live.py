"""Lists the distant light tables registered in the running game (read-only) and says whether ours (268 lamps) are among them."""
import struct, sys
sys.path.insert(0, 'D:/VC2VI/tools')
from gmem import Game
g = Game(); b = g.base
print('disable flag', g.rd(b + 0x6b526ec, 1).hex())
lod, dist = g.q(b + 0x8982228), g.q(b + 0x8982238); nl, nd = g.d(b + 0x8982224), g.d(b + 0x8982234)
print('LOD tables', nl, 'DIST tables', nd); hit = 0
for i in range(nl):
    e = g.rd(lod + 0x50 * i, 0x50)
    if not e: continue
    x = struct.unpack_from('<8f', e); p, q = struct.unpack_from('<2Q', e, 0x20); n = struct.unpack_from('<H', g.rd(p + 8, 2) or b'\0\0')[0]
    if n == 268: hit += 1; print('OURS LOD', i, [round(v) for v in x], 'map', hex(struct.unpack_from('<I', e, 0x40)[0]), 'parent table', hex(q), 'groups ptr', hex(g.q(q + 0xd0) or 0))
for i in range(nd):
    e = g.rd(dist + 0x40 * i, 0x40)
    if not e: continue
    x = struct.unpack_from('<8f', e); q = struct.unpack_from('<Q', e, 0x20)[0]; n = struct.unpack_from('<H', g.rd(q + 8, 2) or b'\0\0')[0]
    if n == 268: hit += 1; print('OURS DIST', i, [round(v) for v in x], 'table', hex(q), 'groups ptr', hex(g.q(q + 0xd0) or 0))
    elif i < 4: print('  stock DIST', i, n, [round(v) for v in x])
print('ours registered:', hit)
