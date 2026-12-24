"""gen_npcs.py: out/nodes.txt (cwx nodes: GTA V road nodes) -> several long roads -> out/phase1/vc2vi_npcs.luau
At every junction a road goes on along the straightest link; what is left over becomes further roads."""
import collections, math, os, sys
sys.path.insert(0, 'D:/GTAV/tools'); import ground, area
CORE = area.tiles(); MIN = 250   # playable tiles; shortest road kept, metres
inside = lambda p: all(area.tile(p[0] + a, p[1] + b) in CORE for a in (-10, 10) for b in (-10, 10))
HWY, SPEC = {}, {}; TOWNS = ((1300, -1250, 2600),)   # people walk here only, and never on a highway
N = {}; L = collections.defaultdict(set); W = {}
for l in open('D:/GTAV/out/nodes_all.txt'):
    q = l.split()
    if q[0] == 'n':
        raw = float(q[5]); p = area.place(float(q[3]), float(q[4]), raw); f = list(map(int, q[6:11]))
        special = f[1] >> 3 & 31   # kind of node: 0 = road; parking places, crossings and the like are not roads
        if inside(p) and p[2] > .6 and special in (0, 15, 16, 17, 20): N[q[1], q[2]] = p; HWY[q[1], q[2]] = bool(f[2] & 64); SPEC[q[1], q[2]] = bool(f[2] & 128 or f[0] & 8) and not f[2] & 64   # alley, car park, track: the game's drivers do not set off there
    else: L[q[1], q[2]].add((q[3], q[4])); W[(q[1], q[2]), (q[3], q[4])] = (int(q[7]) >> 5 & 7, int(q[7]) >> 2 & 7, int(q[6]) >> 4)   # lanes that way, lanes back, middle strip in metres (15: one track for both)
A = {k: {m for m in L[k] if m in N and m != k} for k in N}
for k in list(A):
    for m in A[k]: A[m].add(k)
for (a, b), (to, fro, mid) in list(W.items()): W.setdefault((b, a), (fro, to, mid))
way = lambda a, b: (lambda w: 0 if w[0] and w[1] else 1 if w[0] else -1)(W.get((a, b), (1, 1, 0)))   # 1: only from a to b
free = {frozenset((k, m)) for k in A for m in A[k]}; roads = []; laws = []; cross = []   # cross: junctions on the way, where a car may turn off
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
order = sorted(free, key=lambda e: (-math.dist(*(N[k][:2] for k in sorted(e))), sorted(e)))   # ties always in the same order, or the heights are looked up again (minutes)
memo = {}; by_node = collections.defaultdict(set)   # a walk only changes when a link at one of its nodes is taken
def longest(e):
    if e not in memo:
        a, b = sorted(e); P, u = walk(a, b); Q, w = walk(P[-1], P[-2]) if len(P) > 1 else (P, u); memo[e] = (size(Q), Q, w)
        for k in {*P, *Q}: by_node[k].add(e)
    return memo[e]
