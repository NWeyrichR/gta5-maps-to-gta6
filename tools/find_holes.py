"""find_holes.py x y [step]: vertical rays over a tile; where the visible ground (any material) has no up-facing solid triangle near it."""
import sys, collections
sys.path.insert(0, 'D:/VC2VI/tools')
import numpy as np, struct, zlib
import ny_build as nb
tx, ty = int(sys.argv[1]), int(sys.argv[2]); step = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
G = np.arange(-99.5, 100, step); N = len(G)
def raster(tris, names=None):
    top = np.full((N, N), -1e9); who = np.full((N, N), -1, int)
    for i, (a, b, c) in enumerate(tris):
        d = (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if d <= 1e-9: continue  # only walkable (up-facing) sides
        x0, x1 = min(a[0],b[0],c[0]), max(a[0],b[0],c[0]); y0, y1 = min(a[1],b[1],c[1]), max(a[1],b[1],c[1])
        i0, i1 = np.searchsorted(G, x0), np.searchsorted(G, x1, 'right'); j0, j1 = np.searchsorted(G, y0), np.searchsorted(G, y1, 'right')
        if i0 >= i1 or j0 >= j1: continue
        X, Y = np.meshgrid(G[i0:i1], G[j0:j1], indexing='ij')
        u = ((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d; v = ((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d
        ok = (u >= -1e-6) & (v >= -1e-6) & (u+v <= 1+1e-6); z = a[2]+u*(b[2]-a[2])+v*(c[2]-a[2])
        T = top[i0:i1, j0:j1]; W = who[i0:i1, j0:j1]; m = ok & (z > T); T[m] = z[m]; W[m] = i
    return top, who
s = zlib.decompress(open(f'D:/VC2VI/out/ny/bounds/vc2vi_ny_{tx}_m{-ty}.zbn','rb').read()[16:], -15)
Q = lambda o: struct.unpack_from('<Q', s, o)[0] & 0xFFFFFFF; sol = []
for i in range(struct.unpack_from('<H', s, 152)[0]):
    c = Q(Q(112)+8*i); nv, nf = struct.unpack_from('<II', s, c+208); st = np.array(struct.unpack_from('<3f', s, c+144)); ce = np.array(struct.unpack_from('<3f', s, c+160))
    V = np.frombuffer(s, '<i2', nv*3, Q(c+176)).reshape(-1, 3)*st+ce; F = np.frombuffer(s, '<u2', nf*8, Q(c+136)).reshape(-1, 8)[:, 2:5]; sol += [tuple(V[k] for k in f) for f in F]
mats, _ = nb.read_tile(f'D:/VC2VI/extract/ny2/all/tiles/{tx}_{ty}.txt', tx*200, ty*200, 200, 101.0)
vis, nm = [], []
for (dif, _, cut), (vs, ts) in mats.items():
    for t in ts: vis.append([vs[k][:3] for k in t]); nm.append((dif, bool(cut)))
A, W = raster(vis); B, _ = raster(sol); none = (A > -1e8) & (B < -1e8); low = (A > -1e8) & (B > -1e8) & (A-B > 1.0)
empty = A < -1e8
print(f'{tx},{ty}: visible {int((A>-1e8).sum())} cells, no solid at all {int(none.sum())}, solid >1 m lower {int(low.sum())}, nothing visible {int(empty.sum())}')
print('  uncovered materials', collections.Counter(nm[k] for k in W[none]).most_common(4)); print('  higher only visible', collections.Counter(nm[k] for k in W[low]).most_common(4))
if tx == 26 and ty == -26:
    for x, y in ((-19, -6.5), (-20, -6.6), (-20.3, -6.7), (-21, -7), (-22, -7)):
        i, j = np.abs(G-x).argmin(), np.abs(G-y).argmin(); print('  at', G[i], G[j], 'visible %.2f solid %.2f' % (A[i, j], B[i, j]), nm[W[i, j]] if W[i, j] >= 0 else None)
