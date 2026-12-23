"""atlas.py: puts the many small textures of props and signs of one tile together on 1024 x 1024 sheets, so a tile needs a few materials
instead of hundreds. Works on the compressed 4x4 blocks: nothing is recompressed. Only triangles whose UVs stay inside one repeat move."""
import math, struct, os, sys
sys.path.insert(0, 'D:/VC2VI/pylib')
import numpy as np
VIRT = {}   # sheet name -> (w, h, levels, format, data), read by ny_build.embed_shared
SHEET, AREA = 1024, float(os.environ.get('ATLAS_AREA', 1e12 if os.environ.get('DISTANT') == '1' else 150))   # materials with less than AREA square metres in the tile
FAR = os.environ.get('DISTANT') == '1'   # far scenery: 64 pixels are enough

def to_bc1(d):
    """colour half of BC3 blocks as BC1 blocks (BC1 needs c0 > c1 for its four-colour mode)"""
    b = np.frombuffer(d, dtype=[('a', 'u8'), ('c0', '<u2'), ('c1', '<u2'), ('ix', '<u4')]); lo = b['c0'] < b['c1']
    o = np.empty(len(b), dtype=[('c0', '<u2'), ('c1', '<u2'), ('ix', '<u4')])
    o['c0'] = np.maximum(b['c0'], b['c1']); o['c1'] = np.minimum(b['c0'], b['c1'])
    o['ix'] = np.where(b['c0'] == b['c1'], 0, np.where(lo, b['ix'] ^ 0x55555555, b['ix'])); return o.tobytes()

def to_bc3(d):
    """BC1 blocks as BC3 blocks; index 3 of a c0 <= c1 block is a hole"""
    b = np.frombuffer(d, dtype=[('c0', '<u2'), ('c1', '<u2'), ('ix', '<u4')]); hole = b['c0'] <= b['c1']; a = np.zeros(len(b), 'u8')
    for k in range(16): a |= np.where(hole & (b['ix'] >> 2 * k & 3 == 3), np.uint64(1 << 3 * k), np.uint64(0))
    o = np.empty(len(b), dtype=[('a', '<u8'), ('c', '<u8')]); o['a'] = a << np.uint64(16) | np.uint64(255); o['c'] = np.frombuffer(d, '<u8'); return o.tobytes()

