"""List archetypes (CBaseArchetypeDef) in carved .sys pages of map-types resources and match names.
Usage: ztyp_dump.py names.txt file.sys [file.sys...]"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from meta7a import Meta  # noqa: E402
from make_test_zmap import joaat  # noqa: E402

ARCH = 0x82D6FC83


def load_names(path):
    names = {}
    for line in Path(path).read_text("utf-8", errors="replace").splitlines():
        if line.startswith("#") or "|" not in line:
            continue
        n = line.split("|")[1].strip().lower()
        names[joaat(n)] = n
    return names


def archetypes(m):
    out = []
    for b in m.blocks:
        if b["hash"] != ARCH:
            continue
        raw = m.data(b["ptr"], b["size"])
        size = m.structs[ARCH]["size"]
        for i in range(len(raw) // size):
            a = raw[i * size:(i + 1) * size]
            out.append({
                "index": i, "block_ptr": b["ptr"], "size": size,
                "name": struct.unpack_from("<I", a, 0x74)[0],
                "txd": struct.unpack_from("<I", a, 0x78)[0],
                "dwd": struct.unpack_from("<I", a, 0x7C)[0],
                "phys": struct.unpack_from("<I", a, 0x80)[0],
                "asset": struct.unpack_from("<I", a, 0x88)[0],
                "bbmin": struct.unpack_from("<3f", a, 0x40), "bbmax": struct.unpack_from("<3f", a, 0x4C),
                "lod": struct.unpack_from("<f", a, 0x38)[0],
            })
    return out


def main():
    names = load_names(sys.argv[1])
    for p in sys.argv[2:]:
        m = Meta(Path(p).read_bytes())
        arch = archetypes(m)
        print(f"== {Path(p).name}: {len(arch)} archetypes, struct size 0x{m.structs[ARCH]['size']:x}")
        for a in arch:
            print(f"  {a['name']:08x} {names.get(a['name'], '?'):40} asset={a['asset']:08x} {names.get(a['asset'], '')} "
                  f"txd={a['txd']:08x} phys={a['phys']:08x} lod={a['lod']:.0f} "
                  f"size={[round(a['bbmax'][k] - a['bbmin'][k], 1) for k in range(3)]}")


if __name__ == "__main__":
    main()
