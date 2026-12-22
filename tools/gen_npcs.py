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
P.reverse(); s = open('D:/VC2VI/tools/luau/vc2vi_npcs.luau').read()
open('D:/VC2VI/out/phase1/vc2vi_npcs.luau', 'w', newline='\n').write(s.replace('--ROAD--', '\n'.join('    { %.1f, %.1f, %.1f },' % p for p in P)))
print(len(P), 'points', round(D[b][0]), 'm', P[0], P[-1])