def mips(t, want):
    """block rows of every level: [(blocks across, blocks down, data)]"""
    w, h, levels, fmt, data = t; n, o, out = 8 if fmt == 71 else 16, 0, []
    for _ in range(levels):
        bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4); d = data[o:o + bw * bh * n]; o += len(d)
        if len(d) < bw * bh * n: break
        out.append((bw, bh, d if fmt == want else to_bc1(d) if want == 71 else to_bc3(d))); w, h = max(1, w // 2), max(1, h // 2)
    return out

def high(count, cell):
    """height of a sheet with this many pictures: a power of two"""
    h = cell
    while h < -(-count // (SHEET // cell)) * cell: h *= 2
    return h

def sheet(cells, cell, want):
    H = high(len(cells), cell)
    n = 8 if want == 71 else 16; per = SHEET // cell; levels = int(math.log2(cell)) - 1; out = bytearray()
    for L in range(levels):
        W = (SHEET >> L) // 4; c = (cell >> L) // 4; buf = bytearray(W * ((H >> L) // 4) * n)
        for i, m in enumerate(cells):
            bw, bh, d = m[min(L, len(m) - 1)]; x0, y0 = i % per * c, i // per * c
            for y in range(c):
                row = d[(y % bh) * bw * n:(y % bh + 1) * bw * n]; row = (row * (c // bw + 1))[:c * n]
                at = ((y0 + y) * W + x0) * n; buf[at:at + c * n] = row
        out += buf
    return SHEET, H, levels, want, bytes(out)

def cut(vs, tri, seen):
    """a triangle in pieces that stay inside one repeat of the texture: [(piece, (repeat u, repeat v))]"""
    polys = [list(tri)]
    for k in (6, 7):
        done = []
        for P in polys:
            lo, hi = min(vs[i][k] for i in P), max(vs[i][k] for i in P); m = math.floor(lo + .02) + 1
            while m < hi - .02:
                A, B = [], []
                for a, b in zip(P, P[1:] + P[:1]):
                    da, db = vs[a][k] - m, vs[b][k] - m; (A if da <= 0 else B).append(a)
                    if da == 0: B.append(a)
                    if da * db < 0:
                        e = (min(a, b), max(a, b), k, m)
                        if e not in seen:
                            f = (m - vs[e[0]][k]) / (vs[e[1]][k] - vs[e[0]][k]); seen[e] = len(vs); vs.append([x + (y - x) * f for x, y in zip(vs[e[0]], vs[e[1]])])
                        A.append(seen[e]); B.append(seen[e])
                if len(A) >= 3: done.append(A)
                P = B; m += 1
                if len(P) < 3: break
            if len(P) >= 3: done.append(P)
        polys = done
    out = []
    for P in polys:
        s = [math.floor(sum(vs[i][k] for i in P) / len(P)) for k in (6, 7)]
        out += [((P[0], P[k], P[k + 1]), s) for k in range(1, len(P) - 1)]
    return out

def pack(mats, load):
    """mats: {(diffuse, normal, cut): (verts, tris)}; load(name, limit) -> (w, h, levels, format, data) or None"""
    out, todo = {}, []; seen_t = {}; load0 = load
    def load(n, limit):
        if (n, limit) not in seen_t: seen_t[n, limit] = load0(n, limit)
        return seen_t[n, limit]
    def keep(key, verts, tris):
        a = out.setdefault(key, ([], [])); r = {}
        for t in tris:
            for i in t:
                if i not in r: r[i] = len(a[0]); a[0].append(verts[i])
            a[1].append(tuple(r[i] for i in t))
    for key, (verts, tris) in mats.items():
        area = 0.0
        for t in tris:
            a, b, c = (verts[i] for i in t); u = [b[k] - a[k] for k in range(3)]; w = [c[k] - a[k] for k in range(3)]
            area += math.sqrt((u[1] * w[2] - u[2] * w[1]) ** 2 + (u[2] * w[0] - u[0] * w[2]) ** 2 + (u[0] * w[1] - u[1] * w[0]) ** 2) / 2
            if area > AREA: break
        if area > AREA: keep(key, verts, tris); continue
        t = load(key[0], (64 if area < 2000 else 128) if FAR else 128 if '~' in key[0] or area < 60 else 256)
        if t is None or t[3] not in (71, 77) or max(t[0], t[1]) > 256: keep(key, verts, tris); continue
        spans = [max(max(verts[i][k] for i in q) - min(verts[i][k] for i in q) for k in (6, 7)) for q in tris]
        if sum((x + 1) ** 2 for x in spans) > (4 if FAR else 9) * len(tris) + 400: keep(key, verts, tris); continue   # too many repeats: cutting costs more
        vs, good = list(verts), []; seen = {}
        for q in tris: good += cut(vs, q, seen)
        todo.append((key, vs, good, t))
    pages = {}
    # one texture once, whatever its normal map
    for key, verts, good, t in sorted(todo, key=lambda q: q[0]):
        g = (key[2], 64 if max(t[0], t[1]) <= 64 else 128 if max(t[0], t[1]) <= 128 else 256); L = pages.setdefault(g, [{}]); per = (SHEET // g[1]) ** 2
        at = next(((p, d[key[0]]) for p, d in enumerate(L) if key[0] in d), None)
        if at is None:
            if len(L[-1]) >= per: L.append({})
            L[-1][key[0]] = (len(L[-1]), t); at = (len(L) - 1, L[-1][key[0]])
        p, (i, _) = at; cell = g[1]; x0, y0 = i % (SHEET // cell) * cell, i // (SHEET // cell) * cell; w, h = t[0], t[1]
        vs, ts = out.setdefault((f'zatlas_{g[0]}_{cell}_{p}', '-', g[0]), ([], [])); r = {}
        for q, s in good:
            n = []
            for v in q:
                k = (v, s[0], s[1])
                if k not in r:
                    e = list(verts[v]); r[k] = len(vs)
                    e[6] = (x0 + min(max((e[6] - s[0]) * w, .5), w - .5)) / SHEET; e[7] = (y0 + min(max((e[7] - s[1]) * h, .5), h - .5)) / SHEET; vs.append(e)
                n.append(r[k])
            ts.append(tuple(n))
    VIRT.clear()
    for g, L in pages.items():
        for p, d in enumerate(L):
            for e in out[f'zatlas_{g[0]}_{g[1]}_{p}', '-', g[0]][0]: e[7] *= SHEET / high(len(d), g[1])
            VIRT[f'zatlas_{g[0]}_{g[1]}_{p}'] = sheet([mips(t, 77 if g[0] else 71) for _, t in d.values()], g[1], 77 if g[0] else 71)
    return out
