"""Find drawables whose shader group has a non-empty embedded texture dictionary.
   find_embedded_tex.py archive start stop [max]"""
import re, struct, sys, zlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import zhead, read_resource
arc = sys.argv[1]; start, stop = int(sys.argv[2], 0), int(sys.argv[3], 0)
limit = int(sys.argv[4]) if len(sys.argv) > 4 else 5
NAME = re.compile(rb"([a-z0-9_\-]{3,80})\.#(dr|ft|dd)\x00")
size = Path(arc).stat().st_size
out = Path("extract/zemb"); out.mkdir(parents=True, exist_ok=True)
found = 0
with open(arc, "rb") as f, open(arc, "rb") as g:
    base = start
    while base < min(stop, size) and found < limit:
        f.seek(base); win = f.read((1 << 26) + 32)
        for p in range(0, len(win) - 32, 4096):
            if win[p:p+16] != bytes(16) or not zhead(win[p+16:p+18]): continue
            try: s = zlib.decompressobj().decompress(win[p+16:p+16+0x20000], 0x10000)
            except zlib.error: continue
            m = NAME.search(s)
            if not m or m.group(2) != b"dr" or len(s) < 0x60: continue
            sg = struct.unpack_from("<Q", s, 0x10)[0]
            if sg >> 28 != 5 or (sg & 0xFFFFFFF) + 0x10 > len(s): continue
            td = struct.unpack_from("<Q", s, (sg & 0xFFFFFFF) + 8)[0]
            if td >> 28 != 5 or (td & 0xFFFFFFF) + 0x40 > len(s): continue
            c = struct.unpack_from("<H", s, (td & 0xFFFFFFF) + 0x28)[0]
            if 0 < c < 100:
                data, streams = read_resource(g, base + p, size)
                nm = f"{m.group(1).decode()}@{base+p:012x}"
                (out / f"{nm}.res").write_bytes(data)
                (out / f"{nm}.res.streams").write_text(" ".join(str(x[2]) for x in streams))
                print(nm, "embedded textures", c, "bytes", len(data), flush=True)
                found += 1
                if found >= limit: break
        base += 1 << 26
