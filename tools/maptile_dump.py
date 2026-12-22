"""Save stock sea tiles of the pause map from the running game (map open and zoomed out over the place), as templates for maptile.py.
Usage: maptile_dump.py n0 n1 e0 e1   -> adds to extract/maptile/sea.pkl {(n, e): (address, id, page, [(drawable, geometry, view, index desc, vertices, indices)])}"""
import pickle, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from gmem import Game
from mm3 import mm3_64
g = Game(); T = g.base + 0xA92E780; nb = g.d(T + 0x18); B = struct.unpack(f'<{nb}I', g.rd(g.q(T + 0x10), 4 * nb)); ent = g.q(T); al = g.q(T - 0x48)
def find(k):
    i = B[k % nb]
    while i != 0xFFFFFFFF:
        a, ix, nx = struct.unpack('<QII', g.rd(ent + 16 * i, 16))
        if a == k: return ix
        i = nx
F = Path('D:/VC2VI/extract/maptile/sea.pkl'); S = pickle.load(open(F, 'rb')) if F.exists() else {}
n0, n1, e0, e1 = map(int, sys.argv[1:5]); miss = []
for n in range(n0, n1 + 1):
    for e in range(e0, e1 + 1):
        if (n, e) in S: continue
        k = mm3_64(f'minimap_n{n:02d}e{e:02d}_3d01_water_std'); x = g.q(al + 8 * find(k))
        if not x: miss.append((n, e)); continue
        L = []
        for d in (g.q(g.q(x + 0x30) + 8 * j) for j in range(g.u('H', x + 0x38)[0])):
            m = g.q(g.q(g.q(d + 0x50)))
            for j in range(g.u('H', m + 0x36)[0]):
                ge = g.q(g.q(m + 8) + 8 * j); vi = g.q(ge + 0x40); ii = g.q(vi)
                L.append((d - x, ge - x, vi - x, ii - x, g.rd(g.q(ge + 0x68), 4 * g.d(ge + 0x58)), g.rd(g.q(ii + 0x18), 4 * g.d(ii + 8))))
        page = g.rd(x, 0x2000) or g.rd(x, 0x1000)
        if len({q[0] for q in L}) == len(L) and all(q[4] and q[5] for q in L): S[n, e] = (x, k, page, L)
        else: miss.append((n, e, 'shape'))
pickle.dump(S, open(F, 'wb')); print('saved', sorted(S), 'missing', miss)
