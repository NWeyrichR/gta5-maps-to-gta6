"""Writes the island's distant lights as a pair of native map files (GTA VI's own system).

    make_lodlights.py stockDIST.hex stockLOD.hex outdir      (the pair in use: 752494000 752498000)

DIST file: point, colour, intensity; a small bright dot seen up to 10 km away. LOD file: direction, range, cones; the light on the ground, nearer.
VISE only takes a map file that replaces a stock one, so this rewrites a stock pair that is always loaded and covers the island:
its own 16 lights stay, ours are added. The file names come from tools/namefor (out/names.txt: "key name").
"""
import math, os, struct, sys, zlib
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
        out.append(dict(p=(CX + x - 5300, 4250 + y + 5100, z - 28), d=tuple(map(float, q[4:7])), c=tuple(map(int, q[7:10])), i=float(q[10]), r=float(q[11]), rest=q[12:]))
    return out


def pack(version, sysb):
    """The game inflates every loose resource (one raw deflate stream), while VISE refuses a map file smaller than its pages:
    a stored deflate stream (level 0) suits both. Stock map files are version 3 (read from the mounted archives), not 0x7A."""
    sysb += bytes(-len(sysb) % 16); c = zlib.compressobj(0, zlib.DEFLATED, -15)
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
        if base == 496: carried(at)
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


SIGNAL = .3  # traffic and crossing lights are as strong as street lamps in GTA V and would paint the trees around them
def signal(c): return max(c) > 200 and sorted(c)[1] < 60 or c[1] == 255 and c[0] < 100 and c[2] < 130


def ours(l, i, gain):
    """one GTA V lamp in GTA VI's fields"""
    t = l["rest"]; kind = {"Point": 1, "Spot": 2, "Capsule": 4}[t[1]]; k = math.sqrt(sum(c * c for c in l["d"])); d = tuple(c / k for c in l["d"]) if k > .01 else (0.0, 0.0, -1.0)
    x, y, z = d; n = (0, -z, y) if abs(x) < .9 else (z, 0, -x); k = math.sqrt(sum(c * c for c in n)); n = [c / k for c in n]; deg = lambda v: min(255, round(v * 1.4117647))
    return {"p": l["p"], "rgb": 0xFF << 24 | l["c"][2] << 16 | l["c"][1] << 8 | l["c"][0], "power": l["i"] * gain * (SIGNAL if signal(l["c"]) else 1), "set": joaat("vc2vi_lamp"), "id": joaat(f"vc2vi_lamp_{i}"),
            "t0": half(1.0), "t1": 0, "phase": half(100.0 + 37.0 * i % 900), "blink": 0, "type": kind, "flag": 0, "dir": d, "range": l["r"], "exp": 1.0, "state": 96,
            "inner": deg(float(t[2])) if kind == 2 else 0, "outer": deg(float(t[3])) if kind == 2 else 255, "tan": half(n[0] * .5 + .5) | half(n[1] * .5 + .5) << 16, "planes": 0, "fade": 255}


def main():
    f = open("C:/Users/nic/Documents/GTAVI/levels.rpf", "rb"); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
    sd, sl = (inflate_at(f, int(a, 16) + 16)[0] for a in sys.argv[1:3]); gain = float(os.environ.get("GAIN", 80))
    mine = [ours(l, i, gain) for i, l in enumerate(lamps(os.environ.get("LAMPS", "D:/VC2VI/extract/ny2/hd/lights.txt")))]; stock = stock_lights(Meta(sd), Meta(sl))
    G = clusters(stock) + clusters(mine); L = [l for g in G for l in g]
    for s, tab, base, boxes, grow in ((sd, DIST, 656, 192, 10000.0), (sl, LOD, 496, 112, 3500.0)):
        key = struct.unpack_from("<Q", root_of(Meta(s)), 16)[0]; d = write(s, L, G, tab, base, boxes, grow); Meta(d)
        nm = next(n.rstrip("\n").split(" ", 1)[1] for n in open(out / "names.txt") if n.startswith(f"{key:016x} ")); assert mm3_64(nm) == key
        (out / f"{nm}.zmap").write_bytes(pack(3, d)); (out / ("dist.sys" if base == 656 else "lod.sys")).write_bytes(d); print(f"{key:016x} {nm}.zmap", len(d), "bytes,", len(stock), "stock +", len(mine), "ours,", len(G), "groups")


if __name__ == "__main__": main()
