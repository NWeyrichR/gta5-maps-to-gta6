"""gen_challenges.py: routes of the challenge script from GTA V's road nodes (shortest way on roads and trails) -> out/phase1/lib/vc2vi_routes.luau"""
import collections, heapq, math, sys
sys.path.insert(0, 'D:/SANDY/tools'); import area
CORE = area.tiles(); N, L = {}, collections.defaultdict(set)
for l in open('D:/SANDY/out/nodes_all.txt'):
    q = l.split()
    if q[0] == 'n':
        p = area.place(*map(float, q[3:6]))
        if int(q[7]) >> 3 & 31 in (0, 15, 16, 17, 20) and p[2] > .6 and area.tile(*p[:2]) in CORE: N[q[1], q[2]] = p
    else: L[q[1], q[2]].add((q[3], q[4])); L[q[3], q[4]].add((q[1], q[2]))
near = lambda x, y, z=None: min(N, key=lambda k: math.dist(N[k][:2], (x, y)) + (abs(N[k][2] - z) if z else 0))
def comp(s):
    seen, todo = {s}, [s]
    while todo:
        for m in L[todo.pop()]:
            if m in N and m not in seen: seen.add(m); todo.append(m)
    return seen
def path(a, b):
    D, P, H = {a: 0}, {}, [(0, a)]
    while H:
        d, k = heapq.heappop(H)
        if k == b: break
        if d > D[k]: continue
        for m in L[k]:
            if m in N and d + math.dist(N[k], N[m]) < D.get(m, 1e9): D[m] = d + math.dist(N[k], N[m]); P[m] = k; heapq.heappush(H, (D[m], m))
    if b not in D: return None
    R = [b]
    while R[-1] != a: R.append(P[R[-1]])
    return [N[k] for k in R[::-1]]
def points(P, step):
    out, d = [P[0]], 0
    for a, b in zip(P, P[1:]):
        d += math.dist(a, b)
        if d >= step: out.append(b); d = 0
    if math.dist(out[-1], P[-1]) < step * .4 and len(out) > 2: out.pop()
    return out + [P[-1]]
# trails that stop just short of a road are joined to it (nearest pair of two networks, up to 60 m)
def networks():
    left, out = set(N), []
    while left: c = comp(next(iter(left))); out.append(c); left -= c
    return sorted((c for c in out if len(c) > 15), key=len, reverse=True)
C = networks(); cell = collections.defaultdict(list); joined = 0
for i, c in enumerate(C):
    for k in c: cell[int(N[k][0] // 60), int(N[k][1] // 60)].append((i, k))
best = {}
for i, c in enumerate(C):
    for k in c:
        x, y = int(N[k][0] // 60), int(N[k][1] // 60)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for j, m in cell.get((x + a, y + b), ()):
                    d = math.dist(N[k], N[m])
                    if j > i and d < 60 and d < best.get((i, j), (99,))[0]: best[i, j] = (d, k, m)
for d, k, m in best.values(): L[k].add(m); L[m].add(k); joined += 1
print([(len(c), round(max(N[k][2] for k in c))) for c in C[:9]], 'joined', joined)
main = max((comp(k) for k in (near(2250, 6500), near(4250, 3860), near(4100, 4980))), key=len); print(len(N), 'nodes, connected', len(main))
top = max(main, key=lambda k: N[k][2]); print('highest road node', N[top])
pick = lambda x, y: min(main, key=lambda k: math.dist(N[k][:2], (x, y)))
R = {'downhill': (path(top, pick(2250, 6500)), 170), 'express': (path(pick(4310, 3860), pick(2250, 6500)), 330), 'grapeseed': (path(pick(2288, 6590), pick(4100, 4980)), 330)}
f = open('D:/SANDY/out/phase1/lib/vc2vi_routes.luau', 'w', newline='\n'); f.write('-- written by tools/gen_challenges.py\nreturn {\n')
for k, (P, step) in R.items():
    Q = points(P, step); print(k, round(sum(math.dist(a, b) for a, b in zip(P, P[1:]))), 'm', len(Q), 'points', [tuple(round(c) for c in q) for q in Q[:3] + Q[-2:]])
    f.write(f'    {k} = {{ length = {sum(math.dist(a, b) for a, b in zip(P, P[1:])):.0f}, ' + ', '.join('{ %.1f, %.1f, %.1f }' % q for q in Q) + ' },\n')
# doors for the courier: road points spread over the map
pool = [N[k] for k in main if N[k][2] < 130]; S = [N[pick(2250, 6500)]]
while len(S) < 44: S.append(max(pool, key=lambda p: min(math.dist(p[:2], s[:2]) for s in S)))
f.write('    stops = { ' + ', '.join('{ %.1f, %.1f, %.1f }' % q for q in S) + ' },\n}\n'); f.close()
