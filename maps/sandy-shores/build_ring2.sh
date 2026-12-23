#!/bin/bash
# build_ring2.sh: far scenery again with the collision it already has
cd /d/SANDY || exit 1; JOBS=9 bash tools/build_far.sh
export BOUNDS=D:/SANDY/out/far/bounds; ls out/far/zdr/*.zdr | xargs -P 6 -n 12 python tools/embed_bounds.py > out/far/embed.txt 2>&1; grep -iE "error" out/far/embed.txt
ZLOD=12000 bash tools/make_types.sh out/far/vc2vi_sar out/far/zdr; echo ALL DONE $(date +%T)
