"""ground_points.py <step x> <step y>: test points over the whole map with the height the collision files give there -> out/ground_points.txt (x y z)"""
import array, glob, re, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
D = 'D:/SANDY/out/ny/bounds/'; near = {}
def highest(job):   # (file, x, y inside the tile) -> top surface there
    f, pts = job; s = zlib.decompress(open(f, 'rb').read()[16:], -15); P = lambda o: struct.unpack_from('<Q', s, o)[0] & 0xFFFFFFF; I = lambda o: struct.unpack_from('<I', s, o)[0]; best = [None] * len(pts)
    for c in range(struct.unpack_from('<H', s, 152)[0]):
        h = P(P(112) + 8 * c); nv, nf = I(h + 208), I(h + 212); st = struct.unpack_from('<3f', s, h + 144); ce = struct.unpack_from('<3f', s, h + 160)
        v = array.array('h', s[P(h + 176):P(h + 176) + 6 * nv]); q = array.array('H', s[P(h + 136):P(h + 136) + 16 * nf]); X = [a * st[0] + ce[0] for a in v[0::3]]; Y = [a * st[1] + ce[1] for a in v[1::3]]
        for a, b, d in zip(q[2::8], q[3::8], q[4::8]):
            for k, (px, py) in enumerate(pts):
                ax, bx, dx = X[a] - px, X[b] - px, X[d] - px
                if (ax > 0 and bx > 0 and dx > 0) or (ax < 0 and bx < 0 and dx < 0): continue
                ay, by, dy = Y[a] - py, Y[b] - py, Y[d] - py; w0, w1, w2 = bx * dy - by * dx, dx * ay - dy * ax, ax * by - ay * bx; t = w0 + w1 + w2
                if w0 >= 0 and w1 >= 0 and w2 >= 0 and t > 1e-6:
                    z = (w0 * v[3 * a + 2] + w1 * v[3 * b + 2] + w2 * v[3 * d + 2]) / t * st[2] + ce[2]
                    if best[k] is None or z > best[k]: best[k] = z
    return best
if __name__ == '__main__':
    sx, sy = float(sys.argv[1]), float(sys.argv[2]); T = {}; jobs = {}
    for f in glob.glob(D + '*.zbn'):
        m = re.search(r'_(\d+)_m(\d+)\.', f); T[int(m[1]), -int(m[2])] = f
    y = 3300.0
    while y < 7900:
        x = 1500.0
        while x < 5400:
            t = int((x + 800) // 200), int((y - 9350) // 200)
            if t in T: jobs.setdefault(t, []).append((x - (-700 + t[0] * 200), y - (9450 + t[1] * 200)))
            x += sx
        y += sy
    with ProcessPoolExecutor(4) as ex: got = list(ex.map(highest, [(T[t], p) for t, p in jobs.items()]))
    rows = [(-700 + t[0] * 200 + p[0], 9450 + t[1] * 200 + p[1], 73 + z) for (t, ps), zs in zip(jobs.items(), got) for p, z in zip(ps, zs) if z is not None]
    rows.sort(key=lambda r: (r[1], r[0])); open('D:/SANDY/out/ground_points.txt', 'w').write('\n'.join('%.0f %.0f %.2f' % r for r in rows)); print(len(rows), 'points, lowest %.1f highest %.1f' % (min(r[2] for r in rows), max(r[2] for r in rows)))
