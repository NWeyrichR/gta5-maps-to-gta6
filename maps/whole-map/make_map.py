"""make_map.py: our pieces as ENTITIES of one of GTA VI's own map files (.zmap), so the game itself streams them, swaps the levels of detail and drops them.

VISE takes a map file only when it replaces a stock one, so a stock map that holds a single prop gives its name (that prop is kept).
    write_map(offset in levels.rpf, entities, box) -> page;  entity = dict(name, p=(x, y, z), lod=metres, ...)
Layout: root CMapData, +0x90.. streaming box, +0xB0.. box of the entities, +0xD0 array of references (block 7) to CEntityDef (0x90 bytes each).
CEntityDef: +8 GUID, +0x10 inverse rotation, +0x20 model (MurmurHash3 of the name, 64 bits), +0x38 position, +0x44 model (joaat), +0x48 flags, +0x54/58 scale,
+0x5C parent, +0x60 distance (-1: the model's own), +0x64 distance of the children, +0x7E level of detail (0 full .. 4, 5 = stands alone), +0x80 ffff."""
import struct, sys
sys.path.insert(0, 'D:/VC2VI/tools'); sys.path.insert(0, 'D:/GTAV/tools')  # in this order: both hold a make_lodlights
from make_lodlights import pack, root_of, keep_pages
from make_test_zmap import joaat
from carve_meta import read_resource
from mm3 import mm3_64
from meta7a import Meta
import os
RPF = 'C:/Users/nic/Documents/GTAVI/levels.rpf'; ENT = 0xCE501483
def stock_page(off):
    with open(RPF, 'rb') as f: return bytes(read_resource(f, off, os.path.getsize(RPF))[0])
TPL = None
def plain():
    """a stand-alone prop of a stock map (level of detail 5: no parent, no children), the pattern for ours"""
    global TPL
    if TPL is None: m = Meta(stock_page(0x0023e8a1000)); TPL = next(bytes(m.data(b['ptr'], 0x90)) for b in m.blocks if b['hash'] == ENT)
    return TPL
def entity(tpl, e):
    d = bytearray(tpl); nm = e['name']
    struct.pack_into('<4f', d, 0x10, 0, 0, 0, 1); struct.pack_into('<Q', d, 8, mm3_64('vc2vi_ent_' + nm)); struct.pack_into('<Q', d, 0x20, mm3_64(nm)); struct.pack_into('<3f', d, 0x38, *e['p'])
    struct.pack_into('<I', d, 0x44, joaat(nm)); struct.pack_into('<2f', d, 0x54, 1, 1); struct.pack_into('<i', d, 0x5C, e.get('parent', -1)); struct.pack_into('<f', d, 0x60, e['lod'])
    if 'flags' in e: struct.pack_into('<I', d, 0x48, e['flags'])
    for o, f, v in e.get('put', ()): struct.pack_into('<' + f, d, o, v)
    return bytes(d)
HIDE = lambda e, p: e[:0x38] + struct.pack('<3f', *p) + e[0x44:] if p else e   # the stock prop: out of sight
def write_map(page, ents, stream, inner, keep=True, tpl=None, hide=None):
    """stream, inner: (x0 y0 z0 x1 y1 z1): where the camera makes the map load, and the box of what is in it. The page is laid out like the stock
    ones: header, data, block list, type tables. The order matters: header +0x4E = pages kept after loading; what lies behind the start of the type
    tables is freed, in steps of 64 KB (entities behind them worked in small maps and crashed the game in bigger ones)."""
    m = Meta(bytes(page)); old = bytes(page); order = [b['hash'] for b in m.blocks]; B = {b['hash']: bytearray(m.data(b['ptr'], b['size'])) for b in m.blocks}
    assert len(B) == len(order); r = B[0xD3593FA6]; ne, n7 = order.index(ENT), order.index(7)
    for a, v in zip((0x90, 0xA0, 0xB0, 0xC0), (stream[:3], stream[3:], inner[:3], inner[3:])): struct.pack_into('<4f', r, a, *v, v[0])
    E = [HIDE(bytes(B[ENT][i:i + 0x90]), hide) for i in range(0, len(B[ENT]), 0x90)] if keep else []; E += [entity(tpl or plain(), e) for e in ents]
    B[ENT] = b''.join(E); B[7] = b''.join(struct.pack('<Q', i * 0x90 << 20 | ne + 1) for i in range(len(E))); struct.pack_into('<QHHI', r, 0xD0, n7 + 1, len(E), len(E), 0)
    first = struct.unpack_from('<Q', old, 8)[0] & 0xFFFFFFF; head = min(first, min(b['ptr'] & 0xFFFFFFF for b in m.blocks), struct.unpack_from('<Q', old, 0x38)[0] & 0xFFFFFFF)
    out = bytearray(old[:head]); rows = b''
    for h in order: out += bytes(-len(out) % 16); rows += struct.pack('<IIQ', h, len(B[h]), 0x50000000 + len(out)); out += B[h]
    out += bytes(-len(out) % 16); at = len(out); out += rows; move = len(out) - first; tables = bytearray(old[first:])
    for buf, n in ((tables, len(tables) - 7), (out, head - 7)):   # pointers into the type tables follow them
        for k in range(0, n, 8):
            v = struct.unpack_from('<Q', buf, k)[0]
            if 0x50000000 + first <= v < 0x50000000 + len(old): struct.pack_into('<Q', buf, k, v + move)
    out += tables; out += bytes(-len(out) % 16); struct.pack_into('<Q', out, 0x38, 0x50000000 + at); struct.pack_into('<H', out, 0x4E, keep_pages(first + move, len(out)))
    return bytes(out)
if __name__ == '__main__':
    p = stock_page(int(sys.argv[1], 16)); m = Meta(p); r = root_of(m); print('root', {hex(k): r[k:k + 16].hex(' ', 4) for k in range(0, len(r), 16) if any(r[k:k + 16])})
    for b in m.blocks: print(hex(b['hash']), b['size'], m.data(b['ptr'], min(b['size'], 144)).hex(' ', 4) if b['hash'] != 0xD3593FA6 else '')
