"""Build one VI drawable (.zdr) from a tile of a world-space map export (cwx world).

    python -I ny_build.py <template.res> <export_dir> <tile_x> <tile_y> <out.zdr> [--size 200]

The tile is the square [tile_x*size, (tile_x+1)*size) x [tile_y*size, ...) in GTA V world metres; the
drawable's origin is the tile centre (x, y) and z = --zbase (default 0), so spawn it at (centre x, centre y, 0) + offset.
Every material (diffuse, normal) becomes its own geometry with its own copy of the VI vending shader
(diffusetex + diffusetex2 = colour, normal map), so there is no limit from the template's part count.
The template (a stock VI prop) only lends its record layouts: geometry 0 of LOD 0 is cloned per part.
"""
import math, re
import os
import struct
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import zdr  # noqa: E402
import v2vi  # noqa: E402
import atlas  # noqa: E402

DONOR = Path(__file__).parent.parent / "extract/zvend/prop_am_vending_soda_01a@001098604000.res"
DONOR_SHADER = 0x9430
# decals: GTA VI's own material for them, "standard_decal" (bucket 2, blended by the alpha of the texture times that of the vertex)
DECAL_DONOR = Path(__file__).parent.parent / "extract/zdr/prop_am_tv_cablebox_01a@001008690000.res"
DECAL_SHADER = 0x2700
BLEND = os.environ.get("BLEND", "1") == "1"
LAYER = 3  # a ground layer over the ones below it: material number LAYER + 1..3, drawn in that order and before the decals (2)
blended = lambda key: BLEND and (key[2] == 2 or LAYER < key[2] < 10)
in_order = lambda mats: sorted(mats, key=lambda k: ((9 if k[2] == 2 else k[2]), k))  # solid, cut out, ground layers, decals
P_DIFFUSE, P_COLOUR, P_NORMAL, P_SPEC = 0xC8E8C282, 0x0DF47048, 0x1E77BF4C, 0xC6F46E79
SKIP = ("water", "cable", "decal_normal_only", "decal_glue", "decal_spec_only")  # no picture of their own
def VEG(name, _seen={}):   # GTA V plants that GTA VI's own replace (make_veg.py) are left out of the tiles; VEG_OUT=0 keeps them
    if name not in _seen:
        sys.path.append("D:/GTAV/tools"); import not_drawn
        if not_drawn.hidden(name): _seen[name] = True
        elif os.environ.get("VEG_OUT", "1") == "0": return False
    if name not in _seen:
        import make_veg; import make_props; r = make_veg.rule(name); _seen[name] = bool(r and r[1]) or os.environ.get('PROPS') == '1' and make_props.gone(name)
    return _seen[name]
CUTOUT = ("trees", "decal", "alpha", "cutout", "grass", "fence")  # drawn with the alpha test (bucket 3)
DECAL_LIFT = float(os.environ.get("DECAL_LIFT", 0.008))  # metres along the normal, so decals do not flicker against the ground
CHUNK_MATS = 32  # materials per drawable: the 119-part centre tile drew only some of its parts
MAX_PART_VERTS = 60000
MAX_EDGE, CELL, MAX_HALF = float(os.environ.get("MAX_EDGE", 10)), 8.0, float(os.environ.get("MAX_HALF", 9))  # metres: triangle edge, sorting cell, half meshlet diagonal
MAX_GEOS = 127
BLEND_EDGE = 1.6  # metres: smallest triangle edge made by the ground blend
MASK_SOFT, MASK_POINTS = 0.008, [(x / 2, y / 2) for x in (-2, -1, 0, 1, 2) for y in (-2, -1, 0, 1, 2)]  # the mask is read over 1.6 m, so patches end softly
ICE, BED, BED_DEPTH, ICE_CLEAR = ("plg_dc_frozenriver_01", "plg_dc_ground_022"), "vc2vi_riverbed", 0.7, 0.3
from road_rules import SAND, CRACK, BESIDE, ROAD_MODEL, FLAG
DECAL_PASSES = int(os.environ.get("DECAL_PASSES", "F700"), 16)  # draw mask of a decal: every pass but the shadows (0x0800), else a patch of sand shades the road it lies on
FADE = 5  # steps of the vertex-alpha fade of decals; each step is a dithered copy of the texture
DITHER = os.environ.get("DITHER") == "1"  # interiors: soft shadows and dirt dithered at full strength too
MAX_TEX = int(os.environ.get("MAX_TEX", 512))  # largest texture side kept (memory: 34 MB tiles crashed the game)


import re
PAINTED = re.compile(r"_shadow(map|square|circle)|v_mp_dirt|_floordirt")  # see-through shadows and dirt of the interiors: black blots in GTA VI, which makes its own shadows
DISTANT = os.environ.get("DISTANT") == "1"  # far scenery: no decals, no normal maps, textures stretched where they repeat a lot
DOOR = re.compile(r"v_ilev_.*door")
BAD = re.compile(r"NaN|Inf|\d{7}|E\+").search  # numbers GTA V itself has wrong


# A tile is built twice: PART=base (land, buildings, trees: seen from afar) and PART=detail (small things and the inside of shops: loaded only close by)
PART = os.environ.get("PART")
SMALL = set(open("D:/GTAV/out/detail_models.txt").read().split()) if PART else set()
def is_detail(e):  # e: name [int] map
    return "tunnel" not in e[-1] if e[2] == "int" else e[1].lower() in SMALL


def lines_of(path):
    """lines of a tile; a path with ? is a tile whose parts lie in several folders"""
    import glob
    for f in sorted(glob.glob(str(path))) if any(c in str(path) for c in "?*") else [path]:
        with open(f, buffering=1 << 22) as h:
            mark = os.path.join(os.path.dirname(os.path.dirname(f)), "ramp.txt")
            yield from raised(h, *open(mark).read().split()) if os.path.exists(mark) else h


def raised(lines, low, y0, y1, dz, skip):
    """A part that was exported lower, with a ramp (the first map of the north; ramp.txt: "28-(-2) 5300 5950 30 <list of maps to leave out>"):
    every point back to GTA V's own height. The ramp is a smooth step of y (GTA V), so it can be undone exactly."""
    low, y0, y1, dz = float(low), float(y0), float(y1), float(dz); out = set(open(skip).read().split()); keep = True
    for l in lines:
        if l[0] == "e":
            keep = l.split()[-1] not in out
        elif l[0] == "v" and keep:
            _, x, y, z, rest = l.split(" ", 4); t = min(1.0, max(0.0, (float(y) + 9200 - y0) / (y1 - y0)))
            l = f"v {x} {y} {float(z) + low - dz * t * t * (3 - 2 * t):.4f} {rest}"
        if keep:
            yield l


