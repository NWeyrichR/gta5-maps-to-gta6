"""Far scenery text meshes: out/far/<name>.txt + list. L tiles (200 m): GTA V's LOD models of a playable tile, shown while the
full one is not loaded. O blocks (800 m): everything round them (LOD models + the plg_02 hills, woods and mountains)."""
import os, math
R = 'D:/GTAV/'; drop = {l.strip() for l in open(R + 'out/ny/drop.txt')}
core = {(int(a), int(b)) for a, b in (l.split() for l in open(R + 'out/ny/tiles_core.txt')) if f'vc2vi_ss_{a}_m{b[1:]}' not in drop}
os.makedirs(R + 'out/far', exist_ok=True); files = {}; WEST = -10 ** 6   # the whole map has no neighbour in the west (Leonida is off)
SP = {}   # what sticks out of a playable tile: (file key, block) -> (vertex lines, face lines)
def spill(ent, blk, vs, ids, own):
    """A big triangle of a playable tile reaches over its edge; with the full tile on, that part would be a hole. Its pieces also go to the neighbours."""
    P = [[float(v[k]) for k in (1, 2, 3, 4, 5, 6, 7, 8)] for v in (vs[i] for i in ids)]; X = [p[0] for p in P]; Y = [p[1] for p in P]
    if max(X) < own[0] * 200 + 203 and min(X) > own[0] * 200 - 3 and max(Y) < own[1] * 200 + 203 and min(Y) > own[1] * 200 - 3: return
    if abs((X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])) < 100: return   # less than 50 m2 seen from above
    for i in range(math.floor(min(X) / 200), math.floor(max(X) / 200) + 1):
        for j in range(math.floor(min(Y) / 200), math.floor(max(Y) / 200) + 1):
            if (i + 1) * 200 <= WEST: continue
            Q = P
            for ax, lim, sg in ((0, i * 200, 1), (0, i * 200 + 200, -1), (1, j * 200, 1), (1, j * 200 + 200, -1)):
                R2 = []
                for k in range(len(Q)):
                    A, B = Q[k - 1], Q[k]; da, db = (A[ax] - lim) * sg, (B[ax] - lim) * sg
                    if (da < 0) != (db < 0): t = da / (da - db); R2.append([A[q] + (B[q] - A[q]) * t for q in range(8)])
                    if db >= 0: R2.append(B)
                Q = R2
                if not Q: break
            if len(Q) < 3: continue
            area = sum(Q[k - 1][0] * Q[k][1] - Q[k][0] * Q[k - 1][1] for k in range(len(Q))) / 2
            if abs(area) < 4: continue
            under = (i, j) == own   # also under its own tile, 0.5 m lower and for good: the full tile leaves slivers open at the edge
            if under: Q = [q[:2] + [q[2] - .5] + q[3:] for q in Q]
            key = ('l', i, j) if (i, j) in core and not under else ('o', i // 4, j // 4); vl, fl = SP.setdefault((key, id(blk)), (ent, blk, [], []))[2:]; n = len(vl)
            for q in Q:
                near = vs[min(ids, key=lambda t: (float(vs[t][1]) - q[0]) ** 2 + (float(vs[t][2]) - q[1]) ** 2)]
                vl.append('v %.4f %.4f %.4f %.3f %.3f %.3f %.5f %.5f ' % tuple(q) + ' '.join(near[9:11]) + (' ' + ' '.join(near[11:]) if len(near) > 11 else '') + '\n')
            fl += [f'f {n} {n + k} {n + k + 1}\n' for k in range(1, len(Q) - 1)]
X0, X1 = min(c[0] for c in core) * 200, max(c[0] for c in core) * 200 + 200; Y0, Y1 = min(c[1] for c in core) * 200, max(c[1] for c in core) * 200 + 200
NEAR = 300   # up to here the surroundings are GTA V's LOD models, further out its SLOD1 models (a tenth of the triangles)
def emit(ent, blk, coarse):
    vs = [b.split() for b in blk if b[0] == 'v']; seen = set()
    for b in blk:
        if b[0] != 'f': continue
        t = [vs[int(k)] for k in b.split()[1:4]]; x = sum(float(v[1]) for v in t) / 3; y = sum(float(v[2]) for v in t) / 3
        c = (math.floor(x / 200), math.floor(y / 200))
        if c in core:
            k = ('c', c[0] // 4, c[1] // 4) if coarse else ('l',) + c   # c: a whole 800 m block of the playable area, seen from more than 2.5 km
        elif (max(X0 - x, x - X1, Y0 - y, y - Y1) > NEAR) != coarse: continue
        elif x >= WEST: k = ('o', math.floor(x / 800), math.floor(y / 800))
        else: continue
        if k not in seen:
            seen.add(k)
            if k not in files: files[k] = [[], None]
        f = files[k]
        if f[1] is not blk: f[0].append((ent, blk, [])); f[1] = blk
        f[0][-1][2].append(b)
        if c in core and not coarse: spill(ent, blk, vs, [int(k) for k in b.split()[1:4]], c)
import sys; AREAS = sys.argv[1:] or ['beach']
for src in [a + k for k in ('_lod', '_slod') for a in AREAS]:   # first every LOD, then every SLOD1
    ent, blk, ok = '', [], True
    for l in open(R + f'extract/{src}/mesh.txt'):
        if l[0] in 'eg':
            if blk and ok: emit(ent, blk, src.endswith('_slod'))
            blk = []
            if l[0] == 'e': ent = l; ok = True
            else: blk = [l]
        else: blk.append(l)
    if blk and ok: emit(ent, blk, src.endswith('_slod'))
for (key, _), (ent, blk, vl, fl) in SP.items():
    files.setdefault(key, [[], None])[0].append((ent, [x for x in blk if x[0] in 'gl'] + vl, fl))
print('pieces over the edge', sum(len(v[3]) for v in SP.values()))
with open(R + 'out/far/list.txt', 'w', newline='\n') as L:
    for (k, a, b), (parts, _) in sorted(files.items()):
        n = f'vc2vi_sar{k}_{a}_m{-b}'; tris = 0
        with open(R + f'out/far/{n}.txt', 'w') as f:
            for ent, blk, fs in parts: f.write(ent); f.writelines(x for x in blk if x[0] != 'f'); f.writelines(fs); tris += len(fs)
        L.write(f'{n} {a} {b} {200 if k == "l" else 800} {tris}\n')
print({k: sum(1 for f in files if f[0] == k) for k in 'loc'})
