"""Minimal GTA VI drawable (.zdr) reader/patcher, from SixNG formats/02-resources and 07-models.

Usage:
  zdr.py info  carved.res
  zdr.py obj   carved.res out.obj                    decoded geometry as OBJ
  zdr.py build carved.res out.zdr [scale] [version]  repack as a loose RSC8 file (scale positions)
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from make_test_zmap import page_flags  # noqa: E402
import zlib  # noqa: E402


def rsc8_loose(version, sysb, gfx):
    """Loose RSC8 file as the game reads it (confirmed in game 2026-12-21 with prop_am_tablet_01a):
    "RSC8", u32 version (byte), u32 sys flags | version >> 4, u32 gfx flags | version & 0xf,
    then ONE raw deflate stream (windowBits -15) over sys (16-padded) + gfx."""
    sysb = sysb + bytes((-len(sysb)) % 16)
    # A page of 64 KiB or more is allocated as two chunks (size & 0x7FFF0000, then size & 0xFFF0) that are
    # not contiguous: pad it to whole 64 KiB so data (a texture) never straddles them.
    if len(sysb) > 0x10000:
        sysb += bytes((-len(sysb)) % 0x10000)
    if len(gfx) > 0x10000:
        gfx = gfx + bytes((-len(gfx)) % 0x10000)
    head = b"RSC8" + struct.pack("<III", version, page_flags(len(sysb)) | (version >> 4) & 0xF,
                                 (page_flags(len(gfx)) if gfx else 0) | version & 0xF)
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return head + c.compress(sysb + gfx) + c.flush()


def split_pages(res):
    pagemap = struct.unpack_from("<Q", res, 8)[0]
    assert pagemap >> 28 == 5, hex(pagemap)
    return pagemap & 0xFFFFFFF


class Drawable:
    def __init__(self, res, sys_len):
        self.sys = bytearray(res[:sys_len])
        self.gfx = bytearray(res[sys_len:])

    def ptr(self, v):
        kind, off = v >> 28, v & 0xFFFFFFF
        return ("sys", off) if kind == 5 else ("gfx", off) if kind == 6 else (None, None)

    def blobs(self):
        """Mesh-blob and index-buffer descriptors in the system page."""
        out = []
        for o in range(0, len(self.sys) - 0x20, 8):
            flags = struct.unpack_from("<H", self.sys, o + 0x10)[0]
            if flags not in (0x1601, 0x1380):
                continue
            kind, g = self.ptr(struct.unpack_from("<Q", self.sys, o + 0x18)[0])
            if kind != "gfx" or g >= len(self.gfx):
                continue
            dwords = struct.unpack_from("<I", self.sys, o + 0x08)[0]
            if flags == 0x1601 and struct.unpack_from("<I", self.gfx, g)[0] & 0xFFFF != 0x4042:
                continue
            out.append({"desc": o, "flags": flags, "gfx": g, "size": dwords * 4})
        return out

    def mesh(self, g):
        b = self.gfx
        slots = struct.unpack_from("<23I", b, g)
        base = struct.unpack_from("<3f", b, g + 0x60)
        axis = struct.unpack_from("<I", b, g + 0x6C)[0]
        step = struct.unpack_from("<3f", b, g + 0x70)
        offs = sorted((s >> 8) * 2 for s in slots if s and (s >> 8) * 2 > 0x80)
        v = (offs[0] - 0x80) // 8
        pts = []
        order = {2: (0, 1, 2), 1: (2, 0, 1), 0: (2, 1, 0)}.get(axis, (0, 1, 2))
        for i in range(v):
            q = struct.unpack_from("<Q", b, g + 0x80 + 8 * i)[0]
            sx = (q >> 8) & 0xFFFFFF
            sy = (((q >> 32) & 0xFFFF) << 8) | (q & 0xFF)
            sz = q >> 48
            s = (sx * step[0] + base[0], sy * step[1] + base[1], sz * step[2] + base[2])
            p = [0.0, 0.0, 0.0]
            for slot, axis_i in enumerate(order):
                p[axis_i] = s[slot]
            pts.append(p)
        return {"verts": v, "base": base, "step": step, "axis": axis, "slots": slots, "points": pts}

    def indices(self, g):
        b = self.gfx
        n = struct.unpack_from("<H", b, g)[0]
        t, r = struct.unpack_from("<II", b, g + 4)
        descs = [struct.unpack_from("<IHHI4x", b, g + 0x0C + 16 * k) for k in range(n)]
        tri_at = g + 0x0C + 16 * n
        remap_at = tri_at + 4 * t
        remap = struct.unpack_from(f"<{r}H", b, remap_at)
        starts, prev, wrap = [], 0, 0
        for d in descs:
            s = d[1] + wrap
            if s < prev:
                wrap += 0x10000
                s += 0x10000
            starts.append(s)
            prev = s
        tris = []
        for k in range(t):
            w = struct.unpack_from("<I", b, tri_at + 4 * k)[0]
            ml = w >> 21
            loc = (w & 0x7F, (w >> 7) & 0x7F, (w >> 14) & 0x7F)
            if ml >= n:
                continue
            tri = tuple(remap[starts[ml] + x] for x in loc)
            if len(set(tri)) == 3:
                tris.append(tri)
        return {"meshlets": n, "triangles": t, "remap": r, "tris": tris}


def load(path):
    """System page = whole zlib streams up to the first one that passes the page-map offset
    (stream sizes from the <file>.streams sidecar written by find_drawables.py)."""
    res = Path(path).read_bytes()
    pm = split_pages(res)
    side = Path(str(path) + ".streams")
    sys_len = pm
    if side.exists():
        total = 0
        for n in map(int, side.read_text().split()):
            total += n
            if total > pm:
                sys_len = total
                break
    return Drawable(res, sys_len)


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    d = load(path)
    blobs = d.blobs()
    if cmd == "info":
        print(f"sys {len(d.sys)} gfx {len(d.gfx)} bbox {struct.unpack_from('<3f', d.sys, 0x30)} {struct.unpack_from('<3f', d.sys, 0x40)}")
        for bl in blobs:
            if bl["flags"] == 0x1601:
                m = d.mesh(bl["gfx"])
                print(f"  mesh @sys{bl['desc']:#x} gfx{bl['gfx']:#x} size {bl['size']} verts {m['verts']} axis {m['axis']} "
                      f"slots {[f'{k}:{s & 0xff:02x}' for k, s in enumerate(m['slots']) if s]}")
            else:
                ix = d.indices(bl["gfx"])
                print(f"  index @sys{bl['desc']:#x} gfx{bl['gfx']:#x} meshlets {ix['meshlets']} tris {ix['triangles']} remap {ix['remap']} kept {len(ix['tris'])}")
    elif cmd == "obj":
        lines, base = [], 1
        meshes = [b for b in blobs if b["flags"] == 0x1601]
        idx = [b for b in blobs if b["flags"] == 0x1380]
        for m_bl, i_bl in zip(meshes, idx):
            m = d.mesh(m_bl["gfx"])
            ix = d.indices(i_bl["gfx"])
            lines += [f"v {p[0]:.4f} {p[1]:.4f} {p[2]:.4f}" for p in m["points"]]
            lines += [f"f {a + base} {b + base} {c + base}" for a, b, c in ix["tris"]]
            base += m["verts"]
        Path(sys.argv[3]).write_text("\n".join(lines))
        print(f"wrote {sys.argv[3]}: {base - 1} vertices")
    elif cmd == "build":
        scale = float(sys.argv[4]) if len(sys.argv) > 4 else 1.0
        version = int(sys.argv[5], 0) if len(sys.argv) > 5 else 0xB1
        if scale != 1.0:
            for bl in blobs:
                if bl["flags"] == 0x1601:
                    g = bl["gfx"]
                    for o in (0x60, 0x70):
                        v = struct.unpack_from("<3f", d.gfx, g + o)
                        struct.pack_into("<3f", d.gfx, g + o, *(x * scale for x in v))
            for o in (0x30, 0x40):
                v = struct.unpack_from("<3f", d.sys, o)
                struct.pack_into("<3f", d.sys, o, *(x * scale for x in v))
        data = rsc8_loose(version, bytes(d.sys), bytes(d.gfx))
        Path(sys.argv[3]).write_bytes(data)
        print(f"wrote {sys.argv[3]} ({len(data)} bytes, scale {scale}, version {version:#x})")


if __name__ == "__main__":
    main()
