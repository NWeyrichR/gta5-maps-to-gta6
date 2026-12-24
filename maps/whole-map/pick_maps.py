"""pick_maps.py: out/region_all.txt (cwx region) -> extract/maps/<district>.txt, the maps of the single player world by district.
Taken: every map that the original archives (x64a..x64w.rpf) hold. GTA Online's additions are only in its own packs; names are no help ("sm" is Santa Monica AND Smuggler's Run).
Left out: maps a script switches on (flag 1), except those the present map already uses, and the prologue. They are listed in out/maps_script.txt with their district."""
import re, os, collections
R = collections.defaultdict(list)
for l in open('D:/GTAV/out/region_all.txt', encoding='utf-8'):
    m = re.search(r'^(\S+) (.*) flags (\d+) content (\d+) parent (\S+) n (\d+)', l)
    if m: R[m[1]].append(m.groups()[1:])
old = set()
for k in range(9): old |= {x.strip() for x in open(f'D:/SANDY/extract/maps{k}.txt') if x.strip()}
D, script, online = collections.defaultdict(list), [], 0
for n, v in sorted(R.items()):
    b = [x for x in v if re.match(r'x64\w\.rpf', x[0])]
    if not b and n not in old: online += 1; continue
    p = (b or v)[0]; q = re.search(r'gta5\\([^\\]+)\\([^\\]+)', p[0]); d = q[2].replace('.rpf', '') if q and q[1] != 'interiors' else 'interiors' if q else 'other'
    if q and q[1] == '_prologue': continue
    if int(p[1]) & 1 and n not in old: script.append((d, n)); continue
    D[d].append((n, int(p[4])))
os.makedirs('D:/GTAV/extract/maps', exist_ok=True)
for d, v in sorted(D.items()):
    open(f'D:/GTAV/extract/maps/{d}.txt', 'w', newline='\n').write('\n'.join(n for n, _ in v) + '\n'); print(f'{d:16} {len(v):5} maps {sum(k for _, k in v):7} entities', sum(n in old for n, _ in v), 'in the present map')
open('D:/GTAV/out/maps_script.txt', 'w', newline='\n').write('\n'.join(' '.join(x) for x in sorted(script)) + '\n')
print('total', sum(map(len, D.values())), 'maps', sum(k for v in D.values() for _, k in v), 'entities; Online', online, 'switched by scripts', len(script), 'present ones missing', len(old - {n for v in D.values() for n, _ in v}))
