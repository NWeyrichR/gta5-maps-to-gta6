"""Carve texture dictionaries (pgDictionary<grcTexture>) from an RPF9 archive.
   find_txd.py archive outdir [max] [maxbytes]"""
import struct, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import zhead, read_resource

arc, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 5
maxb = int(sys.argv[4]) if len(sys.argv) > 4 else 1 << 21
size = Path(arc).stat().st_size
found = 0
with open(arc, "rb") as f, open(arc, "rb") as g:
    base = 0
    while base < size and found < limit:
        f.seek(base); win = f.read((1 << 26) + 32)
        for p in range(0, len(win) - 32, 4096):
            if win[p:p+16] != bytes(16) or not zhead(win[p+16:p+18]): continue
            try: s = zlib.decompressobj().decompress(win[p+16:p+16+0x20000], 0x200)
            except zlib.error: continue
            if len(s) < 0x40: continue
            h, c1, cap1, t, c2, cap2 = struct.unpack_from("<QHHQHH", s, 0x20)
            if h >> 28 == 5 and t >> 28 == 5 and 0 < c1 == c2 == cap1 == cap2 < 200 and s[0x10:0x14] != b"0DRP":
                data, streams = read_resource(g, base + p, size)
                if len(data) > maxb: continue
                nm = f"txd@{base+p:012x}"
                (out / f"{nm}.res").write_bytes(data)
                (out / f"{nm}.res.streams").write_text(" ".join(str(x[2]) for x in streams))
                print(nm, "count", c1, "bytes", len(data), flush=True)
                found += 1
                if found >= limit: break
        base += 1 << 26
