"""Pause-map model of Sandy Shores and the Alamo Sea: rewrites the stock sea tiles of the 3D pause map under the island.

A map tile is a drawable dictionary (.zdd, 1024 m, world coordinates) drawn with the shader "minimap": no textures,
the colour is a palette cell in vertex slot 12. The tile keeps its own sea mesh; island ground, roads and buildings
(GTA V's own LOD meshes) are appended to it. extract/maptile/mem.pkl holds the stock tiles, out/maptile_names.txt the
file name whose 64-bit id is the tile's (tools/hashname).

Usage: maptile.py outdir [--swatch]"""
import collections, math, pickle, re, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, 'D:/VC2VI/pylib')
import zdr, area
ROOT = Path('D:/SANDY')
SHADER = 0x6D657461 << 32 | 0x3D88F3F5  # "meta" mark (checked at load), joaat("minimap")
SEA, BUILDING, ROAD, GROUND, TRACK = (bytes.fromhex(c) for c in ('28000028', '00050000', '0a23000a', '28050028', '14280014'))
GRID = 16
SAND, GREEN, FOREST = (bytes.fromhex(c) for c in ('1e05001e', '0a05000a', '14050014'))   # the stock land colours besides GROUND (grey)
SHORE = .3   # height of the shoreline
MAX_ML, MAX_V, MAX_T = 64, 128, 126
R_TRACK = re.compile(r'railway_track|railwayb?_trk')
R_DROP = re.compile(r'_props?_|props|decal|trail(?!er)|trk|tarrd|track|wall|roc?ks?|fence|veg|bush|_bb|cover|cloth|haybale|billb|frame|_em_|wire|pipe|sign|cable|culvert|detail|det\d|tree|shad|glue|ovly|puddle|debris|ladder|water')
R_GROUND = re.compile(r'terrain|land|spine|lnd|lkbed|_hd_|gnd|ground|riverbed|lake|_bed|hill|mount|field|_drt|dirt|beach|shore|^\d+$|_rd_|road|_rd\d|bridge|brg|brdg|runway|canal|_\d+[a-z]?_lod')


def lake():
    """grid points on GTA V's water quads of the lake (level 30 there, 0 here)"""
    W = set()
    for q in re.findall(r'<Item>(.*?)</Item>', (ROOT / 'out/0_water.xml').read_text(), re.S):
        v = {k: float(x) for k, x in re.findall(r'<(\w+) value="(-?[\d.]+)"', q)}
        if 'z' in v and 29 < v['z'] < 31:
            for i in range(math.ceil((v['minX'] + 2400) / GRID), math.floor((v['maxX'] + 2400) / GRID) + 1):
                for j in range(math.ceil((v['minY'] + 150) / GRID), math.floor((v['maxY'] + 150) / GRID) + 1): W.add((i, j))
    return W


def road_ribbons():
    """GTA V's road nodes as flat ribbons 9 m wide: cleaner on the map than the road models, and none is missing"""
    N, E = {}, set()
    for l in open(ROOT / 'out/nodes_all.txt'):
        q = l.split()
        if q[0] == 'n':
            if int(q[7]) >> 3 in (0, 15, 16, 17, 20) and (float(q[5]) > 30.6 or float(q[4]) > 5300 and float(q[5]) > 1):   # 30 = boats on the lake, 0 = boats on the sea
                N[q[1], q[2]] = (*area.place(*map(float, q[3:6])), int(q[8]) & 128)
        elif q[1:3] != q[3:5]: E.add(tuple(sorted(((q[1], q[2]), (q[3], q[4])))))
    T = []
    for a, b in E:
        if a not in N or b not in N: continue
        a, b = N[a], N[b]; d = math.dist(a[:2], b[:2])
        if d < .5 or d > 200: continue
        w = 3.2 if a[3] and b[3] else 5.0; ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d; n = max(1, round(d / 24)); w2 = w * .4
        for k in range(n):
            P = [tuple(a[c] + (b[c] - a[c]) * t for c in range(3)) for t in (k / n, (k + 1) / n)]
            if k == 0: P[0] = (P[0][0] - ux * w2, P[0][1] - uy * w2, P[0][2])
            if k == n - 1: P[1] = (P[1][0] + ux * w2, P[1][1] + uy * w2, P[1][2])
            q = [(p[0] + uy * s * w, p[1] - ux * s * w, p[2]) for p, s in ((P[0], 1), (P[1], 1), (P[1], -1), (P[0], -1))]
            T += [(q[0], q[1], q[2]), (q[0], q[2], q[3])]
    return T


