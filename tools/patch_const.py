"""patch_const.py hash=value[,hash=value] file...: sets named numbers (float) in every material of finished tiles, by the hash of the parameter"""
import os, struct, sys
sys.path.insert(0, 'D:/VC2VI/tools'); sys.path.insert(0, 'D:/SANDY/tools')
import decode_tile, zdr
W = {int(a.split('=')[0], 16): float(a.split('=')[1]) for a in sys.argv[1].split(',')}; n = 0
for f in sys.argv[2:]:
    s, gfx = decode_tile.load(f); s = bytearray(s); Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xFFFFFFF; sg = P(0x10)
    for i in range(struct.unpack_from('<H', s, sg + 0x18)[0]):
        sh = P(P(sg + 0x10) + 8 * i); pt = P(sh + 0x20); cb = P(sh + 8) + 8
        for j in range(s[pt + 4]):
            q, d = struct.unpack_from('<II', s, pt + 8 + 8 * j)
            if q in W and d & 255 == 3: struct.pack_into('<f', s, cb + (d >> 8 & 0xFFF), W[q]); n += 1   # one number: bits 8.. = place, from the start of the values
    open(f + '.new', 'wb').write(zdr.rsc8_loose(0xB1, bytes(s), bytes(gfx))); os.replace(f + '.new', f)
print(len(sys.argv) - 2, 'files', n, 'values', sys.argv[1])
