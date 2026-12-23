"""left_layers.py: writes the tile layers still to build to out/layers.txt, biggest first (built = newer than the start of this set, or logged empty)."""
import glob, os, time
R = 'D:/SANDY/out/'; T0 = os.path.getmtime(R + 'layers_first.txt'); L = []
st = lambda f: os.stat(f).st_mtime if os.path.exists(f) else 0
for l in open(R + 'ny/tiles_core.txt'):
    x, y = map(int, l.split())
    for part, k, d in (('base', 'ss', 'tiles'), ('detail', 'sd', 'detail')):
        n = f'vc2vi_{k}_{x}_m{-y}'; g = f'{R}ny/logs/{n}.txt'
        if st(f'{R}ny/{d}/{n}.zdr') > T0 or (st(g) > T0 and 'empty tile' in open(g, errors='ignore').read()): continue
        z = sum(os.path.getsize(f) for f in glob.glob(f'D:/SANDY/extract/hd?/tiles/{x}_{y}.txt')); L.append((z if part == 'base' else z // 2, x, y, part, k, d))
L.sort(reverse=True); open(R + 'layers.txt', 'w', newline='\n').write(''.join('%d %d %s %s %s\n' % q[1:] for q in L)); print(len(L), 'left,', sum(q[0] for q in L) >> 20, 'MB of meshes')
