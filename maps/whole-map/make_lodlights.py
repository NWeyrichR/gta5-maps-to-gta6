"""Writes the island's distant lights as a pair of native map files (GTA VI's own system).

    make_lodlights.py stockDIST.hex stockLOD.hex outdir      (the pair in use: 752494000 752498000)

DIST file: point, colour, intensity; a small bright dot seen up to 10 km away. LOD file: direction, range, cones; the light on the ground, nearer.
VISE only takes a map file that replaces a stock one, so this rewrites a stock pair that is always loaded and covers the island:
its own 16 lights stay, ours are added. The file names come from tools/namefor (out/names.txt: "key name").
"""
import math, os, re, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import inflate_at
from meta7a import Meta
from make_test_zmap import joaat
from mm3 import mm3_64
import zdr
CX = 4500.0
half = lambda v: struct.unpack("<H", struct.pack("<e", v))[0]


def lamps(path):
    """GTA V's own lamps, one line each: name x y z dx dy dz r g b intensity range type inner outer (see cwx)"""
    out = []
    for l in open(path):
        q = l.split(); x, y, z = map(float, q[1:4])
        out.append(dict(name=q[0], p=(CX + x - 5300, 4250 + y + 5100, z - 28), d=tuple(map(float, q[4:7])), c=tuple(map(int, q[7:10])), i=float(q[10]), r=float(q[11]), rest=q[12:]))
    return out


def pack(version, sysb):
    """The game inflates every loose resource (one raw deflate stream), while VISE refuses a map file smaller than its pages:
    a stored deflate stream (level 0) suits both. Stock map files are version 3 (read from the mounted archives), not 0x7A."""
    # The game allocates the whole 64 KB steps and the rest apart: a list that runs across both is torn. So bigger files have no rest, like many stock ones.
    sysb += bytes(-len(sysb) % (0x10000 if len(sysb) > 0x10000 else 16)); c = zlib.compressobj(0, zlib.DEFLATED, -15)
    return b"RSC8" + struct.pack("<III", version, zdr.page_flags(len(sysb)) | version >> 4, version & 15) + c.compress(sysb) + c.flush()


def keep_pages(data_end, size):
    """header +0x4E: how many 4 KB pages the game keeps after loading (header, data, block list; the type tables are dropped); 0 = keep all"""
    n = (data_end + 4095) // 4096; return n if n < (size + 4095) // 4096 else 0


class Out:
    """A meta page rebuilt from a stock one, in the stock order: header, data blocks (one per type), block list, then the type tables.
    The order matters: only the first pages (header +0x4E) stay in memory after loading."""
    def __init__(self, sysb): self.m = Meta(sysb); self.old = bytes(sysb); self.t = {}

    def add(self, h, data):
        """appends to the block of this type; returns the reference (block number + byte offset)"""
        if h not in self.t: self.t[h] = bytearray()
        d = self.t[h]; at = len(d); d += data + bytes(-len(data) % 8 if h != 0xE2CBCFD4 else 0); return at << 20 | list(self.t).index(h) + 1

    def close(self, patch):
        first = struct.unpack_from("<Q", self.old, 8)[0] & 0xFFFFFFF; ends = [(b["ptr"] & 0xFFFFFFF) + b["size"] for b in self.m.blocks]
        assert max(ends) <= first, "stock data is not in front of the type tables"
        out = bytearray(self.old[:0x60]); rows = b""; patch(self.t[0xD3593FA6])
        for h, d in self.t.items():
            out += bytes(-len(out) % 16); rows += struct.pack("<IIQ", h, len(d), 0x50000000 + len(out)); out += d
        out += bytes(-len(out) % 16); at = len(out); out += rows; move = len(out) - first
        tables = bytearray(self.old[first:]); self.moved = 0
        def shift(buf, k):
            v = struct.unpack_from("<Q", buf, k)[0]
            if 0x50000000 + first <= v < 0x50000000 + len(self.old): struct.pack_into("<Q", buf, k, v + move); self.moved += 1
        for k in range(0, len(tables) - 7, 8): shift(tables, k)
        for k in range(0, 0x60, 8): shift(out, k)
        out += tables
        struct.pack_into("<Q", out, 0x38, 0x50000000 + at); struct.pack_into("<H", out, 0x4C, len(self.t))
        struct.pack_into("<I", out, 0x20, list(self.t).index(0xD3593FA6) + 1)  # number of the root block
        struct.pack_into("<H", out, 0x4E, keep_pages(first + move, len(out)))
        return bytes(out)


