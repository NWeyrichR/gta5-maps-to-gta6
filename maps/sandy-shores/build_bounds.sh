#!/bin/bash
# build_bounds.sh: collision of every tile (TILES = list), biggest first, then into the tiles, checked; archetypes at the end
cd /d/SANDY || exit 1; T=${TILES:-out/ny/tiles_core.txt}; J=${JOBS:-6}
tr -d '\r' < $T | while read x y; do n=vc2vi_ss_${x}_m${y#-}; [ -f out/ny/tiles/$n.zdr ] && echo "$(stat -c %s extract/hd?/tiles/${x}_$y.txt 2>/dev/null | awk '{s+=$1} END{print s+0}') $x $y $n"; done | sort -rn | cut -d' ' -f2- > out/bounds_list.txt
# RESUME=<file>: collision newer than that file is kept
while read x y n; do [ -n "$RESUME" ] && [ out/ny/bounds/$n.zbn -nt "$RESUME" ] || echo "$x $y $n"; done < out/bounds_list.txt > out/bounds_left.txt; echo "to do: $(wc -l < out/bounds_left.txt)"
xargs -a out/bounds_left.txt -P $J -L 1 sh -c 'python tools/ny_bound.py $0 $1 out/ny/bounds/$2.zbn || echo FAIL $2' > out/bounds.txt 2>&1
grep -E "FAIL|Error" out/bounds.txt; echo "bounds: $(wc -l < out/bounds.txt) lines"
while read x y n; do [ -f out/ny/bounds/$n.zbn ] && echo out/ny/tiles/$n.zdr; done < out/bounds_list.txt | xargs -P $J -n 4 python tools/embed_bounds.py > out/embed.txt 2>&1; grep -iE "error" out/embed.txt
while read x y n; do [ -f out/ny/bounds/$n.zbn ] && echo out/ny/bounds/$n.zbn; done < out/bounds_list.txt | xargs -P $J -n 9 python tools/check_bounds.py | grep -v " 0 bad"
bash tools/make_types.sh out/ny/vc2vi_ss out/ny/tiles; bash tools/make_types.sh out/ny/vc2vi_sd out/ny/detail; echo BUILD DONE $(date +%T)
