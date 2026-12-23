"""ground.py: height of the drawn ground (snow included, trees and other cut-outs not) of the island at many points at once, in VI coordinates"""
import collections
from pathlib import Path
E = Path('D:/SANDY/extract/all/tiles')
def heights(pts, base, up=3.0, down=3.0):
    """pts: [(x, y)], base: expected height of each -> highest upward surface between base-down and base+up, or None"""
    cell, by = collections.defaultdict(list), collections.defaultdict(list)
    for i, (x, y) in enumerate(pts):
        by[int((x + 800) // 200), int((y - 9350) // 200)].append(i); cell[int(x // 4), int(y // 4)].append(i)
    out = [None] * len(pts)
    for tx, ty in by:
        F = sorted(Path('D:/SANDY/extract').glob(f'hd?/tiles/{tx}_{ty}.txt'))
        V, use = [], True
        for l in (l for f in F for l in open(f)):
            k = l[0]
            if k == 'g':
                V = []; q = l.lower(); use = any(w in q for w in ('ground', 'road', 'terrain', 'track', 'cs1_', 'cs2_', 'cs4_', 'dirt', 'sand', 'tarmac', 'concrete', 'grav', 'asph')) and not any(w in q for w in ('tree', 'bush', 'branch', 'hedge', 'leaf'))
            elif not use: continue
            elif k == 'v':
                p = l.split(None, 4); V.append((float(p[1]) - 800, float(p[2]) + 9350, float(p[3]) - 28))
            elif k == 'f':
                a, b, c = (V[int(i)] for i in l.split()[1:4])
                d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
                if abs(d) < 1e-6: continue
                x0, x1, y0, y1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0]), min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
                if x1 - x0 > 220 or y1 - y0 > 220: continue
                for cx in range(int(x0 // 4), int(x1 // 4) + 1):
                    for cy in range(int(y0 // 4), int(y1 // 4) + 1):
                        for i in cell.get((cx, cy), ()):
                            x, y = pts[i]
                            u = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d; v = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
                            if u < -1e-6 or v < -1e-6 or u + v > 1.000001: continue
                            z = u * a[2] + v * b[2] + (1 - u - v) * c[2]
                            if base[i] - down < z < base[i] + up and (out[i] is None or z > out[i]): out[i] = z
    return out
