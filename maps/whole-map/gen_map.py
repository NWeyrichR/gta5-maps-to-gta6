"""gen_map.py: the whole ported map as three of GTA VI's own map files -> out/maps/*.zmap. The game streams, swaps and drops everything by itself.

A stock chain of three map files that only load on request (flags 1, 3, 3; one prop each, on the sea bed) gives the names:
    near   (level 0): the full tiles (vc2vi_ss_*), each a child of its simple tile; and what stands alone: small things (sd), surroundings (saro)
    far    (level 1): the simple tiles (sarl), children of their 800 m block; shown where the full tile is not
    coarse (level 2): the blocks (sarc)
A child names its parent by its place in the parent's file (+0x5C). The stock prop stays as entity 0. The main script asks for the near file
(REQUEST_IPL_HASH) and the game brings the parents along. File names come from tools/namefor (out/map_names.txt: "key name")."""
import collections, glob, math, os, re, sys
sys.path.insert(0, 'D:/GTAV/tools')
from make_map import *
import area
R = 'D:/GTAV/out/'; NEAR, FARTHER, COARSE, DETAIL = 270.0, 1800.0, 14000.0, 190.0; LIFT = float(os.environ.get('VC2VI_LIFT', 0)); Z = 73.0 + LIFT   # LIFT: the whole map higher, to try the lake without the sea
_t = area.tiles(); AREA = (min(a for a, b in _t) * 200 - 1100.0, min(b for a, b in _t) * 200 + 9050.0, -400.0, max(a for a, b in _t) * 200 - 300.0, max(b for a, b in _t) * 200 + 9850.0, 1500.0)   # box of what is in them: the tiles and 300 m
LOADS = (-30000.0, -30000.0, -30000.0, 30000.0, 30000.0, 30000.0)
drop = set(open(R + 'ny/drop.txt').read().split())
at = lambda a, b, s=200: (4500 + (a + .5) * s - 5300, 4250 + (b + .5) * s + 5100, Z)
def parts(folder, kind):   # tile -> its files (a big tile has several: _b, _c ...)
    d = collections.defaultdict(list)
    for f in sorted(glob.glob(f'{R}{folder}/vc2vi_{kind}_*.zdr')):
        n = os.path.basename(f)[:-4]; m = re.match(rf'vc2vi_{kind}_(-?\d+)_m(\d+)', n)
        if f'vc2vi_ss_{m[1]}_m{m[2]}' not in drop: d[int(m[1]), -int(m[2])].append(n)
    return d
# +0x7F: which of the map's parents (0 = the only one, 255 = no parent); flag 4: part of a chain. As in 2989 stock maps; 255 with a parent crashes the game
level = lambda lv, kids=0, dist=0.0, parent=-1: ((0x48, 'I', 0x180094 if parent >= 0 or kids else 0x180090), (0x5C, 'h', parent), (0x5E, 'h', -1), (0x64, 'f', dist), (0x68, 'I', kids), (0x7E, 'B', lv), (0x7F, 'B', 0 if parent >= 0 else 255))
BASE = area.bases(); high = lambda t: (*at(*t)[:2], Z + BASE.get(t, 0.0))   # full tiles and small things: at the height of the land
ent = lambda n, p, lod, put: dict(name=n, p=p, lod=lod, put=put)
ss, sd = parts('ny/tiles', 'ss'), parts('ny/detail', 'sd'); wires = {t: [n for n in v if n.endswith('_w')] for t, v in ss.items()}; ss = collections.defaultdict(list, {t: q for t, v in ss.items() if (q := [n for n in v if not n.endswith('_w')])}); sar = collections.defaultdict(lambda: collections.defaultdict(list)); size = {}
for l in open(R + 'far/list.txt'):
    n, a, b, s, _ = l.split(); k = n.split('_')[1]; size[k] = int(s)
    for f in sorted(glob.glob(f'{R}far/zdr/{n}.zdr') + glob.glob(f'{R}far/zdr/{n}_[b-z].zdr')): sar[k][int(a), int(b)].append(os.path.basename(f)[:-4])
