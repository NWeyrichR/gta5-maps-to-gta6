"""Far scenery text meshes: out/far/<name>.txt + list. L tiles (200 m): GTA V's LOD models of a playable tile, shown while the
full one is not loaded. O blocks (800 m): everything round them (LOD models + the plg_02 hills, woods and mountains)."""
import os, math
R = 'D:/VC2VI/'; drop = {l.strip() for l in open(R + 'out/ny/drop.txt')}
core = {(int(a), int(b)) for a, b in (l.split() for l in open(R + 'out/ny/tiles.txt')) if f'vc2vi_ny_{a}_m{b[1:]}' not in drop}
os.makedirs(R + 'out/far', exist_ok=True); files = {}; WEST = 11 * 200  # further west would hang over Leonida
def emit(ent, blk):
    vs = [b.split() for b in blk if b[0] == 'v']; seen = set()
    for b in blk:
        if b[0] != 'f': continue
        t = [vs[int(k)] for k in b.split()[1:4]]; x = sum(float(v[1]) for v in t) / 3; y = sum(float(v[2]) for v in t) / 3
        c = (math.floor(x / 200), math.floor(y / 200))
        if c in core: k = ('l',) + c
        elif x >= WEST: k = ('o', math.floor(x / 800), math.floor(y / 800))
        else: continue
        if k not in seen:
            seen.add(k)
            if k not in files: files[k] = [[], None]
        f = files[k]
        if f[1] is not blk: f[0].append((ent, blk, [])); f[1] = blk
        f[0][-1][2].append(b)
for src, want in (('lod', None), ('hd', 'plg_02')):
    ent, blk, ok = '', [], False
    for l in open(R + f'extract/ny2/{src}/mesh.txt'):
        if l[0] in 'eg':
            if blk and ok: emit(ent, blk)
            blk = []
            if l[0] == 'e': ent = l; n = l.split()[1]; ok = n.startswith('plg_02') if want else not n.startswith('plg_02')
            else: blk = [l]
        else: blk.append(l)
    if blk and ok: emit(ent, blk)
with open(R + 'out/far/list.txt', 'w', newline='\n') as L:
    for (k, a, b), (parts, _) in sorted(files.items()):
        n = f'vc2vi_far{k}_{a}_m{-b}'; tris = 0
        with open(R + f'out/far/{n}.txt', 'w') as f:
            for ent, blk, fs in parts: f.write(ent); f.writelines(x for x in blk if x[0] != 'f'); f.writelines(fs); tris += len(fs)
        L.write(f'{n} {a} {b} {200 if k == "l" else 800} {tris}\n')
print({k: sum(1 for f in files if f[0] == k) for k in 'lo'})
