"""make_water_sheet.py size: a flat square piece whose collision is water (out/ny/detail/vc2vi_water_<size>.zdr). The surface that is seen comes from the
game's own river pieces (out/water.txt); this one is invisible and carries swimmers and boats. Collision type and material as in lo_cnl_01_water_bvh."""
import os, subprocess, sys, zlib
sys.path.insert(0, 'D:/SANDY/tools')
import ny_bound as nb2, zdr
S = int(sys.argv[1]); N = 8; name = f'vc2vi_water_{S}'; R = 'D:/SANDY/out/'; mesh = R + f'rivers/{name}.txt'; out = R + f'ny/detail/{name}.zdr'
tex = next(l.split()[0] for l in open('D:/SANDY/extract/far/tex/textures.txt') if 'grass' in l.lower() or 'sand' in l.lower())
g = lambda i: i * S / N
quads = [(i, j) for i in range(N) for j in range(N)]
with open(mesh, 'w', newline='\n') as f:
    f.write(f'e water water.ymap\ng default {tex} - 0\n')
    P = [(g(i), g(j)) for i in range(N + 1) for j in range(N + 1)]
    for x, y in P: f.write(f'v {x:.3f} {y:.3f} 0.000 0.000 0.000 1.000 {x / S:.4f} {y / S:.4f} 255,255,255,255 255,255,255,255\n')
    for i, j in quads:
        a, b, c, d = i * (N + 1) + j, (i + 1) * (N + 1) + j, (i + 1) * (N + 1) + j + 1, i * (N + 1) + j + 1
        f.write(f'f {a} {b} {c}\nf {a} {c} {d}\n')
r = subprocess.run([sys.executable, '-I', 'D:/SANDY/tools/ny_build.py', 'D:/SANDY/extract/zdr/prop_am_tv_cablebox_01a@001008690000.res', 'D:/SANDY/extract/far', '0', '0', out, '--zbase', '0', '--size', str(S), '--mesh', mesh],
                   capture_output=True, text=True, env={**os.environ, 'MAX_EDGE': '1e9', 'MAX_HALF': '1e9', 'MAX_TEX': '64'}); print(r.stdout[-300:], r.stderr[-600:])
nb2.FILTER = (0x8000000, 0, 0x3E00000, 0); nb2.MATERIAL = 0x84004D9C
V = [(x - S / 2, y - S / 2, 0.0) for x, y in P]; T = []
for i, j in quads:
    a, b, c, d = i * (N + 1) + j, (i + 1) * (N + 1) + j, (i + 1) * (N + 1) + j + 1, i * (N + 1) + j + 1; T += [(a, b, c), (a, c, d)]
data = zdr.rsc8_loose(47, nb2.write([(V, T)]), b''); raw = zlib.decompress(data[16:], -15); z = zlib.compressobj(0, zlib.DEFLATED, -15)
open(R + f'ny/bounds/{name}.zbn', 'wb').write(data[:16] + z.compress(raw) + z.flush())
print(subprocess.run([sys.executable, 'D:/SANDY/tools/embed_bounds.py', out], capture_output=True, text=True))