def clusters(L, size=16):
    """splits the lamps in halves along the longer side until a group has at most 16"""
    if len(L) <= size: return [L]
    ax = max((0, 1), key=lambda k: max(l["p"][k] for l in L) - min(l["p"][k] for l in L)); L = sorted(L, key=lambda l: l["p"][ax]); h = len(L) // 2
    return clusters(L[:h], size) + clusters(L[h:], size)


# columns of the two tables: offset, block type, struct format
DIST = {"p": (0, 0xE2CBCFD4, "3f"), "rgb": (16, 0x15, "I"), "power": (32, 0x21, "f"), "set": (48, 0x15, "I"), "id": (64, 0x15, "I"), "t0": (80, 0x13, "H"),
        "t1": (96, 0x13, "H"), "phase": (112, 0x13, "H"), "blink": (128, 0x13, "H"), "type": (144, 0x11, "B"), "flag": (160, 0x11, "B")}
LOD = {"dir": (0, 0xE2CBCFD4, "3f"), "range": (16, 0x21, "f"), "exp": (32, 0x21, "f"), "state": (48, 0x11, "B"), "inner": (64, 0x11, "B"), "outer": (80, 0x11, "B"),
       "tan": (96, 0x15, "I"), "planes": (128, 0x15, "I"), "fade": (144, 0x11, "B")}


def root_of(m):
    b = next(b for b in m.blocks if b["hash"] == 0xD3593FA6); return bytearray(m.data(b["ptr"], b["size"]))


def column(m, r, at, fmt):
    ref, n = struct.unpack_from("<QH", r, at)
    if not n: return []
    b = m.blocks[(ref & 0xFFF) - 1]; d = m.data(b["ptr"], b["size"]); z = struct.calcsize("<" + fmt); v = [struct.unpack_from("<" + fmt, d, (ref >> 20) + z * k) for k in range(n)]
    return [x[0] if len(x) == 1 else x for x in v]


def stock_lights(md, ml):
    """every stock light of the pair with all its fields, so that it goes back unchanged"""
    rd, rl = root_of(md), root_of(ml); C = {k: column(md, rd, 656 + a, f) for k, (a, _, f) in DIST.items()}; C.update({k: column(ml, rl, 496 + a, f) for k, (a, _, f) in LOD.items()})
    return [{k: v[i] for k, v in C.items()} for i in range(len(C["p"]))]


def write(stock, L, G, table, base, boxes, grow):
    """the same map file with its light table replaced by L (groups G); name, keys and everything else stay"""
    o = Out(stock); r = root_of(o.m); lo = [min(l["p"][k] - l["range"] for l in L) for k in range(3)]; hi = [max(l["p"][k] + l["range"] for l in L) for k in range(3)]
    ext = [list(struct.unpack_from("<3f", r, a)) for a in (144, 160, 176, 192)]
    old = o.m.blocks; keep = {}
    def carried(at):  # an array we do not touch (the clip planes) moves with its data
        ref, n = struct.unpack_from("<QHH", r, at)[:2]
        if n: b = old[(ref & 0xFFF) - 1]; d = o.m.data(b["ptr"], b["size"]); z = {0x34: 16, 0x21: 4}[b["hash"]]; keep[at] = (b["hash"], d[ref >> 20:(ref >> 20) + z * n], n)
    for at in (1088, 1104):
        if base == 496:
            carried(at); h, d, n = keep.get(at, (0x34 if at == 1088 else 0x21, b"", 0))
            keep[at] = (h, d + b"".join(struct.pack("<4f", *p) if at == 1088 else struct.pack("<f", .05) for p in PLANES), n + len(PLANES))
    for k in range(3):  # boxes only grow: what the stock file covered stays covered
        ext[0][k] = min(ext[0][k], lo[k] - grow); ext[1][k] = max(ext[1][k], hi[k] + grow); ext[2][k] = min(ext[2][k], lo[k]); ext[3][k] = max(ext[3][k], hi[k])
    for a, v in zip((144, 160, 176, 192), ext): struct.pack_into("<4f", r, a, *v, v[0])
    o.add(0xD3593FA6, bytes(r)); refs = [(at, o.add(h, d), n) for at, (h, d, n) in keep.items()]
    for k, (at, h, f) in table.items(): refs.append((base + at, o.add(h, b"".join(struct.pack("<" + f, *(l[k] if isinstance(l[k], tuple) else (l[k],))) for l in L)), len(L)))
    refs.append((base + boxes, o.add(0xF377E8C8, b"".join(box(g, base == 496) for g in G)), len(G)))
    if base == 656:
        ids = o.add(0x13, struct.pack(f"<{len(L)}H", *range(len(L)))); rows, at = b"", 0
        for g in G: rows += struct.pack("<QHHI", ids + (at * 2 << 20), len(g), len(g), 0); at += len(g)
        refs.append((base + 208, o.add(0x52, rows), len(G)))
    def patch(root):
        for at, ref, k in refs: struct.pack_into("<QHHI", root, at, ref, k, k, 0)
    return o.close(patch)


