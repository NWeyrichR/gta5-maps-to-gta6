"""Carve PRD0 type-0x7a meta resources (map data etc.) out of an RPF9 archive.

A resource starts at a 4 KiB boundary with 16 zero bytes, then zlib streams on 16-byte boundaries
(system page parts, then graphics). Small graphics pages of meta resources follow uncompressed.
This keeps the raw entry bytes (from the 4 KiB boundary to the end of the last stream, plus a
trailing raw tail up to the next 4 KiB boundary) together with the inflated system page.

Usage: carve_meta.py archive outdir [--start N] [--stop N] [--want-struct HEX] [--max N]
"""
import argparse
import struct
import zlib
from pathlib import Path

PAGE = 4096
WINDOW = 64 * 1024 * 1024


def inflate_at(f, off, limit=1 << 26):
    f.seek(off)
    d = zlib.decompressobj()
    out = bytearray()
    pos = off
    while not d.eof:
        chunk = f.read(1 << 16)
        if not chunk:
            raise ValueError("eof")
        out += d.decompress(chunk)
        if len(out) > limit:
            raise ValueError("too big")
        pos += len(chunk)
    end = pos - len(d.unused_data)
    return bytes(out), end


def zhead(b):
    return len(b) >= 2 and b[0] == 0x78 and (b[0] << 8 | b[1]) % 31 == 0 and not b[1] & 0x20


def read_resource(f, start, filesize):
    """start = 4 KiB boundary with 16 zero bytes. Returns (system_bytes, streams[(off,end,len)])."""
    off = start + 16
    streams = []
    data = bytearray()
    while off < filesize:
        f.seek(off)
        h = f.read(2)
        if not zhead(h):
            break
        try:
            blk, end = inflate_at(f, off)
        except (ValueError, zlib.error):
            break
        streams.append((off, end, len(blk)))
        data += blk
        nxt = (end + 15) // 16 * 16
        f.seek(end)
        if any(f.read(nxt - end)):
            break
        # next stream must continue this entry unless a new resource begins at a 4 KiB boundary
        if nxt % PAGE == 0:
            f.seek(nxt)
            if f.read(16) == bytes(16):
                break
        off = nxt
        if len(streams) > 4096:
            break
    return bytes(data), streams


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--start", type=lambda s: int(s, 0), default=0)
    ap.add_argument("--stop", type=lambda s: int(s, 0), default=None)
    ap.add_argument("--want-struct", type=lambda s: int(s, 16), default=0xD3593FA6)
    ap.add_argument("--max", type=int, default=50)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    size = a.archive.stat().st_size
    stop = min(size, a.stop or size)
    found = scanned = 0
    with a.archive.open("rb") as f, a.archive.open("rb") as g:
        base = a.start // PAGE * PAGE
        while base < stop and found < a.max:
            f.seek(base)
            win = f.read(min(WINDOW, stop - base) + 32)
            for p in range(0, min(WINDOW, stop - base), PAGE):
                if win[p:p + 16] != bytes(16) or not zhead(win[p + 16:p + 18]):
                    continue
                scanned += 1
                start = base + p
                try:
                    head = zlib.decompressobj().decompress(win[p + 16:p + 16 + 4096], 64)
                except zlib.error:
                    continue
                if head[0x10:0x15] != b"0DRP\x7a":
                    continue
                try:
                    first, _ = inflate_at(g, start + 16)
                except (ValueError, zlib.error):
                    continue
                if struct.pack("<I", a.want_struct) not in first:
                    continue
                sysdata, streams = read_resource(g, start, size)
                end = streams[-1][1] if streams else start
                g.seek(start)
                raw = g.read((end + PAGE - 1) // PAGE * PAGE - start)
                name = f"{start:012x}"
                (a.out / f"{name}.raw").write_bytes(raw)
                (a.out / f"{name}.sys").write_bytes(sysdata)
                print(f"{name} raw={len(raw)} sys={len(sysdata)} streams={len(streams)} "
                      f"lens={[s[2] for s in streams][:6]}")
                found += 1
                if found >= a.max:
                    break
            base += WINDOW
    print(f"scanned {scanned} resource starts, kept {found}")


if __name__ == "__main__":
    main()
