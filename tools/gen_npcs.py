"""gen_npcs.py: out/nodes.txt (cwx nodes: GTA V road nodes) -> main road west to east -> out/phase1/vc2vi_npcs.luau"""
import collections, heapq, math
N = {}; L = collections.defaultdict(set)
for l in open('D:/VC2VI/out/nodes.txt'):
    q = l.split()
    if q[0] == 'n': N[q[1], q[2]] = (float(q[3]) - 800, float(q[4]) + 9350, float(q[5]) - 28)
    else: L[q[1], q[2]].add((q[3], q[4]))
up = [k for k in N if N[k][2] > 40]  # the rest of the box is Los Santos' sea floor and train nodes
near = lambda x, y: min(up, key=lambda k: math.dist(N[k][:2], (x, y)))
a, b = near(2041, 4544), near(4923, 4210); D = {a: (0, None)}; h = [(0, a)]
while h:
    d, k = heapq.heappop(h)
    if d > D[k][0]: continue
    for m in L[k]:
        if m in N:
            e = d + math.dist(N[k], N[m])
            if m not in D or e < D[m][0]: D[m] = (e, k); heapq.heappush(h, (e, m))
P = []; k = b
while k: P.append(N[k]); k = D[k][1]
P.reverse(); s = open('D:/VC2VI/tools/luau/vc2vi_npcs.luau', encoding='utf-8').read()
# height of the drawn ground along both edges (4.6 m) and both lanes (2.5 m), every 4 m
import sys; sys.path.insert(0, 'D:/VC2VI/tools'); import ground
# a point every 4 m, rounded off: the nodes make corners of up to 16 degrees
def resample(P, step):
    A = [0.0]
    for a, b in zip(P, P[1:]): A.append(A[-1] + math.dist(a[:2], b[:2]))
    n = int(A[-1] // step); out = []; i = 0
    for k in range(n + 1):
        d = k * step
        while i < len(A) - 2 and A[i + 1] <= d: i += 1
        f = (d - A[i]) / (A[i + 1] - A[i]); out.append(tuple(P[i][c] + (P[i + 1][c] - P[i][c]) * f for c in range(3)))
    return out
F = resample(P, 1.0); S = []
for k in range(len(F)):
    w = [(math.exp(-(j / 5.0) ** 2 / 2), F[min(max(k + j, 0), len(F) - 1)]) for j in range(-15, 16)]; W = sum(a for a, _ in w)
    S.append(tuple(sum(a * q[c] for a, q in w) / W for c in range(3)))
print('rounding moves the line by at most %.2f m' % max(math.dist(a[:2], b[:2]) for a, b in zip(F[15:-15], S[15:-15])))
P = [tuple(round(c, 2) for c in p) for p in resample(S, 4.0)]; Q, B, d, i = [], [], 0.0, 0
A = [0.0]
for a, b in zip(P, P[1:]): A.append(A[-1] + math.dist(a[:2], b[:2]))
while d < A[-1]:
    while A[i + 1] <= d: i += 1
    a, b = P[i], P[i + 1]; n = A[i + 1] - A[i]; t = (d - A[i]) / n; dx, dy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
    for side in (-4.6, -2.5, 2.5, 4.6): Q.append((a[0] + (b[0] - a[0]) * t + dy * side, a[1] + (b[1] - a[1]) * t - dx * side)); B.append(a[2] + (b[2] - a[2]) * t)
    d += 4
H = ground.heights(Q, B, 1.2, 1.2); miss = sum(h is None for h in H)
H = [h if h is not None else b for h, b in zip(H, B)]
off = sorted(h - b for h, b in zip(H, B)); print('ground points', len(H), 'missing', miss, 'against the nodes: %.2f .. %.2f, middle %.2f' % (off[len(off) // 50], off[-len(off) // 50], off[len(off) // 2]))
open('D:/VC2VI/out/phase1/vc2vi_npcs.luau', 'w', encoding='utf-8', newline='\n').write(s.replace('--ROAD--', '\n'.join('    { %.2f, %.2f, %.2f },' % p for p in P)).replace('--GROUND--', '\n'.join('    { %.2f, %.2f, %.2f, %.2f },' % tuple(H[k:k + 4]) for k in range(0, len(H), 4))))
print(len(P), 'points', round(A[-1]), 'm', P[0], P[-1])