def box(g, lit):
    pad = lambda l: l["range"] if lit else .1
    a = [min(l["p"][k] - pad(l) for l in g) for k in range(3)]; b = [max(l["p"][k] + pad(l) for l in g) for k in range(3)]
    return struct.pack("<8f", *a, a[0] if lit else 0.0, *b, b[0] if lit else .2)


# Clip planes keep the light of a room or porch off the roof above it. They are relative to the lamp: only what has
# x*a + y*b + z*c + d > 0 is lit; the second table holds a small number per plane (0 to 0.2 in stock files).
ROOF = (0.0, 0.0, -1.0, .15)  # nothing higher than 15 cm above the lamp
PLANES = []  # filled by ours()


def plane(p):
    """number of a clip plane of ours, counted from 1; equal ones are shared"""
    p = tuple(round(v, 3) + 0.0 for v in p)
    if p not in PLANES: PLANES.append(p)
    return PLANES.index(p) + 1


def octa(v):
    """a direction as two half floats (octahedral, 0.5 = 0)"""
    k = sum(abs(c) for c in v); x, y = v[0] / k, v[1] / k
    if v[2] < 0: x, y = (1 - abs(y)) * (1 if x >= 0 else -1), (1 - abs(x)) * (1 if y >= 0 else -1)
    return half(x * .5 + .5) | half(y * .5 + .5) << 16


INDOOR = float(os.environ.get("INDOOR", .5))  # the script drew these at half the strength
SIGNAL = .3  # traffic and crossing lights are as strong as street lamps in GTA V and would paint the trees around them
def signal(c): return max(c) > 200 and sorted(c)[1] < 60 or c[1] == 255 and c[0] < 100 and c[2] < 130


def ours(l, i, gain):
    """One GTA V lamp in GTA VI's fields. A spot goes dark while the camera is inside its cone (in the stock game a real lamp takes over there),
    a point does not: so every spot becomes a point that only lights what is in front of it."""
    t = l["rest"]; spot = t[1] == "Spot"; k = math.sqrt(sum(c * c for c in l["d"])); d = tuple(c / k for c in l["d"]) if k > .01 else (0.0, 0.0, -1.0)
    half_angle = float(t[3]) if spot else 180; reach = l["r"] * (.6 if half_angle < 40 else 1)  # a narrow beam: smaller, or it floods the place
    cut = plane((*d, .1)) if spot else 0 if "church" in l["name"] else plane(ROOF)
    x, y, z = d; n = (0, -z, y) if abs(x) < .9 else (z, 0, -x)
    return {"p": l["p"], "rgb": 0xFF << 24 | l["c"][2] << 16 | l["c"][1] << 8 | l["c"][0], "power": l["i"] * gain * (SIGNAL if signal(l["c"]) else 1) * l.get("scale", 1), "set": joaat("vc2vi_lamp"), "id": joaat(f"vc2vi_lamp_{i}"),
            "t0": half(1.0), "t1": 0, "phase": half(100.0 + 37.0 * i % 900), "blink": 0, "type": 1, "flag": 0, "dir": d, "range": reach, "exp": 1.0, "state": 0,
            "inner": 0, "outer": 120, "tan": octa(n), "planes": cut, "fade": 255}