def load_lod():
    """{class: [triangles]}, a triangle = 3 points in GTA VI world coordinates; plus what each piece became."""
    out, log = collections.defaultdict(list), collections.defaultdict(list)
    def close():
        if not cur or not tri: return
        n = cur; X = [[p[k] for t in tri for p in t] for k in range(3)]; w = max(max(X[0]) - min(X[0]), max(X[1]) - min(X[1])); h = max(X[2]) - min(X[2])
        cls = ('track' if R_TRACK.search(n) else None if R_DROP.search(n) else 'ground' if w > 90 and R_GROUND.search(n)
               else 'build' if not n.isdigit() and 5 < w < 90 and h > 2.4 and not re.search('terrain|land|gnd|_rd_|road|brg|brdg|bridge|rail|dirt|_drt', n) else 'ground' if R_GROUND.search(n) and w > 25 and h < w * .5 else None)
        log[cls].append(n)
        if cls: out[cls].extend(tri)
    cur, tri, vs = None, [], []
    for part in range(4):
        for l in open(ROOT / f'extract/lod{part}/mesh.txt'):
            k = l[0]
            if k == 'v': p = l.split(None, 4); vs.append((float(p[1]) - 800, float(p[2]) + 9350, float(p[3]) - 28))
            elif k == 'f': tri.append(tuple(vs[int(i)] for i in l.split()[1:4]))
            elif k == 'g': vs = []
            elif k == 'e': close(); cur = l.split()[1].lower(); tri, vs = [], []
        close(); cur = None
    out['road'] = road_ribbons()
    return out, log


def heights(tris):
    """{(i, j): z} on the GRID, from the ground and road triangles."""
    H = {}
    for a, b, c in tris:
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-3: continue
        for i in range(math.ceil(min(a[0], b[0], c[0]) / GRID), math.floor(max(a[0], b[0], c[0]) / GRID) + 1):
            for j in range(math.ceil(min(a[1], b[1], c[1]) / GRID), math.floor(max(a[1], b[1], c[1]) / GRID) + 1):
                x, y = i * GRID, j * GRID
                u = ((x - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (y - a[1])) / d
                v = ((b[0] - a[0]) * (y - a[1]) - (x - a[0]) * (b[1] - a[1])) / d
                if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                    z = a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])
                    H[i, j] = max(H.get((i, j), -1e9), z)
    return H


def smooth(H, rounds=1):
    """takes the small bumps out of the ground: every point moves half way to the mean of its neighbours"""
    for _ in range(rounds):
        N = {}
        for (i, j), z in H.items():
            q = [H[k] for k in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)) if k in H]; N[i, j] = (z + sum(q) / len(q)) / 2 if len(q) == 4 else z
        H = N
    return H


def slope(H, i, j):
    """smooth normal of the ground at a grid point"""
    d = []
    for a, b in ((1, 0), (0, 1)):
        p, q = (i + a, j + b), (i - a, j - b); n = (p in H) + (q in H)
        d.append((H.get(p, H[i, j]) - H.get(q, H[i, j])) / (n * GRID) if n else 0)
    l = math.sqrt(d[0] ** 2 + d[1] ** 2 + 1); return (-d[0] / l, -d[1] / l, 1 / l)


