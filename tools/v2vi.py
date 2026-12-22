"""Put a GTA V mesh (cwx mesh text) into a GTA VI drawable, using a stock VI drawable as template.

    python -I v2vi.py <template.res> <mesh.txt> <out.zdr> [--ground]

The template's first geometry of every LOD gets the new mesh (shared vertex/meshlet buffers
appended to the graphics page); its other geometries are made degenerate (all triangles 0,0,0).
Bounds (root sphere/box, model boxes) and the per-geometry tables are updated.
Formats (see memory vi-loose-rsc8-format, SixNG drawable.rs):
  vertex blob 0x4042: slot k at +4k = (offset/2) << 8 | fmt; base f32x3 @0x60, axis mode @0x6c (2 = z in
  the 16-bit slot), step f32x3 @0x70; positions u64 (x 24 bit, y 24 bit, z 16 bit) from 0x80.
  slot 2 fmt 0x21 normal: octahedral x bits 0-9, y 10-19, bit 31 set. slot 1 fmt 0x26 RGBA8. slot 3 fmt 0x28 UV s16/8192.
  meshlet buffer: u16 n, u16 0x8000, u16 tris, u16 0, u16 remap, u16 0; n x 16-byte descriptors
  (f16 cone cutoff [2.0 = never cull], f16 radius, u16 remap start, u16 tri start, u32, u32);
  u32 per triangle (7-bit local indices, meshlet << 21); u16 remap.
"""
import os
import math
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import zdr  # noqa: E402

MAX_V, MAX_T = int(os.environ.get("MAX_V", 128)), 128


def read_mesh(path, ground, groups=None):
    """groups: list of lists of source geometry indices (the "g" lines); None = everything as one."""
    vs, fs, gi = [], [], -1
    fgeo = []
    for line in open(path):
        p = line.split()
        if not p:
            continue
        if p[0] == "g":
            gi += 1
        elif p[0] == "v":
            vs.append([float(x) for x in p[1:9]] + [int(x) for x in p[9:11]])  # 10th: raw normal word, 11th: raw colour word
        elif p[0] == "f":
            fs.append(tuple(int(x) for x in p[1:4]))
            fgeo.append(max(gi, 0))
    if ground:
        z0 = min(v[2] for v in vs)
        for v in vs:
            v[2] -= z0
    if groups is None:
        return vs, fs
    parts = []
    for grp in groups:
        sel = [f for f, k in zip(fs, fgeo) if k in grp]
        used = sorted({i for f in sel for i in f})
        idx = {o: n for n, o in enumerate(used)}
        parts.append(([vs[i] for i in used], [tuple(idx[i] for i in f) for f in sel]))
    return parts


def f16(x):
    return struct.unpack("<H", struct.pack("<e", x))[0]


def octa(n):
    x, y, z = n
    l = abs(x) + abs(y) + abs(z) or 1.0
    x, y, z = x / l, y / l, z / l
    if z < 0:
        x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
    q = lambda t: max(0, min(1023, round((t * 0.5 + 0.5) * 1023)))
    return q(x) | q(y) << 10 | 0x200 << 20 | 1 << 31


