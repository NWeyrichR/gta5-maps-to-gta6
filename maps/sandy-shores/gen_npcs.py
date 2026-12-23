"""gen_npcs.py: out/nodes.txt (cwx nodes: GTA V road nodes) -> several long roads -> out/phase1/vc2vi_npcs.luau
At every junction a road goes on along the straightest link; what is left over becomes further roads."""
import collections, math, os, sys
sys.path.insert(0, 'D:/SANDY/tools'); import ground, area
CORE = area.tiles(); MIN = 350   # playable tiles; shortest road kept, metres
inside = lambda p: all(area.tile(p[0] + a, p[1] + b) in CORE for a in (-10, 10) for b in (-10, 10))
HWY, SPEC = {}, {}; TOWNS = ((4300, 3900, 650), (4150, 4950, 480), (2200, 6450, 800))   # people walk here only, and never on a highway
N = {}; L = collections.defaultdict(set); W = {}
for l in open('D:/SANDY/out/nodes_all.txt'):
    q = l.split()
    if q[0] == 'n':
        raw = float(q[5]); p = area.place(float(q[3]), float(q[4]), raw); f = list(map(int, q[6:11]))
        special = f[1] >> 3 & 31   # kind of node: 0 = road; parking places, crossings and the like are not roads
        if inside(p) and p[2] > .6 and special in (0, 15, 16, 17, 20): N[q[1], q[2]] = p; HWY[q[1], q[2]] = bool(f[2] & 64)
    else: L[q[1], q[2]].add((q[3], q[4])); W[(q[1], q[2]), (q[3], q[4])] = (int(q[7]) >> 5 & 7, int(q[7]) >> 2 & 7, int(q[6]) >> 4)   # lanes that way, lanes back, middle strip in metres (15: one track for both)
A = {k: {m for m in L[k] if m in N and m != k} for k in N}
for k in list(A):
    for m in A[k]: A[m].add(k)
for (a, b), (to, fro, mid) in list(W.items()): W.setdefault((b, a), (fro, to, mid))
way = lambda a, b: (lambda w: 0 if w[0] and w[1] else 1 if w[0] else -1)(W.get((a, b), (1, 1, 0)))   # 1: only from a to b
free = {frozenset((k, m)) for k in A for m in A[k]}; roads = []; laws = []
def bend(a, b, c):
    u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1]); n = math.hypot(*u) * math.hypot(*v)
    return math.acos(max(-1, min(1, (u[0] * v[0] + u[1] * v[1]) / n))) if n else 9
def walk(a, b):
    P = [a, b]; used = {frozenset((a, b))}; one = way(a, b)
    while True:
        o = [(bend(N[P[-2]], N[P[-1]], N[m]), m) for m in A[P[-1]] if frozenset((P[-1], m)) in free and frozenset((P[-1], m)) not in used and m not in P and way(P[-1], m) * one >= 0]
        if not o or min(o)[0] > .9: return P, used
        m = min(o)[1]; one = one or way(P[-1], m); used.add(frozenset((P[-1], m))); P.append(m)
size = lambda P: sum(math.dist(N[a][:2], N[b][:2]) * (3 if HWY[a] and HWY[b] else 1) for a, b in zip(P, P[1:]))   # a short piece of highway counts as well
while free and len(roads) < 70:
    best = (0, None, None); done = set()
    for e in sorted(free, key=lambda e: -math.dist(*(N[k][:2] for k in e))):
        if e in done: continue
        a, b = e; P, u = walk(a, b); Q, w = walk(P[-1], P[-2]) if len(P) > 1 else (P, u); done |= w
        if size(Q) > best[0]: best = (size(Q), Q, w)
    if best[0] < MIN: break
    K = best[1]; K = K[::-1] if any(way(a, b) < 0 for a, b in zip(K, K[1:])) else K   # one-way: the points go the way the cars go
    roads.append([N[k] for k in K]); free -= best[2]; laws.append([(*W.get((a, b), (1, 1, 0)), HWY[a] and HWY[b]) for a, b in zip(K, K[1:])])
