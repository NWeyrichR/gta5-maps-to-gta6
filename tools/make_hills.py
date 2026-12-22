"""Hills between the island and Leonida (after make_far.py): the two western mountains of GTA V's own North Yankton, which in place
would stand on Leonida's coast. A copy moved east makes the west side, a copy turned by 90 degrees the south side.
Writes out/far/vc2vi_farh_<a>_m<b>.txt (800 m blocks) and adds them to list.txt. Everything here is in GTA V coordinates (VI = +(-800, +9350, -28))."""
import collections, glob, math, os, sys
sys.path.insert(0, 'D:/VC2VI/tools'); R = 'D:/VC2VI/'
NAMES = ('plg_02_mountain_04', 'plg_02_mountain_05')
def vi(x, y): return x - 800, y + 9350
# west: V + 900 m east; south: turned so that the slope that looks east looks north
def west(x, y): return x + 900, y
def north(x, y): return x + 850, y + 900   # closes the gap in the north-west
def south(x, y): return 800 + 3350 - (y + 6700), x - 800 + 2050 - 9350 + 800 - 150   # crest (x 1150) near VI y 3050
def turn_w(nx, ny): return nx, ny
def turn_s(nx, ny): return -ny, nx
def keep_w(x, y):   # x, y in VI; the water between is Leonida's
    return x > 1130 + max(0, 3900 - y) * .25 and 2950 < y < 5450 and x < 2130
def keep_n(x, y): return x > 1130 and 4200 < y < 5800 and x < 2130
def keep_s(x, y):
    return 1420 < x < 3400 and y > (2990 if x < 1850 else 2620) and y < 3900
