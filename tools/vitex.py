from pathlib import Path
"""GTA VI texture helpers: Xbox Series tiling and embedded texture dictionaries (SixNG §3/§4).
Tiles of 16x16 elements, row-major, row pitch padded to 16 elements. In-tile bit order (LSB first):
8-byte elements x0 y0 y1 x1 x2 y2 x3 y3; 16-byte elements y0 y1 x0 x1 y2 x2 y3 x3.
Mips stored smallest first, each at align_up(sum of smaller mips, 4096). Only mips >= 16x16 elements are
written (no packed mip tail)."""
import struct

BPE = {71: 8, 72: 8, 80: 8, 81: 8, 74: 16, 77: 16, 78: 16, 83: 16, 95: 16, 98: 16, 99: 16}
ORDER8 = ("x", 0), ("y", 0), ("y", 1), ("x", 1), ("x", 2), ("y", 2), ("x", 3), ("y", 3)
ORDER16 = ("y", 0), ("y", 1), ("x", 0), ("x", 1), ("y", 2), ("x", 2), ("y", 3), ("x", 3)


def _intile(order):
    lut = [0] * 256
    for lx in range(16):
        for ly in range(16):
            v = 0
            for bit, (axis, k) in enumerate(order):
                v |= (((lx if axis == "x" else ly) >> k) & 1) << bit
            lut[ly * 16 + lx] = v
    return lut


def tile_mip(data, wb, hb, e):
    lut = _intile(ORDER8 if e == 8 else ORDER16)
    pw, ph = -(-wb // 16) * 16, -(-hb // 16) * 16
    out = bytearray(pw * ph * e)
    tiles_x = pw // 16
    for y in range(hb):
        for x in range(wb):
            t = (y // 16) * tiles_x + x // 16
            o = (t * 256 + lut[(y % 16) * 16 + x % 16]) * e
            s = (y * wb + x) * e
            out[o:o + e] = data[s:s + e]
    return bytes(out)


def tiled_chain(full, w, h, fmt, levels):
    """full = linear BCn chain, mip 0 first (as CodeWalker gives it). Returns (bytes, mips used).
    Tiled by tools/vtile (VODKA's own console layout code), swizzle SW_4KB_S (5), the mode VODKA
    gives a loaded texture of layout 0. Mips below 16 elements a side are left out."""
    import subprocess, tempfile, os
    e = BPE[fmt]
    n, size = 0, 0
    for m in range(levels):
        wb, hb = max(1, (w >> m) // 4), max(1, (h >> m) // 4)
        if n and (wb < 16 or hb < 16):
            break
        n += 1
        size += wb * hb * e
    tool = Path(__file__).parent / "vtile" / "target" / "release" / "vtile.exe"
    with tempfile.TemporaryDirectory() as d:
        src, dst = os.path.join(d, "in.bin"), os.path.join(d, "out.bin")
        Path(src).write_bytes(full[:size])
        subprocess.run([str(tool), "tile", src, str(w), str(h), str(fmt), str(n), "5", dst], check=True, capture_output=True)
        out = Path(dst).read_bytes()
    return out, n


def texture_struct(sys_base, data_gfx_off, total, w, h, fmt, mips, rec_ptr):
    """0x70-byte texture struct, copied from stock dictionaries (data.rpf UI dicts, batchlod drawables)."""
    t = bytearray(0x70)
    # The game sizes a loaded texture as (u16 +0x0C & 0xFFF) * u32 +0x08 (RVA 0x3250DE) and VODKA
    # refuses one of size 0: +0x0C = element bytes << 8 | 16, +0x08 = bytes / 16.
    unit = (BPE[fmt] << 8) & 0xFFF or 16
    assert total % unit == 0
    struct.pack_into("<I", t, 0x08, total // unit)
    struct.pack_into("<H", t, 0x0C, (BPE[fmt] << 8 | unit) if unit == 16 else BPE[fmt] << 8)
    t[0x0F] = 8
    struct.pack_into("<I", t, 0x10, 0x980)
    struct.pack_into("<Q", t, 0x18, 0x60000000 | data_gfx_off)
    struct.pack_into("<Q", t, 0x28, 0x50000000 | (sys_base + 0x50))
    struct.pack_into("<Q", t, 0x30, 0x50000000 | rec_ptr)
    struct.pack_into("<HHHBB", t, 0x38, w, h, 1, 1, fmt)
    struct.pack_into("<HH", t, 0x40, 5, mips)
    t[0x46] = 1
    t[0x4C] = 2
    t[0x60:0x68] = bytes.fromhex("4102ffffffffffff")
    return bytes(t)
