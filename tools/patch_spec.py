"""patch_spec.py colour file...: gives every material of finished tiles a texture for its shine (speculartex). Without one the slot stays empty and the
ground gleams like plastic. colour = a picture in extract/gtav/spec (black, white, ...) or r,g,b (0..255). Tiles that have one get the new colour.
SLOT=speculartex2 or bumptex: another slot of the material.
The collision stays where it is, the new parts go behind it: embed_bounds.py must not run on the file afterwards."""
import os, struct, sys
sys.path.insert(0, 'D:/VC2VI/tools'); sys.path.insert(0, 'D:/SANDY/tools')
import decode_tile, mm3, vitex, zdr
from make_test_zmap import joaat
SLOT = os.environ.get('SLOT', 'speculartex'); P_SPEC = dict(speculartex=0xC6F46E79, speculartex2=0x739E3D0D, bumptex=0x1E77BF4C)[SLOT]; NAMED = dict(black=(0, 0, 0), white=(255, 255, 255), red=(255, 0, 0), green=(0, 255, 0), blue=(0, 0, 255), gray=(128, 128, 128))
c = sys.argv[1]; r, g, b = NAMED.get(c) or map(int, c.split(',')); c565 = (r >> 3) << 11 | (g >> 2) << 5 | b >> 3
block = struct.pack('<HHI', c565, c565, 0) * 256; tiled, mips = vitex.tiled_chain(block, 64, 64, 71, 1)
for f in sys.argv[2:]:
    s, gfx = map(bytearray, decode_tile.load(f)); Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xFFFFFFF; H = lambda o: struct.unpack_from('<H', s, o)[0]
    sg = P(0x10); td = P(sg + 8); n = H(td + 0x28); keys = list(struct.unpack_from(f'<{n}I', s, P(td + 0x20))); tex = list(struct.unpack_from(f'<{n}Q', s, P(td + 0x30)))
    name = f'vc2vi_{os.path.basename(f)[:-4].lower()}_shine' + ('' if SLOT == 'speculartex' else '_' + SLOT); h, key = mm3.mm3_64(name), joaat(name)
    if key in keys:
        t = tex[keys.index(key)] & 0xFFFFFFF; at = P(t + 0x18); gfx[at:at + len(tiled)] = tiled
    else:
        gfx += bytes(-len(gfx) % 4096); at = len(gfx); gfx += tiled; gfx += bytes(-len(gfx) % 16); s += bytes(-len(s) % 16); rec = len(s)
        s += struct.pack('<QQIIII', 0x50000000 | rec + 0x14, h, 6, 0, key, 0); t = len(s); s += vitex.texture_struct(t, at, len(tiled), 64, 64, 71, mips, rec); s += bytes(-len(s) % 16)
        E = sorted(zip(keys + [key], tex + [0x50000000 | t])); k = len(s); s += b''.join(struct.pack('<I', a) for a, _ in E); s += bytes(-len(s) % 16); p = len(s); s += b''.join(struct.pack('<Q', a) for _, a in E); s += bytes(-len(s) % 16)
        struct.pack_into('<QHHI', s, td + 0x20, 0x50000000 | k, n + 1, n + 1, 0); struct.pack_into('<QHHI', s, td + 0x30, 0x50000000 | p, n + 1, n + 1, 0)
        for i in range(H(sg + 0x18)):
            sh = P(P(sg + 0x10) + 8 * i); pt = P(sh + 0x20)
            for j in range(s[pt + 1]):
                q, d = struct.unpack_from('<II', s, pt + 8 + 8 * j); slot = Q(P(sh + 0x10) + 8 * (d // 4))
                if q == P_SPEC and slot >> 28 == 5: x = P((slot & 0xFFFFFFF) + 0x30); struct.pack_into('<Q', s, x + 8, h); struct.pack_into('<I', s, x + 0x18, key)
    open(f + '.new', 'wb').write(zdr.rsc8_loose(0xB1, bytes(s), bytes(gfx))); os.replace(f + '.new', f)
print(len(sys.argv) - 2, 'files', c)
