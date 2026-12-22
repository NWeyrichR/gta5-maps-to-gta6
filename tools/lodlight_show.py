"""Prints every filled array of one map file, nested structures included. Usage: lodlight_show.py hexoffset [...]"""
import struct, sys
sys.path.insert(0, 'D:/VC2VI/tools')
from carve_meta import inflate_at
from meta7a import Meta
f = open('C:/Users/nic/Documents/GTAVI/levels.rpf', 'rb')
N = {0x11: ('B', 1), 0x13: ('H', 2), 0x15: ('I', 4), 0x21: ('f', 4), 0x20: ('e', 2), 0x34: ('4f', 16), 0x4a: ('I', 4)}


def show(m, raw, base, h, pre=''):
    ms = m.structs[h]['members']
    for i, q in enumerate(ms):
        if q['hash'] == 0x100: continue
        o = base + q['offset']; nm = pre + f"{q['hash']:08x}+{q['offset']}"
        if q['type'] == 0x05 and q['extra'] in m.structs: show(m, raw, o, q['extra'], nm + '/')
        elif q['type'] == 0x52:
            ref, n = struct.unpack_from('<QH', raw, o)
            if not n: continue
            e = ms[q['ref']]; b = m.blocks[(ref & 0xfff) - 1]; D = m.data(b['ptr'], b['size']); p = ref >> 20
            if e['type'] == 0x05:
                sz = 12 if e['extra'] == 0xe2cbcfd4 else m.structs[e['extra']]['size']
                v = [tuple(round(x, 2) for x in struct.unpack_from(f'<{sz // 4}f', D, p + sz * k)) for k in range(min(n, 6))]
            elif e['type'] == 0x52:
                v = []
                for k in range(min(n, 6)):
                    r2, n2 = struct.unpack_from('<QH', D, p + 16 * k); b2 = m.blocks[(r2 & 0xfff) - 1]
                    v.append((n2, struct.unpack_from(f'<{min(n2, 8)}H', m.data(b2['ptr'], b2['size']), r2 >> 20)))
            else:
                c, z = N[e['type']]; v = [struct.unpack_from('<' + c, D, p + z * k) for k in range(min(n, 12))]
                v = [x[0] if len(x) == 1 else tuple(round(y, 3) for y in x) for x in v]
                if c == 'I': v = [hex(x) for x in v]
            print(f"  {nm} t{e['type']:02x} n={n} blk{(ref & 0xfff)}@{p}", v)
        elif q['type'] in N and base != 0:
            c, z = N[q['type']]; print(f"  {nm} =", struct.unpack_from('<' + c, raw, o))


for a in sys.argv[1:]:
    s, _ = inflate_at(f, int(a, 16) + 16); m = Meta(s); root = next(b for b in m.blocks if b['hash'] == 0xd3593fa6); raw = m.data(root['ptr'], root['size'])
    print('@' + a, 'flags', struct.unpack_from('<2I', raw, 128), 'ext', [tuple(round(x, 1) for x in struct.unpack_from('<4f', raw, o)) for o in (144, 160, 176, 192)])
    print('  header', s[:96].hex(), 'n_roots', m.n_roots, 'pointers', [hex(x) for x in (m.p_struct, m.p_enum, m.p_inst)], [(hex(b['hash']), b['size'], hex(b['ptr'])) for b in m.blocks])
    show(m, raw, 0, 0xd3593fa6)
