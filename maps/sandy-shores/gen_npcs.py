"""gen_npcs.py: out/nodes.txt (cwx nodes: GTA V road nodes) -> several long roads -> out/phase1/vc2vi_npcs.luau
At every junction a road goes on along the straightest link; what is left over becomes further roads."""
import collections, math, os, sys
sys.path.insert(0, 'D:/SANDY/tools'); import ground, area
CORE = area.tiles(); MIN = 350   # playable tiles; shortest road kept, metres
inside = lambda p: all(area.tile(p[0] + a, p[1] + b) in CORE for a in (-10, 10) for b in (-10, 10))
N = {}; L = collections.defaultdict(set); W = {}
for l in open('D:/SANDY/out/nodes_all.txt'):
    q = l.split()
    if q[0] == 'n':
        raw = float(q[5]); p = area.place(float(q[3]), float(q[4]), raw); f = list(map(int, q[6:11]))
        special = f[1] >> 3 & 31   # kind of node: 0 = road; parking places, crossings and the like are not roads
        if inside(p) and p[2] > .6 and special in (0, 15, 16, 17, 20): N[q[1], q[2]] = p
    else: L[q[1], q[2]].add((q[3], q[4])); W[q[1], q[2], q[3], q[4]] = int(q[7]) >> 5 & 7 if len(q) > 7 else 1
A = {k: {m for m in L[k] if m in N and m != k} for k in N}
for k in list(A):
    for m in A[k]: A[m].add(k)
free = {frozenset((k, m)) for k in A for m in A[k]}; roads = []
def bend(a, b, c):
    u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]); n = math.hypot(*u) * math.hypot(*v)
    return math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / n))) if n else 9
def walk(a, b):
    P = [a, b]; used = {frozenset((a, b))}
    while True:
        o = [(bend(N[P[-2]], N[P[-1]], N[m]), m) for m in A[P[-1]] if frozenset((P[-1], m)) in free - used and m not in P]
        if not o or min(o)[0] > .9: return P, used
        m = min(o)[1]; used.add(frozenset((P[-1], m))); P.append(m)
size = lambda P: sum(math.dist(N[a][:2], N[b][:2]) for a, b in zip(P, P[1:]))
while free and len(roads) < 70:
    best = (0, None, None); done = set()
    for e in sorted(free, key=lambda e: -math.dist(*(N[k][:2] for k in e))):
        if e in done: continue
        a, b = e; P, u = walk(a, b); Q, w = walk(P[-1], P[-2]) if len(P) > 1 else (P, u); done |= w
        if size(Q) > best[0]: best = (size(Q), Q, w)
    if best[0] < MIN: break
    roads.append([N[k] for k in best[1]]); free -= best[2]
def resample(P, step):
    D = [0.0]
    for a, b in zip(P, P[1:]): D.append(D[-1] + math.dist(a[:2], b[:2]))
    out = []; i = 0
    for k in range(int(D[-1] // step) + 1):
        d = k * step
        while i < len(D) - 2 and D[i + 1] <= d: i += 1
        f = (d - D[i]) / max(D[i + 1] - D[i], 1e-6); out.append(tuple(P[i][c] + (P[i + 1][c] - P[i][c]) * f for c in range(3)))
    return out
txt = []; Q, B, cut = [], [], []; lines = []
for P in roads:
    F = resample(P, 1.0); S = []
    for k in range(len(F)):
        w = [(math.exp(-(j / 5.0) ** 2 / 2), F[min(max(k + j, 0), len(F) - 1)]) for j in range(-15, 16)]; n = sum(a for a, _ in w); S.append(tuple(sum(a * q[c] for a, q in w) / n for c in range(3)))
    P = [tuple(round(c, 2) for c in p) for p in resample(S, 4.0)]; lines.append(P); start = len(Q)
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; n = math.dist(a[:2], b[:2]) or 1; dx, dy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        for side in (-4.6, -2.5, 2.5, 4.6): Q.append((p[0] + dy * side, p[1] - dx * side)); B.append(p[2])
    cut.append((start, len(Q)))
import hashlib, pickle   # ten minutes of work: kept for the same points and the same meshes
cache = 'D:/SANDY/out/npc_heights.pkl'; key = hashlib.sha1(repr((Q, B, 1.6)).encode()).hexdigest() + str(max(os.path.getmtime(f'D:/SANDY/extract/hd{k}/tiles') for k in range(9)))
old = pickle.load(open(cache, 'rb')) if os.path.exists(cache) else (None, None)
H = old[1] if old[0] == key else ground.heights(Q, B, 1.6, 1.6)
if old[0] != key: pickle.dump((key, H), open(cache, 'wb'))
for P, (a, b) in zip(lines, cut):
    h = H[a:b]; miss = sum(x is None for x in h); d = sorted(x - y for x, y in zip(h, B[a:b]) if x is not None) or [0]
    if miss > .9 * len(h): print('left out, no ground (a boat route):', P[0], P[-1]); continue
    fix = []
    for i in range(0, len(h), 4):   # a gap takes the height of its neighbour across the road, else the node's
        g = h[i:i + 4]; k = [x for x in g if x is not None]; fix += [x if x is not None else sum(k) / len(k) if k else B[a + i] for x in g]
    print(f'{4 * len(P) - 4:5} m  {P[0][0]:.0f},{P[0][1]:.0f} -> {P[-1][0]:.0f},{P[-1][1]:.0f}  no ground {miss}/{len(h)}  against the nodes {d[len(d) // 20]:.2f}..{d[-(len(d) // 20) - 1]:.2f}')
    def pack(rows):  # decimetres (x, y) or centimetres (heights) as differences from the row before: the script may have 256 KB
        out, last = [], [0] * len(rows[0])
        for r in rows: out.append(','.join(str(a - b) if a != b else '' for a, b in zip(r, last))); last = r
        return ';'.join(out)
    txt.append('    { "' + pack([(round(p[0] * 10), round(p[1] * 10), round(p[2] * 100)) for p in P]) + '",\n      "' + pack([[round(x * 100) for x in fix[k:k + 4]] for k in range(0, len(fix), 4)]) + '" },')
# VISE takes at most 256 KB per script: the roads go into modules of their own (scripts/lib)
parts = [[]]
for t in txt:
    if sum(map(len, parts[-1])) + len(t) > 200000: parts.append([])
    parts[-1].append(t)
lib = 'D:/SANDY/out/phase1/lib'; os.makedirs(lib, exist_ok=True)
for f in os.listdir(lib):
    if f.startswith('vc2vi_roads_'): os.remove(f'{lib}/{f}')
for k, part in enumerate(parts, 1): open(f'{lib}/vc2vi_roads_{k}.luau', 'w', encoding='utf-8', newline='\n').write('-- roads of the traffic script, written by tools/gen_npcs.py\nreturn {\n' + '\n'.join(part) + '\n}\n')
s = open('D:/SANDY/tools/luau/vc2vi_npcs.luau', encoding='utf-8').read(); assert '--ROADS--' in s
open('D:/SANDY/out/phase1/vc2vi_npcs.luau', 'w', encoding='utf-8', newline='\n').write(s.replace('--ROADS--', '\n'.join(f'for _, q in ipairs(require("vc2vi_roads_{k}")) do table.insert(ROADS, q) end' for k in range(1, len(parts) + 1))))
print(len(roads), 'roads', sum(4 * len(P) for P in lines), 'm')
