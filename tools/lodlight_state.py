"""Live state of our lamps in the running game (read-only): brightness byte and flag byte of each lamp, and how they relate to the distance from the player."""
import struct, sys, collections, math
sys.path.insert(0, 'D:/VC2VI/tools')
from gmem import Game
g = Game(); b = g.base; T = g.q(b + 0x8982228)
for i in range(g.d(b + 0x8982224)):
    e = g.rd(T + 0x50 * i, 0x50); p, q, r30, r38 = struct.unpack_from('<4Q', e, 0x20); n = struct.unpack_from('<H', g.rd(p + 8, 2))[0]
    if n != 268: continue
    a = g.q(r38 + 8); s = g.rd(a, 2 * n); st = [(s[2 * k], s[2 * k + 1]) for k in range(n)]
    print('entry flag', e[0x44], 'state array', hex(a), 'head', g.rd(r38, 32).hex(' ', 8)); print('stock 16:', st[:16]); print('ours    :', collections.Counter(st[16:]).most_common(8))
    pos = struct.unpack(f'<{3 * n}f', g.rd(g.q(q), 12 * n)); lit = [k for k in range(16, n) if st[k][0]]
    if len(sys.argv) > 2:
        c = [float(v) for v in sys.argv[1:3]]; D = sorted((math.dist(c, pos[3 * k:3 * k + 2]), *st[k]) for k in range(16, n)); print('nearest', [(round(d), x, y) for d, x, y in D[::12]])
