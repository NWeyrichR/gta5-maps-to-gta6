"""make_animals.py: out/scenarios.txt (GTA V's scenario points) -> out/phase1/lib/vc2vi_animals_data.luau: where which kind of animal lives.
Points of one kind that lie closer together than its spacing are thinned out."""
import math, collections
KIND = {'WORLD_RABBIT': ('rabbit', 45), 'WORLD_COYOTE': ('coyote', 90), 'WORLD_MOUNTAIN_LION': ('panther', 220), 'WORLD_COW': ('cow', 9), 'WORLD_DEER': ('deer', 25), 'WORLD_GULL': ('gull', 7),
        'WORLD_RATS': ('rat', 40), 'WORLD_PIG': ('pig', 6), 'WORLD_CAT': ('cat', 40), 'WORLD_HEN': ('hen', 4), 'WORLD_DOG_SITTING_ROTT': ('rottweiler', 30), 'WORLD_DOG_BARKING_ROTT': ('rottweiler', 30),
        'WORLD_DOG_SITTING_SHEP': ('shepherd', 30), 'WORLD_DOG_BARKING_SHEP': ('shepherd', 30), 'WORLD_DOG': ('retriever', 30), 'WORLD_BOAR': ('boar', 20), 'WORLD_CROW': ('crow', 8), 'WORLD_CHICKENHAWK': ('hawk', 40)}
kept = collections.defaultdict(list)
for line in open('D:/SANDY/out/scenarios.txt'):
    p = line.split(); hit = [k for k in KIND if p[0].startswith(k)]
    if not hit: continue
    kind, gap = KIND[max(hit, key=len)]; x, y, z, h = map(float, p[1:5])
    if all(math.hypot(x - a[0], y - a[1]) > gap for a in kept[kind]): kept[kind].append((x, y, z, h, int(p[5]), int(p[6])))
out = ['-- written by tools/make_animals.py: { kind, x, y, z, heading, from hour, to hour }', 'return {']
out += [f'{{"{k}",{x:.1f},{y:.1f},{z:.1f},{h:.0f},{a},{b}}},' for k, l in kept.items() for x, y, z, h, a, b in l]
open('D:/SANDY/out/phase1/lib/vc2vi_animals_data.luau', 'w').write('\n'.join(out + ['}\n']))
print({k: len(v) for k, v in kept.items()})
