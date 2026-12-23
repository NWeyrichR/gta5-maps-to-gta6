"""patch_decals.py [--test] tile.zdr ...: takes the shadow pass (0x0800) out of the draw mask of the decals of finished tiles.
A decal is known by its texture: out/decals.json holds, for every tile, the textures of decals and those of everything else."""
import json, os, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, 'D:/SANDY/tools')
from mm3 import mm3_64
from ny_build import P_DIFFUSE
import zdr
def one(f):
    stem = os.path.basename(f)[:-4].lower(); p = stem.split('_'); tile = f'{p[2]}_-{p[3][1:]}'
    dec, other = DEC[tile]; names = set(n.lower() for n in dec) - set(n.lower() for n in other)
    want = {mm3_64(f'vc2vi_{stem}_{n}{k}'): n for n in names for k in ('', '~1', '~2', '~3', '~4')}
    b = open(f, 'rb').read(); _, sf, gf = struct.unpack_from('<III', b, 4); S = (sf & 0x7FFF0000) + (sf & 0xFFF0); r = zlib.decompress(b[16:], -15); s = bytearray(r[:S])
    Q = lambda o: struct.unpack_from('<Q', s, o)[0]; P = lambda o: Q(o) & 0xFFFFFFF; sg = P(0x10); hit = cut = new = 0
    for i in range(struct.unpack_from('<H', s, sg + 0x18)[0]):
        sh = P(P(sg + 0x10) + 8 * i)
        if s[sh + 0x39] != 3: continue
        cut += 1; pt = P(sh + 0x20)
        for k in range(s[pt + 1]):
            ph, dsc = struct.unpack_from('<II', s, pt + 8 + 8 * k)
            if ph != P_DIFFUSE: continue
            slot = Q(P(sh + 0x10) + 8 * (dsc // 4))
            if slot >> 28 == 5 and Q(P((slot & 0xFFFFFFF) + 0x30) + 8) in want: new += s[sh + 0x3D] >> 3 & 1; s[sh + 0x3D] &= 0xF7; hit += 1
            break
    if new and '--test' not in sys.argv:
        d = zdr.rsc8_loose(0xB1, bytes(s), r[S:]); open(f + '.new', 'wb').write(d); os.replace(f + '.new', f)
    return stem, hit, cut
DEC = json.load(open('D:/SANDY/out/decals.json')) if os.path.exists('D:/SANDY/out/decals.json') else {}
if __name__ == '__main__':
    F = [a for a in sys.argv[1:] if a != '--test']; h = c = 0
    with ProcessPoolExecutor(5) as X:
        for n, a, b in X.map(one, F, chunksize=4): h += a; c += b; print(n, a, 'of', b) if '--test' in sys.argv else None
    print(len(F), 'files,', h, 'of', c, 'cut-out materials no longer cast a shadow')
