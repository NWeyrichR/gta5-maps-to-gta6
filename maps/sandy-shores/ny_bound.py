"""ny_bound.py <tile_x> <tile_y> <out.zbn> [zbase]: static collision (RSC8 v47) of one tile, from its opaque render mesh.
Layout after AmericasM collision/write.rs, filter and material from stock bounds (extract/zbn)."""
import math, struct, sys, zlib
sys.path.insert(0, 'D:/SANDY/tools')
import ny_build as nb, zdr
FILTER = (0x3E, 0, 0x7F33E40, 0x20)
import os
FLAG41 = os.environ.get('B41', '1') == '1'; OLD_W = os.environ.get('BW') == '1'  # stock matrices end in 0
if os.environ.get('BF') == '2': FILTER = (2, 0, 0x610000, 0)
MATERIAL = 0x74CE  # most used by solid stock bounds
MARGIN, D1 = 0.005, struct.unpack('<f', struct.pack('<I', 1))[0]
SKIP = ('hedge', 'bush', 'tree', 'plant', 'grass', 'wire', 'cable', 'leaf', 'light_glow')
GROUND = ('snow_ground', 'snow_hedge_007')  # snow banks: the only ground there, though cut out / named hedge
FENCE = ('fnclink', 'fence', 'chainlink', 'railing')
MAX_TRIS = 7000

def box(ps): return [min(p[k] for p in ps) for k in range(3)], [max(p[k] for p in ps) for k in range(3)]
def merge(bs): return [min(b[0][k] for b in bs) for k in range(3)], [max(b[1][k] for b in bs) for k in range(3)]
def mid(b): return [(b[0][k] + b[1][k]) / 2 for k in range(3)]
def radius(b): return math.dist(*b) / 2

class Out:
    def __init__(s): s.b = bytearray()
    def alloc(s, n):
        s.b.extend(bytes((-len(s.b)) % 16)); a = len(s.b); s.b.extend(bytes(n)); return a
    def ptr(s, at, to): struct.pack_into('<Q', s.b, at, 0x50000000 | to)
    def v4(s, at, v, w): struct.pack_into('<4f', s.b, at, *v, w)
    def put(s, fmt, at, *v): struct.pack_into('<' + fmt, s.b, at, *v)

def partition(el, first, nodes, leaf):
    """el: [(shape, box, centre)], depth first; returns the elements in tree order"""
    b = merge([e[1] for e in el])
    if len(el) <= leaf:
        nodes.append((b, first, len(el))); return el
    here = len(nodes); nodes.append(None)
    ax = max(range(3), key=lambda k: max(e[2][k] for e in el) - min(e[2][k] for e in el))
    el = sorted(el, key=lambda e: e[2][ax]); h = len(el) // 2
    r = partition(el[:h], first, nodes, leaf) + partition(el[h:], first + h, nodes, leaf)
    nodes[here] = (b, len(nodes) - here, 0)  # an inner node skips its subtree on a miss
    return r

def tree(o, fr, nodes, spare=0):
    b, step, c = fr; t = o.alloc(112); a = o.alloc(16 * (len(nodes) + spare))
    o.v4(t, b[0], D1); o.v4(t + 16, b[1], MARGIN); o.v4(t + 32, c, MARGIN / 2)
    o.v4(t + 48, [1 / x for x in step], 65534 / MARGIN); o.v4(t + 64, step, MARGIN / 65534)
    o.ptr(t + 80, a); o.put('II', t + 88, len(nodes), len(nodes) + spare)
    cl = lambda v: max(-32768, min(32767, int(v)))
    for i, (nbx, idx, cnt) in enumerate(nodes):
        lo = [cl(math.floor((nbx[0][k] - MARGIN - c[k]) / step[k]) - 1) for k in range(3)]
        hi = [cl(math.ceil((nbx[1][k] + MARGIN - c[k]) / step[k]) + 1) for k in range(3)]
        o.put('6hHH', a + 16 * i, *lo, *hi, idx, cnt)
    return t

