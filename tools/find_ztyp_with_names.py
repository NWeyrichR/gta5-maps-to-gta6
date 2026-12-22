"""Scan an archive range for map-types resources holding archetypes from a name list.
Usage: find_ztyp_with_names.py archive names.txt outdir start stop [max]"""
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import zhead, inflate_at, read_resource  # noqa: E402
from meta7a import Meta  # noqa: E402
from ztyp_dump import load_names, archetypes  # noqa: E402

PAGE = 4096
WINDOW = 1 << 26


def main():
    arc, names_path, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    start, stop = int(sys.argv[4], 0), int(sys.argv[5], 0)
    limit = int(sys.argv[6]) if len(sys.argv) > 6 else 10
    out.mkdir(parents=True, exist_ok=True)
    names = load_names(names_path)
    want = struct.pack("<I", 0xD98BB561)
    found = seen = 0
    size = Path(arc).stat().st_size
    with open(arc, "rb") as f, open(arc, "rb") as g:
        base = start // PAGE * PAGE
        while base < stop and found < limit:
            f.seek(base)
            win = f.read(WINDOW + 32)
            for p in range(0, min(WINDOW, stop - base), PAGE):
                if win[p:p + 16] != bytes(16) or not zhead(win[p + 16:p + 18]):
                    continue
                try:
                    head = zlib.decompressobj().decompress(win[p + 16:p + 4112], 64)
                except zlib.error:
                    continue
                if head[0x10:0x15] != b"0DRP\x7a":
                    continue
                try:
                    sysb, _ = inflate_at(g, base + p + 16)
                except (ValueError, zlib.error):
                    continue
                if want not in sysb:
                    continue
                seen += 1
                try:
                    arch = archetypes(Meta(sysb))
                except Exception:  # noqa: BLE001
                    continue
                hits = [names[a["name"]] for a in arch if a["name"] in names]
                if hits:
                    name = f"{base + p:012x}"
                    (out / f"{name}.sys").write_bytes(sysb)
                    print(f"{name} sys={len(sysb)} archetypes={len(arch)} known={hits[:6]}", flush=True)
                    found += 1
                    if found >= limit:
                        break
            base += WINDOW
    print(f"map-types files checked: {seen}, with known names: {found}")


if __name__ == "__main__":
    main()
