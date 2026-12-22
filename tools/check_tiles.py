"""check_tiles.py <zdr...>: every LOD0 geometry must hold exactly the triangles its view record promises,
real vertices, a valid shader index and a complete streaming record. Exit 1 on any fault."""
import struct, sys, zlib
sys.path.insert(0, 'D:/VC2VI/tools')
import zdr
bad = 0; tg = tt = 0
for f in sys.argv[1:]:
    b = open(f, 'rb').read(); _, sf, gf = struct.unpack_from('<III', b, 4)
    raw = zlib.decompress(b[16:], -15); S = (sf & 0x7FFF0000) + (sf & 0xFFF0); s, G = raw[:S], raw[S:]
    Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xFFFFFFF; H = lambda o: struct.unpack_from('<H', s, o)[0]
    d = zdr.Drawable(raw, S); m = P(P(P(0x50))); n = H(m + 0x10); err = []; ns = H(P(0x10) + 0x18); tot = 0
    for e in range(4):
        if Q(0x50 + 8 * e): tot += H(P(P(P(0x50 + 8 * e))) + 0x36)
    if H(P(0xB0) + 0x38) != tot: err.append(f'streaming record {H(P(0xB0) + 0x38)} != {tot}')
    for gi in range(n):
        geo = P(P(m + 8) + 8 * gi); view = P(geo + 0x40); nml, nt = struct.unpack_from('<HH', s, view + 8)
        io = Q(P(view) + 0x18) & 0xFFFFFFF; vo = Q(geo + 0x68) & 0xFFFFFFF
        if struct.unpack_from('<HHH', G, io) != (nml, 0x8000, nt): err.append(f'geo {gi}: index header'); continue
        tri = struct.unpack_from(f'<{nt}I', G, io + 12 + 16 * nml)
        z = sum(1 for w in tri if (w & 0x1FFFFF) == 0)
        if z: err.append(f'geo {gi}: {z}/{nt} empty triangles')
        size = struct.unpack_from('<I', s, geo + 0x58)[0] * 4
        if bytes(4096) in G[vo:vo + size]: err.append(f'geo {gi}: 4 KiB of zeros in vertices')
        if H(P(m + 0x20) + 2 * gi) >= ns: err.append(f'geo {gi}: shader index')
        tt += nt
    tg += n
    if err: bad += 1; print(f.replace('\\', '/').split('/')[-1], err[:3])
print(f'{len(sys.argv) - 1} files, {tg} parts, {tt} tris, {bad} bad'); sys.exit(bad > 0)