def vertex_blob(template_hdr, vs, colour=b"\xff\xff\x01\xff"):
    n = len(vs)
    mn = [min(v[k] for v in vs) for k in range(3)]
    mx = [max(v[k] for v in vs) for k in range(3)]
    span = [max(mx[k] - mn[k], 1e-6) for k in range(3)]
    # As stock VI meshes: the smallest extent gets the 16-bit slot; that axis number goes in +0x6C and
    # the slots run cyclically after it: slot0 = axis a+1, slot1 = axis a+2, slot2 = axis a.
    # Seen in game 2026-12-21: parts with another axis than z here came out lying down or up in the sky, so always z.
    a = 2
    order = ((a + 1) % 3, (a + 2) % 3, a)
    # one ruler for all parts (steps are powers of two, origins whole metres): with a ruler per part, borders did not meet (dark lines)
    lo = [math.floor(mn[k]) for k in range(3)]
    two = lambda length, bits, finest: max(finest, 2.0 ** math.ceil(math.log2(length / bits)))
    smn = [float(lo[k]) for k in order]
    step = [two(max(mx[k] - lo[k], 1e-6), bits, finest) for k, bits, finest in zip(order, (0xFFFFFF, 0xFFFFFF, 0xFFFF), (2.0 ** -15, 2.0 ** -15, 2.0 ** -9))]
    # stream order as on stock VI props: position, normal, slot 6, slot 8, colour, uv
    o_pos, o_nrm = 0x80, 0x80 + 8 * n
    o_c2 = o_nrm + 4 * n         # slot 6, fmt 0x26: ff000000 on stock props
    o_s8 = o_c2 + 4 * n          # slot 8, fmt 0x25: 02000000 on stock props
    o_col = o_s8 + 4 * n
    o_uv = o_col + 4 * n
    end = o_uv + 4 * n
    b = bytearray(template_hdr[:0x80])
    b[0:0x5C] = bytes(0x5C)
    for slot, off, fmt in ((0, o_pos, 0x42), (1, o_col, 0x26), (2, o_nrm, 0x21), (3, o_uv, 0x28), (6, o_c2, 0x26), (8, o_s8, 0x25)):
        struct.pack_into("<I", b, 4 * slot, (off // 2) << 8 | fmt)
    struct.pack_into("<3f", b, 0x60, *smn)
    struct.pack_into("<I", b, 0x6C, a)
    struct.pack_into("<3f", b, 0x70, *step)
    b += bytes(end - 0x80)
    for i, v in enumerate(vs):
        qx = round((v[order[0]] - smn[0]) / step[0])
        qy = round((v[order[1]] - smn[1]) / step[1])
        qz = round((v[order[2]] - smn[2]) / step[2])
        qx, qy, qz = min(qx, 0xFFFFFF), min(qy, 0xFFFFFF), min(qz, 0xFFFF)
        # slot 0 = bits 8-31, slot 1 = bits 32-47 (high 16) + bits 0-7 (low 8), slot 2 = bits 48-63
        q = (qy & 0xFF) | (qx & 0xFFFFFF) << 8 | (qy >> 8) << 32 | qz << 48
        struct.pack_into("<Q", b, o_pos + 8 * i, q)
        struct.pack_into("<I", b, o_nrm + 4 * i, v[8] if len(v) > 8 else octa(v[3:6]))
        b[o_col + 4 * i:o_col + 4 * i + 4] = v[9].to_bytes(4, "little") if len(v) > 9 else colour  # byte 2: tint palette index
        u = max(-32768, min(32767, round(v[6] * 8192)))
        w = max(-32768, min(32767, round(v[7] * 8192)))
        struct.pack_into("<hh", b, o_uv + 4 * i, u, w)
        struct.pack_into("<I", b, o_c2 + 4 * i, 0x000000FF)
        struct.pack_into("<I", b, o_s8 + 4 * i, 2)
    offsets = {0: o_pos, 1: o_col, 2: o_nrm, 3: o_uv, 6: o_c2, 8: o_s8}
    return bytes(b), offsets, mn, mx


def cull_desc(pts, lo=1.995):
    """Meshlet bounds, fitted on stock props:
    f16 bounding radius, centre as 12-bit (q - 0x7ff) / 16 m in c bits 0-11 (x), 12-23 (y), e bits 0-11 (z)."""
    mn = [min(p[j] for p in pts) for j in range(3)]
    mx = [max(p[j] for p in pts) for j in range(3)]
    q = [max(0, min(0xFFF, round((mn[j] + mx[j]) / 2 * 16) + 0x7FF)) for j in range(3)]
    ctr = [(q[j] - 0x7FF) / 16 for j in range(3)]
    rad = max(math.sqrt(sum((p[j] - ctr[j]) ** 2 for j in range(3))) for p in pts) * float(os.environ.get("RAD_MUL", 1.02)) + float(os.environ.get("RAD_ADD", 0.01))
    return f16(rad), q[0] | q[1] << 12, q[2]


def meshlet_buffer(fs, pts, lo=1.995, max_half=None):
    """max_half: close a meshlet before half its box diagonal passes this many metres. Meshlets tens of
    metres wide vanish when the camera is near them (map tiles, seen in game 2026-12-21)."""
    meshlets, cur_v, cur_t = [], {}, []
    lo_, hi_ = [1e9] * 3, [-1e9] * 3
    for t in fs:
        new = [i for i in dict.fromkeys(t) if i not in cur_v]
        full = cur_t and (len(cur_v) + len(new) > MAX_V or len(cur_t) >= MAX_T)
        if max_half:
            tl_ = [min(pts[i][k] for i in t) for k in range(3)]
            th_ = [max(pts[i][k] for i in t) for k in range(3)]
            l2, h2 = [min(a, b) for a, b in zip(lo_, tl_)], [max(a, b) for a, b in zip(hi_, th_)]
            full = full or cur_t and math.dist(l2, h2) > 2 * max_half
            lo_, hi_ = (tl_, th_) if full else (l2, h2)
        if full:
            meshlets.append((cur_v, cur_t))
            cur_v, cur_t = {}, []
        for i in t:
            cur_v.setdefault(i, len(cur_v))
        cur_t.append(t)
    if cur_t:
        meshlets.append((cur_v, cur_t))
    if len(meshlets) > 2048:
        raise SystemExit(f"{len(meshlets)} meshlets: a triangle holds an 11-bit meshlet number")
    ntri = sum(len(m[1]) for m in meshlets)
    nrem = sum(len(m[0]) for m in meshlets)
    out = bytearray(struct.pack("<HHHHHH", len(meshlets), 0x8000, ntri, 0, nrem, 0))
    tris, remap, rs, ts = bytearray(), bytearray(), 0, 0
    for k, (vm, tl) in enumerate(meshlets):
        r, c, e = cull_desc([pts[i] for i in vm], lo)
        counts = (len(tl) - 1) << 7 | (len(vm) - 1)  # first word: (triangles - 1) << 7 | (vertices - 1), as on all stock meshlets
        out += struct.pack("<HHHHII", counts, r, rs, ts, c, e)
        for t in tl:
            tris += struct.pack("<I", vm[t[0]] | vm[t[1]] << 7 | vm[t[2]] << 14 | k << 21)
        for vi in vm:
            remap += struct.pack("<H", vi)
        rs += len(vm)
        ts += len(tl)
    out += tris + remap
    out += bytes((-len(out)) % 16)
    return bytes(out), len(meshlets), ntri, nrem


DIFFUSETEX = 0xC8E8C282  # joaat("diffusetex")


def embed_texture(s, g, bin_path, link, params=(DIFFUSETEX,)):
    """Put one texture in the drawable's embedded dictionary (shader group +0x08) and point every
    shader's diffusetex at it. Texture refs are 0x20-byte records {ptr, u64 hash, u32 6, u32 hash32}
    (as in batchlod drawables, whose embedded texture is reached through them).
    link "both": ref hash64 = texture hash64 and ref hash32 = dictionary key.
    link "h64": only the hash64; the key reuses the ref's own hash32."""
    import vitex
    from make_test_zmap import joaat
    import mm3
    name = Path(bin_path).stem
    info = {l.split()[0]: l.split() for l in open(Path(bin_path).parent / "textures.txt")}[name]
    w, h, levels, fmt = int(info[1]), int(info[2]), int(info[3]), int(info[4])
    tiled, mips = vitex.tiled_chain(Path(bin_path).read_bytes(), w, h, fmt, levels)
    Q = lambda o: struct.unpack_from("<Q", s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF
    sg = P(0x10)
    shaders = [P(P(sg + 0x10) + 8 * i) for i in range(struct.unpack_from("<H", s, sg + 0x18)[0])]
    refs = []
    for sh in shaders:
        pt = P(sh + 0x20)
        for k in range(s[pt + 1]):
            ph, dsc = struct.unpack_from("<II", s, pt + 8 + 8 * k)
            slot = Q(P(sh + 0x10) + 8 * (dsc // 4))
            if ph in params and slot >> 28 == 5:
                refs.append(P((slot & 0xFFFFFFF) + 0x30))
    h64 = mm3.mm3_64("vc2vi_" + name.lower())
    key = joaat("vc2vi_" + name.lower()) if link == "both" else struct.unpack_from("<I", s, refs[0] + 0x18)[0]
    for r in refs:
        struct.pack_into("<Q", s, r + 8, h64)
        struct.pack_into("<I", s, r + 0x18, key)
    # graphics data
    g.extend(bytes((-len(g)) % 4096))
    data_off = len(g)
    g.extend(tiled)
    # system data: record, texture struct, key array, pointer array
    s.extend(bytes((-len(s)) % 16))
    rec = len(s)
    s.extend(struct.pack("<QQIIII", 0x50000000 | (rec + 0x14), h64, 6, 0, key, 0))
    tex = len(s)
    s.extend(vitex.texture_struct(tex, data_off, len(tiled), w, h, fmt, mips, rec))
    keys = len(s)
    s.extend(struct.pack("<II", key, 0))
    ptrs = len(s)
    s.extend(struct.pack("<Q", 0x50000000 | tex))
    td = P(sg + 8)
    struct.pack_into("<QHHI", s, td + 0x20, 0x50000000 | keys, 1, 1, 0)
    struct.pack_into("<QHHI", s, td + 0x30, 0x50000000 | ptrs, 1, 1, 0)
    print(f"texture {name} {w}x{h} fmt {fmt} {mips} mips {len(tiled)} bytes @gfx{data_off:#x}; {len(refs)} refs ({",".join(hex(x) for x in params)}), link {link}, key {key:#x}")


TEX_PREFIX = "x"


def embed_textures(s, g, items):
    """items: [(bin_path, [param hashes])]. Like embed_texture with link "both", for several textures
    in one embedded dictionary (keys sorted)."""
    import vitex
    from make_test_zmap import joaat
    import mm3
    Q = lambda o: struct.unpack_from("<Q", s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF
    sg = P(0x10)
    shaders = [P(P(sg + 0x10) + 8 * i) for i in range(struct.unpack_from("<H", s, sg + 0x18)[0])]
    made = []
    for item in items:
        bin_path, params = item[0], item[1]
        only = item[2] if len(item) > 2 else None
        name = Path(bin_path).stem
        info = {l.split()[0]: l.split() for l in open(Path(bin_path).parent / "textures.txt")}[name]
        w, h, levels, fmt = int(info[1]), int(info[2]), int(info[3]), int(info[4])
        tiled, mips = vitex.tiled_chain(Path(bin_path).read_bytes(), w, h, fmt, levels)
        uname = f"vc2vi_{TEX_PREFIX}_{name.lower()}"  # unique per output: textures of one name in two
        h64 = mm3.mm3_64(uname)                      # resources at once crash the game
        key = joaat(uname)
        n = 0
        for si, sh in enumerate(shaders):
            if only is not None and si != only:
                continue
            pt = P(sh + 0x20)
            for k in range(s[pt + 1]):
                ph, dsc = struct.unpack_from("<II", s, pt + 8 + 8 * k)
                slot = Q(P(sh + 0x10) + 8 * (dsc // 4))
                if ph in params and slot >> 28 == 5:
                    r = P((slot & 0xFFFFFFF) + 0x30)
                    struct.pack_into("<Q", s, r + 8, h64)
                    struct.pack_into("<I", s, r + 0x18, key)
                    n += 1
        g.extend(bytes((-len(g)) % 4096))
        data_off = len(g)
        g.extend(tiled)
        s.extend(bytes((-len(s)) % 16))
        rec = len(s)
        s.extend(struct.pack("<QQIIII", 0x50000000 | (rec + 0x14), h64, 6, 0, key, 0))
        tex = len(s)
        s.extend(vitex.texture_struct(tex, data_off, len(tiled), w, h, fmt, mips, rec))
        made.append((key, tex))
        print(f"texture {name} {w}x{h} fmt {fmt} {mips} mips; {n} refs {[hex(x) for x in params]} key {key:#x}")
    made.sort()
    s.extend(bytes((-len(s)) % 16))
    keys = len(s)
    for key, _ in made:
        s.extend(struct.pack("<I", key))
    s.extend(bytes((-len(s)) % 16))
    ptrs = len(s)
    for _, tex in made:
        s.extend(struct.pack("<Q", 0x50000000 | tex))
    td = P(sg + 8)
    struct.pack_into("<QHHI", s, td + 0x20, 0x50000000 | keys, len(made), len(made), 0)
    struct.pack_into("<QHHI", s, td + 0x30, 0x50000000 | ptrs, len(made), len(made), 0)


def transplant_shader(s, donor_path, donor_shader, only=None):
    """Copy shader record donor_shader (0x40 bytes) of another resource, with its constants
    (8-byte header + u16 +0x3A bytes), parameter table (8 + 8 * total), slot array and slot stubs
    (0x50, each with a 0x20 ref record), into s, and make it every shader of the group."""
    D = zdr.load(donor_path).sys
    DQ = lambda o: struct.unpack_from("<Q", D, o)[0]
    DP = lambda o: DQ(o) & 0xFFFFFFF
    Q = lambda o: struct.unpack_from("<Q", s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF

    def put(data, align=16):
        s.extend(bytes((-len(s)) % align))
        at = len(s)
        s.extend(data)
        return at

    sh = donor_shader
    cb, slots, pt = DP(sh + 0x08), DP(sh + 0x10), DP(sh + 0x20)
    csize = struct.unpack_from("<H", D, sh + 0x3A)[0]
    targets = sorted({DQ(o) & 0xFFFFFFF for o in range(0, len(D) - 8, 8) if DQ(o) >> 28 == 5 and DQ(o) >> 32 == 0})
    nxt = next((t for t in targets if t > cb + 8), cb + 8 + csize)
    csize = min(csize, nxt - cb - 8)
    ntex, tot = D[pt + 1], D[pt + 4]
    new_pt = put(D[pt:pt + 8 + 8 * tot])
    new_cb = put(D[cb:cb + 8 + csize])
    struct.pack_into("<Q", s, new_cb, 0x50000000 | (new_cb + 8))
    nslot = max(struct.unpack_from("<I", D, pt + 8 + 8 * k + 4)[0] // 4 for k in range(ntex)) + 1
    arr = bytearray(D[slots:slots + 8 * nslot])
    for i in range(nslot):
        st = DQ(slots + 8 * i)
        if st >> 28 != 5:
            continue
        st &= 0xFFFFFFF
        stub = bytearray(D[st:st + 0x50])
        rec = DP(st + 0x30)
        r = bytearray(D[rec:rec + 0x20])
        new_rec = put(bytes(0x20))
        struct.pack_into("<Q", r, 0, 0x50000000 | (new_rec + 0x14))
        s[new_rec:new_rec + 0x20] = r
        struct.pack_into("<Q", stub, 0x30, 0x50000000 | new_rec)
        new_st = put(stub)
        struct.pack_into("<Q", arr, 8 * i, 0x50000000 | new_st)
    new_slots = put(arr)
    rec = bytearray(D[sh:sh + 0x40])
    struct.pack_into("<Q", rec, 0x08, 0x50000000 | new_cb)
    struct.pack_into("<Q", rec, 0x10, 0x50000000 | new_slots)
    struct.pack_into("<Q", rec, 0x20, 0x50000000 | new_pt)
    sg = P(0x10)
    n = struct.unpack_from("<H", s, sg + 0x18)[0]
    for i in range(n):
        if only is not None and i != only:
            continue
        old = P(P(sg + 0x10) + 8 * i)
        s[old:old + 0x40] = rec
    print(f"shader {struct.unpack_from('<I', D, sh)[0]:#x} from {Path(donor_path).name} -> {n} shaders; {ntex} textures, {tot} params, consts {csize:#x}")


def main():
    tpl, mesh, out = sys.argv[1:4]
    global TEX_PREFIX
    TEX_PREFIX = Path(out).stem.lower()
    if "--parts" in sys.argv:
        spec = sys.argv[sys.argv.index("--parts") + 1]
        parts = read_mesh(mesh, "--ground" in sys.argv, [[int(x) for x in grp.split(",")] for grp in spec.split("|")])
    else:
        parts = [read_mesh(mesh, "--ground" in sys.argv)]
    d = zdr.load(tpl)
    s, g = bytearray(d.sys), bytearray(d.gfx)
    Q = lambda o: struct.unpack_from("<Q", s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF

    root_lods = [P(0x50 + 8 * L) for L in range(4) if Q(0x50 + 8 * L)]
    first_vb = P(P(P(P(P(root_lods[0])) + 8)) + 8)
    vg0 = Q(first_vb + 0x18) & 0xFFFFFFF
    hdr = bytes(g[vg0:vg0 + 0x80])
    # slot 1 word most used by the template's own mesh (its byte 2 picks the material layer)
    o1 = (struct.unpack_from("<I", g, vg0 + 4)[0] >> 8) * 2
    o2 = (struct.unpack_from("<I", g, vg0 + 8)[0] >> 8) * 2
    nv = (o2 - 0x80) // 8
    import collections
    colour = collections.Counter(bytes(g[vg0 + o1 + 4 * i:vg0 + o1 + 4 * i + 4]) for i in range(nv)).most_common(1)[0][0]
    import os
    if os.environ.get("COLOUR_SET"):  # "i=hh,i=hh": override bytes of the colour word
        c = bytearray(colour)
        for kv in os.environ["COLOUR_SET"].split(","):
            i, v = kv.split("="); c[int(i)] = int(v, 16)
        colour = bytes(c)
    print("template colour word", colour.hex())
    def append(data):
        g.extend(bytes((-len(g)) % 256))
        off = len(g)
        g.extend(data)
        return off

    built = []
    mn, mx = [1e9] * 3, [-1e9] * 3
    for vs, fs in parts:
        vb, offsets, pmn, pmx = vertex_blob(hdr, vs, colour)
        ib, nml, ntri, nrem = meshlet_buffer(fs, [v[:3] for v in vs])
        if "--raw-vb" in sys.argv:  # test: a stock vertex blob instead of ours
            vb = Path(sys.argv[sys.argv.index("--raw-vb") + 1]).read_bytes()
            offsets = {k: (w >> 8) * 2 for k in range(23) if (w := struct.unpack_from("<I", vb, 4 * k)[0])}
        if "--raw-ib" in sys.argv:  # test: a stock meshlet index buffer instead of ours
            ib = Path(sys.argv[sys.argv.index("--raw-ib") + 1]).read_bytes()
            nml, _, ntri, _, nrem, _ = struct.unpack_from("<HHHHHH", ib, 0)
        vb_off, ib_off = append(vb), append(ib)
        built.append((vb, offsets, ib, nml, ntri, nrem, vb_off, ib_off))
        mn = [min(mn[k], pmn[k]) for k in range(3)]
        mx = [max(mx[k], pmx[k]) for k in range(3)]
        print(f"part: {len(vs)} verts {len(fs)} tris -> {nml} meshlets; vb @gfx{vb_off:#x}, ib @gfx{ib_off:#x}")
    g.extend(bytes((-len(g)) % 16))
    half = [(mx[k] - mn[k]) / 2 for k in range(3)]
    radius = math.sqrt(sum(h * h for h in half))
    center = [(mx[k] + mn[k]) / 2 for k in range(3)]

    for e in root_lods:
        model = P(P(e))
        ngeo = struct.unpack_from("<H", s, model + 0x10)[0]
        geos = [P(P(model + 8) + 8 * i) for i in range(ngeo)]
        boxes = P(model + 0x18)
        for i in range(ngeo + (1 if ngeo > 1 else 0)):  # one overall box only when several geometries
            struct.pack_into("<4f", s, boxes + 32 * i, *mn, mn[0])
            struct.pack_into("<4f", s, boxes + 32 * i + 16, *mx, mx[0])
        for gi, geo in enumerate(geos):
            vbd = P(geo + 8)
            view = P(geo + 0x40)
            ibd = P(view)
            if gi < len(built):
                vb, offsets, ib, nml, ntri, nrem, vb_off, ib_off = built[gi]
                old = struct.unpack_from("<23I", g, Q(vbd + 0x18) & 0xFFFFFFF)
                old_offs = {k: (v >> 8) * 2 for k, v in enumerate(old) if v}
                struct.pack_into("<I", s, vbd + 8, len(vb) // 4)
                struct.pack_into("<Q", s, vbd + 0x18, 0x60000000 | vb_off)
                struct.pack_into("<I", s, ibd + 8, len(ib) // 4)
                struct.pack_into("<Q", s, ibd + 0x18, 0x60000000 | ib_off)
                struct.pack_into("<HHI", s, view + 8, nml, ntri, nrem << 8)
                tab = P(geo + 0x90)
                # 80-word vertex table (as on the VI vending machine): [4] normal, [16] slot 6, [20] slot 8,
                # [24] colour, [28] uv offsets; [56], [57] strides and [69], [70] formats of slots 6 and 8;
                # [78] = (vertex count * 4) << 8 | 0x71 (0x51 without slots 6 and 8)
                nverts = (offsets[2] - 0x80) // 8  # normals follow the positions
                for idx, k in ((4, 2), (16, 6), (20, 8), (24, 1), (28, 3)):
                    struct.pack_into("<I", s, tab + 4 * idx, offsets[k])
                for idx, v in ((56, 4), (57, 4), (69, 0x1C), (70, 0x1E)):
                    struct.pack_into("<I", s, tab + 4 * idx, v)
                struct.pack_into("<I", s, tab + 4 * 78, (nverts * 4) << 8 | 0x71)
            else:
                go = Q(ibd + 0x18) & 0xFFFFFFF
                n, _, nt = struct.unpack_from("<HHH", g, go)
                t0 = go + 0x0C + 16 * n
                g[t0:t0 + 4 * nt] = bytes(4 * nt)
        if e == root_lods[0]:
            sidx = P(model + 0x20)
            print("LOD0 geometry shaders", [struct.unpack_from("<H", s, sidx + 2 * i)[0] for i in range(ngeo)])

    struct.pack_into("<4f", s, 0x20, *center, radius)
    struct.pack_into("<3f", s, 0x30, *mn)
    struct.pack_into("<3f", s, 0x40, *mx)
    if "--tex" in sys.argv:
        i = sys.argv.index("--tex")
        params = [int(x, 16) for x in sys.argv[i + 3].split(",")] if len(sys.argv) > i + 3 and not sys.argv[i + 3].startswith("--") else [DIFFUSETEX]
        embed_texture(s, g, sys.argv[i + 1], sys.argv[i + 2], params)
    for i, a in enumerate(sys.argv):
        if a == "--shader-from":
            only = int(sys.argv[i + 3]) if len(sys.argv) > i + 3 and not sys.argv[i + 3].startswith("--") else None
            # one separate copy per shader: the game fixes up each shader's pointers in place, so two
            # shaders sharing a slot array get it fixed twice and crash (int3 at RVA 0x4DA6315)
            nsh = struct.unpack_from("<H", s, P(0x10) + 0x18)[0]
            for k in ([only] if only is not None else range(nsh)):
                transplant_shader(s, sys.argv[i + 1], int(sys.argv[i + 2], 0), k)
    if "--texs" in sys.argv:
        i = sys.argv.index("--texs") + 1
        items = []
        while i < len(sys.argv) and not sys.argv[i].startswith("--"):
            b, ps = sys.argv[i].rsplit("=", 1)
            ps, _, sh = ps.partition("@")
            items.append((b, [int(x, 16) for x in ps.split(",")], int(sh) if sh else None))
            i += 1
        embed_textures(s, g, items)
    data = zdr.rsc8_loose(0xB1, bytes(s), bytes(g))
    Path(out).write_bytes(data)
    print(f"wrote {out} ({len(data)} bytes) bbox {[round(x, 3) for x in mn]} {[round(x, 3) for x in mx]}")


if __name__ == "__main__":
    main()