def common(o, at, kind, b):
    o.b[at + 16], o.b[at + 17] = kind, 1; o.put('f', at + 20, radius(b))
    o.v4(at + 32, b[1], MARGIN); o.v4(at + 48, b[0], D1); o.v4(at + 64, mid(b), 0); o.v4(at + 80, mid(b), 0); o.v4(at + 96, (1, 1, 1), 1)

def child(o, at, verts, tris, mats=None):
    """mats: a material (u64) for every triangle; None = MATERIAL for all"""
    b = box(verts); b = ([x - MARGIN for x in b[0]], [x + MARGIN for x in b[1]]); step = [(b[1][k] - b[0][k]) / 65534 for k in range(3)]; c = mid(b); fr = (b, step, c)
    el = []
    for k_, t in enumerate(tris):
        tb = box([verts[i] for i in t]); el.append((t, tb, mid(tb), mats[k_] if mats else MATERIAL))
    nodes = []; el = partition(el, 0, nodes, 4); common(o, at, 5, b)
    f = o.alloc(16 * len(el)); edges = {}
    for i, (t, _, _, _) in enumerate(el):
        o.put('4x3H3H', f + 16 * i, *t, 0xFFFF, 0xFFFF, 0xFFFF)
        for j in range(3):
            p, q = t[j], t[(j + 1) % 3]; fld = f + 16 * i + 10 + 2 * j; other = edges.pop((q, p), None)
            if other: o.put('H', fld, other[0]); o.put('H', other[1], i)
            else: edges.setdefault((p, q), (i, fld))
    o.ptr(at + 136, f); o.v4(at + 144, step, MARGIN / 65534); o.v4(at + 160, c, MARGIN / 2)
    v = o.alloc(6 * len(verts) + 16)
    for i, p in enumerate(verts): o.put('3h', v + 6 * i, *[max(-32767, min(32767, round((p[k] - c[k]) / step[k]))) for k in range(3)])
    o.ptr(at + 176, v); o.put('I', at + 132, len(verts)); o.put('III', at + 208, len(verts), len(tris), 0x10000)
    ms = list(dict.fromkeys(e[3] for e in el)); assert len(ms) < 256; m = o.alloc(max(32, 8 * len(ms))); o.put(f'{len(ms)}Q', m, *ms); o.ptr(at + 240, m)
    x = o.alloc(len(tris)); num = {v: i for i, v in enumerate(ms)}; o.b[x:x + len(el)] = bytes(num[e[3]] for e in el); o.ptr(at + 280, x); o.b[at + 288] = len(ms)
    if FLAG41: o.b[at + 17] = 0x41  # every stock mesh child has it
    o.ptr(at + 304, tree(o, fr, nodes)); return b

def write(parts, filters=None, mats=None):
    n = len(parts); assert 1 <= n <= 16, n
    o = Out(); root = o.alloc(176); o.ptr(8, o.alloc(48)); ch = o.alloc(336 * n); rf = o.alloc(8 * n); tr = o.alloc(64 * n); fl = o.alloc(16 * n)
    o.ptr(112, rf); o.ptr(120, tr); o.ptr(128, tr); o.ptr(136, fl); o.put('HHI', 152, n, n, 5); bs = []
    for i, (v, t) in enumerate(parts):
        o.ptr(rf + 8 * i, ch + 336 * i); o.put('4I', fl + 16 * i, *(filters[i] if filters else FILTER))
        for k in range(3): o.put('f', tr + 64 * i + 20 * k, 1.0)
        if not OLD_W: pass
        else: o.put('f', tr + 64 * i + 60, 1.0)
        bs.append(child(o, ch + 336 * i, v, t, mats[i] if mats else None))
    b = merge(bs); common(o, 0, 6, b)
    if n > 5:
        nodes = []; el = partition([(i, x, mid(x)) for i, x in enumerate(bs)], 0, nodes, 1)
        nodes = [(nb_, el[i][0], c) if c == 1 else (nb_, i, c) for nb_, i, c in nodes]
        o.ptr(160, tree(o, (b, [(b[1][k] - b[0][k]) / 65534 for k in range(3)], mid(b)), nodes, 2))
    o.b.extend(bytes((-len(o.b)) % 16)); return bytes(o.b)

