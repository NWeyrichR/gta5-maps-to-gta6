"""Shows the state of map requests in the running game (read only). Usage: ipl_state.py name [name...]"""
import sys, collections
sys.path.insert(0, 'D:/VC2VI/tools')
from gmem import Game
from mm3 import mm3_64
g = Game(); n = g.d(g.base + 0x9df7928); t = g.q(g.base + 0x9df7930); E = {}
for i in range(n):
    b = g.rd(t + i * 0x210, 0x210)
    for k in range(16):
        if b[k] and b[k] != 0x80 or int.from_bytes(b[0x10 + 32 * k:0x18 + 32 * k], 'little'):
            e = b[0x10 + 32 * k:0x30 + 32 * k]; E[int.from_bytes(e[:8], 'little')] = e
print('buckets', n, 'entries', len(E), 'states', collections.Counter(e[0x18] for e in E.values()))
for a in sys.argv[1:]: print(a, (E.get(mm3_64(a)) or b'').hex(' ', 8) or 'absent')
for x in (0xa614cb3860d9f7c7,): print('%x' % x, (E.get(x) or b'').hex(' ', 8) or 'absent')
for k, e in list(E.items())[:6]: print('%016x' % k, e.hex(' ', 8))
