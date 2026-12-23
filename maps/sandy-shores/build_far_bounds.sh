#!/bin/bash
# build_far_bounds.sh: solid ground for the far scenery. sarl_* (simple version of a tile): the big triangles of the FULL tile, so both
# versions have the same ground; saro_* (surroundings): what is seen. Then into the drawables and the far map.
cd /d/SANDY; export BOUNDS=D:/SANDY/out/far/bounds
tr -d '\r' < out/far/list.txt | grep -v sarc | sort -k5 -n -r | while read -r n r; do [ out/far/bounds/$n.zbn -nt out/far/list.txt ] || echo "$n $r"; done | xargs -P ${JOBS:-4} -L 1 sh -c 'case $0 in *sarl*) MIN_AREA=0.25 python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn;; *) SIZE=$3 MESH=D:/SANDY/out/far/$0.txt python tools/ny_bound.py $1 $2 out/far/bounds/$0.zbn;; esac || echo FAIL $0' > out/far/bounds.txt 2>&1
grep -E "FAIL|Error|no solid" out/far/bounds.txt | sort | uniq -c; echo bounds $(ls out/far/bounds | wc -l) $(du -sm out/far/bounds | cut -f1)MB
ls out/far/zdr/*.zdr | xargs -P ${JOBS:-4} -n 12 python tools/embed_bounds.py > out/far/embed.txt 2>&1; grep -iE "error" out/far/embed.txt; wc -l < out/far/embed.txt
ls out/far/bounds/*.zbn | xargs -P ${JOBS:-4} -n 12 python tools/check_bounds.py | grep -v " 0 bad"
ZLOD=12000 bash tools/make_types.sh out/far/vc2vi_sar out/far/zdr
echo FARBOUNDS DONE