while free and len(roads) < 160:
    best = (0, None, None); done = set()
    for e in order:
        if e in done or e not in free: continue
        r = longest(e); done |= r[2]
        if r[0] > best[0]: best = r
    for k in {k for e in best[2] or () for k in e}:
        for e in by_node.pop(k, ()): memo.pop(e, None)
    if best[0] < MIN: break
    K = best[1]; K = K[::-1] if any(way(a, b) < 0 for a, b in zip(K, K[1:])) else K   # one-way: the points go the way the cars go
    roads.append([N[k] for k in K]); cross.append([N[k] for k in K[1:-1] if len(A[k]) > 2 and not HWY[k]]); free -= best[2]; laws.append([(*W.get((a, b), (1, 1, 0)), HWY[a] and HWY[b], SPEC[a] or SPEC[b]) for a, b in zip(K, K[1:])])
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
# where people walk: GTA V's own navigation mesh (cwx paths -> out/paths.txt). Pavement first; where there is none (Sandy Shores) the ground beside the road, never the road itself
CELL = 4.0; GRID = collections.defaultdict(list)
for l in open('D:/GTAV/out/paths_town.txt'):
    q = l.split(); f, g = int(q[1]), int(q[2]); v = [area.place(*(float(c) for c in q[i:i + 3])) for i in range(3, len(q), 3)]
    kind = 0 if g & 1024 else -1 if f & (64 | 128 | 8) or g & (64 | 4096) else 2 if f & 4 else 1   # road, no go, pavement, open ground
    xs, ys = [c[0] for c in v], [c[1] for c in v]; e = (kind, v, sum(c[2] for c in v) / len(v))
    for i in range(int(min(xs) // CELL), int(max(xs) // CELL) + 1):
        for j in range(int(min(ys) // CELL), int(max(ys) // CELL) + 1): GRID[i, j].append(e)
def what(x, y, z):   # kind of ground at a place; None = no mesh there (wall, fence, car park furniture)
    best = None
    for kind, v, h in GRID.get((int(x // CELL), int(y // CELL)), ()):
        if abs(h - z) > 3.5: continue
        inside_ = False
        for a, b in zip(v, v[1:] + v[:1]):
            if (a[1] > y) != (b[1] > y) and x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]: inside_ = not inside_
        if inside_ and (best is None or kind == 0): best = kind
    return best
def footway(p, n, x0, sign):   # metres to the right of the line for a person on this side, or None. n = unit vector to the right
    ks = [(x0 + sign * k * .5) for k in range(0, 27)]; w = [what(p[0] + n[0] * x, p[1] + n[1] * x, p[2]) for x in ks]
    for want, gap in ((2, 1), (1, 3)):   # pavement half a metre in; open ground 1.5 m from the road
        for i in range(gap, len(ks) - 1):
            if w[i] == want and w[i + 1] in (1, 2) and 0 not in w[i - gap:i + 2] and None not in w[i - 1:i + 2]: return ks[i]
    return None
def lanes(to, fro, mid, hwy):   # metres to the right of the line: right lane, left lane, the same for the other direction, right edge, left edge
    if mid == 15: a = b = (1.8, 1.8); a = (0.0, 0.0) if not fro else a
    elif not fro: a = ((to - 1) / 2 * LANE, (to - 1) / 2 * LANE - (LANE if to > 1 else 0)); b = (0.0, 0.0)
    else: x = mid / 2 + LANE / 2; a = (x + (to - 1) * LANE, x + max(to - 2, 0) * LANE); b = (x + (fro - 1) * LANE, x + max(fro - 2, 0) * LANE)
    return a[0], a[1], -b[0], -b[1], a[0] + (3.4 if mid != 15 else 2.6), -(b[0] if fro else a[0]) - (3.4 if mid != 15 else 2.6)
lines, sides, flags = [], [], []; Q, B, slot = [], [], []
for K, law, C in zip(roads, laws, cross):
    idx = []; F = resample(K, 1.0, idx); S = []; X = [lanes(*law[i][:4]) for i in idx]; Y = []
    for k in range(len(F)):
        w = [(math.exp(-(j / 5.0) ** 2 / 2), F[min(max(k + j, 0), len(F) - 1)]) for j in range(-15, 16)]; n = sum(a for a, _ in w); S.append(tuple(sum(a * q[c] for a, q in w) / n for c in range(3)))
        w = [(math.exp(-(j / 9.0) ** 2 / 2), X[min(max(k + j, 0), len(F) - 1)]) for j in range(-24, 25, 2)]; n = sum(a for a, _ in w); Y.append(tuple(sum(a * q[c] for a, q in w) / n for c in range(6)))
    P, near = [], []; d = 0.0; last = S[0]; want = 0.0   # every 4 m of the smooth line, with the lanes of that place
    P = [tuple(round(c, 2) for c in p) for p in resample(S, 4.0)]; D = [0.0]
    for u, v in zip(S, S[1:]): D.append(D[-1] + math.dist(u[:2], v[:2]))
    j = 0; side, flag = [], []
    for i, p in enumerate(P):
        while j < len(D) - 1 and D[j] < 4 * i: j += 1
        to, fro, mid, hwy, off = law[idx[j]]; town = any(math.dist(p[:2], t[:2]) < t[2] for t in TOWNS)
        side.append([round(x, 1) for x in Y[j]]); flag.append((1 if to and not off else 0) + (2 if fro and not off else 0) + (4 if hwy else 0) + (8 if town and not hwy else 0) + (16 if mid == 15 else 0) + (32 if not hwy and any(math.dist(p[:2], c[:2]) < 7 for c in C) else 0))
    way_ = []   # the two footways of this road, smooth, and only where they go on for a while
    for col, sign in ((4, 1), (5, -1)):
        f = []
        for i, p in enumerate(P):
            if not flag[i] & 8: f.append(None); continue
            a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; n = math.dist(a[:2], b[:2]) or 1; f.append(footway(p, ((b[1] - a[1]) / n, -(b[0] - a[0]) / n), side[i][col] - sign * 1.5, sign))
        ok = [x is not None for x in f]
        for i in range(1, len(f)):   # a jump of more than 3 m sideways in 4 m: another path begins
            if ok[i] and f[i - 1] is not None and abs(f[i] - f[i - 1]) > 3: ok[i] = False
        i = 0
        while i < len(ok):
            j = i
            while j < len(ok) and ok[j]: j += 1
            if j - i < 8:
                for k in range(i, j): ok[k] = False
            i = max(j, i + 1)
        for i in range(len(P)):
            if ok[i]: side[i][col] = f[i]
            elif flag[i] & 8: flag[i] |= 64 if col == 4 else 128
        way_.append(sum(ok) * 4)
    print('footways', way_, end=' ')
    lines.append(P); sides.append(side); flags.append(flag)
    for i, p in enumerate(P):
        a, b = P[max(i - 1, 0)], P[min(i + 1, len(P) - 1)]; n = math.dist(a[:2], b[:2]) or 1; dx, dy = (b[0] - a[0]) / n, (b[1] - a[1]) / n; row = {}
        for x in side[i] if flag[i] & 8 else side[i][:2 if not flag[i] & 2 else 4]:
            if x not in row: row[x] = len(Q); Q.append((p[0] + dy * x, p[1] - dx * x)); B.append(p[2])
        slot.append(row)
print(len(Q), 'heights to look up', flush=True)
txt = []
import hashlib, pickle   # ten minutes of work: kept for the same points and the same meshes
cache = 'D:/GTAV/out/npc_heights.pkl'; key = hashlib.sha1(repr((Q, B, 1.6)).encode()).hexdigest() + 'collision'
old = pickle.load(open(cache, 'rb')) if os.path.exists(cache) else (None, None)
if os.environ.get('ONLYKEY'): print(key, len(lines)); raise SystemExit   # test: the same twice?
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
    txt.append('    { "' + '",\n      "'.join((pack([(round(p[0] * 10), round(p[1] * 10), round(p[2] * 100)) for p in P]), pack([[round(x * 100) for x in g] for g in G]), pack([[round(x * 10) for x in q] + [f] for q, f in zip(side, flag)]), ','.join(str(round(v)) for v in (min(p[0] for p in P), min(p[1] for p in P), max(p[0] for p in P), max(p[1] for p in P))))) + '" },')
# VISE takes at most 256 KB per script: the roads go into modules of their own (scripts/lib)
parts = [[]]
for t in txt:
    if sum(map(len, parts[-1])) + len(t) > 200000: parts.append([])
    parts[-1].append(t)
lib = 'D:/GTAV/out/phase_beach/lib'; os.makedirs(lib, exist_ok=True)
for f in os.listdir(lib):
    if f.startswith('vc2vi_roads_'): os.remove(f'{lib}/{f}')
for k, part in enumerate(parts, 1): open(f'{lib}/vc2vi_roads_{k}.luau', 'w', encoding='utf-8', newline='\n').write('-- roads of the traffic script, written by tools/gen_npcs.py\nreturn {\n' + '\n'.join(part) + '\n}\n')
s = open('D:/SANDY/tools/luau/vc2vi_npcs.luau', encoding='utf-8').read(); assert '--ROADS--' in s
cars = 'primo emperor minivan sultan buffalo stanier futo intruder bison baller2 manana banshee penumbra bobcatxl speedo dominator granger mesa'.split()   # all known to the game (IS_MODEL_A_VEHICLE)
people = ['a_f_y_aa_skatewear_casual_mixed_mid_00', 'a_m_x_aa_genpop_casual_mixed_mid_00', 'a_f_x_aa_yoga_sport_mixed_mid_00', 'a_m_m_aa_touristhigh_mixed_mixed_high_00', 'a_f_x_ca_tourist_mixed_mixed_mid_00', 'a_m_o_aa_tourist_mixed_mixed_high_00',
          'a_f_y_aa_genpop_casual_mixed_mid_00', 'a_m_x_aa_beachpop_swim_mixed_mid_00', 'a_m_x_aa_hiphop_casual_mixed_mid_00', 'a_f_y_aa_streetwear_casual_mixed_mid_00']
import re
for k, v in (('CAR_MODELS', cars), ('PED_MODELS', people)): s, n = re.subn(r'(local %s = )\{[^}]*\}' % k, lambda m: m[1] + '{ ' + ', '.join(f'"{x}"' for x in v) + ' }', s); assert n == 1, k
for a, b in (('local DEPOT = { 3500.0, 4400.0, 420.0 }', 'local DEPOT = { 1300.0, -1200.0, 420.0 }'), ('{ 1600.0, 4000.0, 4750.0, 6500.0, 55.0 }', '{ 0.0, 0.0, 0.0, 0.0, 9999.0 }'),
             ('px > 1350 and px < 5200 and py > 3250 and py < 7700', 'px > -500 and px < 3100 and py > -2700 and py < 1000')):   # places of the north in the script
    assert s.count(a) == 1, a; s = s.replace(a, b)
open('D:/GTAV/out/phase_beach/vc2vi_npcs.luau', 'w', encoding='utf-8', newline='\n').write(s.replace('--ROADS--', '\n'.join(f'for _, q in ipairs(require("vc2vi_roads_{k}")) do table.insert(ROADS, q) end' for k in range(1, len(parts) + 1))))
print(len(txt), 'roads', sum(4 * len(P) for P in lines), 'm')
