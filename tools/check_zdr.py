"""Read a built .zdr back: every LOD0 geometry's mesh and triangles, pointer sanity."""
import struct, sys, math, zlib
sys.path.insert(0, 'D:/VC2VI/tools')
import zdr
b = open(sys.argv[1], 'rb').read(); v, sf, gf = struct.unpack_from('<III', b, 4)
raw = zlib.decompress(b[16:], -15); S = (sf & 0x7FFF0000) + (sf & 0xFFF0)
s, G = raw[:S], raw[S:]
Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xfffffff
bad = [hex(o) for o in range(0, len(s) - 8, 8) if Q(o) >> 28 == 5 and Q(o) >> 32 == 0 and P(o) >= len(s)]
badg = [hex(o) for o in range(0, len(s) - 8, 8) if Q(o) >> 28 == 6 and Q(o) >> 32 == 0 and P(o) >= len(G)]
print('sys', len(s), 'gfx', len(G), 'bad sys ptrs', bad[:5], 'bad gfx ptrs', badg[:5])
d = zdr.Drawable(s + G, len(s))
m = P(P(P(0x50))); n = struct.unpack_from('<H', s, m + 0x10)[0]
sidx = [struct.unpack_from('<H', s, P(m + 0x20) + 2 * i)[0] for i in range(n)]
tv = tt = 0; worst = 0
for gi in range(n):
    geo = P(P(m + 8) + 8 * gi)
    me = d.mesh(Q(geo + 0x68) & 0xfffffff); pts = me['points']
    tr = d.indices(Q(P(P(geo + 0x40)) + 0x18) & 0xfffffff)['tris']
    used = {i for t in tr for i in t}
    e = max(max(math.dist(pts[a], pts[b]) for a, b in ((t[0], t[1]), (t[1], t[2]), (t[0], t[2]))) for t in tr)
    worst = max(worst, e); tv += len(pts); tt += len(tr)
    print(f' geo {gi} shader {sidx[gi]} verts {len(pts)} tris {len(tr)} unused verts {len(pts) - len(used)} max edge {e:.1f} m')
print('total', tv, tt, 'shaders', struct.unpack_from('<H', s, P(0x10) + 0x18)[0], 'lod dists', struct.unpack_from('<4f', s, 0x70))