def read_tile(path, x0, y0, size, zbase=0.0):
    """{(diffuse, normal): (verts, tris)} with positions relative to the tile centre."""
    cx, cy = x0 + size / 2, y0 + size / 2
    mats = defaultdict(lambda: ([], []))
    block, mat, lift, fade, open_door, on_road = [], None, 0.0, False, None, False

    def flush():
        if mat is None or not block:
            return
        vs = [b for b in block if b[0] == "v"]
        fs = [b for b in block if b[0] == "f"]
        verts, tris = mats[mat]
        remap = {}
        for f in fs:
            a, b, c = (vs[int(i)] for i in f[1:4])
            mx = (float(a[1]) + float(b[1]) + float(c[1])) / 3
            my = (float(a[2]) + float(b[2]) + float(c[2])) / 3
            if not (x0 <= mx < x0 + size and y0 <= my < y0 + size):
                continue
            t = []
            for i in f[1:4]:
                i = int(i)
                if i not in remap:
                    v = vs[i]
                    remap[i] = len(verts)
                    n = [float(x) for x in v[4:9]]
                    verts.append([float(v[1]) - cx + n[0] * lift, float(v[2]) - cy + n[1] * lift,
                                  float(v[3]) - zbase + n[2] * lift] + n
                                 + [int(v[9].split(",")[3]) / 255 if fade and len(v) > 9 and v[9] != "-" else 1.0])
                    if mat[1].startswith("T:"):
                        c = [int(q) / 255 for q in v[10].split(",")] if len(v) > 10 and v[10] != "-" else (0, 0, 0, 0)
                        verts[-1] += [c[1], c[2], int(v[9].split(",")[3]) / 255 if v[9] != "-" else 1.0,
                                      *(map(float, v[11:13]) if len(v) > 12 else (0.0, 0.0))]
                t.append(remap[i])
            for k in (6, 7):  # broken UVs of GTA V itself: refine() would cut them into thousands of pieces
                if max(verts[i][k] for i in t) - min(verts[i][k] for i in t) > 60:
                    for i in t:
                        verts[i][k] %= 1.0
            tris.append(tuple(t))

    for line in lines_of(path):
        p = line.split()
        if not p or open_door and p[0] != "e":
            continue
        if p[0] == "g":
            flush()
            block = []
            shader, dif, nrm = p[1], p[2], p[3]
            mat = None if (dif == "-" or any(k in shader for k in SKIP) or PAINTED.search(dif) or DISTANT and "decal" in shader) else (
                dif, nrm, int(p[4] in "23" or p[4] == "1" and dif.endswith("_a")) if len(p) > 4  # GTA V's own draw bucket
                else int(any(k in shader for k in CUTOUT) or "tree_bb" in dif))
            if mat and mat[2] and "decal" in shader:
                mat = None if SAND.match(dif.lower()) or on_road and BESIDE.match(dif.lower()) else (mat[0], mat[1], 2)  # its own material, so that it can stay out of the shadow pass
            lift = DECAL_LIFT if "decal" in shader else 0.0
            fade = "decal" in shader and len(p) > 4 and p[4] == "2"
        elif p[0] == "l" and mat is not None and not mat[2]:  # terrain layers: slot=texture ...
            q = dict(x.split("=") for x in p[1:])
            if all(f"texturesampler_layer{i}" in q for i in range(4)):
                mat = (mat[0], "T:" + "|".join([q[f"texturesampler_layer{i}"] + "," + q.get(f"bumpsampler_layer{i}", "-") for i in range(4)]
                                               + [q.get("lookupsampler", "-") if "2tex_blend" in shader else "-"]), 0)
        elif p[0] in ("v", "f"):
            block.append(p if p[0] == "f" or not BAD(line) else [p[0]] + [x if "," in x or x == "-" or abs(float(x)) < 1e5 and float(x) == float(x) else "0" for x in p[1:]])
        elif p[0] == "e":
            flush()
            block, mat = [], None
            on_road = bool(ROAD_MODEL.search(p[1].lower()))
            open_door = DOOR.match(p[1].lower()) or VEG(p[1].lower()) or PART and is_detail(p) != (PART == "detail")  # nothing here can swing: the shops' doors are left out, so that one can go in
    flush()
    return {k: v for k, v in mats.items() if v[1]}, (cx, cy)


def refine(verts, tris):
    """Halve every edge longer than MAX_EDGE (longest first). Both triangles of an edge cut it at the same
    midpoint, so no cracks. Then order triangles by CELL-metre cells so meshlets stay small."""
    verts, mid, out, stack = list(verts), {}, [], list(tris)[::-1]
    while stack:
        t = stack.pop()
        e = []
        for k in range(3):  # too long, or too many texture repeats for the 16-bit UVs
            p, q = verts[t[k]], verts[t[(k + 1) % 3]]
            e.append(max(math.dist(p[:3], q[:3]) / MAX_EDGE, abs(p[6] - q[6]) / 3.4, abs(p[7] - q[7]) / 3.4,
                         abs(p[8] - q[8]) / 0.3 if len(p) > 8 and math.dist(p[:3], q[:3]) > 0.8 else 0))
        k = max(range(3), key=lambda k: e[k])
        if e[k] <= 1:
            out.append(t)
            continue
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        key = (min(a, b), max(a, b))
        if key not in mid:
            mid[key] = len(verts)
            verts.append([(x + y) / 2 for x, y in zip(verts[a], verts[b])])
        m = mid[key]
        stack += [(m, b, c), (a, m, c)]

    def cell(t):
        q = [int(sum(verts[i][k] for i in t) / 3 / CELL + 512) for k in range(3)]
        return sum((q[k] >> b & 1) << (3 * b + k) for b in range(10) for k in range(3))
    out.sort(key=cell)  # stable: the exporter's order survives inside a cell
    return verts, out


def fade_levels(mats):
    """GTA V fades snow, tyre tracks and dirt out through the vertex alpha. The VI shader only has an alpha test, so
    triangles go by their alpha into FADE steps, each drawn with a dithered copy of the texture ("name~step")."""
    out = {}
    for key, (verts, tris) in mats.items():
        if not key[2] or blended(key) or "~" in key[0] or not DITHER and all(v[8] > .95 for v in verts):
            out[key] = (verts, tris)
            continue
        verts, tris = refine(verts, tris)
        steps = defaultdict(list)
        for t in tris:
            a = sum(verts[i][8] for i in t) / 3
            if a >= 0.07:
                steps[max(1, min(FADE, round(a * FADE)))].append(t)
        if CRACK.match(key[0].lower()):  # painted lines, cracks, road edges: only where they are at full strength
            steps = {FADE: steps[FADE]} if steps.get(FADE) else {}
        for k, ts in steps.items():
            ids = {}
            for t in ts:
                for i in t:
                    ids.setdefault(i, len(ids))
            out[key if k == FADE and not DITHER else (f"{key[0]}~{k}", *key[1:])] = ([verts[i] for i in ids], [tuple(ids[i] for i in t) for t in ts])
    return out


