#!/bin/bash
# redo.sh: tiles of out/ny/redo.txt again, their collision put back, types and menu map
cd /d/SANDY || exit 1; TILES=out/ny/redo.txt JOBS=5 bash tools/build_all.sh; echo tiles $(date +%T)
while read x y; do ls out/ny/tiles/vc2vi_ss_${x}_m${y#-}.zdr out/ny/tiles/vc2vi_ss_${x}_m${y#-}_?.zdr 2>/dev/null; done < out/ny/redo.txt | BOUNDS=D:/SANDY/out/ny/bounds xargs -P 4 -n 10 python tools/embed_bounds.py > out/ny/embed_redo.txt 2>&1; grep -iE "error|fail" out/ny/embed_redo.txt
bash tools/make_types.sh out/ny/vc2vi_ss out/ny/tiles; python tools/maptile.py out/maptile > out/maptile.log 2>&1; echo ALL DONE $(date +%T)