blk = lambda t: (t[0] // 4, t[1] // 4); simple = {t: v for t, v in sar['sarl'].items()}
# One chain of map files per square of 1600 m. While a map file loads the game makes one list of all its objects and plant lists in 256 KB, so 32768 is the most one file can hold
# (more: write to address 0 at 5235fd7); GTA VI's own files are small for that reason. The simple tiles and the blocks of every square stay loaded; its full tiles, small things and plants
# only while the camera is within MARGIN of it. What has no simpler version goes with the simple tiles, so it does not vanish. Water, wires and props go by where they are.
SIDE, MARGIN, MOST = 8, 800.0, 32000
reg = lambda t: (t[0] // SIDE, t[1] // SIDE); reg_b = lambda c: (c[0] // (SIDE // 4), c[1] // (SIDE // 4)); tile_of = lambda p: (math.floor((p[0] + 800) / 200), math.floor((p[1] - 9350) / 200))
regions = sorted({reg(t) for d in (ss, sd, simple, wires) for t, v in d.items() if v} | {reg_b(c) for k in ('sarc', 'saro') for c, v in sar[k].items() if v})
def region_at(t): q = reg(t); return q if q in SET else min(regions, key=lambda x: (x[0] - q[0]) ** 2 + (x[1] - q[1]) ** 2)
SET = set(regions); loose = collections.defaultdict(list)   # region -> what goes by its place
WATER = {'surface': (0xcd4709973b506cd2, 0xdb05214e, 289.0), 'volume': (0x3379f05dca9a6e90, 0x5068318c, 121.0)}   # GTA VI's own river pieces, 64 x 64 m, named by key only: key, joaat, distance as in lo_cnl_01_water
if os.path.exists(R + 'water.txt'):   # "surface|volume x y z" (the middle of a piece, the height of the water)
    for i, l in enumerate(q for q in open(R + 'water.txt') if q.strip()):
        kind, x, y, z = l.split(); k, j, lod = WATER[kind]; q = (float(x), float(y), float(z))
        loose[region_at(tile_of(q))].append(ent(f'water_{i}', q, lod, level(5) + ((0x20, 'Q', k), (0x44, 'I', j), (0x48, 'I', 0x180014))))
import make_props; VEG = os.environ.get('VC2VI_VEG', 'none'); _r = [int(x) for x in VEG.split(',')] if ',' in VEG else None   # only where the tiles were built without GTA V's pieces
_only = {(a, b) for a in range(_r[0], _r[1] + 1) for b in range(_r[2], _r[3] + 1)} if _r else None if VEG == 'all' else set()
for e in make_props.load(_only): loose[region_at(tile_of(e['p']))].append(e)   # GTA VI's fences, bins ... as ordinary entities
# GTA VI's plants in place of GTA V's (make_veg.py). VC2VI_VEG: none, all, or a0,a1,b0,b1 (tiles)
import make_map_veg, make_veg, make_cover; pn, pf = collections.defaultdict(list), collections.defaultdict(list)
if VEG != 'none':
    vn, vf, _ = make_veg.lists(_only, make_cover.load(_only) if os.environ.get('COVER', '1') == '1' else ()); place = []
    for l in vf: q = pf[region_at(l['t'])]; place.append(len(q)); q.append(l)
    for l in vn:
        if l['up'] >= 0: assert tuple(vf[l['up']]['t']) == tuple(l['t']); l['up'] = place[l['up']]
        pn[region_at(l['t'])].append(l)
def build(q):
    near, far, coarse, where, cwhere, lone = [], [], [], {}, {}, 0; mine = lambda d: sorted((t, v) for t, v in d.items() if v and reg(t) == q); blocks = lambda d: sorted((c, v) for c, v in d.items() if v and reg_b(c) == q)
    for c, names in blocks(sar['sarc']):
        kids = sum(len(v) for t, v in simple.items() if blk(t) == c)
        for i, n in enumerate(names):
            if i == 0: cwhere[c] = len(coarse) + 1   # entity 0 is the stock prop
            coarse.append(ent(n, at(*c, 800), COARSE, level(2, kids if i == 0 else 0, FARTHER)))
    for t, names in mine(simple):
        for i, n in enumerate(names):
            if i == 0: where[t] = len(far) + 1
            c = cwhere.get(blk(t), -1); far.append(ent(n, high(t), FARTHER if c > 0 else COARSE, level(1, len(ss.get(t, ())) if i == 0 else 0, NEAR, c)))
    for t, names in mine(ss):
        for n in names:
            if t in where: near.append(ent(n, high(t), NEAR, level(0, 0, 0.0, where[t])))
            else: far.append(ent(n, high(t), COARSE, level(5))); lone += 1   # no simple version: always there
    for t, names in mine(sd): near += [ent(n, high(t), DETAIL, level(5)) for n in names]
    for t, names in blocks(sar['saro']): far += [ent(n, at(*t, 800), COARSE, level(5)) for n in names]
    for t, names in mine(wires): near += [ent(n, high(t), 400.0, level(5) + ((0x48, 'I', 0x180014),)) for n in names]   # with the flag and the distance of GTA VI's own wires
    near += loose[q]
    for l in pn[q]: l['up'] += (1 + len(far)) if l['up'] >= 0 else 0   # +0x5C counts the parent file's entities first (the stock prop, the simple tiles), then its lists (read in the game: 23d0c70)
    return dict(near=near, far=far, coarse=coarse), lone
CHAINS = [(l[0], l[1], l[4], l[5], l[8], l[9]) for l in map(str.split, open(R + 'chains_ok.txt'))]   # map_chains.py, chain_test.py: key and offset of near, far, coarse
assert len(regions) <= len(CHAINS); OUT = R + 'maps_new/'; os.makedirs(OUT, exist_ok=True); [os.remove(f) for f in glob.glob(glob.escape(OUT) + '*.zmap')]; rowsm, tot, top, alone = [], collections.Counter(), collections.Counter(), 0
for i, q in enumerate(regions):
    E, lone = build(q); alone += lone; P = dict(near=pn[q], far=pf[q], coarse=[]); x0, y0 = q[0] * SIDE * 200 - 800.0, q[1] * SIDE * 200 + 9350.0; S = SIDE * 200.0; box = (x0 - 300, y0 - 300, -400.0, x0 + S + 300, y0 + S + 300, 1500.0); mid = (x0 + S / 2, y0 + S / 2)
    for n, k in enumerate(('near', 'far', 'coarse')):
        h, off = CHAINS[i][2 * n], int(CHAINS[i][2 * n + 1], 16); kk, nm = open(R + 'names/' + h).read().rstrip('\n').split(' ', 1); assert kk == h and mm3_64(nm) == int(h, 16), nm
        assert len({e['name'] for e in E[k]}) == len(E[k]); c = 1 + len(E[k]) + len(P[k]); assert c <= MOST, (q, k, c); hide = (*mid, -300.0) if i else None
        if P[k]: f, d, g = make_map_veg.write(off, E[k], P[k], LOADS, box, k, hide); tot['lists ' + k] += make_map_veg.check(d, g)[0]
        else: d = write_map(stock_page(off), E[k], LOADS, box, hide=hide); Meta(d); f = pack(3, d)
        open(OUT + nm + '.zmap', 'wb').write(f); tot[k] += len(E[k]); tot['KB ' + k] += len(f) >> 10; top[k] = max(top[k], c); half = S / 2 + MARGIN
        if k == 'near': rowsm.append(f'map {h} {mid[0]:.0f} {mid[1]:.0f} 0 {half:.0f} {half:.0f} 6000 {math.hypot(half, half, 3000):.0f}')
        else: rowsm.append(f'map {h}')
old = glob.glob(glob.escape(R + 'maps/') + '*.zmap'); os.makedirs(R + 'maps', exist_ok=True); [os.remove(f) for f in old]; [os.rename(f, R + 'maps/' + os.path.basename(f)) for f in glob.glob(glob.escape(OUT) + '*.zmap')]   # only when all of them could be written
open(R + 'phase_beach/vc2vi_maps.txt', 'w', newline='\n').write('\n'.join(rowsm) + '\n'); print('regions', len(regions), 'near', tot['near'], 'entities', dict(tot), 'most in one file', dict(top)); cwhere = sar['sarc']; lone = alone
print('tiles', len(ss), 'without a simple version', lone, 'detail', len(sd), 'simple', len(simple), 'blocks', len(cwhere))
# What carries the player: the game gives scenery from a map file no physics, so the main script puts the same piece there once more, unseen, close to the player.
solid = lambda folder, n: os.path.exists(f'{R}{folder}/bounds/{n}.zbn')
rows = [(n, high(t), 100, 1) for t, v in sorted(ss.items()) for n in v if solid('ny', n)] + [(n, high(t), 100, 2) for t, v in sorted(simple.items()) for n in v if solid('far', n)]
rows += [(n, at(*t, 800), 400, 3) for t, v in sorted(sar['saro'].items()) for n in v if solid('far', n)]
open(R + 'phase1/lib/vc2vi_solid.luau', 'w', newline='\n').write('return { -- name, x, y, height, half size, 1 full tile 2 simple tile 3 surroundings\n' + ''.join(f'{{"{n}",{q[0]:.0f},{q[1]:.0f},{q[2]:.0f},{h},{k}}},\n' for n, q, h, k in rows) + '}\n'); print('solid pieces', len(rows))
