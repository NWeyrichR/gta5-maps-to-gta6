"""Write the tile list of vc2vi_sandy.luau from out/ny/tiles (minus drop.txt), nearest to the centre first."""
import glob, os, re
CX = 4500.0  # far out at sea (5850 3850, 5600 4250) the game kills the player after about 60 s; east edge is now x 5400
drop = set(open('D:/SANDY/out/ny/drop.txt').read().split()); rows = []
for f in glob.glob('D:/SANDY/out/ny/tiles/*.zdr'):
    n = os.path.basename(f)[:-4]; base, a, b = re.match(r'(vc2vi_ss_(\d+)_m(\d+))', n).groups()
    if base not in drop: rows.append((n, CX + (int(a) - 26) * 200, 4250.0 + (26 - int(b)) * 200))
rows.sort(key=lambda r: ((r[1] - 4300) ** 2 + (r[2] - 3850) ** 2, r[0]))
p = 'D:/SANDY/out/sandy_full.luau'; s = open(p, 'rb').read().decode('cp1252')
i = s.index('local TILES = {'); j = s.index('\n}', i) + 2
def block(s, name, body):  # replaces (or adds before AUTO_NAME) one generated table
    new = f'local {name} = {{\n{body}}}\n'
    if f'local {name} = {{\n' in s:
        a = s.index(f'local {name} = {{\n'); return s[:a] + new + s[s.index('\n}\n', a) + 3:]
    a = s.index('local AUTO_NAME'); return s[:a] + new + s[a:]
s = s[:i] + 'local TILES = {\n' + ''.join(f'    {{ "{n}", {x:.1f}, {y:.1f} }},\n' for n, x, y in rows) + '}' + s[j:]
det = [(n, *re.match(r'vc2vi_sd_(\d+)_m(\d+)', n).groups()) for n in (os.path.basename(f)[:-4] for f in glob.glob('D:/SANDY/out/ny/detail/*.zdr'))]
det = sorted((n, CX + (int(a) - 26) * 200, 4250.0 + (26 - int(b)) * 200) for n, a, b in det if f'vc2vi_ss_{a}_m{b}' not in drop)
s = block(s, 'DETAILS', ''.join(f'    {{ "{n}", {x:.1f}, {y:.1f} }},\n' for n, x, y in det)); print(len(det), 'detail')
far = []
for l in (open('D:/SANDY/out/far/list.txt') if os.path.exists('D:/SANDY/out/far/list.txt') else []):
    n, a, b, size, _ = l.split(); size = int(size); x = CX + (int(a) + .5) * size - 5300; y = 4250 + (int(b) + .5) * size + 5100
    for f in sorted(glob.glob(f'D:/SANDY/out/far/zdr/{n}.zdr') + glob.glob(f'D:/SANDY/out/far/zdr/{n}_[b-z].zdr')):
        far.append((os.path.basename(f)[:-4], x, y, n.replace('sarl', 'ss') if 'sarl' in n else ''))
s = block(s, 'FARS', ''.join(f'    {{ "{n}", {x:.1f}, {y:.1f}, "{h}" }},\n' for n, x, y, h in far))
have = {r[0][:15] if r[0][15:16] == '' else re.match(r'vc2vi_ss_\d+_m\d+', r[0]).group() for r in rows}; lit = []
for l in open('D:/SANDY/extract/hd/lights.txt'):  # GTA V's own prop lights
    q = l.split(); x, y, z = map(float, q[1:4])
    if f'vc2vi_ss_{int(x // 200)}_m{-int(y // 200)}' in have: lit.append((CX + x - 5300, 4250 + y + 5100, z - 28, *map(int, q[7:10]), float(q[11]), float(q[10])))
s = block(s, 'LIGHTS', ''.join('    { %.1f, %.1f, %.1f, %d, %d, %d, %.1f, %.2f },\n' % t for t in lit))
ins = []
for l in open('D:/SANDY/extract/int/lights.txt'):  # bank interior: always on; without the tree's fairy lights and the red alarm beams
    q = l.split(); x, y, z = map(float, q[1:4]); r, g, b = map(int, q[7:10])
    if float(q[11]) < .5 or (g < 20 and b < 20) or q[0].startswith('prop_cs'): continue
    ins.append((CX + x - 5300, 4250 + y + 5100, z - 28, r, g, b, float(q[11]), float(q[10])))
s = block(s, 'INSIDE', ''.join('    { %.1f, %.1f, %.1f, %d, %d, %d, %.1f, %.2f },\n' % t for t in ins))
print(len(ins), 'interior lights'); print(len(far), 'far,', len(lit), 'lights'); open(p, 'wb').write(s.encode('cp1252')); print(len(rows), 'tiles, first', rows[0])