def main():
    tx, ty, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    size, mesh = int(os.environ.get('SIZE', 200)), os.environ.get('MESH', f'D:/SANDY/extract/hd?/tiles/{tx}_{ty}.txt')
    big = float(os.environ.get('MIN_AREA', 0))  # far versions: only the big triangles (terrain, roads, walls), ground materials whole
    import area; up_by = area.bases().get((tx, ty), 0.0) if size == 200 else 0.0   # as ny_build.py
    mats, _ = nb.read_tile(mesh, tx * size, ty * size, size, 101.0 + up_by)
    ids, verts, tris, up, bush = {}, [], [], 0, []; area = {}
    for (dif, nrm, cut), (vs, ts) in mats.items():
        if nrm.startswith('T:') or any(k in dif.lower() for k in FENCE) or 'grass' in dif.lower() and not cut: pass  # terrain is always solid, and so are wire fences
        elif not any(k in dif.lower() for k in GROUND) and not (any(k in dif.lower() for k in ('hedge', 'snowbush')) and not cut) and (cut or any(k in dif.lower() for k in SKIP)): continue
        for t in ts:
            q = []
            for i in t:
                k = tuple(round(x, 3) for x in vs[i][:3])
                if k not in ids: ids[k] = len(verts); verts.append(k)
                q.append(ids[k])
            if len(set(q)) < 3: continue
            a, b, c = (verts[i] for i in q); u = [b[k] - a[k] for k in range(3)]; w = [c[k] - a[k] for k in range(3)]
            nr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
            if nr[0] ** 2 + nr[1] ** 2 + nr[2] ** 2 < 1e-10: continue
            if big and not any(k in dif.lower() for k in ('ground', 'road')) and math.hypot(*nr) / 2 < big: continue
            nv = [sum(vs[i][3 + k] for i in t) for k in range(3)]; up += 1 if sum(x * y for x, y in zip(nr, nv)) > 0 else -1
            tris.append(tuple(q))
            if not nrm.startswith('T:'): area[tris[-1]] = math.sqrt(sum(n * n for n in nr)) / 2
    full = len(tris)  # litter, pebbles, nuts and bolts: their tiny triangles hold nobody, but fill the file (at most 16 children of 65535)
    for least in (.002, .004, .008, .015, .03, .06):
        if len(tris) <= 220000: break
        tris = [t for t in tris if area.get(t, 9) >= least]
    if len(tris) < full: print(f'{tx},{ty}: {full} -> {len(tris)} triangles, those under {least} m2 left out')
    if not tris: print('no solid triangles'); return
    if up < 0: tris = [(a, c, b) for a, b, c in tris]
    todo, done = [tris], []
    cap = max(MAX_TRIS, len(tris) // 8)
    while todo:  # halve along the longer side until every child is small enough
        t = todo.pop()
        if len(t) <= cap: done.append(t); continue
        cen = [[sum(verts[i][k] for i in x) for k in range(2)] for x in t]; ax = max((0, 1), key=lambda k: max(c[k] for c in cen) - min(c[k] for c in cen))
        o = sorted(range(len(t)), key=lambda i: cen[i][ax]); h = len(o) // 2; todo += [[t[i] for i in o[:h]], [t[i] for i in o[h:]]]
    parts = []
    for t in done:
        r = {}; parts.append(([], []))
        for x in t:
            for i in x:
                if i not in r: r[i] = len(r); parts[-1][0].append(verts[i])
            parts[-1][1].append(tuple(r[i] for i in x))
    data = zdr.rsc8_loose(47, write(parts), b''); raw = zlib.decompress(data[16:], -15); z = zlib.compressobj(0, zlib.DEFLATED, -15)
    data = data[:16] + z.compress(raw) + z.flush()  # stored: vise-vfs wants the file at least as long as its pages
    open(out + '.tmp', 'wb').write(data); os.replace(out + '.tmp', out)  # an interrupted run leaves no half file
    print(f'{tx},{ty}: {len(tris)} tris, {len(parts)} children, winding {up:+d}, {len(data) / 1024:.0f} KiB')
if __name__ == '__main__': main()
