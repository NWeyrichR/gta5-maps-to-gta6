"""map_store.py out.txt: every stock map file as the running game knows it (read only): slot, 64-bit name, centre, half size, reach (m), streaming state."""
import sys, struct, math, collections
sys.path.insert(0, 'D:/VC2VI/tools')
from gmem import Game
g = Game(); b = g.base; S = b + 0xA024230; first = g.d(S + 8)
g.dump(S, 0x200)
B = S + 0xC8; n = 0
for o in range(0, 0x120, 16): print(hex(o), hex(g.q(B + o)), g.d(B + o + 8), g.d(B + o + 12))
# reverse index: streaming index -> name
t = b + 0x76D5CD0; nb = g.d(t + 4); names = {}
raw = g.rd(t + 8, 0x58 * nb)
for i in range(nb):
    c = min(struct.unpack_from('<I', raw, i * 0x58 + 4)[0], 4096)
    if not c: continue
    ks, vs = g.rd(struct.unpack_from('<Q', raw, i * 0x58 + 8)[0], 8 * c), g.rd(struct.unpack_from('<Q', raw, i * 0x58 + 0x18)[0], 4 * c)
    if ks and vs: names.update(zip(struct.unpack(f'<{c}I', vs), struct.unpack(f'<{c}Q', ks)))
print('names', len(names), 'first map index', first)
idx = sorted(i & 0x3FFFFF for i in names); total = 0
N = 60000
box = g.rd(g.q(B + 0x40), 12 * N); cen = [g.rd(g.q(B + 0x50 + 16 * k), 4 * N) for k in range(3)]; rea = g.rd(g.q(B + 0x80), 4 * N)
print([x is not None for x in (box, *cen, rea)])
st = g.q(g.base + 0x76D5C98)
with open(sys.argv[1], 'w') as f:
    for s in range(N):
        k = names.get(first + s)
        if k is None: continue
        q = struct.unpack_from('<6h', box, 12 * s); c = [struct.unpack_from('<f', cen[a], 4 * s)[0] for a in range(3)]; r = struct.unpack_from('<f', rea, 4 * s)[0]
        f.write(f"{s} {k:016x} {c[0] + q[0]:.0f} {c[1] + q[2]:.0f} {c[2] + q[4]:.0f} {q[1]} {q[3]} {q[5]} {math.sqrt(max(r, 0)):.0f}\n"); total += 1
print(total, 'maps')