_masks = {}
def mask_at(path, u, v):
    """green, blue of a BC1 mask texture (nearest texel)"""
    if path not in _masks:
        w, h, _, fmt = (int(x) for x in {l.split()[0]: l.split() for l in open(path.parent / "textures.txt")}[path.stem][1:5])
        assert fmt == 71, (path, fmt)
        _masks[path] = (w, h, path.read_bytes(), {})
    w, h, data, blocks = _masks[path]
    x, y = int(u % 1 * w) % w, int(v % 1 * h) % h
    b = y // 4 * (w // 4) + x // 4
    if b not in blocks:
        c0, c1, bits = struct.unpack_from("<HHI", data, 8 * b)
        p, q = (((c >> 5 & 63) / 63, (c & 31) / 31) for c in (c0, c1))
        mix = lambda t: tuple(i * (1 - t) + j * t for i, j in zip(p, q))
        blocks[b] = ((p, q, mix(1 / 3), mix(2 / 3)) if c0 > c1 else (p, q, mix(.5), (0.0, 0.0)), bits)
    pal, bits = blocks[b]
    return pal[bits >> 2 * (y % 4 * 4 + x % 4) & 3]


def terrain_layers(mats, exp):
    """GTA V ground = 4 textures mixed by vertex colour (green, blue) or, where alpha is 0, by a mask texture: weights
    (1-g)(1-b), (1-g)b, g(1-b), gb. Here: each triangle opaque with its lowest layer, every other one blended over it with GTA VI's
    decal material: vertex alpha = its weight / (its weight + all below it), which gives exactly the same mix. (BLEND=0: dithered steps.)"""
    out = {}
    for key, (verts, tris) in mats.items():
        if not key[1].startswith("T:"):
            a = out.setdefault(key, ([], [])); o = len(a[0])
            a[0].extend(verts); a[1].extend(tuple(i + o for i in t) for t in tris)
            continue
        *names, mask = key[1][2:].split("|")
        layers = [tuple(n.split(",")) for n in names]
        mpath = exp / "tex" / f"{mask}.bin" if mask != "-" else None

        def weights(v):
            g, b, a = v[9], v[10], v[11]
            if mpath and a < .99:
                q = [mask_at(mpath, v[12] + dx * MASK_SOFT, v[13] + dy * MASK_SOFT) for dx, dy in MASK_POINTS]
                mg, mb = sum(x[0] for x in q) / len(q), sum(x[1] for x in q) / len(q)
                g, b = mg * (1 - a) + g * a, mb * (1 - a) + b * a
            return ((1 - g) * (1 - b), (1 - g) * b, g * (1 - b), g * b)
        verts, W, mid, stack, done = list(verts), {}, {}, list(tris), []
        w_of = lambda i: W[i] if i in W else W.setdefault(i, weights(verts[i]))
        def halve(t, at):
            a, b, c = t[at], t[(at + 1) % 3], t[(at + 2) % 3]
            e = (min(a, b), max(a, b))
            if e not in mid:
                mid[e] = len(verts)
                verts.append([(p + q) / 2 for p, q in zip(verts[a], verts[b])])
            return (mid[e], b, c), (a, mid[e], c)

        def mixed(i, j, d):  # does the mix change along this edge?
            wi, wj = w_of(i), w_of(j)
            if BLEND:  # the vertex alpha follows a straight change by itself: only the bends of the mask have to be cut
                if not mpath or min(verts[i][11], verts[j][11]) >= .9:
                    return False
                n = min(8, int(d / BLEND_EDGE) + 1)
                return any(max(abs(a + (c - a) * m / n - b) for a, c, b in zip(wi, wj, weights([p + (q - p) * m / n for p, q in zip(verts[i], verts[j])]))) > .15
                           for m in range(1, n))
            if max(abs(a - b) for a, b in zip(wi, w_of(j))) > .2:
                return True
            if mpath and min(verts[i][11], verts[j][11]) < .9:
                n = min(8, int(d / BLEND_EDGE) + 1)
                return any(max(abs(a - b) for a, b in zip(wi, weights([p + (q - p) * m / n for p, q in zip(verts[i], verts[j])]))) > .2
                           for m in range(1, n))
            return False
        known = {}
        while stack:  # cut the longest edge while the mix changes along any edge, down to BLEND_EDGE metres
            t = stack.pop()
            ds = [math.dist(verts[t[k]][:3], verts[t[(k + 1) % 3]][:3]) for k in range(3)]
            at = max(range(3), key=lambda k: ds[k])
            cut = False
            if ds[at] > BLEND_EDGE and not DISTANT:
                for k in range(3):
                    i, j = t[k], t[(k + 1) % 3]
                    e = (min(i, j), max(i, j))
                    if e not in known:
                        known[e] = ds[k] > BLEND_EDGE / 2 and mixed(*e, ds[k])
                    cut = cut or known[e]
            if cut:
                stack += halve(t, at)
            else:
                done.append(t)
        stack, done = done, []
        while stack:  # neighbours of a cut edge are cut at the same point: no cracks
            t = stack.pop()
            at = next((k for k in range(3) if (min(t[k], t[(k + 1) % 3]), max(t[k], t[(k + 1) % 3])) in mid), None)
            if at is None:
                done.append(t)
            else:
                stack += halve(t, at)
        ids = {}

        def add(k, t, lift, al=None):
            vs, ts = out.setdefault(k, ([], []))
            r = []
            for i in t:
                if (k, i) not in ids:
                    ids[k, i] = len(vs)
                    v = verts[i]
                    vs.append([v[0] + v[3] * lift, v[1] + v[4] * lift, v[2] + v[5] * lift] + v[3:8] + [al[i] if al else 1.0])
                r.append(ids[k, i])
            ts.append(tuple(r))
        for t in done if BLEND and not DISTANT else ():
            ws = {i: w_of(i) for i in t}
            use = [n for n in range(4) if max(ws[i][n] for i in t) > .04]
            for n in use:
                if n == use[0]:
                    add((*layers[n], 0), t, 0)
                    continue
                al = {i: ws[i][n] / below if (below := sum(ws[i][m] for m in use if m <= n)) > .02 else 1.0 for i in t}
                if max(al.values()) > .03:
                    add((*layers[n], LAYER + n), t, .002 * n, al)
        for t in done if not BLEND or DISTANT else ():
            w, below, base = [sum(q) / 3 for q in zip(*(w_of(i) for i in t))], 0.0, True
            if DISTANT:  # one layer per triangle, nothing cut
                w = [float(i == w.index(max(w))) for i in range(4)]
            for n, (dif, nrm) in enumerate(layers):
                if w[n] < .06:
                    continue
                below += w[n]
                step = FADE if base else max(1, min(FADE, round(w[n] / below * FADE)))
                add((dif if step == FADE else f"{dif}~{step}", nrm, int(step != FADE)), t, 0 if base else .004 * n)
                base = False
    return out


