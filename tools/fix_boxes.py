"""One-off: move the overall box of LOD0's model to the front of the box array in built .zdr files."""
import struct, sys, zlib
sys.path.insert(0, 'D:/VC2VI/tools')
import zdr
n = 0
for f in sys.argv[1:]:
    b = open(f, 'rb').read(); _, sf, gf = struct.unpack_from('<III', b, 4); raw = zlib.decompress(b[16:], -15)
    S = (sf & 0x7FFF0000) + (sf & 0xFFF0); s = bytearray(raw[:S]); P = lambda o: struct.unpack_from('<Q', s, o)[0] & 0xFFFFFFF
    m = P(P(P(0x50))); k = struct.unpack_from('<H', s, m + 0x10)[0]; a = P(m + 0x18)
    if k < 2: continue
    bx = [bytes(s[a + 32 * i:a + 32 * i + 32]) for i in range(k + 1)]
    v = [struct.unpack('<8f', x) for x in bx]
    holds = lambda i: all(v[i][c] <= v[j][c] + 1e-3 and v[i][4 + c] >= v[j][4 + c] - 1e-3 for j in range(k + 1) for c in range(3))
    if holds(0) and not holds(k): continue  # already right
    assert holds(k), f
    s[a:a + 32 * (k + 1)] = bx[k] + b''.join(bx[:k])
    open(f, 'wb').write(zdr.rsc8_loose(0xB1, bytes(s), raw[S:])); n += 1
print(n, 'fixed of', len(sys.argv) - 1)
