"""Lists stock distant light pairs whose streaming box covers the island, script groups first."""
import json, struct, sys, collections
sys.path.insert(0, 'D:/VC2VI/tools')
from carve_meta import inflate_at
from meta7a import Meta
I = (1400, 3000, 5400, 5700)  # our island, x0 y0 x1 y1
f = open('C:/Users/nic/Documents/GTAVI/levels.rpf', 'rb'); D = {}; O = []
for l in open('D:/VC2VI/out/lodscan.jsonl'):
    r = json.loads(l)
    try: s, _ = inflate_at(f, r['at'] + 16); m = Meta(s)
    except Exception: continue
    b = next(b for b in m.blocks if b['hash'] == 0xd3593fa6); w = m.data(b['ptr'], b['size'])
    q = lambda o: struct.unpack_from('<Q', w, o)[0]
    e = struct.unpack_from('<2f', w, 144) + struct.unpack_from('<2f', w, 160); c = struct.unpack_from('<2f', w, 176) + struct.unpack_from('<2f', w, 192)
    O.append(dict(at='%x' % r['at'], k='LOD' if r['lod'] else 'DIST', n=r['dist'].get('01166164') or r['lod'].get('34df9828'), f=struct.unpack_from('<2I', w, 128), key=q(16), parent=q(40), group=q(72), e=[round(v) for v in e], c=[round(v) for v in c], cat=struct.unpack_from('<H', w, 960)[0]))
json.dump([{**o, 'key': '%016x' % o['key'], 'parent': '%016x' % o['parent'], 'group': '%016x' % o['group']} for o in O], open('D:/VC2VI/out/lodlist.json', 'w'))
P = {o['key']: o for o in O}
cov = lambda o: o['e'][0] <= I[0] and o['e'][1] <= I[1] and o['e'][2] >= I[2] and o['e'][3] >= I[3]
hit = lambda o: o['e'][0] < I[2] and o['e'][1] < I[3] and o['e'][2] > I[0] and o['e'][3] > I[1]
print('total', len(O), 'groups', collections.Counter('%x' % o['group'] for o in O if o['group']).most_common(12))
print('cover', collections.Counter((o['k'], o['f']) for o in O if cov(o)), 'touch', collections.Counter((o['k'], o['f']) for o in O if hit(o)))
for o in sorted((o for o in O if o['k'] == 'LOD' and hit(o)), key=lambda o: (not cov(o), o['n']))[:14]:
    p = P.get(o['parent']); print(o['at'], o['n'], o['f'], o['e'], o['c'], '%x' % o['group'], '| parent', p and (p['at'], p['n'], p['f'], p['e'], p['cat'], cov(p)))
