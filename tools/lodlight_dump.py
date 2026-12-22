"""Prints the distant light tables (LODLightsSOA / DistantLODLightsSOA) of unpacked stock map files.
Usage: lodlight_dump.py file.sys [...]"""
import glob, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from meta7a import Meta
SIZE = {0x10: 1, 0x11: 1, 0x12: 2, 0x13: 2, 0x14: 4, 0x15: 4, 0x20: 2, 0x21: 4, 0x17: 8, 0x33: 16, 0x34: 16, 0x32: 12, 0x4a: 4}


def arr(m, raw, off):
    ref, n = struct.unpack_from("<QH", raw, off)
    if not ref or not n: return None, 0, n
    b = m.blocks[(ref & 0xfff) - 1]
    return b, ref >> 20, n


def main():
    schema = False
    for p in sys.argv[1:]:
        try: m = Meta(Path(p).read_bytes())
        except Exception: continue
        if 0x87ac4538 not in m.structs: continue
        root = next(b for b in m.blocks if b["hash"] == 0xd3593fa6)
        raw = m.data(root["ptr"], root["size"])
        if not schema:
            schema = True
            for h in (0x87ac4538, 0x793441f4):
                print(f"struct {h:08x} size {m.structs[h]['size']}")
                for q in m.structs[h]["members"]: print(f"   {q['hash']:08x} +{q['offset']} t{q['type']:02x}.{q['sub']} ref{q['ref']} {q['extra']:08x}")
        out = []
        for h, base in ((0x87ac4538, 496), (0x793441f4, 656)):
            for q in m.structs[h]["members"]:
                if q["type"] == 0x52:
                    b, o, n = arr(m, raw, base + q["offset"])
                    if n: out.append(f"{'LOD' if base == 496 else 'DIST'} {q['hash']:08x} n={n} block={b and hex(b['hash'])}/{b and b['size']} first={m.data(b['ptr'], b['size'])[o:o + 32].hex() if b else None}")
        if out: print(Path(p).name, "flags", struct.unpack_from("<2I", raw, 128), "extents", [round(v) for v in struct.unpack_from("<3f", raw, 144) + struct.unpack_from("<3f", raw, 160)]); print("  " + "\n  ".join(out))


main()