def land_colours(H):
    """{(i, j): palette cell} from the real colour of the ground (tools/ground_colour.py): green, forest, sand or grey rock"""
    C = {}
    for f in (ROOT / 'out/maptile_col').glob('*_*.txt'):
        for l in open(f):
            q = l.split()
            if len(q) == 5: C.setdefault((round(float(q[0]) / 64), round(float(q[1]) / 64)), []).append([float(v) for v in q[2:]])
    C = {k: [sum(c[m] for c in v) / len(v) for m in range(3)] for k, v in C.items()}; out = {}; B = {}
    for (i, j) in C:   # wider mean: patches, not speckles
        q = [C[i + a, j + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if (i + a, j + b) in C]; r, g, b = (sum(c[m] for c in q) / len(q) for m in range(3))
        light = (r + g + b) / 3; green = (g - (r + b) / 2) / light; warm = (r - b) / light; B[i, j] = (green, warm, light)
    # Round borders: the colour is smoothed, every point votes for one of the four, and the votes are smoothed again. ground_tris cuts where one vote overtakes another.
    import numpy as np
    x0, y0 = min(i for i, _ in H) - 8, min(j for _, j in H) - 8; w, h = max(i for i, _ in H) - x0 + 9, max(j for _, j in H) - y0 + 9
    F, N = np.zeros((h, w, 3)), np.zeros((h, w, 1))
    for i, j in H:
        x, y = i * GRID / 64, j * GRID / 64; a, b = math.floor(x), math.floor(y); u, v = x - a, y - b
        for k, t in (((a, b), (1 - u) * (1 - v)), ((a + 1, b), u * (1 - v)), ((a, b + 1), (1 - u) * v), ((a + 1, b + 1), u * v)):
            if k in B: F[j - y0, i - x0] += [c * t for c in B[k]]; N[j - y0, i - x0] += t
    def blur(A, sigma):
        k = np.exp(-.5 * (np.arange(-3 * sigma, 3 * sigma + 1) / sigma) ** 2); k /= k.sum()
        for ax in (0, 1): A = np.apply_along_axis(lambda q: np.convolve(q, k, 'same'), ax, A)
        return A
    has = blur(N, COLOUR_BLUR); F = blur(F, COLOUR_BLUR) / np.maximum(has, 1e-6); vote = np.zeros((h, w, 4))
    for q in range(h):
        for p in range(w): vote[q, p, COLOURS.index(kind(*F[q, p]) if has[q, p, 0] > .02 else GROUND)] = 1
    vote = blur(vote, VOTE_BLUR)
    return {(i, j): tuple(vote[j - y0, i - x0]) for i, j in H}, B


COLOURS = (GROUND, SAND, GREEN, FOREST); COLOUR_BLUR, VOTE_BLUR = 2, 4   # in steps of GRID


def by_colour(poly):
    """cuts a flat piece [(point, normal, votes)] along the lines where one colour's vote overtakes another's; neighbours share these lines exactly"""
    for c in {max(range(4), key=lambda k: v[2][k]) for v in poly} | ({k for k in range(4) if any(v[2][k] > .3 for v in poly)}):
        W = poly
        for d in range(4):
            if d == c: continue
            V, W = W, []
            for k in range(len(V)):
                a, b = V[k - 1], V[k]; da, db = a[2][c] - a[2][d], b[2][c] - b[2][d]; ina, inb = da > 0 or da == 0 and c < d, db > 0 or db == 0 and c < d
                if ina != inb: f = da / (da - db); W.append(tuple(tuple(a[q][m] + (b[q][m] - a[q][m]) * f for m in range(len(a[q]))) for q in range(3)))
                if inb: W.append(b)
            if len(W) < 3: break
        if len(W) >= 3: yield COLOURS[c], W


def kind(green, warm, light):
    return (FOREST if light < .27 else GREEN) if green > GREEN_FROM else SAND if warm > SAND_FROM else GROUND
GREEN_FROM, SAND_FROM = .035, .30


def ground_tris(H, x0, y0, cells):
    """Ground of one tile: smooth normals, cut along the borders of the colours and the shoreline. H goes on under the lake where the bed is known. [((p, p, p), cell, (n, n, n))]"""
    n, T = 1024 // GRID, []; NR = {}
    def P(i, j):
        if (i, j) not in NR: NR[i, j] = slope(H, i, j)
        return (i * GRID, j * GRID, H[i, j] - .6), NR[i, j], cells.get((i, j)) or near(i, j)
    def near(i, j):   # points of the bed have no colour of their own
        q = [cells[k] for k in ((i + a, j + b) for a in (-1, 0, 1) for b in (-1, 0, 1)) if k in cells]
        return tuple(sum(v) / len(q) for v in zip(*q)) if q else (1., 0., 0., 0.)
    ok = lambda i, j: all((i + a, j + b) in H for a in (0, 1) for b in (0, 1)); level = SHORE - .6
    for i in range(x0 // GRID, x0 // GRID + n):
        for j in range(y0 // GRID, y0 // GRID + n):
            if not ok(i, j): continue
            q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]; tri = ((0, 1, 2), (0, 2, 3)) if abs(q[0][0][2] - q[2][0][2]) <= abs(q[1][0][2] - q[3][0][2]) else ((0, 1, 3), (1, 2, 3))
            for t in tri:
                V = [q[k] for k in t]; W = []
                for k in range(3):   # keep what is above the shoreline
                    a, b = V[k - 1], V[k]; da, db = a[0][2] - level, b[0][2] - level
                    if (da > 0) != (db > 0): f = da / (da - db); W.append(tuple(tuple(a[q][m] + (b[q][m] - a[q][m]) * f for m in range(len(a[q]))) for q in range(3)))
                    if db > 0: W.append(b)
                if len(W) < 3: continue
                for cell, W in list(by_colour(W)):
                    for k in range(1, len(W) - 1): T.append(((W[0][0], W[k][0], W[k + 1][0]), cell, (W[0][1], W[k][1], W[k + 1][1])))
            for (di, dj), (a, b) in (((0, -1), (0, 1)), ((1, 0), (1, 2)), ((0, 1), (2, 3)), ((-1, 0), (3, 0))):   # the edge of the map: a wall down to the sea
                if not ok(i + di, j + dj) and q[a][0][2] > level and q[b][0][2] > level:
                    p, r = q[a][0], q[b][0]; cell = COLOURS[max(range(4), key=lambda k: q[a][2][k])]; p0, r0 = (*p[:2], -2.0), (*r[:2], -2.0); T += [((p0, r0, r), cell), ((p0, r, p), cell)]
    return T


def normal(t):
    a, b, c = t
    p, q = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
    n = (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])
    l = math.sqrt(sum(v * v for v in n))
    return tuple(v / l for v in n) if l > 1e-6 else None


def blob_parts(vb):
    """points and the three 4-byte streams of a stock map mesh"""
    class D: gfx = vb
    P = zdr.Drawable.mesh(D, 0)['points']
    s = struct.unpack_from('<23I', vb, 0)
    st = lambda k: [vb[(s[k] >> 8) * 2 + 4 * i:(s[k] >> 8) * 2 + 4 * i + 4] for i in range(len(P))]
    return P, st(1), st(2), st(12)


def stock_tris(ib):
    n, _, t, _, r = struct.unpack_from('<HHHHH', ib, 0)
    rem = struct.unpack_from(f'<{r}H', ib, 12 + 16 * n + 4 * t)
    st = [struct.unpack_from('<H', ib, 12 + 16 * k + 4)[0] for k in range(n)]
    for k in range(t):
        w = struct.unpack_from('<I', ib, 12 + 16 * n + 4 * k)[0]
        yield tuple(rem[st[w >> 21] + (w >> s & 127)] for s in (0, 7, 14))


def normal_codes(mem):
    """[(normal, 4 bytes)] learnt from the stock building and terrain meshes"""
    acc = {}
    for key in (438, 15):
        vb, ib = mem[key][3][-1][4:6]
        P, _, N, _ = blob_parts(vb)
        for t in stock_tris(ib):
            n = normal([P[i] for i in t])
            if n and len({N[i] for i in t}) == 1:
                acc.setdefault(tuple(round(v * 12) for v in n), collections.Counter())[N[t[0]]] += 1
    out = []
    for q, c in acc.items():
        l = math.sqrt(sum(v * v for v in q)) or 1
        out.append((tuple(v / l for v in q), c.most_common(1)[0][0]))
    return out


def vertex_blob(V):
    """V: [(point, slot 1, slot 2, slot 12)]"""
    n = len(V); mn = [min(v[0][k] for v in V) for k in range(3)]; mx = [max(v[0][k] for v in V) for k in range(3)]
    st = [max(mx[0] - mn[0], 1e-6) / 0xFFFFFF, max(mx[1] - mn[1], 1e-6) / 0xFFFFFF, max(mx[2] - mn[2], 1e-6) / 0xFFFF]
    o2 = 0x80 + 8 * n; o1 = o2 + 4 * n; o12 = o1 + 4 * n
    b = bytearray(o12 + 4 * n)
    for slot, off, fmt in ((0, 0x80, 0x42), (1, o1, 0x26), (2, o2, 0x21), (12, o12, 0x26)):
        struct.pack_into('<I', b, 4 * slot, off // 2 << 8 | fmt)
    struct.pack_into('<3fI3f', b, 0x60, *mn, 2, *st)
    for i, (p, a, c, e) in enumerate(V):
        x, y, z = (min(m, round((p[k] - mn[k]) / st[k])) for k, m in ((0, 0xFFFFFF), (1, 0xFFFFFF), (2, 0xFFFF)))
        struct.pack_into('<Q', b, 0x80 + 8 * i, y & 0xFF | x << 8 | y >> 8 << 32 | z << 48)
        b[o2 + 4 * i:o2 + 4 * i + 4] = c; b[o1 + 4 * i:o1 + 4 * i + 4] = a; b[o12 + 4 * i:o12 + 4 * i + 4] = e
    return bytes(b), (o1, o2, o12), mn, mx


def index_blob(P, T):
    ML, cv, ct = [], {}, []
    for t in T:
        if ct and (len(cv) + sum(i not in cv for i in set(t)) > MAX_V or len(ct) >= MAX_T):
            ML.append((cv, ct)); cv, ct = {}, []
        for i in t: cv.setdefault(i, len(cv))
        ct.append(t)
    ML.append((cv, ct))
    nt, nr = len(T), sum(len(m[0]) for m in ML)
    out = bytearray(struct.pack('<HHHHHH', len(ML), 0x8000, nt, 0, nr, 0)); tr, rm, rs, ts = bytearray(), bytearray(), 0, 0
    from v2vi import f16
    for k, (vm, tl) in enumerate(ML):
        p = [P[i] for i in vm]; c = [(min(q[a] for q in p) + max(q[a] for q in p)) / 2 for a in range(3)]
        q = [max(0, min(0xFFF, round(v / 4) + 0x7FF)) for v in c]              # unit = 2 ** (code - 4): code 6 = 4 m
        ce = [(v - 0x7FF) * 4 for v in q]; rad = max(math.dist(v, ce) for v in p) * 1.02 + 1
        out += struct.pack('<HHHHII', len(tl) - 1 << 7 | len(vm) - 1, f16(rad), rs, ts, q[0] | q[1] << 12 | 0x60 << 24, q[2])
        for t in tl: tr += struct.pack('<I', vm[t[0]] | vm[t[1]] << 7 | vm[t[2]] << 14 | k << 21)
        for i in vm: rm += struct.pack('<H', i)
        rs += len(vm); ts += len(tl)
    out += tr + rm; out += bytes(-len(out) % 16)
    return bytes(out), len(ML), nt, nr


def joaat(s):
    h = 0
    for c in s.lower().encode(): h = h + c & M32; h = h + (h << 10) & M32; h ^= h >> 6
    h = h + (h << 3) & M32; h ^= h >> 11
    return h + (h << 15) & M32


M32 = 0xFFFFFFFF


def file_page(tile):
    """System page of a stock tile taken from the running game, back in file form: own pointers -> 5xxxxxxx, vtables -> 0"""
    base, _, s, G = tile
    ptrs = lambda n: [struct.unpack_from('<Q', s, o)[0] - base for o in range(0, n, 8)]
    size = -(-(max(max(q[:4]) for q in G) + 0x40) // 0x800) * 0x800
    while any(size <= v < 0x2000 for v in ptrs(size)): size += 0x800
    s = bytearray(s[:size])
    for o in range(0, size, 8):
        v = struct.unpack_from('<Q', s, o)[0]
        if base <= v < base + size: struct.pack_into('<Q', s, o, 0x50000000 | v - base)
        elif 0x7FF000000000 <= v < 0x800000000000: struct.pack_into('<Q', s, o, 0)
    return s


def make_parts(soup, codes):
    """[(vertices, triangles)], 64 meshlets each at most as in the stock tiles"""
    parts, V, T, idx = [], [], [], {}
    for t, cell, *own in soup:
        n = normal(t)
        if not n or n[2] < -0.05: continue
        if len(T) >= 4800 or len(V) > 6600: parts.append((V, T)); V, T, idx = [], [], {}
        flat = code_of(codes, n); r = []
        for m, p in enumerate(t):
            c = code_of(codes, own[0][m]) if own else flat
            k = (round(p[0], 1), round(p[1], 1), round(p[2], 1), c, cell)
            if k not in idx: idx[k] = len(V); V.append((k[:3], b'\xff' * 4, c, cell))
            r.append(idx[k])
        if len(set(r)) == 3: T.append(tuple(r))
    return parts + ([(V, T)] if T else [])


def build(tile, layers, codes, donor):
    """tile: stock sea tile, its drawables are kept; donor: a stock tile with a single drawable, copied for each new one; layers: {drawable name: [(triangle, palette cell)]} in world coordinates"""
    s, g = file_page(tile), bytearray()
    Q = lambda o: struct.unpack_from('<Q', s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF
    W = lambda f, o, *v: struct.pack_into('<' + f, s, o, *v)
    def put(d):
        s.extend(bytes(-len(s) % 16)); s.extend(d); return len(s) - len(d)
    def gput(d):
        g.extend(bytes(-len(g) % 256)); g.extend(d); return len(g) - len(d)
    W('2Q', P(8) + 0x10, 0, 0)                                               # page addresses
    box, entries = [], []

    def fill(dr, geo, view, ibd, todo):
        tab = P(geo + 0x90); assert P(geo + 0x40) == view and P(view) == ibd
        for o in (geo + 0x20, geo + 0x88, view + 0x38, ibd + 0x38, ibd + 0x58): W('Q', o, 0)
        tpl = [bytes(s[o:o + n]) for o, n in ((geo, 0xA0), (view, 0x40), (ibd, 0x60), (tab, 0x140))]
        geos, B = [], []
        for V, T in todo:
            vb, (o1, o2, o12), mn, mx = vertex_blob(V); ib, nml, nt, nr = index_blob([v[0] for v in V], T)
            vo, io_ = gput(vb), gput(ib)
            if geos: ge, vi, ii, ta = (put(d) for d in tpl)
            else: ge, vi, ii, ta = geo, view, ibd, tab
            for o, v in ((ge + 8, ge + 0x50), (ge + 0x40, vi), (ge + 0x78, vi + 0x20), (ge + 0x90, ta), (vi, ii), (vi + 0x28, ge + 0x50), (ii + 0x28, ii + 0x40), (ii + 0x48, ii)): W('Q', o, 0x50000000 | v)
            W('I', ge + 0x58, len(vb) // 4); W('Q', ge + 0x68, 0x60000000 | vo); W('I', ii + 8, len(ib) // 4); W('Q', ii + 0x18, 0x60000000 | io_)
            W('HHI', vi + 8, nml, nt, nr << 8)
            for i, v in ((4, o2), (24, o1), (25, o12), (78, len(V) << 10 | 0x51)): W('I', ta + 4 * i, v)
            geos.append(ge); B.append((mn, mx)); box.append((len(V), nt, nml))
        mn, mx = [min(b[0][k] for b in B) for k in range(3)], [max(b[1][k] for b in B) for k in range(3)]
        n = len(geos); m = P(P(P(dr + 0x50)))
        if n > 1: B = [(mn, mx)] + B
        W('Q', m + 8, 0x50000000 | put(b''.join(struct.pack('<Q', 0x50000000 | v) for v in geos)))
        W('Q', m + 0x18, 0x50000000 | put(b''.join(struct.pack('<8f', *a, a[0], *b, b[0]) for a, b in B)))
        W('Q', m + 0x20, 0x50000000 | put(bytes(2 * n)))
        W('HH', m + 0x10, n, n); W('H', m + 0x36, n)
        if n > 1: W('H', m + 0x16, n); s[m + 0x35] = n << 1 & 0xFE | s[m + 0x35] & 1
        W('4f', dr + 0x20, *[(a + b) / 2 for a, b in zip(mn, mx)], math.dist(mn, mx) / 2); W('3f', dr + 0x30, *mn); W('3f', dr + 0x40, *mx)
        W('Q', P(P(P(dr + 0x10) + 0x10)), SHADER)
        # geometry record (+0xB0): the game sizes a stack array from its counts and copies every geometry pointer into it
        e = bytes(s[P(P(dr + 0xB0) + 0x40):][:0x50]); H = lambda *v: struct.pack('<HH', *v)
        rec = b''.join(struct.pack('<QHHI', 0x50000000 | put(d), c, c, 0) for d, c in (
            (bytes(16 * n), 4 * n), (H(0, 1), 1), (H(0, n), 1), (b''.join(H(i, i + 1) for i in range(n)), n), (e * (n + 1), n + 1)))
        W('Q', dr + 0xB0, 0x50000000 | put(rec + bytes(0x20)))

    D = list(dict.fromkeys(q[0] for q in tile[3])); keys = dict((P(P(0x30) + 8 * k), struct.unpack_from('<I', s, P(0x20) + 4 * k)[0]) for k in range(len(D)))
    for dr, geo, view, ibd, vb, ib in tile[3]:
        fill(dr, geo, view, ibd, [(list(zip(*blob_parts(vb))), list(stock_tris(ib)))]); entries.append((keys[dr], dr))
    page = file_page(donor); W_ = struct.unpack_from
    for name, soup in layers.items():
        parts = make_parts(soup, codes)
        if not parts: continue
        c = bytearray(page); k = put(bytes(len(c)))
        for o in range(0, len(c), 8):
            v = W_('<Q', c, o)[0]
            if v >> 28 == 5 and v & 0xFFFFFFF < len(c): struct.pack_into('<Q', c, o, v + k)
        s[k:k + len(c)] = c
        dr, geo, view, ibd = (v + k for v in donor[3][0][:4])
        W('Q', dr + 0xA8, 0x50000000 | put(name.encode() + b'.#dr' + bytes(16)))
        fill(dr, geo, view, ibd, parts); entries.append((joaat(name), dr))
    entries.sort(); n = len(entries)
    W('QHH', 0x20, 0x50000000 | put(struct.pack(f'<{n}I', *(e[0] for e in entries))), n, n)
    W('QHH', 0x30, 0x50000000 | put(struct.pack(f'<{n}Q', *(0x50000000 | e[1] for e in entries))), n, n)
    s.extend(bytes(-len(s) % 16)); g.extend(bytes(-len(g) % 16))
    return bytes(s), bytes(g), box


_cache = {}
def code_of(codes, n):
    k = tuple(round(v * 20) for v in n)
    if k not in _cache: _cache[k] = max(codes, key=lambda e: e[0][0] * n[0] + e[0][1] * n[1] + e[0][2] * n[2])[1]
    return _cache[k]


def tile_name(x0, y0, layer):
    """minimap_n05e05_3d01_water_std = x 4096..5120, y 4096..5120 (format string and grid read in the game's code)"""
    i, j = x0 // 1024, y0 // 1024
    return 'minimap_%s%02d%s%02d_3d01_%s_std' % ('n' if j >= 0 else 's', j + 1 if j >= 0 else -j, 'e' if i >= 0 else 'w', i + 1 if i >= 0 else -i, layer)


def ground():
    """heights, colours and the waterline of the whole map"""
    keep = ROOT / f'out/maptile_col/heights{GRID}.pkl'; src = max(f.stat().st_mtime for f in (ROOT / 'extract').glob('lod?/mesh.txt'))   # reading the meshes takes minutes
    if keep.exists() and keep.stat().st_mtime > src: lod, log, bed = pickle.load(open(keep, 'rb')); lod['road'] = road_ribbons()
    else:
        lod, log = load_lod(); bed = heights([t for t in lod['ground'] if (normal(t) or (0, 0, 0))[2] > .35]); lod = {k: v for k, v in lod.items() if k != 'ground'}
        pickle.dump((lod, log, bed), open(keep, 'wb'))
    H = dict(bed)
    land = {(int(a), int(b)) for a, b in re.findall(r'vc2vi_ss_(-?\d+)_m(\d+)', ' '.join(f.name for f in (ROOT / 'out/ny/tiles').iterdir()))} | {tuple(map(int, l.split())) for l in open(ROOT / 'out/ny/tiles_core.txt')}
    land = {(a, abs(b)) for a, b in land}
    on_land = lambda i, j: any(((i * GRID + a + 800) // 200, -((j * GRID + b - 9350) // 200)) in land for a in (-1, 1) for b in (-1, 1))
    H = {k: z for k, z in H.items() if on_land(*k) and z > SHORE}   # below 0 is the lake: GTA VI's own sea shows there
    wet = {k for k, z in bed.items() if z <= SHORE} | {k for k in lake() if k not in bed}
    for _ in range(16):                                                       # holes (under houses, the bank, the river): from the points around
        near = collections.defaultdict(list)
        for (i, j), z in H.items():
            for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (i + a, j + b) not in H and (i + a, j + b) not in wet and on_land(i + a, j + b): near[i + a, j + b].append(z)
        H.update({k: min(v) - 2 for k, v in near.items() if len(v) > 1})             # lower, so bridges stay on top
    H = smooth(H, 2); cells, _ = land_colours(H)
    W = dict(H)                                                              # with the bed next to the shore, for a clean waterline
    for i, j in list(H):
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                k = (i + a, j + b)
                if k not in W and k in wet: W[k] = min(bed.get(k, -1), SHORE - .4)
    return lod, log, H, W, cells, on_land, land


def main():
    """One file per sea tile under the island: its own water + maptile_3d01_terrain/routes/buildings_std in the same dictionary.
    The game asks each layer for its own file (minimap_n05e05_3d01_terrain_std ...): files under new names are registered too late
    and are not drawn, so the plugin vc2vi_map points those layers of the cells in vc2vi_map.txt to the sea tile."""
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    mem = pickle.load(open(ROOT / 'extract/maptile/mem.pkl', 'rb')); codes = normal_codes(mem)
    sea = pickle.load(open(ROOT / 'extract/maptile/sea.pkl', 'rb')); donor = mem[423]
    lod, log, H, W, cells, on_land, land = ground()
    print(collections.Counter(COLOURS[max(range(4), key=lambda k: c[k])].hex() for c in cells.values()))
    print({k: len(v) for k, v in lod.items()}, 'pieces left out', len(log[None]), 'ground points', len(H))
    if '-v' in sys.argv: print({str(k): sorted(set(v)) for k, v in log.items() if k in (None, 'build')})
    def top(x, y):  # height of the map's ground at a point: roads must lie on it, not under it
        i, j = math.floor(x / GRID), math.floor(y / GRID); u, v = x / GRID - i, y / GRID - j; q = [H.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
        if None in q: return -99
        a, b, c, d = q; return a + u * (b - a) + v * (c - b) if u >= v else a + v * (d - a) + u * (c - d)
    drape = lambda t, d: tuple((p[0], p[1], max(p[2], top(p[0], p[1])) + d) for p in t)
    lift = lambda t, d: tuple((p[0], p[1], p[2] + d) for p in t)
    by = collections.defaultdict(lambda: collections.defaultdict(list))
    for k, layer, cell, d in (('road', 'routes_ab', ROAD, 1.5), ('track', 'routes_rail', TRACK, 1.5), ('build', 'buildings', BUILDING, 0)):
        for t in lod[k]:
            x, y = (math.floor(sum(p[a] for p in t) / 3072) * 1024 for a in (0, 1))
            if all((int((p[0] + 800) // 200), int((9350 - p[1]) // 200) + 1) in land or on_land(math.floor(p[0] / GRID), math.floor(p[1] / GRID)) for p in t): by[x, y]['maptile_3d01_%s_std' % layer].append((drape(t, d) if k == 'road' else lift(t, d), cell))
    for x, y in sorted({(i * GRID // 1024 * 1024, j * GRID // 1024 * 1024) for i, j in H}):
        by[x, y]['maptile_3d01_terrain_std'] = ground_tris(W, x, y, cells)
    if '--swatch' in sys.argv:
        L = by[3072, 3072]['maptile_3d01_terrain_std']
        for k, c in enumerate(SWATCH.split()):
            x, y = 3100 + 100 * (k % 9), 3150 + 130 * (k // 9); q = lambda a, b: (x + a, y + b, 60)
            L += [((q(0, 0), q(90, 0), q(90, 110)), bytes.fromhex(c)), ((q(0, 0), q(90, 110), q(0, 110)), bytes.fromhex(c))]
    cells = []
    for (x, y), dr in sorted(by.items()):
        n = tile_name(x, y, 'water'); tile = sea.get((y // 1024 + 1, x // 1024 + 1))
        if not tile or not any(dr.values()): print(n, 'left out'); continue
        s, g, box = build(tile, dr, codes, donor); data = zdr.rsc8_loose(0xB1, s, g); (out / (n + '.zdd')).write_bytes(data)
        cells.append('%d %d %s' % (y // 1024, x // 1024, ' '.join(sorted({k.split('_')[2] for k, v in dr.items() if v}))))
        print(n, 'vertices/triangles/meshlets', box, len(data) >> 10, 'KB')
    (out / 'vc2vi_map.txt').write_text('\n'.join(cells) + '\n')


SWATCH = '28000028 00050000 32050032 28050028 28040028 1e05001e 0a05000a 14050014 0a23000a 14280014 001e0000 3c05003c 00000000 0a00000a 46050046 50050050 5a050050 64050064'

if __name__ == '__main__':
    main()
