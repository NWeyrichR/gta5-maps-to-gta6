"""merge_lights.py: lamps of all export parts -> extract/hd/lights.txt (outdoors, lit at night) and extract/int/lights.txt (rooms and tunnels, always lit).
Only lamps inside the playable tiles; the same lamp once."""
import glob, os
core = {tuple(map(int, l.split())) for l in open('D:/SANDY/out/ny/tiles_core.txt')}; seen, out, ins = set(), [], []
for f in sorted(glob.glob('D:/SANDY/extract/hd[0-9]/lights.txt')):
    for l in open(f):
        q = l.split(); x, y, z = map(float, q[1:4]); k = (round(x, 1), round(y, 1), round(z, 1))
        if k in seen or (int(x // 200), int(y // 200)) not in core or float(q[10]) <= 0 or float(q[11]) <= .3: continue
        seen.add(k); (ins if q[0].startswith('v_') or 'tunnel' in q[0] and q[0].endswith('_int') else out).append(l)
for k, L in (('hd', out), ('int', ins)): os.makedirs(f'D:/SANDY/extract/{k}', exist_ok=True); open(f'D:/SANDY/extract/{k}/lights.txt', 'w').writelines(L)
print(len(out), 'outdoors', len(ins), 'always lit')
