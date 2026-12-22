"""Stock light pairs whose own box already covers our lamps (the game culls a whole file by the box in its own table, which a loose file cannot change)."""
import json, struct, sys, zlib
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, 'D:/VC2VI/tools')
def one(j):
    import make_lodlights as M
    from meta7a import Meta
    from carve_meta import inflate_at
    with open('C:/Users/nic/Documents/GTAVI/levels.rpf', 'rb') as f: s = inflate_at(f, j['at'] + 16)[0]
    r = M.root_of(Meta(s)); q = lambda o, f: struct.unpack_from('<' + f, r, o)
    d = q(656 + 8, 'H')[0]; l = q(496 + 8, 'H')[0]
    return dict(at=j['at'], key='%016x' % q(16, 'Q')[0], parent='%016x' % q(40, 'Q')[0], flags=q(128, '2I') , group='%016x' % q(72, 'Q')[0], n=d or l, dist=bool(d), box=[round(v) for o in (176, 192) for v in q(o, '3f')], cat=q(656 + 304, 'H')[0], other=q(208 + 8, 'H')[0])
if __name__ == '__main__':
    import make_lodlights as M
    L = M.lamps('D:/VC2VI/extract/ny2/hd/lights.txt'); lo = [min(l['p'][k] for l in L) for k in range(3)]; hi = [max(l['p'][k] for l in L) for k in range(3)]; print('ours', [round(v) for v in lo + hi])
    J = [json.loads(l) for l in open('D:/VC2VI/out/lodscan.jsonl')]
    with ProcessPoolExecutor(6) as p: A = list(p.map(one, J, chunksize=60))
    json.dump(A, open('D:/VC2VI/out/lodboxes.json', 'w')); K = {a['key']: a for a in A}
    print(len(A), 'files;', sum(a['dist'] for a in A), 'dist')
    def gap(a): return max(max(a['box'][k] - lo[k], hi[k] - a['box'][3 + k], 0) for k in range(2))
    R = sorted((max(gap(a), gap(K[a['parent']])), a['n'], a['at'], K[a['parent']]['at'], a['key'], a['parent'], a['box'], K[a['parent']]['box'], K[a['parent']]['cat'], a['group'], a['flags']) for a in A if not a['dist'] and a['parent'] in K)
    for x in R[:12]: print(x[0], 'm short,', x[1], 'lamps, LOD', hex(x[2]), 'DIST', hex(x[3]), x[4], x[5], 'box', x[6], x[7], 'cat', x[8], 'group', x[9], x[10])
