"""Repack .zbn as deflate level 0: still the stream the game reads, but at least as long as its pages (vise-vfs checks that)."""
import struct, sys, zlib
for f in sys.argv[1:]:
    b = open(f, 'rb').read(); s = zlib.decompress(b[16:], -15); c = zlib.compressobj(0, zlib.DEFLATED, -15)
    d = b[:16] + c.compress(s) + c.flush(); assert len(d) >= 16 + len(s); open(f, 'wb').write(d)
print(len(sys.argv) - 1, 'stored')
