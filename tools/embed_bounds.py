"""embed_bounds.py <tile.zdr ...>: put out/ny/bounds/<name>.zbn inside the drawable (+0xC8), where the game takes a prop's collision from.
Without it every tile carries the template prop's own 37 cm box. Safe to run again: an earlier embedded bound is cut off first."""
import os, struct, sys, zlib
sys.path.insert(0, 'D:/VC2VI/tools'); import zdr
TEMPLATE = 0x15C0
def split(f):
    b = open(f, 'rb').read(); _, sf, gf = struct.unpack_from('<III', b, 4); S = (sf & 0x7FFF0000) + (sf & 0xFFF0); r = zlib.decompress(b[16:], -15); return bytearray(r[:S]), r[S:]
for f in sys.argv[1:]:
    z = f'{os.environ.get("BOUNDS", "D:/VC2VI/out/ny/bounds")}/{os.path.basename(f)[:-4]}.zbn'
    if not os.path.exists(z): continue
    s, gfx = split(f); b, _ = split(z); P = lambda o: struct.unpack_from('<Q', b, o)[0] & 0xFFFFFFF
    old = struct.unpack_from('<Q', s, 0xC8)[0] & 0xFFFFFFF
    if old != TEMPLATE: del s[old:]
    base = len(s); assert base % 16 == 0 and b[16] == 6
    n = struct.unpack_from('<H', b, 152)[0]; ptrs = [112, 120, 128, 136]; kids = []
    for i in range(n):
        c = P(P(112) + 8 * i); kids.append(c); ptrs += [P(112) + 8 * i, c + 136, c + 176, c + 240, c + 280, c + 304, P(c + 304) + 80]
        b[c + 17] = 0x41; struct.pack_into('<f', b, P(120) + 64 * i + 60, 0.0)  # as on every stock mesh child
    if P(160): ptrs += [160, P(160) + 80]
    for o in sorted(set(ptrs)): struct.pack_into('<Q', b, o, 0x50000000 | (P(o) + base))
    struct.pack_into('<Q', b, 8, 0); s += b; struct.pack_into('<Q', s, 0xC8, 0x50000000 | base)
    d = zdr.rsc8_loose(0xB1, bytes(s), gfx); open(f + '.new', 'wb').write(d); os.replace(f + '.new', f)
    # read back
    s2, g2 = split(f); r = struct.unpack_from('<Q', s2, 0xC8)[0] & 0xFFFFFFF; assert s2[r + 16] == 6 and g2[:len(gfx)] == gfx
    c0 = struct.unpack_from('<Q', s2, struct.unpack_from('<Q', s2, r + 112)[0] & 0xFFFFFFF)[0] & 0xFFFFFFF; assert s2[c0 + 16:c0 + 18] == b'\x05\x41'
    print(os.path.basename(f), n, 'children', len(s2) // 1024, 'KiB sys')
