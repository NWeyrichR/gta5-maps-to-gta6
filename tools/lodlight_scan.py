"""Scans an archive for map files that hold distant lights. Usage: lodlight_scan.py archive out.jsonl [workers]"""
import json, struct, sys, time, zlib
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from carve_meta import zhead, inflate_at
from meta7a import Meta
W = 1 << 26


def count(m, raw, base, h):
    r = {}
    for q in m.structs[h]["members"]:
        if q["type"] == 0x52:
            n = struct.unpack_from("<H", raw, base + q["offset"] + 8)[0]
            if n: r[f"{q['hash']:08x}"] = n
    return r


def work(a):
    path, base = a
    out, metas = [], 0
    with open(path, "rb") as f, open(path, "rb") as g:
        f.seek(base); win = f.read(W)
        z = bytes(16)
        for p in range(0, len(win) - 64, 4096):
            if win[p:p + 16] != z or not zhead(win[p + 16:p + 18]): continue
            try: head = zlib.decompressobj().decompress(win[p + 16:p + 1040], 64)
            except zlib.error: continue
            if head[0x10:0x15] != b"0DRP\x7a": continue
            metas += 1
            try:
                sysb, _ = inflate_at(g, base + p + 16); m = Meta(sysb)
                if 0x793441f4 not in m.structs: continue
                root = next(b for b in m.blocks if b["hash"] == 0xd3593fa6); raw = m.data(root["ptr"], root["size"])
                l, d = count(m, raw, 496, 0x87ac4538), count(m, raw, 656, 0x793441f4)
                if l or d: out.append({"at": base + p, "lod": l, "dist": d})
            except Exception: continue
    return base, metas, out


if __name__ == "__main__":
    path, n = sys.argv[1], int(sys.argv[3]) if len(sys.argv) > 3 else 8
    size, t, tot, hit = Path(path).stat().st_size, time.time(), 0, 0
    with Pool(n) as P, open(sys.argv[2], "w") as o:
        for i, (b, m, r) in enumerate(P.imap_unordered(work, [(path, x) for x in range(0, size, W)])):
            tot += m; hit += len(r)
            for x in r: o.write(json.dumps(x) + "\n")
            if r: o.flush()
    print(f"{tot} metas, {hit} with distant lights, {time.time() - t:.0f} s")
