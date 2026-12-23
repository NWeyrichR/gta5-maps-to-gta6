"""make_ladders.py: GTA V's ladders (out/ladders_v.txt, from `cwx ladders`) as GTA VI's own ladder extension (class 821D5421, 112 bytes) on the types of the
tiles they stand in -> out/ny/vc2vi_sl_all*.ztyp, and out/ny/ladder_tiles.txt (these tiles must not be in vc2vi_ss_all as well).
The template is a stock types file that has ladders. A type points at a list (+0x90 reference, +0x98 count twice) of references to extensions.
Record: +08 name, +10 offset (= top), +20 bottom, +30 top, +40 normal, +54 template (joaat, ladders.meta), +58 0.0, +5C 1.0, +60 02 0e."""
import collections, glob, math, os, re, struct, subprocess, sys, zlib
sys.path.insert(0, 'D:/SANDY/tools'); sys.path.insert(0, 'D:/VC2VI/tools')
import area, zdr
from meta7a import Meta
from ztyp_dump import archetypes
from make_test_zmap import joaat
from make_map import keep_pages
R = 'D:/SANDY/out/'; DONOR = R + 'ladders/00101d2c9000.sys'; ARCH, LAD, PTR = 0x82D6FC83, 0x821D5421, 7; ROOM = 70; BASE = area.bases()
def mid(t): return (4500 + (t[0] + .5) * 200 - 5300, 4250 + (t[1] + .5) * 200 + 5100, 73.0 + BASE.get(t, 0.0))   # as in gen_map.py
def turned(x, y, z): p, q = area.place(x, y, z), area.place(x + 1, y, z); return q[0] - p[0], q[1] - p[1]
tiles = {}
for f in sorted(glob.glob(R + 'ny/tiles/vc2vi_ss_*.zdr')):
    m = re.match(r'vc2vi_ss_(\d+)_m(\d+)', os.path.basename(f)); tiles.setdefault((int(m[1]), -int(m[2])), f)
L = collections.defaultdict(dict); out = 0
for l in open(R + 'ladders_v.txt'):
    q = l.split(); b = area.place(*map(float, q[1:4])); t = area.place(*map(float, q[4:7])); n = tuple(map(float, q[7:10])); k = (math.floor((b[0] + 800) / 200), math.floor((b[1] - 9350) / 200))
    if k not in tiles: out += 1; continue
    L[k][tuple(round(v, 1) for v in b)] = (b, t, n, q[12] == '1')   # the same ladder can be in two map files
def grow(raw, add):
    """The same file with more data at the end of some blocks: header, data, block list, type tables (see make_map.write_map)."""
    m = Meta(raw); order = [b['hash'] for b in m.blocks]; B = {b['hash']: bytes(m.data(b['ptr'], b['size'])) + add.get(b['hash'], b'') for b in m.blocks}; assert len(B) == len(order)
    first = struct.unpack_from('<Q', raw, 8)[0] & 0xFFFFFFF; head = min(first, min(b['ptr'] & 0xFFFFFFF for b in m.blocks), struct.unpack_from('<Q', raw, 0x38)[0] & 0xFFFFFFF); new = bytearray(raw[:head]); rows = b''
    for h in order: new += bytes(-len(new) % 16); rows += struct.pack('<IIQ', h, len(B[h]), 0x50000000 + len(new)); new += B[h]
    new += bytes(-len(new) % 16); at = len(new); new += rows; move = len(new) - first; tab = bytearray(raw[first:])
    for buf, n in ((tab, len(tab) - 7), (new, head - 7)):
        for i in range(0, n, 8):
            v = struct.unpack_from('<Q', buf, i)[0]
            if 0x50000000 + first <= v < 0x50000000 + len(raw): struct.pack_into('<Q', buf, i, v + move)
    new += tab; new += bytes(-len(new) % 16); struct.pack_into('<Q', new, 0x38, 0x50000000 + at); struct.pack_into('<H', new, 0x4E, keep_pages(first + move, len(new))); return bytes(new)
todo = sorted(L); count = 0; names = []
for f in glob.glob(R + 'ny/vc2vi_sl_all*.ztyp'): os.remove(f)
for part, i in enumerate(range(0, len(todo), ROOM)):
    some = todo[i:i + ROOM]; o = f'{R}ny/vc2vi_sl_all{"_" + "abcdefgh"[part] if part else ""}.ztyp'; nm = [os.path.basename(tiles[k])[:-4] for k in some]; names += nm
    subprocess.run([sys.executable, '-I', 'D:/SANDY/tools/make_ny_ztyp.py', DONOR, o, *(f'{n}:{tiles[k]}' for n, k in zip(nm, some))], check=True, stdout=subprocess.DEVNULL)
    raw = bytearray(zlib.decompress(open(o, 'rb').read()[16:], -15)); m = Meta(bytes(raw)); num = {b['hash']: (j + 1, b) for j, b in enumerate(m.blocks)}; recs, refs = b'', b''; st = m.structs[ARCH]['size']
    for a, k in zip(archetypes(m), some):
        c = mid(k); own = []
        for b, t, n, top in L[k].values():
            loc = lambda p: (p[0] - c[0], p[1] - c[1], p[2] - c[2]); lb, lt = loc(b), loc(t); s = math.hypot(*n[:2]) or 1; r = bytearray(112); count += 1
            struct.pack_into('<I', r, 8, joaat(f'vc2vi_ladder_{count}'))
            for w, v in ((0x10, lt), (0x20, lb), (0x30, lt), (0x40, (n[0] / s, n[1] / s, 0.0))): struct.pack_into('<4f', r, w, *v, v[0])
            struct.pack_into('<IffI', r, 0x54, joaat('rungladder'), 0.0, 1.0, 0x0E02); own.append(num[LAD][1]['size'] + len(recs)); recs += r
        p = (a['block_ptr'] & 0xFFFFFFF) + a['index'] * st; struct.pack_into('<QHHI', raw, p + 0x90, (num[PTR][1]['size'] + len(refs)) << 20 | num[PTR][0], len(own), len(own), 0); refs += b''.join(struct.pack('<Q', x << 20 | num[LAD][0]) for x in own)
    new = grow(bytes(raw), {LAD: recs, PTR: refs}); open(o, 'wb').write(zdr.rsc8_loose(0x7A, new, b''))
    q = Meta(new); A = list(archetypes(q)); x = (A[0]['block_ptr'] & 0xFFFFFFF); ref, c0 = struct.unpack_from('<QH', new, x + 0x90); B = q.blocks; at = lambda z: (B[(z & 0xFFFFF) - 1]['ptr'] & 0xFFFFFFF) + (z >> 20); z = struct.unpack_from('<Q', new, at(ref))[0]
    print(os.path.basename(o), len(A), 'types,', len(new), 'bytes; first:', nm[0], c0, 'ladder(s), template', hex(struct.unpack_from('<I', new, at(z) + 0x54)[0]))
open(R + 'ny/ladder_tiles.txt', 'w').write('\n'.join(names) + '\n'); print(len(todo), 'tiles,', count, 'ladders,', out, 'outside the map')