def river_ice(mats):
    """GTA V's river ice is dark and glossy; the VI material is matt. So the clear ice is see-through (fine dither) over a river bed."""
    out = {}
    for key, (verts, tris) in mats.items():
        k = key
        if key[0].partition("~")[0] in ICE:
            if key[0] == "plg_dc_frozenriver_01" and not key[2]:
                b = out.setdefault((BED, ICE[0] + "_n", 0), ([], []))
                o = len(b[0])
                b[0].extend([v[0], v[1], v[2] - BED_DEPTH, *v[3:]] for v in verts)
                b[1].extend(tuple(i + o for i in t) for t in tris)
            k = (key[0].partition("~")[0] + "~ice" + (key[0].partition("~")[2] or str(FADE)), key[1], 1)
        a = out.setdefault(k, ([], []))
        o = len(a[0])
        a[0].extend(verts)
        a[1].extend(tuple(i + o for i in t) for t in tris)
    return out


def ice_texture(name, data, w, h, levels, fmt, step):
    """-> BC3: dark texels (clear ice) keep ICE_CLEAR of their coverage, white ones (snow) all; per-texel noise so it blends to glass."""
    import random
    rnd, out, o, n = random.Random(name), bytearray(), 0, 8 if fmt == 71 else 16
    edge = patches(name.partition("~")[0], w, h) if step < FADE else None
    w0 = w
    for m in range(levels):
        bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
        for b in range(bw * bh):
            blk = data[o + b * n + n - 8:o + b * n + n]
            c0, c1, ix = struct.unpack("<HHI", blk)
            l0, l1 = (((c >> 11) / 31 * .3 + (c >> 5 & 63) / 63 * .6 + (c & 31) / 31 * .1) for c in (c0, c1))
            pal = (l0, l1, (2 * l0 + l1) / 3, (l0 + 2 * l1) / 3)
            bits = 0
            for k in range(16):
                a = ICE_CLEAR + (1 - ICE_CLEAR) * max(0.0, min(1.0, (pal[ix >> 2 * k & 3] - .38) / .3))
                if edge:
                    x, y = (b % bw * 4 + k % 4) << m, (b // bw * 4 + k // 4) << m
                    a = a if edge[min(len(edge) - 1, y * w0 + x)] < step / FADE else 0
                bits |= (0 if rnd.random() < a else 1) << 3 * k
            out += b"\xff\x00" + bits.to_bytes(6, "little") + blk
        o += bw * bh * n
        w, h = max(1, w // 2), max(1, h // 2)
    return bytes(out)


_noise = {}
def patches(name, w, h):
    """Tileable field of soft patches, every value 0..1 equally common; the same for all steps of a texture, so they join up."""
    if (name, w, h) not in _noise:
        import random
        rnd, f = random.Random(name), [0.0] * (w * h)
        for cell, amp in ((8, 1.0), (4, .6), (2, .35)):
            nx, ny = max(1, w // cell), max(1, h // cell)
            g = [[rnd.random() for _ in range(nx)] for _ in range(ny)]
            s = [(x // cell % nx, (x // cell + 1) % nx, (lambda q: q * q * (3 - 2 * q))(x % cell / cell)) for x in range(w)]
            for y in range(h):
                v = y % cell / cell
                v, r0, r1 = v * v * (3 - 2 * v), g[y // cell % ny], g[(y // cell + 1) % ny]
                for x, (i, j, u) in enumerate(s):
                    f[y * w + x] += amp * ((r0[i] * (1 - u) + r0[j] * u) * (1 - v) + (r1[i] * (1 - u) + r1[j] * u) * v)
        for k, i in enumerate(sorted(range(w * h), key=f.__getitem__)):
            f[i] = (k + .5) / (w * h)
        _noise[name, w, h] = f
    return _noise[name, w, h]


def fade_texture(name, data, w, h, levels, fmt, step):
    """BC1/BC3 -> BC3 whose alpha shows step/FADE of the original in soft patches; every mip has its own, so the share stays right far away."""
    from bc3a import alphas
    base, out, o = name.partition("~")[0], bytearray(), 0
    for _ in range(levels):
        bw, bh, n = max(1, (w + 3) // 4), max(1, (h + 3) // 4), 8 if fmt == 71 else 16
        blk = data[o:o + bw * bh * n]
        o += len(blk)
        al, f, W = alphas(blk, bw * 4, bh * 4) if fmt == 77 else None, patches(base, bw * 4, bh * 4), bw * 4
        for b in range(bw * bh):
            bits, by, bx = 0, b // bw * 4, b % bw * 4
            for k in range(16):
                y, x = by + k // 4, bx + k % 4
                v = (al[y][x] / 255 if al else 1) * step / FADE - f[y * W + x]
                q = max(0, min(7, round(3.5 + 24 * v)))                       # soft edge, half way at the threshold
                bits |= (0 if q == 7 else 1 if q == 0 else 8 - q) << 3 * k
            out += b"\xff\x00" + bits.to_bytes(6, "little") + blk[b * n + n - 8:b * n + n]
        w, h = max(1, w // 2), max(1, h // 2)
    return bytes(out)


def fit_uv(verts, tris):
    """VI stores UV as s16/8192 (-4..4). Tiling ground UVs go far past that, so move each triangle
    by whole repeats (same picture) and copy a vertex when its triangles need different shifts."""
    out_v, out_t, seen = [], [], {}
    for t in tris:
        du = math.floor(min(verts[i][6] for i in t))
        dw = math.floor(min(verts[i][7] for i in t))
        tt = []
        for i in t:
            k = (i, du, dw)
            if k not in seen:
                v = list(verts[i])
                v[6] -= du
                v[7] -= dw
                seen[k] = len(out_v)
                out_v.append(v)
            tt.append(seen[k])
        out_t.append(tuple(tt))
    return out_v, out_t


def split_parts(verts, tris):
    """Chunks of at most MAX_PART_VERTS vertices (16-bit remap indices)."""
    parts, cur_t, remap, cur_v = [], [], {}, []
    for t in tris:
        new = [i for i in t if i not in remap]
        if cur_t and len(cur_v) + len(new) > MAX_PART_VERTS:
            parts.append((cur_v, cur_t))
            cur_t, remap, cur_v = [], {}, []
        tt = []
        for i in t:
            if i not in remap:
                remap[i] = len(cur_v)
                cur_v.append(verts[i])
            tt.append(remap[i])
        cur_t.append(tuple(tt))
    if cur_t:
        parts.append((cur_v, cur_t))
    return parts


# GTA VI's own beach sand in place of every sand of GTA V (SAND=0 keeps GTA V's). The tile only names the textures: the game takes them out of its own pools,
# as its dunes nb_nrb_02_dune_01_d_* do. parameter -> (mm3_64 of the name, joaat of the name)
SAND = re.compile(r'(cs_|ap_|og_|im_|hp_)?[a-z0-9_]*(dessand|bchsand|shoresand|shorewetsand|riverbedsand|uwsand|gullysand|dykesand|hp_sand_|rls_sand_|cs_sand_d|duneridge|beach_dune|desertgrnd01_002|sl_desscrub_05)')
VI_SAND = {P_DIFFUSE: (0x681FFE9F59446CA6, 0xDFA95041), P_COLOUR: (0x681FFE9F59446CA6, 0xDFA95041), P_NORMAL: (0x7043D8D8773AD3E5, 0x1D6309AA), P_SPEC: (0x3D8C0AD1258A2829, 0xEBD8A562)}
# GTA V's textures in the game's own pools (make_pool.py; the plugin serves them): the tile only names them. POOL=0: embedded as before
def pool():
    global _pool
    if _pool is None:
        f = Path(__file__).parent.parent / 'out/pool/names.txt'; _pool = {}
        if os.environ.get('POOL', '1') != '0' and not DISTANT and os.environ.get('BAKE') != '1' and f.exists():
            for l in open(f): q = l.split(); _pool[q[0]] = (int(q[2], 16), int(q[3], 16))
    return _pool
_pool = None
def vi_sand(mats):
    if os.environ.get('SAND') == '0': return mats
    out = {}
    for (dif, spec, cut), (vs, ts) in mats.items():
        if spec.startswith('T:'):
            *names, mask = spec[2:].split('|'); spec = 'T:' + '|'.join(['vi_sand,-' if SAND.match(n.split(',')[0]) else n for n in names] + [mask])
        elif not cut and SAND.match(dif): dif, spec = 'vi_sand', '-'
        a = out.setdefault((dif, spec, cut), ([], [])); o = len(a[0])
        a[0].extend(vs); a[1].extend(tuple(i + o for i in t) for t in ts)
    return out


def main():
    tpl, exp, tx, ty, out = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    size = float(sys.argv[sys.argv.index("--size") + 1]) if "--size" in sys.argv else 200.0
    zbase = float(sys.argv[sys.argv.index("--zbase") + 1]) if "--zbase" in sys.argv else 0.0
    mesh = Path(sys.argv[sys.argv.index("--mesh") + 1]) if "--mesh" in sys.argv else exp / "mesh.txt"
    if size == 200:  # tiles in the mountains have their origin up there: the full ones and the simple ones, whose place decides for both
        import area
        zbase += area.bases().get((tx, ty), 0.0)
    mats, (cx, cy) = read_tile(mesh, tx * size, ty * size, size, zbase)
    if not mats:
        print("empty tile")
        return 1
    mats = vi_sand(mats)
    ground = None
    if os.environ.get("BAKE") == "1":  # far tiles: the ground layers mixed in one picture (bake.py)
        import bake
        ground = bake.bake(mats, lambda n, limit: load_texture(exp / "tex", n, limit), "zbake", atlas.VIRT)
    mats = fade_levels(terrain_layers(mats, exp))
    fm = lambda n: int(next(iter([_info[exp / "tex"][n.partition("~")[0]]] if n.partition("~")[0] in _info[exp / "tex"] else [[0] * 5]))[4])
    load_texture(exp / "tex", "", 1)  # reads the list
    clean = {}
    for (dif, nrm, cut), (vs, ts) in mats.items():  # formats VI's shader cannot read; dithered copies do without a normal map
        if fm(dif) not in (71, 77) or DISTANT and "~" in dif:
            continue
        a = clean.setdefault((dif, nrm if nrm != "-" and not DISTANT and "~" not in dif and fm(nrm) in (71, 77, 80, 83) else "-", cut), ([], []))
        o = len(a[0])
        a[0].extend(vs)
        a[1].extend(tuple(i + o for i in t) for t in ts)
    mats = clean
    for vs, ts in [m for m in mats.values() if m[1]] if DISTANT else ():  # refine() cuts a triangle at every 3.4 repeats: five times the triangles, for nothing one sees from afar
        for k in (6, 7):
            span = sorted(max(vs[i][k] for i in t) - min(vs[i][k] for i in t) for t in ts)
            f = span[int(len(span) * .9)] / 3
            if f > 1:
                for v in vs:
                    v[k] /= f
            for n, t in enumerate(ts):  # the few that still repeat more: stretched on their own
                lo, hi = min(vs[i][k] for i in t), max(vs[i][k] for i in t)
                if hi - lo > 3.3:
                    ts[n] = tuple(range(len(vs), len(vs) + 3))
                    vs.extend([list(vs[i]) for i in t])
                    for v in vs[-3:]:
                        v[k] = (v[k] - lo) * 3.3 / (hi - lo)
    before, baked = len(mats), atlas.VIRT.get("zbake")
    if os.environ.get("ATLAS", "1") == "1":
        mats = atlas.pack(mats, lambda n, limit: load_texture(exp / "tex", n, limit))
    if ground:
        atlas.VIRT[ground[0]] = baked  # pack() empties the list
        mats[ground[0], "-", 0] = ground[1:]
    print(f"materials {before} -> {len(mats)}")
    order = in_order(mats)
    for i in range(0, len(order), CHUNK_MATS):  # name.zdr, name_b.zdr, name_c.zdr ...
        o = Path(out)
        path = o if i == 0 else o.with_name(f"{o.stem}_{chr(97 + i // CHUNK_MATS)}{o.suffix}")
        build({k: mats[k] for k in order[i:i + CHUNK_MATS]}, tpl, exp, path, f"{tx},{ty}")
    return 0


def build(mats, tpl, exp, out, label):
    v2vi.TEX_PREFIX = Path(out).stem.lower()
    d = zdr.load(tpl)
    s, g = bytearray(d.sys), bytearray(d.gfx)
    Q = lambda o: struct.unpack_from("<Q", s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF

    def put(data, align=16):
        s.extend(bytes((-len(s)) % align))
        at = len(s)
        s.extend(data)
        return at

    def gput(data):
        g.extend(bytes((-len(g)) % 256))
        at = len(g)
        g.extend(data)
        return at

    root_lods = [P(0x50 + 8 * L) for L in range(4) if Q(0x50 + 8 * L)]
    model = P(P(root_lods[0]))
    geo0 = P(P(model + 8))
    view0 = P(geo0 + 0x40)
    ibd0 = P(view0)
    tab0 = P(geo0 + 0x90)
    vg0 = Q(geo0 + 0x68) & 0xFFFFFFF
    hdr = bytes(g[vg0:vg0 + 0x80])
    o1 = (struct.unpack_from("<I", g, vg0 + 4)[0] >> 8) * 2
    colour = bytes(g[vg0 + o1:vg0 + o1 + 4])
    geo_t, view_t, ibd_t, tab_t = (bytes(s[geo0:geo0 + 0xA0]), bytes(s[view0:view0 + 0x40]),
                                   bytes(s[ibd0:ibd0 + 0x60]), bytes(s[tab0:tab0 + 0x140]))

    # materials -> shaders; parts -> geometries
    if os.environ.get("DECAL_TEST"):  # test: strips of 3 m along y, each with another bit of the draw mask off
        split = {}
        for key, (verts, tris) in mats.items():
            if key[2] != 2:
                split[key] = (verts, tris)
                continue
            for t in tris:
                k = [int(b) for b in os.environ["DECAL_TEST"].split(",")]
                k = k[int((sum(verts[i][1] for i in t) / 3 + 100) // 3) % len(k)]
                split.setdefault((key[0], key[1], 10 + k), (verts, []))[1].append(t)
        mats = split
    mat_list = in_order(mats)
    if os.environ.get("ONLY_MAT"):  # test: one material alone
        mat_list = [mat_list[int(os.environ["ONLY_MAT"])]]
    if len(mat_list) > MAX_GEOS - 8:  # the model counts geometries in 7 bits (+0x35 = n << 1)
        keep = set(sorted(mat_list, key=lambda k: -len(mats[k][1]))[:MAX_GEOS - 8])
        print("dropped small materials:", [k[0] for k in mat_list if k not in keep])
        mat_list = [k for k in mat_list if k in keep]
    geos, shader_of, boxes, areas = [], [], [], []
    mn, mx = [1e9] * 3, [-1e9] * 3
    total_v = total_t = 0
    for si, key in enumerate(mat_list):
        verts, tris = fit_uv(*refine(*mats[key]))
        v2vi.BONE = key[3] if len(key) > 3 else 2  # props that move: one part per bone
        if blended(key):  # GTA V's vertex alpha goes into the vertex colour (byte 3), as in the decal part of a stock prop
            verts = [[*v[:8], v2vi.octa(v[3:6]), int.from_bytes(colour[:3] + bytes([max(0, min(255, round(v[8] * 255)))]), "little")] for v in verts]
        else:
            verts = [v[:8] for v in verts]  # the packer takes a 9th value for a packed normal
        for pv, pt, (ib, nml, ntri, nrem) in meshlet_parts(verts, tris):
            vb, offsets, pmn, pmx = v2vi.vertex_blob(hdr, pv, colour)
            vb_off, ib_off = gput(vb), gput(ib)
            # clone the geometry records
            ibd = put(ibd_t)
            struct.pack_into("<Q", s, ibd + 0x28, 0x50000000 | (ibd + 0x40))
            struct.pack_into("<I", s, ibd + 8, len(ib) // 4)
            struct.pack_into("<Q", s, ibd + 0x18, 0x60000000 | ib_off)
            view = put(view_t)
            struct.pack_into("<Q", s, view, 0x50000000 | ibd)
            struct.pack_into("<HHI", s, view + 8, nml, ntri, nrem << 8)
            tab = put(tab_t)
            nverts = len(pv)
            for idx, k in ((4, 2), (16, 6), (20, 8), (24, 1), (28, 3)):
                struct.pack_into("<I", s, tab + 4 * idx, offsets[k])
            for idx, v in ((56, 4), (57, 4), (69, 0x1C), (70, 0x1E)):
                struct.pack_into("<I", s, tab + 4 * idx, v)
            struct.pack_into("<I", s, tab + 4 * 78, (nverts * 4) << 8 | 0x71)
            geo = put(geo_t)
            struct.pack_into("<Q", s, geo + 0x08, 0x50000000 | (geo + 0x50))
            struct.pack_into("<Q", s, geo + 0x40, 0x50000000 | view)
            struct.pack_into("<Q", s, geo + 0x78, 0x50000000 | (view + 0x20))
            struct.pack_into("<Q", s, geo + 0x90, 0x50000000 | tab)
            struct.pack_into("<I", s, geo + 0x58, len(vb) // 4)      # embedded VB descriptor: size in dwords
            struct.pack_into("<Q", s, geo + 0x68, 0x60000000 | vb_off)
            geos.append(geo)
            shader_of.append(si)
            boxes.append((pmn, pmx))
            areas.append(texture_area(pv, pt))
            mn = [min(mn[k], pmn[k]) for k in range(3)]
            mx = [max(mx[k], pmx[k]) for k in range(3)]
            total_v += nverts
            total_t += len(pt)
    n = len(geos)
    # model: geometry pointers, counts, boxes (+1 overall when several), shader index per geometry
    arr = put(b"".join(struct.pack("<Q", 0x50000000 | x) for x in geos))
    bx = b"".join(struct.pack("<8f", *a, a[0], *b, a[0]) for a, b in boxes)
    if n > 1:
        bx = struct.pack("<8f", *mn, mn[0], *mx, mx[0]) + bx  # overall box FIRST (stock); last = parts culled by a neighbour's box
    bxo = put(bx)
    sio = put(b"".join(struct.pack("<H", i) for i in shader_of))
    struct.pack_into("<Q", s, model + 0x08, 0x50000000 | arr)
    struct.pack_into("<HH", s, model + 0x10, n, n)
    # second geometry count the renderer walks: +0x35 = n << 1 | flag bit, +0x36 = n (stock props:
    # 1 -> 02 01, 2 -> 04 02, 3 -> 06 03). Left at the template's 2, only geometries 0 and 1 drew.
    if n > MAX_GEOS:
        raise SystemExit(f"{n} geometries: the model holds at most {MAX_GEOS}")
    s[model + 0x35] = (n << 1) & 0xFE | (s[model + 0x35] & 1)
    struct.pack_into("<H", s, model + 0x36, n)
    struct.pack_into("<H", s, model + 0x16, n)
    struct.pack_into("<Q", s, model + 0x18, 0x50000000 | bxo)
    struct.pack_into("<Q", s, model + 0x20, 0x50000000 | sio)
    # other LODs: keep their records but draw nothing
    for e in root_lods[1:]:
        m = P(P(e))
        sm = P(m + 0x20)  # their shader indices point into the template's group: keep them on shader 0
        for gi in range(struct.unpack_from("<H", s, m + 0x10)[0]):
            struct.pack_into("<H", s, sm + 2 * gi, 0)
            ib_go = Q(P(P(P(P(m + 8) + 8 * gi) + 0x40)) + 0x18) & 0xFFFFFFF  # geo -> view -> ibd
            if struct.unpack_from("<H", g, ib_go + 2)[0] != 0x8000:
                raise SystemExit(f"LOD index buffer not at {ib_go:#x}")  # a wrong pointer wiped our own mesh
            nm_, _, nt = struct.unpack_from("<HHH", g, ib_go)
            t0 = ib_go + 0x0C + 16 * nm_
            g[t0:t0 + 4 * nt] = bytes(4 * nt)
    struct.pack_into("<4f", s, 0x70, 9000.0, 9500.0, 9800.0, 10000.0)  # LOD switch distances
    streaming_record(s, put, root_lods, areas, boxes)

    # shaders: a fresh group array, one record per material, then the donor shader into each
    sg = P(0x10)
    rec0 = bytes(s[P(P(sg + 0x10)):P(P(sg + 0x10)) + 0x40])
    recs = [put(rec0) for _ in mat_list]
    sarr = put(b"".join(struct.pack("<Q", 0x50000000 | r) for r in recs))
    struct.pack_into("<Q", s, sg + 0x10, 0x50000000 | sarr)
    struct.pack_into("<HH", s, sg + 0x18, len(recs), len(recs))
    for si in range(len(recs)):
        blend = blended(mat_list[si])
        v2vi.transplant_shader(s, str(DECAL_DONOR if blend else DONOR), DECAL_SHADER if blend else DONOR_SHADER, si)
    # draw bucket: +0x39, mask u16 +0x3C (stock decal shader of the cablebox: 2 / 0xFF04). Bucket 3 is
    # drawn with the technique "deferredalphaclip" (texels under alpha 0.5 dropped).
    mask = 0xFF00
    for r_, key in zip(recs, mat_list):
        b = 2 if blended(key) else 3 if key[2] else 0
        s[r_ + 0x39] = b
        passes = 0xFF00 if key[2] < 2 else DECAL_PASSES if key[2] == 2 or blended(key) else 0xFF00 & ~(0x100 << key[2] - 10)
        struct.pack_into("<H", s, r_ + 0x3C, passes | 1 << b)
        mask |= 1 << b
    struct.pack_into("<4I", s, 0x80, mask, mask, mask, mask)

    # textures: each once, referenced by every shader that uses it
    flat = Path(__file__).parent.parent / "extract/gtav/soda_tex/vc2vi_flat_n.bin"
    uses = defaultdict(list)
    for si, (dif, nrm, *_) in enumerate(mat_list):
        uses[exp / "tex" / f"{dif}.bin"] += [(si, P_DIFFUSE), (si, P_COLOUR)]
        if dif == 'vi_sand': uses[exp / "tex/vi_sand.bin"] += [(si, P_NORMAL), (si, P_SPEC)]; continue
        nb = exp / "tex" / f"{nrm}.bin"
        uses[nb if nrm != "-" and nb.exists() else flat] += [(si, P_NORMAL)]
    spec = os.environ.get("SPEC_TEX", "")   # shine: a texture of one colour in extract/gtav/spec; without one the slot stays empty and the ground gleams
    if spec:
        uses[Path(__file__).parent.parent / f"extract/gtav/spec/vc2vi_spec_{spec}.bin"] += [(si, P_SPEC) for si in range(len(mat_list)) if mat_list[si][0] != 'vi_sand']
    embed_shared(s, g, uses)

    s.extend(bytes((-len(s)) % 16))
    g.extend(bytes((-len(g)) % 16))
    half = [(mx[k] - mn[k]) / 2 for k in range(3)]
    struct.pack_into("<4f", s, 0x20, *[(mx[k] + mn[k]) / 2 for k in range(3)], math.sqrt(sum(h * h for h in half)))
    struct.pack_into("<3f", s, 0x30, *mn)
    struct.pack_into("<3f", s, 0x40, *mx)
    global LAST_SYS; LAST_SYS = len(s) if len(s) <= 0x10000 else len(s) + -len(s) % 0x10000  # size of the first page of the file, for frag.py
    data = zdr.rsc8_loose(0xB1, bytes(s), bytes(g))
    Path(out).write_bytes(data)
    print(f"tile {label}: {len(mat_list)} materials, {n} parts, {total_v} verts, "
          f"{total_t} tris, {len(uses)} textures -> {out} ({len(data) / 1048576:.1f} MB) "
          f"bbox {[round(x, 1) for x in mn]} {[round(x, 1) for x in mx]}")


def meshlet_parts(verts, tris):
    """split_parts, then halve any part whose index buffer passes its counters
    (16-bit remap and triangle numbers, 11-bit meshlet number). Yields (verts, tris, index buffer tuple)."""
    todo = split_parts(verts, tris)[::-1]
    while todo:
        pv, pt = todo.pop()
        ok = len(pt) <= 0xFFFF
        if ok:
            try:
                r = v2vi.meshlet_buffer(pt, [v[:3] for v in pv], max_half=MAX_HALF)
                ok = r[3] <= 0xFFFF
            except (struct.error, SystemExit):
                ok = False
        if ok:
            yield pv, pt, r
        else:
            h = len(pt) // 2
            todo += [split_parts(pv, pt[h:])[0], split_parts(pv, pt[:h])[0]]


def texture_area(verts, tris):
    """Square metres per unit of UV area (what the texture streamer uses to pick mips)."""
    surface = mapped = 0.0
    for t in tris:
        a, b, c = (verts[i] for i in t)
        p = [b[k] - a[k] for k in range(3)]
        q = [c[k] - a[k] for k in range(3)]
        area = math.sqrt((p[1] * q[2] - p[2] * q[1]) ** 2 + (p[2] * q[0] - p[0] * q[2]) ** 2
                         + (p[0] * q[1] - p[1] * q[0]) ** 2)
        if area:
            surface += area
            mapped += abs((b[6] - a[6]) * (c[7] - a[7]) - (b[7] - a[7]) * (c[6] - a[6]))
    return surface / mapped if mapped else 0.0


def streaming_record(s, put, root_lods, areas, boxes):
    """Drawable +0xB0: texture density + box of EVERY geometry of EVERY LOD. The game sizes a stack
    array from the count at +0x38 and then copies all geometry pointers into it (game RVA 0x54BFF1):
    left at the template's 8, big tiles smashed the stack (crash at 0x528A1F7)."""
    H = lambda o: struct.unpack_from("<H", s, o)[0]
    P = lambda o: struct.unpack_from("<Q", s, o)[0] & 0xFFFFFFF
    areas, boxes = list(areas), list(boxes)
    lod_r, model_r = [], []
    models = geoms = 0
    for L, e in enumerate(root_lods):
        lod_r.append((models, models + H(e + 8)))
        for mi in range(H(e + 8)):
            n = H(P(P(e) + 8 * mi) + 0x36)
            model_r.append((geoms, geoms + n))
            geoms += n
            if L:  # emptied LODs: neutral entries
                areas += [1.0] * n
                boxes += [boxes[0]] * n
        models += H(e + 8)
    if not len(areas) == len(boxes) == geoms:
        raise SystemExit(f"streaming record: {len(areas)} areas for {geoms} geometries")
    pairs = lambda r: b"".join(struct.pack("<HH", *x) for x in r)
    parts = (
        (b"".join(struct.pack("<4f", a, 0, 0, 0) for a in areas), 4 * geoms),
        (pairs(lod_r), len(lod_r)),
        (pairs(model_r), len(model_r)),
        (pairs((i, i + 1) for i in range(geoms)), geoms),
        (b"".join(struct.pack("<20f", *a, 0, *b, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0) for a, b in boxes), geoms),
    )
    rec = b"".join(struct.pack("<QHHI", 0x50000000 | put(data), n, n, 0) for data, n in parts)
    struct.pack_into("<Q", s, 0xB0, 0x50000000 | put(rec + bytes(0x20)))


_info = {}
def load_texture(tdir, name, limit):
    """(w, h, levels, format, data) of a texture, its top mips dropped down to the limit; "name~step" = dithered copy"""
    if tdir not in _info:
        _info[tdir] = {l.split()[0]: l.split() for l in open(tdir / "textures.txt")}
    base, _, step = name.partition("~")
    if base not in _info[tdir]:
        return None
    w, h, levels, fmt = (int(x) for x in _info[tdir][base][1:5])
    data = (tdir / f"{base}.bin").read_bytes()
    bpb = 8 if fmt in (71, 80) else 16  # bytes per 4x4 block: DXT1/ATI1 8, DXT5/ATI2 16
    while max(w, h) > (min(limit, 256) if step else limit) and levels > 1:  # drop the top mip: 1/4 of the memory per step
        data = data[max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * bpb:]
        w, h, levels = max(1, w // 2), max(1, h // 2), levels - 1
    have, a, b, n = 0, w, h, 0  # some textures end before their last mip
    while n < levels and have + max(1, (a + 3) // 4) * max(1, (b + 3) // 4) * bpb <= len(data):
        have, a, b, n = have + max(1, (a + 3) // 4) * max(1, (b + 3) // 4) * bpb, max(1, a // 2), max(1, b // 2), n + 1
    levels = max(n, 1)
    if n == 0:  # an empty texture in GTA V's files: plain grey
        data = (b'' if bpb == 8 else b'\xff\xff' + bytes(6)) + b'\xef\x7b\xef\x7b' + bytes(4)
        data *= max(1, (w + 3) // 4) * max(1, (h + 3) // 4)
    if step and fmt in (71, 77):
        cache = Path(__file__).parent.parent / "out/texcache" / f"{tdir.parent.name}_{name}_{w}x{h}_{fmt}.bin"
        if cache.exists():
            data = cache.read_bytes()
        else:
            data = fade_texture(name, data, w, h, levels, fmt, int(step))
            cache.parent.mkdir(exist_ok=True)
            tmp = cache.with_suffix(f".{os.getpid()}")
            tmp.write_bytes(data)
            try: os.replace(tmp, cache)
            except PermissionError: os.path.exists(cache) or sys.exit("texture cache")  # another tile is writing or reading the same one
        fmt = 77
    return w, h, levels, fmt, data


def embed_shared(s, g, uses):
    """uses: {bin_path: [(shader index, param hash)]}. One dictionary entry per texture."""
    import vitex
    import mm3
    from make_test_zmap import joaat
    Q = lambda o: struct.unpack_from("<Q", s, o)[0]
    P = lambda o: Q(o) & 0xFFFFFFF
    sg = P(0x10)
    shaders = [P(P(sg + 0x10) + 8 * i) for i in range(struct.unpack_from("<H", s, sg + 0x18)[0])]
    made = []
    for bin_path, refs in uses.items():
        bin_path = Path(bin_path)
        tdir = bin_path.parent
        name = bin_path.stem
        stock = name == 'vi_sand' or name not in atlas.VIRT and pool().get(name.lower())
        if not stock: w, h, levels, fmt, data = atlas.VIRT[name] if name in atlas.VIRT else load_texture(tdir, name, MAX_TEX)
        if not stock: tiled, mips = vitex.tiled_chain(data, w, h, fmt, levels)
        uname = f"vc2vi_{v2vi.TEX_PREFIX}_{name.lower()}"
        h64, key = mm3.mm3_64(uname), joaat(uname)
        for si, ph in refs:
            if stock: h64, key = VI_SAND[ph] if name == 'vi_sand' else stock
            sh = shaders[si]
            pt = P(sh + 0x20)
            for k in range(s[pt + 1]):
                p2, dsc = struct.unpack_from("<II", s, pt + 8 + 8 * k)
                slot = Q(P(sh + 0x10) + 8 * (dsc // 4))
                if p2 == ph and slot >> 28 == 5:
                    r = P((slot & 0xFFFFFFF) + 0x30)
                    struct.pack_into("<Q", s, r + 8, h64)
                    if stock: struct.pack_into("<Q", s, r, Q(r) | 1)  # bit 0: look in the game's pools; every stock reference has it, without it the surface stays grey
                    struct.pack_into("<I", s, (P(r) & ~3) + 4, key)  # the record {6, 0, key} may lie before or behind the reference; its pointer leads to it (+4)
        if stock: continue
        g.extend(bytes((-len(g)) % 4096))
        data_off = len(g)
        g.extend(tiled)
        s.extend(bytes((-len(s)) % 16))
        rec = len(s)
        s.extend(struct.pack("<QQIIII", 0x50000000 | (rec + 0x14), h64, 6, 0, key, 0))
        tex = len(s)
        s.extend(vitex.texture_struct(tex, data_off, len(tiled), w, h, fmt, mips, rec))
        made.append((key, tex))
    made.sort()
    s.extend(bytes((-len(s)) % 16))
    keys = len(s)
    for key, _ in made:
        s.extend(struct.pack("<I", key))
    s.extend(bytes((-len(s)) % 16))
    ptrs = len(s)
    for _, tex in made:
        s.extend(struct.pack("<Q", 0x50000000 | tex))
    td = P(sg + 8)   # a dictionary without entries has no lists: 0, as in the game's own files. An address at the very end of the page stops the game at 0x4DA6315
    struct.pack_into("<QHHI", s, td + 0x20, (0x50000000 | keys) if made else 0, len(made), len(made), 0)
    struct.pack_into("<QHHI", s, td + 0x30, (0x50000000 | ptrs) if made else 0, len(made), len(made), 0)


if __name__ == "__main__":
    sys.exit(main())
