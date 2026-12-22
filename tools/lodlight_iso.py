"""Test: writes the stock pair unchanged in our packing. Usage: lodlight_iso.py outdir [deflate|plain]"""
import struct, sys, zlib
sys.path.insert(0, 'D:/VC2VI/tools')
import make_lodlights as M, zdr
from carve_meta import inflate_at
f = open('C:/Users/nic/Documents/GTAVI/levels.rpf', 'rb'); names = dict(l.rstrip('\n').split(' ', 1) for l in open('D:/VC2VI/out/lights/names.txt'))
for a in (0x752494000, 0x752498000):
    s, _ = inflate_at(f, a + 16); s += bytes(-len(s) % 16); k = '%016x' % struct.unpack_from('<Q', M.root_of(M.Meta(s)), 16)[0]
    d = M.pack(3, s) if sys.argv[2:] != ['plain'] else b'RSC8' + struct.pack('<III', 3, zdr.page_flags(len(s)), 3) + s
    open(sys.argv[1] + '/' + names[k] + '.zmap', 'wb').write(d); print(k, len(s), len(d), d[:32].hex(' ', 4))
