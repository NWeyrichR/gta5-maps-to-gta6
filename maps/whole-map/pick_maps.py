"""pick_maps.py: out/region_all.txt (cwx region) -> out/maps_all.txt, the maps of the single player world. Left out: GTA Online's replacements and additions, and maps a script switches on, except those the present map already uses (their normal state)."""
import re, collections
ONLINE = set('hei lr xm xm3 apa gr m23 m24 m25 m26 p26 ch sf xs ba bkr ex imp sm vw h4 tr sum reh mp hw1mp'.split())
R = {}
for l in open('D:/GTAV/out/region_all.txt', encoding='utf-8'):
    m = re.search(r'^(\S+) (.*) flags (\d+) content (\d+) parent (\S+) n (\d+) grass (\d+) cars (\d+)(.*)', l)
    if m: R.setdefault(m[1], []).append(m.groups()[1:])
old = set()
for k in range(9): old |= {x.strip() for x in open(f'D:/SANDY/extract/maps{k}.txt') if x.strip()}
fam = lambda n: n.split('.')[0].split('_')[0]
take, script, left = [], [], collections.Counter()
for n, v in sorted(R.items()):
    if n in old: take.append(n)
    elif fam(n) in ONLINE: left[fam(n)] += 1
    elif int(v[0][1]) & 1: script.append(n)
    else: take.append(n)
open('D:/GTAV/out/maps_all.txt', 'w', newline='\n').write('\n'.join(take) + '\n'); open('D:/GTAV/out/maps_script.txt', 'w', newline='\n').write('\n'.join(script) + '\n')
print(len(R), 'maps, taken', len(take), 'entities', sum(int(R[n][0][4]) for n in take), 'left out', sum(left.values()), 'switched by scripts', len(script), 'old ones missing', len(old - set(R)))
print('families taken', dict(collections.Counter(map(fam, take)).most_common(70)))
print('scripts', ' '.join(script))
