"""Find drawable resources (<name>.#dr in the system page) whose name is in a name list.
Usage: find_drawables.py archive names.txt outdir start stop [max] [maxbytes]
Writes <name>@<offset>.res (all inflated streams, system then graphics) and prints the stream sizes."""
import re
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import zhead, read_resource  # noqa: E402

PAGE = 4096
WINDOW = 1 << 26
import os
SUFFIX = os.environ.get("SUFFIX", "dr").encode()
NAME = re.compile(rb"([a-z0-9_\-]{3,80})\.#" + SUFFIX + rb"\x00")


def load_names(path):
    out = set()
    for line in Path(path).read_text("utf-8", errors="replace").splitlines():
        if "|" in line and not line.startswith("#"):
            out.add(line.split("|")[1].strip().lower())
    return out


def main():
    arc, names_path, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    start, stop = int(sys.argv[4], 0), int(sys.argv[5], 0)
    limit = int(sys.argv[6]) if len(sys.argv) > 6 else 10
    maxbytes = int(sys.argv[7]) if len(sys.argv) > 7 else 1 << 20
    names = None if names_path == "-" else load_names(names_path)
    out.mkdir(parents=True, exist_ok=True)
    size = Path(arc).stat().st_size
    found = checked = 0
    with open(arc, "rb") as f, open(arc, "rb") as g:
        base = start // PAGE * PAGE
        while base < min(stop, size) and found < limit:
            f.seek(base)
            win = f.read(WINDOW + 32)
            for p in range(0, min(WINDOW, stop - base), PAGE):
                if win[p:p + 16] != bytes(16) or not zhead(win[p + 16:p + 18]):
                    continue
                try:
                    first = zlib.decompressobj().decompress(win[p + 16:p + 16 + 0x20000], 0x10000)
                except zlib.error:
                    continue
                checked += 1
                if first[0x10:0x14] == b"0DRP":
                    continue
                m = NAME.search(first)
                if not m or (names is not None and m.group(1).decode() not in names):
                    continue
                data, streams = read_resource(g, base + p, size)
                if len(data) > maxbytes:
                    continue
                nm = m.group(1).decode()
                (out / f"{nm}@{base + p:012x}.res").write_bytes(data)
                (out / f"{nm}@{base + p:012x}.res.streams").write_text(" ".join(str(s[2]) for s in streams))
                print(f"{base + p:012x} {nm} total={len(data)} streams={[s[2] for s in streams]}", flush=True)
                found += 1
                if found >= limit:
                    break
            base += WINDOW
    print(f"checked {checked} resources, found {found}")


if __name__ == "__main__":
    main()
