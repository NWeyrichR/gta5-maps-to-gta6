"""check_bounds.py <zbn...>: every tree leaf must cover its triangles and every triangle must be in one leaf."""
import struct, sys, zlib
bad = 0; T = 0
for f in sys.argv[1:]:
    b = open(f, 'rb').read(); s = zlib.decompress(b[16:], -15); Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xFFFFFFF; I = lambda o: struct.unpack_from('<I', s, o)[0]
    e = None; n = struct.unpack_from('<H', s, 152)[0]
    for c in range(n):
        ch = P(P(112) + 8 * c); nv, nf = I(ch + 208), I(ch + 212); V = P(ch + 176); F = P(ch + 136); t = P(ch + 304); N = P(t + 80); seen = 0; T += nf; k = 0; cnt = I(t + 88)
        while k < cnt:
            *bx, i, m = struct.unpack_from('<6hHH', s, N + 16 * k)
            if m:
                if i != seen: e = f'child {c} leaf order'
                for j in range(i, i + m):
                    for v in struct.unpack_from('<3H', s, F + 16 * j + 4):
                        if v >= nv: e = 'vertex index'; break
                        p = struct.unpack_from('<3h', s, V + 6 * v)
                        if any(p[a] < bx[a] or p[a] > bx[3 + a] for a in range(3)): e = f'child {c} leaf box'
                seen += m
            elif not 0 < i <= cnt - k: e = 'skip'
            k += 1
        if seen != nf: e = f'child {c}: {seen} of {nf} faces'
    if e: bad += 1; print(f, e)
print(len(sys.argv) - 1, 'files', T, 'tris', bad, 'bad'); sys.exit(bad > 0)
