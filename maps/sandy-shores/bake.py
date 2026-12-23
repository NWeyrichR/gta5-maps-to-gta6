"""bake.py: one picture per far tile with GTA V's ground layers already mixed. The dithered layers of terrain_layers() turn into whole triangles
with hard edges once their mips are small; a baked picture stays smooth and needs one material instead of up to 20. Seen from above (x, y)."""
import math, struct, sys
sys.path.insert(0, 'D:/VC2VI/pylib')
import numpy as np

def decode(data, w, h, fmt):
    """BC1 / BC3 colour as h x w x 3 floats (0..1)"""
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4); n = bw * bh
    b = np.frombuffer(data[:n * (8 if fmt == 71 else 16)], dtype=([] if fmt == 71 else [('a', '<u8')]) + [('c0', '<u2'), ('c1', '<u2'), ('ix', '<u4')])
    c = lambda q: np.stack([(q >> 11) / 31, (q >> 5 & 63) / 63, (q & 31) / 31], 1)
    p, q = c(b['c0']), c(b['c1']); four = ((b['c0'] > b['c1']) | (fmt != 71))[:, None]
    pal = np.stack([p, q, np.where(four, (2 * p + q) / 3, (p + q) / 2), np.where(four, (p + 2 * q) / 3, (p + q) / 2)], 1)
    t = pal[np.arange(n)[:, None], b['ix'][:, None] >> (2 * np.arange(16, dtype='u4')) & 3]
    return t.reshape(bh, bw, 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 3)[:h, :w]