def resample(P, step, where=None):
    D = [0.0]
    for a, b in zip(P, P[1:]): D.append(D[-1] + math.dist(a[:2], b[:2]))
    out = []; i = 0
    for k in range(int(D[-1] // step) + 1):
        d = k * step
        while i < len(D) - 2 and D[i + 1] <= d: i += 1
        f = (d - D[i]) / max(D[i + 1] - D[i], 1e-6); out.append(tuple(P[i][c] + (P[i + 1][c] - P[i][c]) * f for c in range(3))); where.append(i) if where is not None else None
    return out
LANE = 5.5
def lanes(to, fro, mid, hwy):   # metres to the right of the line: right lane, left lane, the same for the other direction, right edge, left edge
    if mid == 15: a = b = (1.8, 1.8); a = (0.0, 0.0) if not fro else a
    elif not fro: a = ((to - 1) / 2 * LANE, (to - 1) / 2 * LANE - (LANE if to > 1 else 0)); b = (0.0, 0.0)
    else: x = mid / 2 + LANE / 2; a = (x + (to - 1) * LANE, x + max(to - 2, 0) * LANE); b = (x + (fro - 1) * LANE, x + max(fro - 2, 0) * LANE)
    return a[0], a[1], -b[0], -b[1], a[0] + (3.4 if mid != 15 else 2.6), -(b[0] if fro else a[0]) - (3.4 if mid != 15 else 2.6)
lines, sides, flags = [], [], []; Q, B, slot = [], [], []
for K, law in zip(roads, laws):
    idx = []; F = resample(K, 1.0, idx); S = []; X = [lanes(*law[i]) for i in idx]; Y = []
    for k in range(len(F)):
        w = [(math.exp(-(j / 5.0) ** 2 / 2), F[min(max(k + j, 0), len(F) - 1)]) for j in range(-15, 16)]; n = sum(a for a, _ in w); S.append(tuple(sum(a * q[c] for a, q in w) / n for c in range(3)))
        w = [(math.exp(-(j / 9.0) ** 2 / 2), X[min(max(k + j, 0), len(F) - 1)]) for j in range(-24, 25, 2)]; n = sum(a for a, _ in w); Y.append(tuple(sum(a * q[c] for a, q in w) / n for c in range(6)))
    P, near = [], []; d = 0.0; last = S[0]; want = 0.0   # every 4 m of the smooth line, with the lanes of that place
    P = [tuple(round(c, 2) for c in p) for p in resample(S, 4.0)]; D = [0.0]
    for u, v in zip(S, S[1:]): D.append(D[-1] + math.dist(u[:2], v[:2]))
    j = 0; side, flag = [], []
    for i, p in enumerate(P):
        while j < len(D) - 1 and D[j] < 4 * i: j += 1
        to, fro, mid, hwy = law[idx[j]]; town = any(math.dist(p[:2], t[:2]) < t[2] for t in TOWNS)
        side.append([round(x, 1) for x in Y[j]]); flag.append((1 if to else 0) + (2 if fro else 0) + (4 if hwy else 0) + (8 if town and not hwy else 0) + (16 if mid == 15 else 0))
    lines.append(P); sides.append(side); flags.append(flag)
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; n = math.dist(a[:2], b[:2]) or 1; dx, dy = (b[0] - a[0]) / n, (b[1] - a[1]) / n; row = {}
        for x in side[i] if flag[i] & 8 else side[i][:2 if not flag[i] & 2 else 4]:
            if x not in row: row[x] = len(Q); Q.append((p[0] + dy * x, p[1] - dx * x)); B.append(p[2])
        slot.append(row)
print(len(Q), 'heights to look up', flush=True)
txt = []
import hashlib, pickle   # ten minutes of work: kept for the same points and the same meshes
cache = 'D:/SANDY/out/npc_heights.pkl'; key = hashlib.sha1(repr((Q, B, 1.6)).encode()).hexdigest() + str(max(os.path.getmtime(f'D:/SANDY/extract/hd{k}/tiles') for k in range(9)))
old = pickle.load(open(cache, 'rb')) if os.path.exists(cache) else (None, None)
H = old[1] if old[0] == key else ground.heights(Q, B, 1.6, 1.6)
if old[0] != key: pickle.dump((key, H), open(cache, 'wb'))
at = 0
for P, side, flag in zip(lines, sides, flags):
    rows_ = slot[at:at + len(P)]; at += len(P); h = [H[i] for r in rows_ for i in r.values()]; miss = sum(x is None for x in h)
    if miss > .9 * len(h): print('left out, no ground (a boat route):', P[0], P[-1]); continue
    G = []; d = sorted(H[i] - B[i] for r in rows_ for i in r.values() if H[i] is not None)
    for i, r in enumerate(rows_):   # a gap takes the height of its neighbours across the road, else the node's
        known = {x: H[k] for x, k in r.items() if H[k] is not None}; g = []
        for x in side[i]: g.append(known[min(known, key=lambda q: abs(q - x))] if known else P[i][2])
        G.append(g)
    print(f'{4 * len(P) - 4:5} m  {P[0][0]:.0f},{P[0][1]:.0f} -> {P[-1][0]:.0f},{P[-1][1]:.0f}  highway {4 * sum(f & 4 > 0 for f in flag)} m, one way {4 * sum(f & 3 != 3 for f in flag)} m, no ground {miss}/{len(h)}, against the nodes {d[len(d) // 20]:.2f}..{d[-(len(d) // 20) - 1]:.2f}')
    def pack(rows):  # decimetres (x, y, sideways) or centimetres (heights) as differences from the row before: the script may have 256 KB
        out, last = [], [0] * len(rows[0])
        for r in rows: out.append(','.join(str(a - b) if a != b else '' for a, b in zip(r, last))); last = r
        return ';'.join(out)
    txt.append('    { "' + '",\n      "'.join((pack([(round(p[0] * 10), round(p[1] * 10), round(p[2] * 100)) for p in P]), pack([[round(x * 100) for x in g] for g in G]), pack([[round(x * 10) for x in q] + [f] for q, f in zip(side, flag)]))) + '" },')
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
print(len(txt), 'roads', sum(4 * len(P) for P in lines), 'm')
