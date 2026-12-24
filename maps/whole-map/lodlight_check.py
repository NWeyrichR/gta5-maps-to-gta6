"""Checks our two .zmap files against the stock pair: block layout, every field of the stock lamps, box and group tables. Exit 1 on any difference."""
import struct, sys, zlib
sys.path.insert(0, 'D:/GTAV/tools')
import make_lodlights as M
from carve_meta import inflate_at
from meta7a import Meta
f = open('C:/Users/nic/Documents/GTAVI/levels.rpf', 'rb'); bad = []
S = [Meta(inflate_at(f, a + 16)[0]) for a in (0x752494000, 0x752498000)]; N = []
for l in open('D:/GTAV/out/lights/names.txt'):
    d = open('D:/GTAV/out/lights/' + l.rstrip('\n').split(' ', 1)[1] + '.zmap', 'rb').read(); v, a, b = struct.unpack_from('<3I', d, 4)
    if v != 3 or (a & 15) << 4 | b & 15 != 3 or len(d) < 16 + (a & 0x7ffffff0): bad.append('header')
    N.append(Meta(zlib.decompress(d[16:], -15)))
for s, m, base in zip(S, N, (656, 496)):
    A, B = (struct.unpack_from('<Q', x.sys, 8)[0] & 0xfffffff for x in (s, m)); L = len(s.sys) - A
    if struct.unpack_from('<H', m.sys, 0x4e)[0] not in {M.keep_pages(B, len(m.sys)), M.keep_pages(B, len(m.sys.rstrip(b'\0')))}: bad.append('kept pages')   # the page is padded; 0 (all) is right when tables and data end in the same 4 KB
    if any((b['ptr'] & 0xfffffff) + b['size'] > B for b in m.blocks): bad.append('data behind the type tables')
    for q in range(0, L - 7, 8):
        u, w = struct.unpack_from('<Q', s.sys, A + q)[0], struct.unpack_from('<Q', m.sys, B + q)[0]
        if w != (u + B - A if 0x50000000 + A <= u < 0x50000000 + len(s.sys) else u) or (u != w and u >> 28 != 5) or (u == w and u >> 28 == 5 and u & 7 == 0): bad.append(f'type table word {q:x}: {u:x} -> {w:x}')
    i = struct.unpack_from('<I', m.sys, 0x20)[0]
    if m.blocks[i - 1]['hash'] != 0xD3593FA6: bad.append('root block')
    if len({b['hash'] for b in m.blocks}) != len(m.blocks): bad.append('a type has two blocks')
    r, o = M.root_of(m), M.root_of(s); skip = set(range(base, base + (224 if base == 656 else 160))) | set(range(144, 208)) | set(range(1088, 1120))
    d = [k for k in range(1120) if k not in skip and r[k] != o[k]]
    if d: bad.append(f'root differs at {d[:9]}')
    print('blocks', [(hex(b['hash']), b['size'], hex(b['ptr'])) for b in m.blocks])
    for at, fm in ((1088, '4f'), (1104, 'f')):
        if base == 496 and M.column(m, r, at, fm)[:len(M.column(s, o, at, fm))] != M.column(s, o, at, fm): bad.append('planes')
A, B = M.stock_lights(*S), {l['id']: l for l in M.stock_lights(*N)}
if any(B.get(l['id']) != l for l in A): bad.append('stock lamps changed')
rr = M.root_of(N[0]); n = struct.unpack_from('<QH', rr, 656 + 208); b = N[0].blocks[(n[0] & 0xfff) - 1]; d = N[0].data(b['ptr'], b['size']); ids = []
for k in range(n[1]): q, c = struct.unpack_from('<QH', d, (n[0] >> 20) + 16 * k); e = N[0].blocks[(q & 0xfff) - 1]; ids += struct.unpack_from(f'<{c}H', N[0].data(e['ptr'], e['size']), q >> 20)
if sorted(ids) != list(range(len(B))): bad.append('groups')
np = struct.unpack_from('<H', M.root_of(N[1]), 1096)[0]
if any((l['planes'] >> 16) > np or (l['planes'] & 65535) > (l['planes'] >> 16) for l in B.values()): bad.append('plane numbers')
print(len(A), 'stock lamps kept,', len(B), 'in all;', 'FAILED: ' + ', '.join(bad) if bad else 'all checks passed'); sys.exit(bool(bad))