def encode(im):
    """h x w x 3 floats as BC1 (four-colour blocks)"""
    h, w = im.shape[:2]
    if h < 4 or w < 4: im = np.tile(im, (-(-4 // h), -(-4 // w), 1))[:max(4, h), :max(4, w)]; h, w = im.shape[:2]
    b = im.reshape(h // 4, 4, w // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3); m = b.mean(1, keepdims=True); d = b - m
    ax = np.einsum('nij,nik->njk', d, d) @ np.ones(3); ax += 1e-6
    for _ in range(3): ax = np.einsum('njk,nk->nj', np.einsum('nij,nik->njk', d, d), ax) + 1e-9
    ax /= np.linalg.norm(ax, axis=1, keepdims=True); t = np.einsum('nij,nj->ni', d, ax); lo, hi = t.min(1, keepdims=True), t.max(1, keepdims=True); s = (hi - lo) / 32
    q = lambda e: (np.rint(np.clip(e, 0, 1) * (31, 63, 31)).astype('u4') * np.array([2048, 32, 1], 'u4')).sum(1).astype('u2')
    A, B = q(m[:, 0] + ax * (hi - s)), q(m[:, 0] + ax * (lo + s)); c0, c1 = np.maximum(A, B), np.minimum(A, B)
    c = lambda q: np.stack([(q >> 11) / 31, (q >> 5 & 63) / 63, (q & 31) / 31], 1); P, Q = c(c0), c(c1)
    pal = np.stack([P, Q, (2 * P + Q) / 3, (P + 2 * Q) / 3], 1); ix = ((b[:, :, None] - pal[:, None]) ** 2).sum(3).argmin(2).astype('u4'); ix[c0 == c1] = 0
    o = np.empty(len(b), dtype=[('c0', '<u2'), ('c1', '<u2'), ('ix', '<u4')]); o['c0'], o['c1'] = c0, c1; o['ix'] = (ix << 2 * np.arange(16, dtype='u4')).sum(1, dtype='u4'); return o.tobytes()

def sample(im, u, v):
    """bilinear, repeating"""
    h, w = im.shape[:2]; x, y = (u % 1) * w - .5, (v % 1) * h - .5; x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    g = lambda a, b: im[b % h, a % w]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy

def bake(mats, load, name, virt):
    """takes the ground materials ("T:...") out of mats; returns (texture name, verts, tris) or None. load(texture, limit) = ny_build.load_texture, virt = atlas.VIRT"""
    T = {k: mats.pop(k) for k in [k for k in mats if k[1].startswith('T:')]}; T = {k: v for k, v in T.items() if v[1]}
    if not T: return None
    A = {k: (np.array(v[0], float), np.array(v[1], int)) for k, v in T.items()}
    x0, y0, z0 = np.min([a[t.ravel(), :3].min(0) for a, t in A.values()], 0); x1, y1, z1 = np.max([a[t.ravel(), :3].max(0) for a, t in A.values()], 0)
    span = max(x1 - x0, y1 - y0) + .01; N = 1024 if z1 - z0 > 60 or span > 400 else 512; px = N / span
    best = np.full((N, N), -1e9); pic = np.zeros((N, N, 3)); have = np.zeros((N, N), bool); missing = set()
    for (_, spec, _c), (v, tris) in A.items():
        *names, mask = spec[2:].split('|'); own = np.full((N, N), -1); bar = np.zeros((N, N, 3))
        X, Y, Z = (v[:, 0] - x0) * px - .5, (v[:, 1] - y0) * px - .5, v[:, 2]
        for n, (a, b, c) in enumerate(tris):
            xs, ys = (X[a], X[b], X[c]), (Y[a], Y[b], Y[c]); d = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
            if abs(d) < 1e-4: continue
            l, r, o, u = max(0, math.floor(min(xs))), min(N - 1, math.ceil(max(xs))), max(0, math.floor(min(ys))), min(N - 1, math.ceil(max(ys)))
            gx, gy = np.arange(l, r + 1)[None], np.arange(o, u + 1)[:, None]
            wb = ((gx - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (gy - ys[0])) / d; wc = ((xs[1] - xs[0]) * (gy - ys[0]) - (gx - xs[0]) * (ys[1] - ys[0])) / d; wa = 1 - wb - wc
            z = wa * Z[a] + wb * Z[b] + wc * Z[c]; B = best[o:u + 1, l:r + 1]; hit = (wa > -.02) & (wb > -.02) & (wc > -.02) & (z > B)
            if hit.any(): B[hit] = z[hit]; own[o:u + 1, l:r + 1][hit] = n; bar[o:u + 1, l:r + 1][hit] = np.stack([wa, wb, wc], 2)[hit]
        iy, ix = np.nonzero(own >= 0)
        if not len(iy): continue
        t = tris[own[iy, ix]]; w = np.clip(bar[iy, ix], 0, 1); w /= w.sum(1, keepdims=True); q = (v[t] * w[:, :, None]).sum(1); g, b = q[:, 9], q[:, 10]
        m = load(mask, 512) if mask != '-' else None
        if m and m[3] in (71, 77):
            s = sample(decode(m[4], m[0], m[1], m[3]), q[:, 12], q[:, 13]); al = q[:, 11]; g, b = s[:, 1] * (1 - al) + g * al, s[:, 2] * (1 - al) + b * al
        e1, e2 = v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]]; area = np.linalg.norm(np.cross(e1[:, :3], e2[:, :3]), axis=1).sum(); uv = abs(e1[:, 6] * e2[:, 7] - e1[:, 7] * e2[:, 6]).sum()
        col = np.zeros((len(iy), 3)); tot = np.zeros(len(iy))
        for lay, wt in zip(names, ((1 - g) * (1 - b), (1 - g) * b, g * (1 - b), g * b)):
            dif = lay.split(',')[0]; want = max(4, math.sqrt(area / uv) * px if uv else 64); tex = load(dif, 2 ** round(math.log2(want)))   # one texel of the ground texture = one of the picture
            if not tex or tex[3] not in (71, 77): missing.add(dif); continue
            col += sample(decode(tex[4], tex[0], tex[1], tex[3]), q[:, 6], q[:, 7]) * wt[:, None]; tot += wt
        ok = tot > .02; iy, ix = iy[ok], ix[ok]; pic[iy, ix] = col[ok] / tot[ok, None]; have[iy, ix] = True
    # smaller levels count covered texels only; holes are filled from the next smaller level
    L = [(pic * have[:, :, None], have.astype(float))]
    while L[-1][1].shape[0] > 1: L.append(tuple(sum(a[i::2, j::2] for i in (0, 1) for j in (0, 1)) / 4 for a in L[-1]))
    out = [None] * len(L)
    for i in range(len(L) - 1, -1, -1):
        c, w = L[i]; f = np.zeros_like(c) if out[i + 1:] == [] else out[i + 1].repeat(2, 0).repeat(2, 1); out[i] = np.where(w[:, :, None] > 0, c / np.maximum(w, 1e-9)[:, :, None], f)
    levels = int(math.log2(N)) - 1; virt[name] = (N, N, levels, 71, b''.join(encode(a) for a in out[:levels])); vs, ts = [], []
    for v, tris in T.values():
        o = len(vs); vs += [[*q[:6], (q[0] - x0) / span, (q[1] - y0) / span, 1.0] for q in v]; ts += [tuple(i + o for i in t) for t in tris]
    print(f'baked {len(T)} ground materials, {len(ts)} triangles, {N} px, {span / N:.2f} m a texel, {have.mean():.0%} covered' + (f', no texture: {sorted(missing)}' if missing else '')); return name, vs, ts