core = {(int(a), int(b)) for a, b in (l.split() for l in open(R + 'out/ny/tiles.txt'))} - {tuple(int(v) for v in l.strip().replace('vc2vi_ny_', '').replace('_m', ' -').split()) for l in open(R + 'out/ny/drop.txt') if l.strip()}
# height of the ground that is there already (V), 25 m cells, for the foot of the hills
G = {}; ent = ''; vs = []; parts = []
for src in ('lod', 'hd'):
    ok = hill = False
    for l in open(R + f'extract/ny2/{src}/mesh.txt'):
        k = l[0]
        if k == 'e':
            ent = l; n = l.split()[1]; ok = n.startswith('plg_02') == (src == 'hd'); hill = n in NAMES and src == 'hd'
        elif k == 'g':
            vs = []
            if hill: blk = [l]; parts.append((ent, blk))
        elif hill: blk.append(l)
        elif ok and k == 'v': p = l.split(None, 4); vs.append((float(p[1]), float(p[2]), float(p[3])))
        elif ok and k == 'f':
            t = [vs[int(i)] for i in l.split()[1:4]]
            if min(q[0] for q in t) > 4400: continue
            n = min(40, int(max(math.dist(t[0], t[1]), math.dist(t[1], t[2]), math.dist(t[0], t[2])) / 25) + 1)
            if math.dist(t[0], t[1]) < 12: continue
            for i in range(n + 1):
                for j in range(n + 1 - i):
                    x, y, z = (t[0][q] + (t[1][q] - t[0][q]) * i / n + (t[2][q] - t[0][q]) * j / n for q in range(3)); c = (x // 25, y // 25)
                    if z < G.get(c, 9e9): G[c] = z
print('hill parts', len(parts), [p[0].split()[1] for p in parts])
def ground(x, y):
    for r in range(4):
        v = [G[c] for c in ((x // 25 + i, y // 25 + j) for i in range(-r, r + 1) for j in range(-r, r + 1)) if c in G]
        if v: return min(v)
    return None
def smooth(t): t = min(1, max(0, t)); return t * t * (3 - 2 * t)
def off_core(x, y):   # metres to the nearest detailed tile (V); the last bit of road in the west ends under the hill
    a, b = math.floor(x / 200), math.floor(y / 200); best = 400
    for i in range(a - 2, a + 3):
        for j in range(b - 2, b + 3):
            if i >= 14 and (i, j) in core: best = min(best, math.hypot(max(i * 200 - x, 0, x - i * 200 - 200), max(j * 200 - y, 0, y - j * 200 - 200)))
    return best
def mesh_end(x): return 4660 + max(0, x - 1250)   # VI y where the model of the western hill stops, a slanted edge
def height_w(x, y): return smooth((2060 - x) / 380) * smooth((mesh_end(x) - y) / 350)   # VI: share of the hill's height that stays
def height_n(x, y): return smooth((2000 - x) / 380) * smooth((mesh_end(x + 50) + 900 - y) / 350) * smooth((y - 4230) / 300)
def height_s(x, y): return smooth((3800 - y) / 380) * smooth((3090 - 330 * smooth((3080 - y) / 250) - x) / 480)   # the mountain itself ends near x 3150
SPLIT = 3; SINK = 6.0
files = collections.defaultdict(list); crest = collections.defaultdict(lambda: -9e9); tot = 0
for move, keep, high, tag in ((west, keep_w, height_w, 'w'), (north, keep_n, height_n, 'n'), (south, keep_s, height_s, 's')):
    for ent, blk in parts:
        raw = [l.split() for l in blk if l[0] == 'v']; V, ix, faces = [], {}, []
        def point(tri, i, j):   # corner weights (SPLIT-i-j, i, j)
            w = (SPLIT - i - j, i, j); key = tuple(sorted((tri[k], w[k]) for k in range(3) if w[k]))
            if key not in ix:
                q = [sum(float(raw[t][c]) * n for t, n in key) / SPLIT for c in (1, 2, 3, 7, 8)]; near = raw[max(key, key=lambda t: t[1])[0]]
                x, y = move(q[0], q[1]); X, Y = vi(x, y); f = high(X, Y) * smooth(off_core(x, y) / 260); z = q[2]; low = False
                if f < 1:
                    g = ground(x, y)
                    if g is None: g = 108.0   # past the edge of the fields: as if they went on, or the hill would end in a wall
                    z = min(g - SINK + max(0, z - g + SINK) * f, z); low = z < g - 2
                ix[key] = len(V); V.append([x, y, z, q[3], q[4], near[9:], low])
            return ix[key]
        for l in blk:
            if l[0] != 'f': continue
            t = [int(k) for k in l.split()[1:4]]
            for i in range(SPLIT):
                for j in range(SPLIT - i):
                    faces.append((point(t, i, j), point(t, i + 1, j), point(t, i, j + 1)))
                    if i + j < SPLIT - 1: faces.append((point(t, i + 1, j), point(t, i + 1, j + 1), point(t, i, j + 1)))
        pos = lambda k: (round(V[k][0], 1), round(V[k][1], 1)); N = collections.defaultdict(lambda: [0, 0, 0]); good = []
        for f in faces:
            a, b, c = (V[k] for k in f); u = [b[k] - a[k] for k in range(3)]; v = [c[k] - a[k] for k in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            for k in f:
                for q in range(3): N[pos(k)][q] += n[q] if n[2] >= 0 else -n[q]
            cx, cy = (sum(V[k][q] for k in f) / 3 for q in (0, 1))
            if keep(*vi(cx, cy)) and not all(V[k][6] for k in f): good.append(f)
        edges = collections.Counter(frozenset((pos(a), pos(b))) for f in good for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])))
        skirt = [(a, b) for f in good for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))   # cut above the sea: a cliff down into it
                 if edges[frozenset((pos(a), pos(b)))] == 1 and not (V[a][6] and V[b][6])]
        head = [l for l in blk if l[0] in 'gl']; out = collections.defaultdict(lambda: ([], [], {}))
        def put(key, k, low=None, n=None):
            vl, _, seen = out[key]; h = (k, low, n)
            if h not in seen:
                x, y, z, u, v, rest, _l = V[k]; m = n or N[pos(k)]; L = math.sqrt(sum(q * q for q in m)) or 1
                if low is not None: v += (z - low) / 60; z = low
                seen[h] = len(vl); vl.append(f'v {x:.4f} {y:.4f} {z:.4f} {m[0] / L:.3f} {m[1] / L:.3f} {m[2] / L:.3f} {u:.5f} {v:.5f} {" ".join(rest)}\n')
            return seen[h]
        for f in good:
            cx, cy = (sum(V[k][q] for k in f) / 3 for q in (0, 1)); key = (math.floor(cx / 800), math.floor(cy / 800)); out[key][1].append('f %d %d %d\n' % tuple(put(key, k) for k in f)); tot += 1
            for k in f: c = (tag, int(vi(*V[k][:2])[0 if tag == 's' else 1] // 100)); crest[c] = max(crest[c], V[k][2] - 28)
        for a, b in skirt:
            cx, cy = (V[a][0] + V[b][0]) / 2, (V[a][1] + V[b][1]) / 2; key = (math.floor(cx / 800), math.floor(cy / 800)); dx, dy = V[b][0] - V[a][0], V[b][1] - V[a][1]; L = math.hypot(dx, dy) or 1
            n = (round(dy / L, 3), round(-dx / L, 3), .1); low = 20.0   # VI -8
            A, B, C, D = put(key, a, None, n), put(key, b, None, n), put(key, b, low, n), put(key, a, low, n)
            out[key][1].append(f'f {A} {D} {C}\n'); out[key][1].append(f'f {A} {C} {B}\n'); tot += 2
        for key, (vl, fl, _) in out.items(): files[key].append((ent, head, vl, fl))
for f in glob.glob(R + 'out/far/*farh_*.txt') + glob.glob(R + 'out/far/zdr/*farh_*') + glob.glob(R + 'out/far/bounds/*farh_*'): os.remove(f)
rows = [l for l in open(R + 'out/far/list.txt') if 'farh' not in l]
for (a, b), pp in sorted(files.items()):
    n = f'vc2vi_farh_{a}_m{-b}'
    with open(R + f'out/far/{n}.txt', 'w') as f:
        for ent, head, vl, fl in pp: f.write(ent); f.writelines(head); f.writelines(vl); f.writelines(fl)
    rows.append(f'{n} {a} {b} 800 {sum(len(p[3]) for p in pp)}\n')
open(R + 'out/far/list.txt', 'w', newline='\n').writelines(rows)
print('triangles', tot, 'blocks', {f'{a},{b}': sum(len(p[3]) for p in pp) for (a, b), pp in sorted(files.items())})
for t, w in (('w', 'crest by VI y'), ('n', 'north-west by VI y'), ('s', 'crest by VI x')): print(w, ' '.join(f'{k[1]}:{crest[k]:.0f}' for k in sorted(crest) if k[0] == t))
