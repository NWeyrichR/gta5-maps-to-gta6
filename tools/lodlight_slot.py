"""Where our replaced maps sit in the running game: slot, streaming state, box and range the engine keeps (read-only).
Usage: lodlight_slot.py rawIdx...   (numbers from the 'intercepted_at_mount' lines of vise.log)"""
import struct, sys
sys.path.insert(0, 'D:/VC2VI/tools')
from gmem import Game
g = Game(); b = g.base; m = b + 0xA024230; bi = g.d(m + 8); N = 187000; H = g.q(b + 0xabcc598); mm = m + 0xC8
hs = struct.unpack('<%dI' % N, g.rd(H + 4 * bi, 4 * N)); print('module', g.rd(mm, 0xC0).hex(' ', 8))
fl = lambda a, n=1: [round(v, 1) for v in struct.unpack('<%df' % n, g.rd(a, 4 * n))]
for w in map(int, sys.argv[1:]):
    for i in [i for i, h in enumerate(hs) if h == w]:
        c = [fl(g.q(mm + o) + 4 * i)[0] for o in (0x50, 0x60, 0x70)]; e = struct.unpack('<6h', g.rd(g.q(mm + 0x40) + 12 * i, 12)); mid = [c[k] + e[2 * k] for k in range(3)]; half = [e[2 * k + 1] & 0xffff for k in range(3)]
        print('raw', w, 'slot', i, 'min', [round(mid[k] - half[k]) for k in range(3)], 'max', [round(mid[k] + half[k]) for k in range(3)], 'range', fl(g.q(mm + 0x80) + 4 * i), 'extents at', hex(g.q(mm + 0x40)))

def col(h):
    reg = g.q(b + 0x98D4B30); c = h >> 16; P = g.q(g.q(reg + (0x20 if h >= 0x3e80000 else 0x10)) + 8 * (c - 0x3e8 if h >= 0x3e80000 else c)); return P, g.q(P)
P, v = col(int(sys.argv[1])); print('loose collection', hex(P), 'info getter', hex(g.q(v + 0x318) - b))
