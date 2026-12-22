"""Sample meta (PRD0 0x7a) resources across an archive and list their struct hashes."""
import struct
import sys
import zlib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import zhead, inflate_at  # noqa: E402

KNOWN = {0xd3593fa6: "CMapData", 0xd98bb561: "CMapTypes", 0xce501483: "CEntityDef", 0x82d6fc83: "CBaseArchetypeDef",
         0xf14a15be: "fwInstancedMapData", 0x10506455: "CMloArchetypeDef", 0x09cc28be: "CMloInstanceDef"}


def structs(sysb):
    n_struct = struct.unpack_from("<H", sysb, 0x48)[0]
    ptr = struct.unpack_from("<Q", sysb, 0x28)[0]
    if ptr >> 28 != 5:
        return []
    o = ptr & 0xFFFFFFF
    return [struct.unpack_from("<I", sysb, o + 32 * i)[0] for i in range(n_struct) if o + 32 * i + 4 <= len(sysb)]


def main():
    path = sys.argv[1]
    step = int(sys.argv[2], 0) if len(sys.argv) > 2 else 1 << 32
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    size = Path(path).stat().st_size
    tally = Counter()
    with open(path, "rb") as f, open(path, "rb") as g:
        for base in range(0, size, step):
            f.seek(base)
            win = f.read(1 << 26)
            got = 0
            for p in range(0, len(win) - 4096, 4096):
                if win[p:p + 16] != bytes(16) or not zhead(win[p + 16:p + 18]):
                    continue
                try:
                    head = zlib.decompressobj().decompress(win[p + 16:p + 4112], 64)
                except zlib.error:
                    continue
                if head[0x10:0x15] != b"0DRP\x7a":
                    continue
                sysb, _ = inflate_at(g, base + p + 16)
                hs = structs(sysb)
                names = [KNOWN.get(h, f"{h:08x}") for h in hs]
                for nm in names:
                    tally[nm] += 1
                print(f"{base + p:012x} sys={len(sysb)} n={len(hs)} {names[:14]}")
                got += 1
                if got >= per:
                    break
    print(tally.most_common(20))


if __name__ == "__main__":
    main()