def indoor(path=os.environ.get("INDOOR_LIGHTS", "D:/GTAV/extract/no_indoor.txt")):
    """lamps of rooms and tunnels: always on; without fairy lights and red alarm beams"""
    out = []
    for l in open(path):
        q = l.split(); r, g, b = map(int, q[7:10]); x, y, z = map(float, q[1:4])
        if float(q[11]) < .5 or (g < 20 and b < 20) or q[0].startswith("prop_cs"): continue
        out.append(dict(name="indoor", p=(CX + x - 5300, 4250 + y + 5100, z - 28), d=(0.0, 0.0, -1.0), c=(r, g, b), i=float(q[10]), r=float(q[11]), rest=["", "Point", "0", "0"], scale=INDOOR))
    return out


def near_table(mine, inside, lib="D:/GTAV/out/phase_beach/lib"):
    """The game leaves out a distant lamp while the camera is within its range (a stock map has a real lamp there). The script draws an ordinary
    light just then, so it needs the same lamps. One text per square of 100 m (key = floor(x/100)*1000 + floor(y/100)): "x,y,z,r,g,b,range,power[,1];..."
    with 1 = indoors. The script reads only the squares round the camera: 30,000 lamps as tables made the game stand still for seconds."""
    sq = {}
    for n, l in enumerate(mine):
        x, y, z = l["p"]; k = math.floor(round(x, 2) / 100) * 1000 + math.floor(round(y, 2) / 100)
        sq.setdefault(k, []).append("%.2f,%.2f,%.2f,%d,%d,%d,%g,%g%s" % (x, y, z, l["rgb"] & 255, l["rgb"] >> 8 & 255, l["rgb"] >> 16 & 255, round(l["range"], 2), round(l["power"], 1), ",1" if n >= len(mine) - inside else ""))
    parts, size = [[]], 0
    for k, q in sorted(sq.items()):
        r = '[%d]="%s",' % (k, ";".join(q))
        if size + len(r) > 200000: parts.append([]); size = 0
        parts[-1].append(r); size += len(r) + 1
    os.makedirs(lib, exist_ok=True)
    for f in os.listdir(lib):
        if f.startswith("vc2vi_data_"): os.remove(f"{lib}/{f}")
    for k, q in enumerate(parts, 1): open(f"{lib}/vc2vi_data_lamps_{k}.luau", "w", newline="\n").write("return {\n" + "\n".join(q) + "\n}\n")
    t = open("D:/GTAV/tools/luau_beach.luau", encoding="utf-8").read(); assert "--LAMPS--" in t
    t = t.replace("--LAMPS--", "\n".join(f'for k, text in pairs(require("vc2vi_data_lamps_{k}")) do LAMP_TEXT[k] = text end' for k in range(1, len(parts) + 1)))
    open("D:/GTAV/out/phase_beach/vc2vi_beach.luau", "w", encoding="utf-8", newline="\n").write(t); print(len(mine), "lamps,", inside, "indoors,", len(parts), "modules, script", len(t))


def main():
    f = open("C:/Users/nic/Documents/GTAVI/levels.rpf", "rb"); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    sd, sl = (inflate_at(f, int(a, 16) + 16)[0] for a in sys.argv[1:3]); gain = float(os.environ.get("GAIN", 80))
    I = indoor(); mine = [ours(l, i, gain) for i, l in enumerate(lamps(os.environ.get("LAMPS", "D:/GTAV/extract/beach_lights.txt")) + I)]; stock = stock_lights(Meta(sd), Meta(sl))
    n = struct.unpack_from("<H", root_of(Meta(sl)), 1088 + 8)[0]
    for l in mine:
        if l["planes"]: l["planes"] = n + l["planes"] - 1 | n + l["planes"] << 16  # first plane, one past the last
    near_table(mine, len(I))
    G = clusters(stock) + clusters(mine); L = [l for g in G for l in g]
    for s, tab, base, boxes, grow in ((sd, DIST, 656, 192, 10000.0), (sl, LOD, 496, 112, 3500.0)):
        key = struct.unpack_from("<Q", root_of(Meta(s)), 16)[0]; d = write(s, L, G, tab, base, boxes, grow); Meta(d)
        nm = next(n.rstrip("\n").split(" ", 1)[1] for n in open(out / "names.txt") if n.startswith(f"{key:016x} ")); assert mm3_64(nm) == key
        (out / f"{nm}.zmap").write_bytes(pack(3, d)); (out / ("dist.sys" if base == 656 else "lod.sys")).write_bytes(d); print(f"{key:016x} {nm}.zmap", len(d), "bytes,", len(stock), "stock +", len(mine), "ours,", len(G), "groups")


if __name__ == "__main__": main()
