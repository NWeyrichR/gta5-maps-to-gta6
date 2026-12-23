"""patch_sand.py [--test] tile.zdr ...: takes GTA V's sand and dirt off the asphalt of finished tiles, and the dithered (half-strength) parts of
the cracks, which showed as rows of teeth. GTA VI's material here has no soft transparency. The parts stay in the file; no pass draws them.
The untouched file is kept in out/before_sand."""
import json, os, struct, sys, zlib
sys.path.insert(0, 'D:/SANDY/tools')
from mm3 import mm3_64
from ny_build import P_DIFFUSE
import zdr
SAND = ('cs_rsn_sl_road_0006', 'cs_rsn_sl_townroad_03', 'cs_rsn_sl_townroad_06')   # all of it
CRACK = ('cs_rsn_sl_road_0007', 'cs_rsn_sl_road_0008')                             # only the dithered steps
DEC = json.load(open('D:/SANDY/out/decals.json')); KEEP = 'D:/SANDY/out/before_sand/'; os.makedirs(KEEP, exist_ok=True); test = '--test' in sys.argv; files = parts = 0
for f in [a for a in sys.argv[1:] if a != '--test']:
    stem = os.path.basename(f)[:-4].lower(); p = stem.split('_'); dec = [n.lower() for n in DEC.get(f'{p[2]}_-{p[3][1:]}', [[]])[0]]
    want = {mm3_64(f'vc2vi_{stem}_{n}{k}') for n in dec for k in ('', '~1', '~2', '~3', '~4') if n.startswith(SAND) or k and n.startswith(CRACK)}
    if not want: continue
    b = open(f, 'rb').read(); _, sf, gf = struct.unpack_from('<III', b, 4); S = (sf & 0x7FFF0000) + (sf & 0xFFF0); r = zlib.decompress(b[16:], -15); s = bytearray(r[:S])
    Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xFFFFFFF; sg = P(0x10); hit = 0
    for i in range(struct.unpack_from('<H', s, sg + 0x18)[0]):
        sh = P(P(sg + 0x10) + 8 * i); pt = P(sh + 0x20)
        if s[sh + 0x39] != 3 or not s[sh + 0x3D]: continue
        for k in range(s[pt + 1]):
            ph, dsc = struct.unpack_from('<II', s, pt + 8 + 8 * k)
            if ph != P_DIFFUSE: continue
            slot = Q(P(sh + 0x10) + 8 * (dsc // 4))
            if slot >> 28 == 5 and Q(P((slot & 0xFFFFFFF) + 0x30) + 8) in want: s[sh + 0x3D] = 0; hit += 1
            break
    if hit:
        files += 1; parts += hit
        if not test:
            if not os.path.exists(KEEP + stem + '.zdr'): os.link(f, KEEP + stem + '.zdr')
            open(f + '.new', 'wb').write(zdr.rsc8_loose(0xB1, bytes(s), r[S:])); os.replace(f + '.new', f)
print(files, 'files,', parts, 'materials', 'would be' if test else '', 'taken off')
