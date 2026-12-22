"""Merge several `cwx world` exports into one folder and cut the meshes by tile.

    python -I ny_split.py <out_dir> <export_dir> [<export_dir> ...] [--size 200]

out_dir/tex: every texture (first export that has a name wins) + textures.txt.
out_dir/tiles/<tx>_<ty>.txt: every "g" block (with its "e" line) that has a triangle centroid in that
tile, so ny_build.py --mesh reads only its own part. Blocks crossing tiles go to each of them.
"""
import shutil
import sys
from collections import defaultdict
from pathlib import Path


def main():
    args = [a for a in sys.argv[1:]]
    size = 200.0
    if "--size" in args:
        i = args.index("--size")
        size = float(args[i + 1])
        del args[i:i + 2]
    out, exps = Path(args[0]), [Path(a) for a in args[1:]]
    (out / "tex").mkdir(parents=True, exist_ok=True)
    (out / "tiles").mkdir(exist_ok=True)
    have = {}
    for e in exps:
        for line in open(e / "tex" / "textures.txt"):
            n = line.split()[0]
            if n not in have:
                have[n] = line
                shutil.copyfile(e / "tex" / f"{n}.bin", out / "tex" / f"{n}.bin")
    with open(out / "tex" / "textures.txt", "w") as f:
        f.writelines(have.values())
    files = {}

    def emit(ent, block):
        vs = [b for b in block if b[0] == "v"]
        tiles = set()
        for b in block:
            if b[0] == "f":
                p = b.split()
                a, bb, c = (vs[int(k)].split() for k in p[1:4])
                mx = (float(a[1]) + float(bb[1]) + float(c[1])) / 3
                my = (float(a[2]) + float(bb[2]) + float(c[2])) / 3
                tiles.add((int(mx // size), int(my // size)))
        for t in tiles:
            if t not in files:
                files[t] = open(out / "tiles" / f"{t[0]}_{t[1]}.txt", "w")
            files[t].write(ent)
            files[t].writelines(block)

    for e in exps:
        ent, block = "e ?\n", []
        for line in open(e / "mesh.txt"):
            c = line[0]
            if c == "e" or c == "g":
                if block:
                    emit(ent, block)
                block = []
                if c == "e":
                    ent = line
                else:
                    block = [line]
            elif c in "vfl" and block:
                block.append(line)
        if block:
            emit(ent, block)
    for f in files.values():
        f.close()
    print(f"{len(have)} textures, {len(files)} tiles")


if __name__ == "__main__":
    main()
